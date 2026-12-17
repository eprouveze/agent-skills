#!/usr/bin/env python3
"""skill-structural-check.py — deterministic frontmatter/symlink/budget audit for skill trees.

Checks:
- broken symlinks
- exact-case SKILL.md presence (catches lowercase skill.md even on case-insensitive macOS APFS)
- valid YAML frontmatter against bundled frontmatter-schema.json
- name == dir.name (for non-symlinked skill dirs)
- description length (min 40, max 300 hard cap, >240 advisory) and trigger phrase presence
- deprecated user_invocable underscore key
- oversized SKILL.md (>250L target / >500L limit)
- proposed (never-written) visibility heuristic

Usage:
  python3 scripts/skill-structural-check.py [--dir PATH] [--schema PATH] [--markers-file JSON] [--json] [--strict]
  python3 scripts/skill-structural-check.py --fix-safe   # ONLY renames user_invocable -> user-invocable
"""
from __future__ import annotations

import argparse
import json
import re
import sys
from pathlib import Path

import yaml

DEFAULT_SKILLS_DIR = Path.home() / ".claude" / "skills"
SCHEMA_PATH = Path(__file__).resolve().parent.parent / "frontmatter-schema.json"

TRIGGER_PATTERNS = [
    re.compile(r"use (when|on|for|before|after)", re.IGNORECASE),
    re.compile(r"trigger (on|when)", re.IGNORECASE),
    re.compile(r'"[^"]{3,}"'),
    re.compile(r"'[^']{3,}'"),
]


def load_schema(schema_path: Path = SCHEMA_PATH) -> dict:
    if not schema_path.exists():
        return {}
    return json.loads(schema_path.read_text(encoding="utf-8"))


def load_markers(markers_path: Path | None) -> tuple[list[str], list[str]]:
    if markers_path and markers_path.exists():
        data = json.loads(markers_path.read_text(encoding="utf-8"))
        return list(data.get("brand_names", [])), list(data.get("personal_markers", []))
    return [], [str(Path.home())]


def split_frontmatter(text: str) -> tuple[dict | None, str]:
    """Return (frontmatter_dict_or_None, body). None frontmatter means parse/format failure."""
    if not text.startswith("---"):
        return None, text
    m = re.match(r"^---\r?\n(.*?)\r?\n---(?:\r?\n(.*))?$", text, re.DOTALL)
    if not m:
        return None, text
    fm_text, body = m.group(1), m.group(2) or ""
    try:
        fm = yaml.safe_load(fm_text) or {}
    except yaml.YAMLError:
        return None, body
    if not isinstance(fm, dict):
        return None, body
    return fm, body


def _exact_skill_md(entry: Path) -> tuple[Path | None, str | None]:
    """Return (SKILL.md path, issue_if_missing_or_wrong_case) with case-sensitive check on APFS."""
    try:
        resolved = entry.resolve()
        if not resolved.is_dir():
            return None, None
        entries = {p.name: p for p in resolved.iterdir()}
    except OSError:
        return None, None
    if "SKILL.md" in entries and entries["SKILL.md"].is_file():
        return entries["SKILL.md"], None
    if "skill.md" in entries:
        return entries["skill.md"], "lowercase 'skill.md' — must be uppercase 'SKILL.md'"
    return None, None


def find_skill_entries(skills_dir: Path) -> tuple[list[tuple[Path, Path, str | None]], list[dict]]:
    """Return ([(skill_dir, skill_md, case_issue)], broken_symlinks)."""
    real: list[tuple[Path, Path, str | None]] = []
    broken: list[dict] = []
    if not skills_dir.exists():
        return real, broken
    for entry in sorted(skills_dir.iterdir()):
        if entry.name.startswith(".") or entry.name in ("_archived", "synced", "anatomy"):
            continue
        if entry.is_symlink() and not entry.exists():
            try:
                target = str(entry.readlink())
            except OSError:
                target = "?"
            broken.append({"name": entry.name, "target": target})
            continue
        if entry.is_dir():
            skill_md, case_issue = _exact_skill_md(entry)
            if skill_md is not None:
                real.append((entry, skill_md, case_issue))
    return real, broken


def has_trigger_phrase(description: str) -> bool:
    return any(p.search(description) for p in TRIGGER_PATTERNS)


def check_frontmatter(skill_dir: Path, skill_md: Path, case_issue: str | None, schema: dict) -> tuple[list[dict], list[dict], int, int]:
    """Return (violations, warnings, desc_len, lines)."""
    violations: list[dict] = []
    warnings: list[dict] = []
    if case_issue:
        violations.append({"field": "(filename)", "issue": case_issue})

    text = skill_md.read_text(encoding="utf-8", errors="replace")
    lines = len(text.splitlines())
    fm, _body = split_frontmatter(text)

    if fm is None:
        violations.append({"field": "(frontmatter)", "issue": "missing or unparsable YAML frontmatter block"})
        return violations, warnings, 0, lines

    fields = (schema or {}).get("fields", {})

    for key, spec in fields.items():
        if "." in key:
            continue
        if spec.get("required") and key not in fm:
            violations.append({"field": key, "issue": "required field missing"})

    if not skill_dir.is_symlink() and "name" in fm and fm["name"] != skill_dir.name:
        violations.append({
            "field": "name",
            "issue": f"name {fm['name']!r} does not match directory name {skill_dir.name!r}",
        })

    description = fm.get("description")
    desc_len = 0
    if isinstance(description, str):
        desc_len = len(description.strip())
        min_len = fields.get("description", {}).get("min_length", 40)
        max_len = fields.get("description", {}).get("max_length", 300)
        rec_max = fields.get("description", {}).get("recommended_max_length", 240)
        if desc_len < min_len:
            violations.append({
                "field": "description",
                "issue": f"description is {desc_len} chars, under min_length {min_len}",
            })
        if desc_len > max_len:
            violations.append({
                "field": "description",
                "issue": f"description is {desc_len} chars, exceeds {max_len}-char listing cap",
            })
        elif desc_len > rec_max:
            warnings.append({
                "field": "description",
                "issue": f"description is {desc_len} chars (>{rec_max} target)",
            })
        if not has_trigger_phrase(description):
            violations.append({
                "field": "description",
                "issue": "no obvious trigger phrase (no 'Use when/on' substring or quoted invocation string)",
            })

    if "user_invocable" in fm:
        violations.append({
            "field": "user_invocable",
            "issue": "deprecated underscore key — canonical is 'user-invocable' (hyphen)",
        })

    prog = (schema or {}).get("conventions", {}).get("progressive_disclosure", {})
    max_lines = prog.get("max_skill_md_lines", 500)
    rec_lines = prog.get("recommended_max_lines", 250)
    if lines > max_lines:
        violations.append({
            "field": "(size)",
            "issue": f"SKILL.md is {lines} lines (>{max_lines} hard limit)",
        })
    elif lines > rec_lines:
        warnings.append({
            "field": "(size)",
            "issue": f"SKILL.md is {lines} lines (>{rec_lines} progressive-disclosure target)",
        })

    return violations, warnings, desc_len, lines


def propose_visibility(
    skill_md: Path,
    fm: dict,
    brand_names: list[str],
    personal_markers: list[str],
) -> str | None:
    """Heuristic-only proposal. Never written to any file."""
    metadata = fm.get("metadata") if isinstance(fm.get("metadata"), dict) else {}
    if metadata.get("visibility"):
        return None

    text = skill_md.read_text(encoding="utf-8", errors="replace")

    for marker in personal_markers:
        if marker and marker in text:
            return "personal"
    for brand in brand_names:
        if brand and brand in text:
            return "personal"
    if re.search(r"/(?:Users|home)/[A-Za-z0-9._-]+", text):
        return "personal"

    meta_markers = ["orchestration", "task tracker", "memory.db", "SKILL.md", "session brief", "skill audit"]
    if any(m.lower() in text.lower() for m in meta_markers):
        return "meta"

    return "generic"


def run_report(skills_dir: Path, schema_path: Path = SCHEMA_PATH, markers_path: Path | None = None) -> dict:
    schema = load_schema(schema_path)
    brand_names, personal_markers = load_markers(markers_path)
    real_entries, broken = find_skill_entries(skills_dir)

    frontmatter_violations: dict[str, list[dict]] = {}
    warnings: dict[str, list[dict]] = {}
    proposed_visibility: dict[str, str] = {}
    total_desc_chars = 0

    for skill_dir, skill_md, case_issue in real_entries:
        v, w, desc_len, _lines = check_frontmatter(skill_dir, skill_md, case_issue, schema)
        total_desc_chars += desc_len
        if v:
            frontmatter_violations[skill_dir.name] = v
        if w:
            warnings[skill_dir.name] = w

        text = skill_md.read_text(encoding="utf-8", errors="replace")
        fm, _ = split_frontmatter(text)
        if fm is not None:
            proposal = propose_visibility(skill_md, fm, brand_names, personal_markers)
            if proposal:
                proposed_visibility[skill_dir.name] = proposal

    return {
        "skills_dir": str(skills_dir),
        "installed_real_dirs": len(real_entries),
        "total_desc_chars": total_desc_chars,
        "broken_symlinks": broken,
        "frontmatter_violations": frontmatter_violations,
        "warnings": warnings,
        "proposed_visibility": proposed_visibility,
    }


def apply_fix_safe(skills_dir: Path, dry_run_report: dict) -> list[str]:
    """Rename user_invocable -> user-invocable in-place for violating skills. Reversible, single-key rename only."""
    fixed: list[str] = []
    for skill_name, violations in dry_run_report["frontmatter_violations"].items():
        if not any(v["field"] == "user_invocable" for v in violations):
            continue
        skill_md = skills_dir / skill_name / "SKILL.md"
        if not skill_md.exists():
            continue
        text = skill_md.read_text(encoding="utf-8")
        new_text = re.sub(r"(?m)^user_invocable:", "user-invocable:", text, count=1)
        if new_text != text:
            skill_md.write_text(new_text, encoding="utf-8")
            fixed.append(skill_name)
    return fixed


def main(argv: list[str]) -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", type=Path, default=DEFAULT_SKILLS_DIR, help="Skill root directory to scan")
    ap.add_argument("--schema", type=Path, default=SCHEMA_PATH, help="Path to frontmatter-schema.json")
    ap.add_argument("--markers-file", type=Path, default=None, help="Optional JSON with brand_names and personal_markers lists")
    ap.add_argument("--json", action="store_true")
    ap.add_argument("--strict", action="store_true", help="Exit 1 if broken symlinks or frontmatter violations exist")
    ap.add_argument("--fix-safe", action="store_true", help="apply ONLY the user_invocable -> user-invocable rename")
    args = ap.parse_args(argv)

    skills_dir = args.dir.expanduser().resolve()
    report = run_report(skills_dir, schema_path=args.schema.expanduser().resolve(), markers_path=args.markers_file)

    if args.fix_safe:
        fixed = apply_fix_safe(skills_dir, report)
        if args.json:
            print(json.dumps({"fixed": fixed}, indent=2))
        else:
            print(f"renamed user_invocable -> user-invocable in: {', '.join(fixed) if fixed else '(none)'}")
        return 0

    if args.json:
        print(json.dumps(report, indent=2))
    else:
        lines: list[str] = [
            "# Skill structural check",
            "",
            f"Directory: `{report['skills_dir']}`",
            f"Skills scanned: **{report['installed_real_dirs']}** · Total desc chars: **{report['total_desc_chars']}**",
            f"Broken symlinks: **{len(report['broken_symlinks'])}**",
            f"Frontmatter violations: **{len(report['frontmatter_violations'])}** skill(s)",
            f"Warnings: **{len(report['warnings'])}** skill(s)",
            "",
        ]
        if report["broken_symlinks"]:
            lines.append("## Broken symlinks\n")
            for b in report["broken_symlinks"]:
                lines.append(f"- {b['name']} -> {b['target']} (stale)")
            lines.append("")
        if report["frontmatter_violations"]:
            lines.append("## Frontmatter violations\n")
            for name, violations in sorted(report["frontmatter_violations"].items()):
                for v in violations:
                    lines.append(f"- **{name}**: `{v['field']}` — {v['issue']}")
            lines.append("")
        if report["warnings"]:
            lines.append("## Warnings\n")
            for name, warns in sorted(report["warnings"].items()):
                for w in warns:
                    lines.append(f"- **{name}**: `{w['field']}` — {w['issue']}")
            lines.append("")
        if report["proposed_visibility"]:
            lines.append("## Proposed visibility (never auto-written)\n")
            for name, vis in sorted(report["proposed_visibility"].items()):
                lines.append(f"- {name}: {vis}")
        print("\n".join(lines))

    if args.strict and (report["broken_symlinks"] or report["frontmatter_violations"]):
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
