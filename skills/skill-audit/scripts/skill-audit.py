#!/usr/bin/env python3
"""skill-audit.py — which installed skills actually fired in the last N days?

Every skill loaded at session start costs prompt tokens, so periodic audits help
identify unused skills and broken symlinks before pruning.

Ground-truth signal: a skill firing is a `tool_use` block with name "Skill" and
`input.skill = <name>` in a session transcript under ~/.claude/projects/**/*.jsonl.

Usage:
  python3 scripts/skill-audit.py [--days 30] [--skills-dir PATH] [--projects-dir PATH] [--out report.md] [--json]
"""
from __future__ import annotations

import argparse
import json
import os
import socket
import sys
from collections import defaultdict
from datetime import datetime, timedelta, timezone
from pathlib import Path

DEFAULT_SKILLS_DIR = Path.home() / ".claude" / "skills"
DEFAULT_PROJECTS_DIR = Path.home() / ".claude" / "projects"


def installed_skills(skills_dir: Path) -> list[str]:
    """Skill names = entries in skills_dir holding a SKILL.md (dir or valid symlink)."""
    out: list[str] = []
    if not skills_dir.exists():
        return out
    for entry in sorted(skills_dir.iterdir()):
        if entry.is_dir() and (entry / "SKILL.md").exists():
            out.append(entry.name)
    return out


def broken_symlinks(skills_dir: Path) -> list[str]:
    """Names in skills_dir that are symlinks whose target does not resolve."""
    out: list[str] = []
    if not skills_dir.exists():
        return out
    for entry in sorted(skills_dir.iterdir()):
        if entry.is_symlink() and not entry.exists():
            out.append(entry.name)
    return out


def _norm(skill: str) -> str:
    """Normalise a fired skill name to its bare slug (drop a plugin: namespace)."""
    return skill.split(":")[-1].strip()


def scan_firings(projects_dir: Path, days: int) -> tuple[dict[str, int], dict[str, str]]:
    """Return ({skill: count}, {skill: last_iso}) over firings within `days`."""
    cutoff = datetime.now(timezone.utc) - timedelta(days=days)
    cutoff_epoch = cutoff.timestamp()
    counts: dict[str, int] = defaultdict(int)
    last_seen: dict[str, str] = {}

    if not projects_dir.exists():
        return dict(counts), last_seen

    for root, _dirs, files in os.walk(projects_dir):
        for fn in files:
            if not fn.endswith(".jsonl"):
                continue
            fp = os.path.join(root, fn)
            try:
                if os.path.getmtime(fp) < cutoff_epoch - 172800:  # 2d slack
                    continue
            except OSError:
                continue
            try:
                fh = open(fp, "rb")
            except OSError:
                continue
            with fh:
                for raw in fh:
                    if b'"Skill"' not in raw:
                        continue
                    try:
                        obj = json.loads(raw)
                    except ValueError:
                        continue
                    ts = obj.get("timestamp")
                    if not isinstance(ts, str):
                        continue
                    try:
                        when = datetime.fromisoformat(ts.replace("Z", "+00:00"))
                    except ValueError:
                        continue
                    if when < cutoff:
                        continue
                    msg = obj.get("message") or {}
                    content = msg.get("content")
                    if not isinstance(content, list):
                        continue
                    for c in content:
                        if (
                            isinstance(c, dict)
                            and c.get("type") == "tool_use"
                            and c.get("name") == "Skill"
                        ):
                            skill = _norm(str((c.get("input") or {}).get("skill", "")))
                            if not skill:
                                continue
                            counts[skill] += 1
                            if ts > last_seen.get(skill, ""):
                                last_seen[skill] = ts
    return dict(counts), last_seen


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--days", type=int, default=30)
    ap.add_argument("--skills-dir", type=Path, default=DEFAULT_SKILLS_DIR)
    ap.add_argument("--projects-dir", type=Path, default=DEFAULT_PROJECTS_DIR)
    ap.add_argument("--out", type=str, default="")
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args(argv)

    skills_dir = args.skills_dir.expanduser().resolve()
    projects_dir = args.projects_dir.expanduser().resolve()

    installed = installed_skills(skills_dir)
    broken = broken_symlinks(skills_dir)
    counts, last_seen = scan_firings(projects_dir, args.days)
    installed_set = set(installed)

    fired = {s: counts[s] for s in installed if counts.get(s, 0) > 0}
    foreign = {s: n for s, n in counts.items() if s not in installed_set}

    def alias_in_foreign(skill: str) -> str | None:
        for f in foreign:
            if f != skill and (f in skill or skill in f):
                return f
        return None

    zero: list[str] = []
    aliased: dict[str, str] = {}
    for s in installed:
        if counts.get(s, 0) > 0:
            continue
        a = alias_in_foreign(s)
        if a:
            aliased[s] = a
        else:
            zero.append(s)

    if args.json:
        payload = {
            "days": args.days,
            "skills_dir": str(skills_dir),
            "installed": len(installed),
            "fired": len(fired),
            "zero_fires": zero,
            "fired_detail": {s: {"count": counts[s], "last": last_seen.get(s, "")} for s in fired},
            "aliased": aliased,
            "foreign_fires": foreign,
            "broken_symlinks": broken,
        }
        print(json.dumps(payload, indent=2))
        return 0

    lines: list[str] = []
    lines.append(f"# Skill audit — last {args.days} days")
    lines.append("")
    lines.append(
        f"Installed: **{len(installed)}**  ·  Fired: **{len(fired)}**  ·  "
        f"Zero-fires (delete candidates): **{len(zero)}**  ·  "
        f"Broken symlinks: **{len(broken)}**"
    )
    lines.append("")
    if broken:
        lines.append(f"## Broken symlinks (dangling, not counted in installed) — {len(broken)}")
        lines.append("")
        lines.append(", ".join(broken))
        lines.append("")
    lines.append("## Fired (keep) — by frequency")
    lines.append("")
    lines.append("| skill | fires | last fired |")
    lines.append("|---|--:|---|")
    for s in sorted(fired, key=lambda k: (-counts[k], k)):
        lines.append(f"| {s} | {counts[s]} | {last_seen.get(s,'')[:10]} |")
    lines.append("")
    lines.append(f"## Zero fires in {args.days}d (delete candidates) — {len(zero)}")
    lines.append("")
    lines.append(
        "Scope caveats before deleting: (1) this sees this machine's transcripts only "
        f"(`{projects_dir}` on {socket.gethostname().split('.')[0]}), so domain skills "
        "exercised on another workstation or CI runner read as zero here; "
        "(2) firings are matched by exact invocation name — check the aliased section below."
    )
    lines.append("")
    lines.append(", ".join(zero) if zero else "_(none)_")
    if aliased:
        lines.append("")
        lines.append("## Likely aliased (KEEP — fired under another name)")
        lines.append("")
        for s, a in sorted(aliased.items()):
            lines.append(f"- {s} -> used as `{a}` ({foreign.get(a, 0)} fires)")
    if foreign:
        lines.append("")
        lines.append("## Fired but NOT in skills-dir (project-local / removed)")
        lines.append("")
        for s in sorted(foreign, key=lambda k: -foreign[k]):
            lines.append(f"- {s} ({foreign[s]})")
    report = "\n".join(lines)

    if args.out:
        Path(args.out).expanduser().write_text(report + "\n", encoding="utf-8")
        print(f"wrote {args.out}")
    else:
        print(report)
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
