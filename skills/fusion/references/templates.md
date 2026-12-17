# Fusion — Live Mode Commands & Report Template

## Mode 3: Live Execution

Run two independent model CLIs (for example OpenAI Codex + Google Antigravity `agy`, or any two distinct providers) on the same input in parallel, then fuse.

### 3a. Pre-flight checks

```bash
# Codex auth check
grep -q '"auth_mode": "chatgpt"' ~/.codex/auth.json 2>/dev/null \
  && echo "OK: codex chatgpt auth" \
  || echo "WARN: codex not authed"

# Second CLI check (e.g. agy or curl endpoint)
command -v agy >/dev/null && echo "OK: agy found" || echo "WARN: agy not found"
```

If only one model is available, inform the user and proceed explicitly as a labeled single-opinion review rather than faking consensus.

### 3b. Write and scrub the shared prompt

Assemble the prompt into a durable session directory and verify it contains no raw secrets, credentials, or private PII before dispatching externally:

```bash
FUSION_DIR="docs/fusion-sessions/$(date +%Y-%m-%d)-$(echo '<slug>' | tr ' ' '-' | cut -c1-50)"
mkdir -p "$FUSION_DIR"

cat > "$FUSION_DIR/prompt.md" << 'PROMPT_EOF'
<the assembled question / diff / plan / context>
PROMPT_EOF
```

### 3c. Launch both models in parallel

**Source A — Codex (`-s read-only`):**

```bash
codex exec "$(cat "$FUSION_DIR/prompt.md")" \
  -s read-only \
  -c 'model_reasoning_effort="xhigh"' \
  --json 2>/dev/null > "$FUSION_DIR/codex-raw.jsonl"

python3 -c "
import json, sys
for line in open('$FUSION_DIR/codex-raw.jsonl'):
    try:
        d = json.loads(line)
        if 'agent_message' in d:
            print(d['agent_message'])
    except Exception:
        pass
" > "$FUSION_DIR/source-a.md"
```

**Source B — Second Model (e.g. `agy` with `</dev/null`, or OpenAI-compatible API):**

```bash
(cd "$(mktemp -d)" && agy -p "$(cat "$FUSION_DIR/prompt.md")" --model "${FUSION_SECOND_MODEL:-gemini-3-pro}" </dev/null) > "$FUSION_DIR/source-b.md" 2>/dev/null
```

### 3d. Verify both outputs

```bash
for f in "$FUSION_DIR/source-a.md" "$FUSION_DIR/source-b.md"; do
  if [ ! -s "$f" ] || [ "$(wc -c < "$f")" -lt 100 ]; then
    echo "WARN: $f is missing or trivially short"
  fi
done
```

## Fusion Report Template

Save to `docs/fusion-sessions/YYYY-MM-DD-<slug>/fusion-report.md`:

```markdown
# Fusion Report — <date>

## Input
- **Source A:** <model/file origin>
- **Source B:** <model/file origin>
- **Context:** <what was reviewed — diff, plan, question>

## Consensus (highest confidence)
1. <consensus point 1>
2. <consensus point 2>

## Divergence (needs human judgment)
| Topic | Source A position | Source B position |
|---|---|---|
| <topic 1> | <position A> | <position B> |

## Discarded (low-value / uncorroborated)
| Claim | Source | Reason discarded |
|---|---|---|
| <claim 1> | <A or B> | <one-line reason> |

## Summary
<2-3 sentences: what's solid, what's contested, what was dropped.>
```
