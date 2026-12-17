#!/usr/bin/env python3
"""tldr-preflight.py — compact ground-truth snapshot for `/tldr` recaps.

Replaces repetitive git/gh shell calls in `/tldr` with one deterministic pass:
- Current repo branch, ahead/behind vs upstream, dirty/untracked count
- Recent commits (limit 5)
- Open PRs by current repo (via `gh pr list` with 6s timeout, fail-soft on offline/rate-limit)

Usage:
  python3 scripts/tldr-preflight.py --help
  python3 scripts/tldr-preflight.py [--repo PATH] [--no-gh] [--json]
"""
from __future__ import annotations

import argparse
import json
import shutil
import socket
import subprocess
from pathlib import Path


def _run(cmd: list[str], cwd: Path, timeout: int = 6) -> tuple[int, str]:
    try:
        proc = subprocess.run(cmd, cwd=str(cwd), capture_output=True, text=True, timeout=timeout)
        return proc.returncode, proc.stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""


def gather_preflight(repo: Path, include_gh: bool = True) -> dict:
    rc, branch = _run(["git", "branch", "--show-current"], repo)
    if rc != 0:
        branch = "HEAD"
    _, status_raw = _run(["git", "status", "--porcelain"], repo)
    dirty_lines = [l for l in status_raw.splitlines() if l.strip()]

    _, ab_raw = _run(["git", "rev-list", "--left-right", "--count", "origin/main...HEAD"], repo)
    behind, ahead = 0, 0
    if ab_raw and len(ab_raw.split()) == 2:
        b_s, a_s = ab_raw.split()
        behind, ahead = int(b_s), int(a_s)

    _, recent_raw = _run(["git", "log", "-n", "5", "--oneline"], repo)
    recent_commits = [l for l in recent_raw.splitlines() if l.strip()]

    open_prs: list[dict] = []
    if include_gh and shutil.which("gh"):
        rc_gh, pr_raw = _run(
            ["gh", "pr", "list", "--limit", "5", "--json", "number,title,headRefName,isDraft"],
            repo,
            timeout=6,
        )
        if rc_gh == 0 and pr_raw:
            try:
                open_prs = json.loads(pr_raw)
            except json.JSONDecodeError:
                open_prs = []

    return {
        "host": socket.gethostname().split(".")[0],
        "repo": str(repo),
        "branch": branch,
        "ahead_origin_main": ahead,
        "behind_origin_main": behind,
        "dirty_count": len(dirty_lines),
        "dirty_preview": dirty_lines[:12],
        "recent_commits": recent_commits,
        "open_prs": open_prs,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Deterministic ground-truth preflight for /tldr.")
    ap.add_argument("--repo", type=Path, default=Path.cwd(), help="Repo directory (default: cwd)")
    ap.add_argument("--no-gh", action="store_true", help="Skip GitHub PR lookup")
    ap.add_argument("--json", action="store_true", help="Emit JSON")
    args = ap.parse_args(argv)

    data = gather_preflight(args.repo.resolve(), include_gh=not args.no_gh)
    if args.json:
        print(json.dumps(data, indent=2))
        return 0

    print(
        f"Host: {data['host']} | Branch: {data['branch']} "
        f"(+{data['ahead_origin_main']}/-{data['behind_origin_main']} vs origin/main) | "
        f"Dirty: {data['dirty_count']}"
    )
    if data["dirty_preview"]:
        print("Dirty files:", ", ".join(l[3:] for l in data["dirty_preview"][:6]))
    if data["open_prs"]:
        print("Open PRs:", "; ".join(f"#{p['number']} {p['title'][:45]}" for p in data["open_prs"]))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
