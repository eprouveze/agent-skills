# Feature Branch Workflow — Scenarios, Templates & Preflight

## Detailed Commit & Branch Examples

- **Good branch names:** `feature/chat-panel`, `feature/template-versioning`, `feature/multi-year-guidance`, `fix/database-connection-conflicts`, `fix/invoice-reconciliation`, `refactor/async-database-patterns`, `docs/api-documentation`.
- **Bad branch names:** `my-branch`, `feature`, `fix-bug`, `FeatureName`, `feature_name`.
- **Good commit messages:**
  - `feat: add risk scoring calculation to AI service`
  - `feat: add risk score display to guidance UI`
  - `fix: resolve order-ledger join on invoice id`
  - `refactor: extract database connection to service class`
  - `docs: add API documentation for risk scoring endpoint`
- **Bad commit messages:** `update`, `fix`, `changes`, `wip`.

### End-of-Session Report Template
```text
Work committed on branch: feature/descriptive-name
3 commits made:
  - feat: <step 1>
  - feat: <step 2>
  - feat: <step 3>
Branch pushed to remote (optional)

To continue later:
  git checkout feature/descriptive-name
```

---

## PR Creation Template

```bash
git push -u origin HEAD:refs/heads/feature/descriptive-name

gh pr create --title "Feature: <title>" --body "$(cat <<'EOF'
## Summary
- <change 1>
- <change 2>
- Closes #<issue-number>

## Test Plan
- [x] <test/check 1>
- [x] <test/check 2>
EOF
)"
```

---

## Common Scenarios

### Scenario 1: Starting Fresh Feature
```bash
git status
git checkout main && git pull
git checkout -b feature/ai-chat-panel
git branch --show-current
```
Tell user: `"Created branch feature/ai-chat-panel. Starting implementation."`

### Scenario 2: Continuing Existing Feature
```bash
git branch --show-current
git checkout feature/ai-chat-panel
git pull origin feature/ai-chat-panel
git log --oneline -5
```

### Scenario 3: User on Main by Mistake
If `git branch --show-current` shows `main`, warn the user (`"Currently on main branch. Creating feature branch for safety."`) and create `feature/<descriptive-name>` immediately.

### Scenario 4: Uncommitted Changes, Need to Switch
Run `git status` and offer options:
1. Commit them now
2. Stash them (save for later)
3. Discard them (if not needed)

### Scenario 5: Feature Complete, Ready to Merge
Prefer creating a PR over direct `main` merge when branch protection or team review applies. For solo repos without PR gates:
```bash
git checkout feature/name && git log --oneline -10
git checkout main && git pull origin main
git merge --no-ff feature/name -m "feat: [summary]"
git push origin main
```

---

## Branch & PR Preflight Checklist

1. **PR description & test plan:** Cite the linked issue (`#<id>`) and list observed verification results.
2. **Executable bits:** Run `chmod +x` on any new or modified `.py`, `.sh`, or `.mjs` script before committing.
3. **Explicit branch refspec on push:** When a worktree branch is created from `origin/main`, push with `git push -u origin HEAD:refs/heads/<branch>` so git does not push to `main`.
4. **Clean working tree:** Run `/workspace-cleanup` before the final commit so scratch scripts and logs stay out of the PR.

## Protection Checklist

- Never work directly on `main`/`master` or force-push (`git push --force`) without explicit user confirmation.
- Never commit broken/untested code or generic messages (`wip`, `fix`, `update`).
- Success criteria: descriptive branch `type/kebab-name` verified before edits, incremental logical commits, clean status, and passing preflight checks.
- Integrations: pairs with `workspace-cleanup` before commit and `review` before PR merge.
