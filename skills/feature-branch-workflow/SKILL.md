---
name: feature-branch-workflow
description: "Set up proper Git feature branch workflow at start of new features. Use when user requests new features or major changes to ensure proper branching."
allowed-tools: Bash
user-invocable: true
metadata:
  version: "1.0.0"
  author: Emmanuel Prouveze
---

# Feature Branch Workflow

Keep `main`/`master` clean and releasable by isolating multi-file features, bug fixes, and refactors on descriptive branches or isolated worktrees. Scenario walkthroughs, commit/PR templates, and preflight checklists live in [references/examples-and-preflight.md](references/examples-and-preflight.md).

**Skip when:** trivial one-line typo fixes, read-only exploration, running tests without edits, or when the user explicitly requests `main`.

## Parallel Agent Worktrees

When multiple sessions touch the same repo, **never switch branches in a shared checkout** — use isolated Git worktrees (`wt` / Worktrunk or `git worktree`):

```bash
# Using Worktrunk (if installed)
wt list                      # Status table of all active worktrees
wt switch -c feat/my-change  # Create branch + isolated worktree
wt switch feat/my-change     # Jump to an existing worktree

# Standard Git worktree fallback
git worktree add ../repo-feat -b feat/my-change origin/main
```

**Worktree zero-loss guardrail:** Never run `wt remove --force` or `git worktree remove --force` without verifying either (1) commit ancestry in `origin/main` (`git rev-list --count origin/main..<branch> == 0`), (2) merged PR matching tip SHA, or (3) empty diff against `origin/main`.

## 6-Step Branch Workflow

### Step 1: Check Current Status
Run `git status` and `git branch --show-current`:
- **On `main`/`master`:** proceed to Step 2.
- **Already on a feature branch:** ask user whether to continue there or branch fresh.
- **Uncommitted changes:** ask user to commit, stash, or discard before branching.

### Step 2: Create Feature Branch (`type/kebab-name`, <=40 chars)
Types: `feature/`, `fix/`, `refactor/`, `docs/`, `chore/` (e.g. `fix/invoice-reconciliation`, `feature/chat-panel`).
```bash
git checkout -b feature/descriptive-name
```
(In shared checkouts, prefer `wt switch -c feature/descriptive-name` or `git worktree add --detach ... origin/main`.)

### Step 3: Verify Branch
Confirm `git branch --show-current` and `git status` show the target branch before editing files.

### Step 4: Set Incremental Commit Strategy
Commit after each logical step that compiles/passes using `type: brief description` (`feat:`, `fix:`, `refactor:`, `docs:`, `chore:`). Never leave work in generic `wip`/`update`/`fix` commits.

### Step 5: Work -> Stage Explicitly -> Commit
Stage touched files by explicit path (`git add <file1> <file2>`) — never blind `git add -A` in shared repos — inspect `git diff --cached`, and commit incrementally. Run `/workspace-cleanup` before the final commit.

### Step 6: Push & Open PR
1. Push with explicit refspec: `git push -u origin HEAD:refs/heads/<branch>`.
2. Open PR with Summary + Test Plan + linked issue (see [references/examples-and-preflight.md](references/examples-and-preflight.md)).

## Stacked PRs (Branch-off-Branch Mode)

When a large feature splits into dependent layers and layer 1 will sit in review:
```bash
git checkout -b layer1-branch main && ... && gh pr create --base main --title "Layer 1: ..."
git checkout -b layer2-branch layer1-branch && ... && gh pr create --base layer1-branch --title "Layer 2: ..."
```
When layer 1 merges and its branch is deleted, GitHub automatically retargets layer 2 onto `main` — do not manually retarget. Deliver via PRs whenever branch protection applies.

## Pre-Push Preflight Checklist

1. **PR body context:** Include Summary, Test Plan, and linked issue/ticket (`#123`).
2. **Executable bits:** `chmod +x` every new or modified `.py`/`.sh`/`.mjs` script before committing.
3. **Explicit refspec on push:** `git push -u origin HEAD:refs/heads/<branch>` prevents accidentally pushing to `main` under `push.default=upstream`.

## Cross-Harness Notes

- **Claude Code / Codex / Antigravity (`agy`):** All git and `gh` steps execute identically in shell; in shared workspaces, never run `git checkout` inside the shared primary checkout — always use a separate worktree. Pass `</dev/null` on non-piped `agy -p` calls.

## Gotchas

- **Shared checkout branch switching:** Running `git checkout -b` in a shared repo disrupts concurrent sessions; use `wt switch -c` or `git worktree add`.
- **`push.default=upstream` trap:** Branching off `origin/main` without `--no-track` or `--detach` causes plain `git push` to target `origin/main` — always pass `HEAD:refs/heads/<branch>`.
- **Force-deleting unverified worktrees:** Always verify ancestry, merged PR tip SHA, or empty diff before `git worktree remove --force`.
