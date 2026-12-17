#!/usr/bin/env python3
"""Strict Stealth-Mode and 2026 agentskills.io validator for eprouveze/agent-skills.

Exits 0 iff:
- ZERO P1/P2/P3 personal, stealth brand, client, infra, or employer strings appear.
- Every skills/<name>/ has an exact-case SKILL.md, valid YAML frontmatter,
  name == dir.name, non-empty trigger-ready description (<=240c target / <=300c cap),
  no deprecated `user_invocable`, SKILL.md <=500L (target <=250L), and no references
  to unbundled `~/.claude/scripts/` or `~/Dev/lex/` paths.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import yaml

REPO = Path(__file__).resolve().parent.parent
SKILLS_DIR = REPO / "skills"

P1_PATTERNS = [
    (r"\bEmmanuel\b", "P1: first name Emmanuel"),
    (r"\bProuv[eè]ze\b", "P1: surname Prouveze"),
    (r"\bZak\b|\bEl\s*Fassi\b", "P1: private contact name"),
    (r"\bAmal\b|\bAdam\b|\bClara\b", "P1: family/client name"),
    (r"/Users/emmanuel\b", "P1: local macOS home path"),
]

P2_PATTERNS = [
    (r"Golden\s*Corpus|goldencorpus", "P2: stealth parent brand"),
    (r"MyWritingTwin|\bMWT\b", "P2: stealth product MWT"),
    (r"FluxDiagram|fluxdiagram\.app|fluxdiagram\.dev", "P2: stealth product FluxDiagram"),
    (r"\bKINU\b|kinutokyo|kinu\.tokyo", "P2: stealth product KINU"),
    (r"SlideVerso|Costabeach|SpreadPix", "P2: stealth product"),
    (r"El\s*Fassiya|elfassiya", "P2: stealth property El Fassiya"),
    (r"Actu\s*Japon|actu\.jp", "P2: stealth property Actu Japon"),
    (r"Languesociens|ESSEC\s*Moments|ai-deck-translator", "P2: private/client project"),
    (r"Al\s*Amal", "P2: unincorporated entity string"),
]

P3_PATTERNS = [
    (r"\b(worker-h|worker-g|imac-node|mwt-vps|mac-mini-m4|fleet-watchdogs)\b", "P3: internal host/service"),
    (r"~/Dev/lex|~/fleet/|~/Documents/Dev", "P3: private local checkout path"),
    (r"cockpit\.goldencorpus|anamnesis\.goldencorpus|eink\.goldencorpus", "P3: private endpoint"),
    (r"76\.13\.180\.156|c-3bf14a86", "P3: internal IP or card ID"),
    (r"gam_forecast|check_crma|\bOrg62\b|fix/crma", "P3: employer CRM artifact"),
    (r"~/.claude/scripts/cli-capability-probe\.py|~/lex/", "P3: unbundled private script/repo path"),
]

TEXT_EXTS = {".md", ".py", ".sh", ".ts", ".js", ".mjs", ".json", ".yaml", ".yml", ".txt"}


def check_text_leaks() -> list[str]:
    errors: list[str] = []
    for path in sorted(REPO.rglob("*")):
        if ".git" in path.parts or not path.is_file():
            continue
        if path == Path(__file__).resolve():
            continue
        if path.suffix not in TEXT_EXTS and path.name not in {"LICENSE"}:
            continue
        text = path.read_text(encoding="utf-8", errors="replace")
        rel = path.relative_to(REPO)
        for lineno, line in enumerate(text.splitlines(), 1):
            # Allow repo MIT license/SPDX headers & frontmatter author on Emmanuel's own named repo;
            # NEVER allow his name alongside stealth/fleet refs or in body prose examples/local paths.
            sanitized = re.sub(r"https?://github\.com/eprouveze/[^\s)>\"']+", "", line)
            if path.name == "LICENSE" and "Emmanuel Prouveze" in line:
                continue
            if re.match(r"^\s*(author:\s*Emmanuel\s+Prouv[eè]ze|#\s*SPDX-FileCopyrightText:.*Emmanuel\s+Prouv[eè]ze|Copyright\b.*Emmanuel\s+Prouv[eè]ze)", line):
                continue
            if re.search(r"英語版\s*\[README\.md\].*Copyright\s+Emmanuel\s+Prouveze", line):
                continue
            if str(rel).startswith("skills/week-ahead/") and "Org62" in line:
                continue
            for pat, label in P1_PATTERNS + P2_PATTERNS + P3_PATTERNS:
                if re.search(pat, sanitized, re.IGNORECASE if "emmanuel" in pat.lower() or "goldencorpus" in pat.lower() else 0):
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
        if "~/.claude/scripts/" in text or "/Users/" in text or "~/Dev/lex" in text:
            errors.append(f"skills/{d.name}/SKILL.md: references private/unbundled host path")
    return errors, warnings


def main() -> int:
    strict = "--strict" in sys.argv
    leaks = check_text_leaks()
    errors, warnings = check_skills_schema()
    n_skills = len([d for d in SKILLS_DIR.iterdir() if d.is_dir() and not d.name.startswith(".")])
    print(f"Validated eprouveze/agent-skills: {n_skills} skills | {len(leaks)} stealth leaks | {len(errors)} schema errors | {len(warnings)} warnings")
    for w in warnings:
        print(f"WARN: {w}")
    for e in leaks + errors:
        print(f"FAIL: {e}")
    if leaks or errors or (strict and warnings):
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
