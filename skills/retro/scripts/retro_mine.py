#!/usr/bin/env python3
"""retro_mine.py — mine completed PRs and transcripts for standards and nav-pointer gaps.

Inspired by Matt Pocock's "Fixing the PR Bottleneck" (AI Hero, Oct 2026, #39):
mines completed PRs + session transcripts to flag:
1. Navigation-pointer gaps (files edited/referenced that are absent from CLAUDE.md / pointer maps)
2. Tool economy waste (excessive Bash/Read calls or high error ratios)
3. Coding standards updates / recurring review corrections

Stdlib only.
"""
from __future__ import annotations

import argparse
import json
import re
import subprocess
import sys
from pathlib import Path

# Reuse optional skill_loop transcript parser if installed in environment
try:
    from scripts.skill_loop import skill_loop as sl
except ImportError:
    sys.path.insert(0, str(Path(__file__).resolve().parent / "skill-loop"))
    try:
        import skill_loop as sl
    except ImportError:
        sl = None

FILE_PATH_RE = re.compile(
    r"(?:[\s'\"`(=]|^)([a-zA-Z0-9_\-./]+\.[a-zA-Z0-9_\-]+)(?:[\s'\"`:;,)\]]|$)"
)


def extract_files_from_diff(diff_text: str) -> list[str]:
    """Extract list of modified, added, or deleted files from a git diff."""
    files = []
    for line in diff_text.splitlines():
        if line.startswith("+++ b/"):
            files.append(line[6:].strip())
        elif line.startswith("--- a/") and not line.startswith("--- a/dev/null"):
            files.append(line[6:].strip())
    return sorted(set(f for f in files if f and f != "/dev/null"))


def extract_signposts(pointer_content: str) -> set[str]:
    """Extract file paths and directories referenced in a pointer file (e.g. CLAUDE.md)."""
    signposts = set()
    for m in FILE_PATH_RE.finditer(pointer_content):
        path_candidate = m.group(1).strip()
        if any(path_candidate.endswith(ext) for ext in [
            ".md", ".py", ".sh", ".json", ".ts", ".tsx", ".js", ".mjs", ".yaml", ".yml", ".html", ".css"
        ]):
            signposts.add(path_candidate.lstrip("./"))
    for m in re.finditer(r"`([a-zA-Z0-9_\-./]+)`", pointer_content):
        cand = m.group(1).strip().lstrip("./")
        if "/" in cand or "." in cand:
            signposts.add(cand)
    return signposts


def detect_nav_pointer_gaps(changed_files: list[str], signposts: set[str]) -> list[dict]:
    """Find changed files or functional areas that lack signposts in pointer docs."""
    gaps = []
    for f in changed_files:
        p = Path(f)
        if f in signposts or str(p) in signposts:
            continue
        parent_dir = str(p.parent)
        if any(s == parent_dir or s.rstrip("/") == parent_dir for s in signposts):
            continue

        area = p.parts[0] if len(p.parts) > 1 else "root"
        gaps.append({
            "file": f,
            "area": area,
            "suggestion": f"Add signpost pointer for {f} (or directory {area}/) to CLAUDE.md"
        })
    return gaps


def analyze_transcript(transcript_path: Path) -> dict:
    """Analyze a session transcript using skill_loop parser if present or JSONL fallback."""
    if not transcript_path.exists():
        return {"error": f"Transcript not found: {transcript_path}"}

    entries = []
    if sl and hasattr(sl, "parse_transcript"):
        entries = sl.parse_transcript(transcript_path)
    else:
        try:
            with transcript_path.open("r", encoding="utf-8", errors="replace") as f:
                for line in f:
                    if line.strip():
                        try:
                            entries.append(json.loads(line))
                        except Exception:
                            pass
        except Exception as e:
            return {"error": f"Failed reading transcript: {e}"}

    tool_calls = 0
    tool_errors = 0
    corrections = []
    edits = set()

    for e in entries:
        kind = e.get("kind")
        if kind == "tool_use":
            tool_calls += 1
            if e.get("name") in {"Edit", "Write", "MultiEdit"}:
                fp = (e.get("input") or {}).get("file_path")
                if fp:
                    edits.add(fp)
        elif kind == "tool_result":
            if e.get("is_error"):
                tool_errors += 1
        elif kind == "user_text":
            text = e.get("text", "")
            if sl and hasattr(sl, "CORRECTION_RE"):
                if sl.CORRECTION_RE.search(text):
                    corrections.append(text[:200])
            elif any(w in text.lower() for w in ["wrong", "no, ", "don't", "stop", "revert"]):
                corrections.append(text[:200])

    tool_economy = {
        "total_tool_calls": tool_calls,
        "tool_errors": tool_errors,
        "error_rate": round(tool_errors / tool_calls, 3) if tool_calls else 0.0,
        "waste_flag": tool_errors >= 3 or (tool_calls >= 10 and (tool_errors / tool_calls) > 0.3)
    }

    return {
        "tool_economy": tool_economy,
        "corrections": corrections,
        "files_edited": sorted(edits)
    }


def analyze_diff(diff_text: str, pointer_path: Path) -> dict:
    """Analyze diff for modified files and check against pointer map."""
    changed_files = extract_files_from_diff(diff_text)
    signposts = set()
    if pointer_path.exists():
        signposts = extract_signposts(pointer_path.read_text(encoding="utf-8"))

    gaps = detect_nav_pointer_gaps(changed_files, signposts)
    return {
        "changed_files": changed_files,
        "signposts_count": len(signposts),
        "nav_gaps": gaps
    }


def run_retro(diff_text: str, pointer_path: Path, transcript_path: Path | None = None) -> dict:
    diff_analysis = analyze_diff(diff_text, pointer_path)
    transcript_analysis = analyze_transcript(transcript_path) if transcript_path else None

    proposed_standards = []
    if transcript_analysis and transcript_analysis.get("corrections"):
        for c in transcript_analysis["corrections"]:
            proposed_standards.append({
                "type": "correction_pattern",
                "evidence": c,
                "proposal": f"Consider encoding rule or review check to prevent: {c}"
            })

    return {
        "nav_pointer_gaps": diff_analysis["nav_gaps"],
        "changed_files": diff_analysis["changed_files"],
        "tool_economy": transcript_analysis.get("tool_economy") if transcript_analysis else None,
        "proposed_standards": proposed_standards
    }


def format_markdown_report(result: dict) -> str:
    lines = [
        "# Retro Mining Report",
        "",
        "## 1. Navigation-Pointer Gaps (CLAUDE.md / Pointer Maps)",
    ]
    gaps = result.get("nav_pointer_gaps", [])
    if not gaps:
        lines.append("No navigation pointer gaps detected. All touched areas are signposted.")
    else:
        lines.append(f"Found {len(gaps)} file(s) in un-signposted paths:")
        for g in gaps:
            lines.append(f"- **{g['file']}** ({g['area']}): {g['suggestion']}")

    lines.append("")
    lines.append("## 2. Tool Economy & Transcript Waste")
    te = result.get("tool_economy")
    if not te:
        lines.append("No transcript provided or analyzed.")
    else:
        lines.append(f"- Total tool calls: {te['total_tool_calls']}")
        lines.append(f"- Tool errors: {te['tool_errors']} (error rate: {te['error_rate'] * 100:.1f}%)")
        lines.append(f"- Tool waste flagged: {'YES (high friction)' if te['waste_flag'] else 'NO'}")

    lines.append("")
    lines.append("## 3. Coding Standards & Review Checks")
    ps = result.get("proposed_standards", [])
    if not ps:
        lines.append("No user corrections or standards updates detected.")
    else:
        lines.append(f"Derived {len(ps)} candidate rule/standard update(s):")
        for s in ps:
            lines.append(f"- **Evidence**: \"{s['evidence']}\"")
            lines.append(f"  **Proposal**: {s['proposal']}")

    return "\n".join(lines)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Mine PR diff and transcript for retro improvements")
    parser.add_argument("--diff", help="Path to diff file (or pass via stdin if omitted and no --pr)")
    parser.add_argument("--pr", help="PR number to fetch diff for using gh CLI")
    parser.add_argument("--transcript", help="Path to session transcript jsonl")
    parser.add_argument("--pointer", default="CLAUDE.md", help="Pointer file (default: CLAUDE.md)")
    parser.add_argument("--json", action="store_true", help="Output JSON instead of Markdown")
    args = parser.parse_args(argv)

    diff_text = ""
    if args.pr:
        res = subprocess.run(["gh", "pr", "diff", str(args.pr)], capture_output=True, text=True)
        if res.returncode != 0:
            print(f"Error running gh pr diff: {res.stderr}", file=sys.stderr)
            return 1
        diff_text = res.stdout
    elif args.diff:
        diff_path = Path(args.diff)
        if not diff_path.exists():
            print(f"Diff file not found: {diff_path}", file=sys.stderr)
            return 1
        diff_text = diff_path.read_text(encoding="utf-8")
    elif not sys.stdin.isatty():
        diff_text = sys.stdin.read()
    else:
        try:
            res = subprocess.run(["git", "diff", "origin/main...HEAD"], capture_output=True, text=True)
            if res.returncode == 0:
                diff_text = res.stdout
        except Exception:
            pass

    transcript_path = Path(args.transcript) if args.transcript else None
    pointer_path = Path(args.pointer)

    result = run_retro(diff_text, pointer_path, transcript_path)

    if args.json:
        print(json.dumps(result, indent=2))
    else:
        print(format_markdown_report(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
