---
name: second-opinion
description: "Get an independent cross-model code review, adversarial challenge, or consult via Codex CLI or Antigravity (agy). Use on 'second-opinion', 'codex review', 'adversarial review', or 'challenge this code'."
allowed-tools:
  - Bash
  - Read
effort: medium
user-invocable: true
metadata:
  author: Emmanuel Prouveze
  version: "1.7.0"
  last-updated: "2026-12-17"
  last-consolidated: "2026-06-04"
---

# /second-opinion — Cross-Model Code Review & Challenge

Get an independent cross-family review (`review`), adversarial break-it audit (`challenge`), or multi-turn consultation (`consult`) via Codex CLI (`gpt-5.5` / `gpt-6.x` on ChatGPT subscription auth) or Antigravity CLI (`agy` on Google AI subscription auth).

Model tier matrix, auth checks, `agy` headless flags, and troubleshooting live in [references/lanes-and-modes.md](references/lanes-and-modes.md).

## Mode Detection

| Input | Mode | Stakes |
|---|---|---|
| `second-opinion review` | **Review** — diff review (`[P1]`/`[P2]`/`[P3]`, verdict PASS/FAIL) | Low on small cleanups; High on auth/secrets/billing/migrations |
| `second-opinion challenge [security]` | **Challenge** — adversarial break-it or security audit | Always High (`xhigh` reasoning) |
| `second-opinion <question>` | **Consult** — multi-turn Q&A saved to `.context/second-opinion-consult.md` | High |
| `second-opinion` (no args) | Auto-detect: uncommitted/branch diff exists -> **Review**, else -> **Consult** | Per above |

## Pre-Flight Checks

1. **Cross-family rule:** Pick a reviewer from a **different model family** than the one that authored the code when available.
2. **Subscription auth check (Codex):** Prefer ChatGPT subscription auth over metered API keys:
   ```bash
   grep -q '"auth_mode": "chatgpt"' ~/.codex/auth.json 2>/dev/null || echo "Run: codex login"
   ```
3. **Secret scrubbing:** Before invoking any external CLI/API, confirm the diff/prompt contains no raw secrets, credentials, or private PII.

## Execution

### Mode 1: Review (diff against base)
```bash
ROOT=$(git rev-parse --show-toplevel) && cd "$ROOT"
MB=$(git merge-base origin/main HEAD 2>/dev/null || echo HEAD~1)
git diff "$MB" -- $SCOPE > /tmp/so-diff.txt
[ -s /tmp/so-diff.txt ] || { echo "NO DIFF"; exit 1; }
# Low stakes fast path (or omit -m to use configured default):
codex exec "Review this diff. Tag findings [P1], [P2], or [P3]. Quote the offending diff line for every finding; drop unquoted findings. End with VERDICT: PASS or VERDICT: FAIL. Do not run tools or edit files.\n\n$(cat /tmp/so-diff.txt)" \
  -s read-only -c 'model_reasoning_effort="xhigh"' --json 2>/dev/null
```
For large diffs (`>100 KB`), slice by `SCOPE="src/auth"` rather than truncating silently.

### Mode 2: Challenge (adversarial / security)
Replace the prompt intro with:
- General: `"Adversarial review: break this code (edge cases, races, security, error gaps). Tag [P1]/[P2]/[P3] with exact diff quotes and end with VERDICT: PASS or FAIL."`
- Security (`FOCUS=security`): `"Security audit: find injection, auth bypass, SSRF, XSS, CSRF, or data exposure. Tag [P1]/[P2]/[P3] with exact diff quotes and end with VERDICT: PASS or FAIL."`

### Mode 3: Consult (multi-turn Q&A)
Append each `QUESTION` / `ANSWER` pair to `.context/second-opinion-consult.md` (or use `codex exec resume <session_id>`) so follow-up calls retain full context while staying `-s read-only`.

### Antigravity (`agy`) Alternate / Fallback Lane
When Codex is unavailable or when reviewing OpenAI-authored code, invoke `agy` from a clean scratch dir with stdin redirected (`</dev/null` is mandatory so `agy` never hangs on TTY input):
```bash
(cd "$(mktemp -d)" && agy -p "$(cat /tmp/so-prompt.txt)" --model "${SECOND_OPINION_AGY_MODEL:-gemini-3-pro}" </dev/null)
```

## Rules & Output Contract

- **Present reviewer output verbatim** under `### CODEX SAYS` or `### AGY SAYS (<model>)` — never editorialize or bury disagreements.
- **Never treat `rc=0` with empty stdout as PASS:** verify non-empty output containing explicit findings or `VERDICT: PASS|FAIL` (an exhausted quota can exit `0` with empty stdout).
- **Always use `-s read-only`** on Codex challenge/consult calls so the reviewer cannot mutate the tree.
- **Require diff quotes:** drop vague findings that cannot quote an offending line.
