#!/usr/bin/env python3
"""diff-inventory.py — compact deterministic change & test-coverage inventory for reviews.

Replaces repetitive git diff / grep / test-discovery calls in `review`, `evaluate-implementation`,
and `second-opinion` with a single structured summary:
- Changed files vs merge-base(origin/main, HEAD) plus uncommitted edits
- Diffstat summary (+added/-removed lines per file)
- Modified/added symbol definitions (Python def/class, TS/JS function/class/export const)
- Matching existing test files and changed source files missing an obvious test twin.

Usage:
  python3 scripts/diff-inventory.py --help
  python3 scripts/diff-inventory.py [--base origin/main] [--json]
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

SYMBOL_RE = re.compile(
    r"^\+(?!\+\+)\s*(?:async\s+)?(?:def|class)\s+([A-Za-z_][A-Za-z0-9_]*)"
    r"|^\+(?!\+\+)\s*(?:export\s+(?:default\s+)?)?(?:async\s+)?function\s+([A-Za-z_][A-Za-z0-9_]*)"
    r"|^\+(?!\+\+)\s*(?:export\s+)?(?:const|let)\s+([A-Za-z_][A-Za-z0-9_]*)\s*="
)


def _git(repo: Path, *args: str) -> str:
    proc = subprocess.run(["git", "-C", str(repo), *args], capture_output=True, text=True)
    return proc.stdout if proc.returncode == 0 else ""


def resolve_base(repo: Path, requested_base: str) -> str:
    mb = _git(repo, "merge-base", requested_base, "HEAD").strip()
    if mb:
        return mb
    rev = _git(repo, "rev-parse", "--verify", "HEAD~1").strip()
    return rev or "HEAD"


def parse_numstat(numstat_text: str) -> list[dict]:
    files: list[dict] = []
    for line in numstat_text.splitlines():
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        add_s, del_s, path = parts[0], parts[1], parts[2]
        files.append({
            "path": path,
            "added": int(add_s) if add_s.isdigit() else 0,
            "removed": int(del_s) if del_s.isdigit() else 0,
        })
    return files


def extract_added_symbols(diff_text: str) -> dict[str, list[str]]:
    by_file: dict[str, list[str]] = {}
    cur_file: str | None = None
    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            cur_file = line[6:].strip()
            continue
        if cur_file is None:
            continue
        m = SYMBOL_RE.match(line)
        if m:
            sym = next((g for g in m.groups() if g), None)
            if sym:
                syms = by_file.setdefault(cur_file, [])
                if sym not in syms:
                    syms.append(sym)
    return by_file


def discover_test_coverage(repo: Path, changed_paths: list[str]) -> tuple[list[str], list[str]]:
    """Return (matching_tests, source_files_without_matching_test)."""
    all_tests: list[str] = []
    for p in repo.rglob("*"):
        if not p.is_file():
            continue
        rel = p.relative_to(repo).as_posix()
        if any(seg in rel for seg in ("node_modules/", ".git/", "__pycache__/")):
            continue
        if rel.startswith("tests/") or "/tests/" in rel or p.name.startswith("test_") or ".test." in p.name or ".spec." in p.name:
            all_tests.append(rel)

    matched_tests: set[str] = set()
    missing_tests: list[str] = []

    for rel in changed_paths:
        p = Path(rel)
        if rel in all_tests:
            matched_tests.add(rel)
            continue
        if p.suffix not in (".py", ".ts", ".tsx", ".js", ".jsx", ".sh"):
            continue
        stem = p.stem.replace("-", "_")
        found = [
            t for t in all_tests
            if stem in Path(t).stem.replace("-", "_") or p.stem in Path(t).stem
        ]
        if found:
            matched_tests.update(found)
        else:
            missing_tests.append(rel)

    return sorted(matched_tests), sorted(missing_tests)


def build_inventory(repo: Path, base: str = "origin/main") -> dict:
    resolved_base = resolve_base(repo, base)
    numstat = parse_numstat(_git(repo, "diff", "--numstat", resolved_base))
    diff_text = _git(repo, "diff", resolved_base)
    untracked_raw = _git(repo, "ls-files", "--others", "--exclude-standard")
    untracked = [u.strip() for u in untracked_raw.splitlines() if u.strip()]

    changed_paths = [f["path"] for f in numstat] + [u for u in untracked if u not in {f["path"] for f in numstat}]
    symbols = extract_added_symbols(diff_text)
    matched_tests, missing_tests = discover_test_coverage(repo, changed_paths)

    return {
        "repo": str(repo),
        "base": resolved_base,
        "file_count": len(changed_paths),
        "total_added": sum(f["added"] for f in numstat),
        "total_removed": sum(f["removed"] for f in numstat),
        "files": numstat,
        "untracked": untracked,
        "added_symbols": symbols,
        "matching_tests": matched_tests,
        "sources_without_test_match": missing_tests,
    }


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description="Compact git diff & test inventory for reviews.")
    ap.add_argument("--base", default="origin/main", help="Git ref to compare against (default: origin/main)")
    ap.add_argument("--repo", type=Path, default=Path.cwd(), help="Repository path (default: cwd)")
    ap.add_argument("--json", action="store_true", help="Emit JSON")
    args = ap.parse_args(argv)

    inv = build_inventory(args.repo.resolve(), base=args.base)
    if args.json:
        print(json.dumps(inv, indent=2))
        return 0

    print(
        f"Diff inventory vs {inv['base'][:10]}: {inv['file_count']} files "
        f"(+{inv['total_added']}/-{inv['total_removed']} lines)"
    )
    for f in inv["files"]:
        syms = ", ".join(inv["added_symbols"].get(f["path"], [])[:6])
        sym_note = f" [{syms}]" if syms else ""
        print(f"  {f['path']} (+{f['added']}/-{f['removed']}){sym_note}")
    for u in inv["untracked"]:
        print(f"  {u} (untracked)")
    print(f"Matching tests ({len(inv['matching_tests'])}): {', '.join(inv['matching_tests'][:10]) or 'none'}")
    if inv["sources_without_test_match"]:
        print(f"No matching test twin ({len(inv['sources_without_test_match'])}): {', '.join(inv['sources_without_test_match'][:10])}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
