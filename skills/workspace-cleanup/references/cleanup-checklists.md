# Workspace Cleanup — Templates, Patterns & Edge Cases

## Preview & Report Templates

### Step 3 Preview Template
```text
Workspace Cleanup Preview

Found temporary files:

Scripts (6):
  scripts/test_connection.py
  scripts/debug_query.py
  scripts/temp_analyze.py
  scripts/investigate_q3.py
  scripts/check_debug.py
  scripts/analyze_delta.py

Implementation Plans (2):
  docs/CHAT_PANEL_IMPLEMENTATION.md (feature complete)
  docs/TEMPLATE_VERSION_IMPLEMENTATION.md (feature complete)

Log Files (1):
  debug.log

Total: 9 files

Safe to remove? (All are temporary investigation files)
```

### Step 5 Cleanup Report Template
```text
Workspace Cleanup Complete

Removed:
- 6 temporary investigation scripts
- 2 completed implementation plan docs
- 1 debug log file

Preserved:
- Test suite (tests/)
- Script templates (scripts/templates/)
- Production scripts
- All configuration files

Status: Workspace is clean
```

---

## Common Cleanup Patterns

### Pattern 1: Post-Debugging Session
Remove `scripts/test_connection.py`, `scripts/debug_connection.py`, `connection_errors.log`; keep fixed production code:
```bash
rm scripts/test_connection.py scripts/debug_connection.py connection_errors.log
```

### Pattern 2: Post-Feature Implementation
Remove completed plan + one-off scratch scripts; keep feature code + `tests/` additions:
```bash
rm docs/CHAT_PANEL_IMPLEMENTATION.md scripts/test_chat_api.py
```

### Pattern 3: Post-Investigation
Remove temporary analysis scripts (`scripts/analyze_q3_delta.py`, `scripts/investigate_historical.py`, `scripts/check_metrics_temp.py`); keep documented findings:
```bash
rm scripts/analyze_q3_delta.py scripts/investigate_historical.py scripts/check_metrics_temp.py
```

### Pattern 4: Before PR / Commit
Preview first, then remove temporary scripts outside `tests/` and root `*.log` files while verifying `git status`:
```bash
git status --short | grep -E "test_|debug_|temp_|analyze_"
```

---

## Detailed Safety Checks & Special Cases

### Check 1: Not in `tests/`
- Safe: `scripts/test_connection.py` (untracked scratch script outside `tests/`)
- NEVER remove: `tests/test_api.py`, `tests/api/test_endpoints.py`

### Check 2: Not a Template
- Safe: `scripts/test_specific_query.py`
- NEVER remove: `scripts/templates/db_query_template.py`

### Check 3: Git Tracking Status
```bash
git ls-files scripts/test_something.py
```
If output is non-empty, the file is tracked — confirm before removing; if empty, it is untracked.

### Check 4: Environment & Config
- NEVER remove: `.env`, `.env.local`, `config.json`, `pyproject.toml`, `package.json`
- Safe after confirmation: `debug.log`, `test.log`, `temp_config.json.bak`

### Special Cases
1. **Database backups (`data/*.duckdb.backup`, `*.db.bak`):** Always ask before removing (e.g., `data/analytics.duckdb.backup (10 MB, 3 days old)` — recommend keeping recent backups).
2. **Mid-development implementation plans (`docs/*_IMPLEMENTATION.md`):** Ask if the feature is complete before removing.
3. **Python caches (`__pycache__/`, `*.pyc`):** Safe to regenerate:
   ```bash
   find . -type d -name __pycache__ -exec rm -r {} + 2>/dev/null
   find . -name "*.pyc" -delete
   ```
4. **Dependencies (`node_modules/`, `frontend/node_modules/`):** NEVER remove unless explicitly asked.

## Verification Checklist
- [ ] Listed all temporary files to user
- [ ] User confirmed removal
- [ ] Files removed explicitly by path (never wildcards)
- [ ] Verified no `tests/`, `scripts/templates/`, or config files removed
- [ ] `git status` cleaner than before and cleanup report delivered
