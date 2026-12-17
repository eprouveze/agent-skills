---
name: workspace-cleanup
description: "Clean temporary files, debug scripts, and test outputs after tasks. Use when asked to 'clean up', 'cleanup workspace', or before commits."
allowed-tools: Bash, Glob, Read
user-invocable: true
metadata:
  version: "1.0.0"
  author: Emmanuel Prouveze
---

# Workspace Cleanup

Remove temporary investigation scripts, scratch logs, and completed implementation-note clutter before commits or PRs without ever touching real test suites, templates, configs, or databases. Detailed templates, patterns, and checklists live in [references/cleanup-checklists.md](references/cleanup-checklists.md).

**Skip when:** mid-investigation (temp files still needed), user hasn't confirmed removal, or target files are project fixtures/databases.

## Safety Rules (Non-Negotiable)

| Category | Examples | Rule |
|---|---|---|
| **Always safe (after preview)** | `scripts/{test,debug,temp,analyze,investigate,check}_*.py`, root `*.log`, `.DS_Store`, `__pycache__/` | Remove **explicitly by path** after user confirmation (no wildcards) |
| **Verify first** | `docs/*_IMPLEMENTATION.md` (completed), `*.bak`, `*.duckdb.backup` | Check `git ls-files` and confirm with user |
| **NEVER remove** | `tests/**`, `scripts/templates/**`, `.env*`, `venv*/`/`.venv/`, `data/*.duckdb`, `node_modules/`, config files, tracked production code | Hard stop — preserve unconditionally |

## 6-Step Cleanup Workflow

### Step 1: Discover Temporary Files
```bash
find . -type f \( -name "test_*.py" -o -name "debug*.py" -o -name "temp*.py" -o -name "analyze_*.py" \) \
  -not -path "./tests/*" -not -path "./venv*" -not -path "./.venv/*"
find . -name "*.sh" \( -name "test_*" -o -name "debug_*" -o -name "temp_*" \) -type f
find . -maxdepth 2 -name "*.log" -type f
find scripts/ -name "analyze_*.py" -o -name "investigate_*.py" -o -name "check_*.py" 2>/dev/null
find docs/ -name "*_IMPLEMENTATION.md" -type f 2>/dev/null
```
Check `git ls-files <path>` before listing any file so tracked repo tests are never flagged as scratch.

### Step 2: Categorize
Sort candidates into **Safe to Remove**, **Verify First** (e.g., `data/analytics.duckdb.backup`), and **Preserve** (`tests/`, `scripts/templates/`, configs).

### Step 3: Preview Before Removal
Show the full grouped list and count to the user and **wait for explicit confirmation** before deleting anything. Template in [references/cleanup-checklists.md](references/cleanup-checklists.md).

### Step 4: Execute Explicit Removal
Delete each approved file by explicit path (`rm <file1> <file2> ...`) — **never use shell wildcards** in `rm`. Clean `__pycache__` / `*.pyc` separately if needed.

### Step 5: Verify Cleanup & Report
```bash
git status
ls scripts/ | grep -E "^(test|debug|temp|analyze)_" || true
```
Summarize removed counts by category, preserved surfaces, and clean `git status`.

## Cross-Harness Notes

- **Claude Code / Codex / Antigravity (`agy`):** Run Steps 1–5 identically using shell + file-search tools and always pause for explicit confirmation in Step 3 before removing files. Pass `</dev/null` on non-piped `agy -p` invocations.

## Gotchas

- **`scripts/tests/` vs `scripts/test_*.py`:** Many repos store real tracked tests in both `tests/` and `scripts/tests/` (or `scripts/test_*.py`). Always run `git ls-files <path>` before recommending deletion.
- **Wildcard `rm` accidents:** Never run `find ... -exec rm {} \;` without previewing first; explicit per-file `rm` prevents deleting tracked helpers or `.env` files.
- **Concurrent sessions in shared checkouts:** Untracked scratch files may belong to another parallel session — inspect `git status` and mtimes before removing unfamiliar files.
- **Durable docs & databases:** Never delete `data/*.duckdb` or durable engineering docs (`docs/plans/`, `docs/solutions/`, `docs/decisions/`, `docs/sessions/`).
