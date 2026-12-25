#!/usr/bin/env python3
"""Private-name and agentskills.io validator for eprouveze/agent-skills.

Exits 0 iff:
- No string from the maintainer's private list appears (the list is not in this repo; --require-private fails without it).
- Every skills/<name>/ has an exact-case SKILL.md, valid YAML frontmatter,
  name == dir.name, non-empty trigger-ready description (<=240c target / <=300c cap),
  no deprecated `user_invocable`, SKILL.md <=500L (target <=250L), and no references
  to unbundled `~/.claude/scripts/` paths.
"""
from __future__ import annotations

import json
import os
import re
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO / "skills"

# The names to keep out are private themselves, so they are never written in this repository.
# The file holds {"patterns": [["regex", "label"], ...], "allowed_lines": ["regex", ...]}.
PATTERNS_FILE = Path(os.environ.get("PUBLIC_SKILLS_PRIVATE_PATTERNS", "~/.claude/fleet/common/config/agent-skills-private-patterns.json")).expanduser()


def load_patterns() -> dict | None:
    return json.loads(PATTERNS_FILE.read_text(encoding="utf-8")) if PATTERNS_FILE.is_file() else None


TEXT_EXTS = {".md", ".py", ".sh", ".ts", ".js", ".mjs", ".json", ".yaml", ".yml", ".txt"}


def check_text_leaks(patterns: list[tuple[str, str]], allowed: list[str]) -> list[str]:
    errors: list[str] = []
    for path in sorted(REPO.rglob("*")):
        if ".git" in path.parts or not path.is_file():
            continue
        if path.suffix not in TEXT_EXTS and path.name not in {"LICENSE"}:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        rel = path.relative_to(REPO)
        for lineno, line in enumerate(text.splitlines(), 1):
            # The author's name is allowed in licence, copyright and frontmatter author lines only.
            sanitized = re.sub(r"https?://github\.com/eprouveze/[^\s)>\"']+", "", line)
            if any(re.search(pat, line) for pat in allowed):
                continue
            for pat, label in patterns:
                if re.search(pat, sanitized, re.IGNORECASE):
                    errors.append(f"{rel}:{lineno}: {label} -> {line.strip()[:120]}")
    return errors


def check_skills_schema() -> tuple[list[str], list[str]]:
    errors: list[str] = []
    warnings: list[str] = []
    if not SKILLS_DIR.is_dir():
        return [f"Missing {SKILLS_DIR}"], warnings

    for d in sorted(SKILLS_DIR.iterdir()):
        if not d.is_dir() or d.name.startswith("."):
            continue
        entries = {p.name: p for p in d.iterdir()}
        if "SKILL.md" not in entries:
            errors.append(f"skills/{d.name}: missing exact-case SKILL.md")
            continue
        sm = entries["SKILL.md"]
        text = sm.read_text(encoding="utf-8", errors="replace")
        lines = text.splitlines()
        if len(lines) > 500:
            errors.append(f"skills/{d.name}/SKILL.md: {len(lines)} lines (>500 hard limit)")
        elif len(lines) > 250:
            warnings.append(f"skills/{d.name}/SKILL.md: {len(lines)} lines (>250 target)")

        if not text.startswith("---"):
            errors.append(f"skills/{d.name}/SKILL.md: missing YAML frontmatter")
            continue
        parts = text.split("---", 2)
        if len(parts) < 3:
            errors.append(f"skills/{d.name}/SKILL.md: unterminated YAML frontmatter")
            continue
        try:
            fm = yaml.safe_load(parts[1]) or {}
        except yaml.YAMLError as e:
            errors.append(f"skills/{d.name}/SKILL.md: invalid YAML: {e}")
            continue
        if not isinstance(fm, dict):
            errors.append(f"skills/{d.name}/SKILL.md: frontmatter must be a mapping")
            continue
        if fm.get("name") != d.name:
            errors.append(f"skills/{d.name}/SKILL.md: name {fm.get('name')!r} != dir name {d.name!r}")
        if "user_invocable" in fm:
            errors.append(f"skills/{d.name}/SKILL.md: deprecated user_invocable underscore key")
        desc = " ".join(str(fm.get("description") or "").split())
        if not desc:
            errors.append(f"skills/{d.name}/SKILL.md: empty description")
        elif len(desc) > 300:
            errors.append(f"skills/{d.name}/SKILL.md: description is {len(desc)}c (>300 hard cap)")
        elif len(desc) > 240:
            warnings.append(f"skills/{d.name}/SKILL.md: description is {len(desc)}c (>240 target)")
        if "references/" in text and not (d / "references").exists():
            errors.append(f"skills/{d.name}/SKILL.md: cites references/ which does not exist")
        # Catch broken references/<file>.md links
        for ref_m in re.finditer(r"references/([A-Za-z0-9._-]+\.md)", text):
            ref_p = d / "references" / ref_m.group(1)
            if not ref_p.exists():
                errors.append(f"skills/{d.name}/SKILL.md: broken reference link references/{ref_m.group(1)}")
        # Catch unbundled private script pointers inside public skills
        if "~/.claude/scripts/" in text or "/Users/" in text:
            errors.append(f"skills/{d.name}/SKILL.md: references private/unbundled host path")
    return errors, warnings


def main() -> int:
    strict = "--strict" in sys.argv
    patterns = load_patterns()
    if patterns is None and "--require-private" in sys.argv:
        print(f"FAIL: private name list not found: {PATTERNS_FILE}")
        return 1
    leaks = check_text_leaks(patterns["patterns"], patterns["allowed_lines"]) if patterns else []
    errors, warnings = check_skills_schema()
    n_skills = len([d for d in SKILLS_DIR.iterdir() if d.is_dir() and not d.name.startswith(".")])
    print(f"Validated eprouveze/agent-skills: {n_skills} skills | {len(leaks) if patterns is not None else "NOT CHECKED:"} private names | {len(errors)} schema errors | {len(warnings)} warnings")
    for w in warnings:
        print(f"WARN: {w}")
    for e in leaks + errors:
        print(f"FAIL: {e}")
    if leaks or errors or (strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
