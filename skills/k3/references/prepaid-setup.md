# K3 CLI & Moonshot API Setup

Configure Kimi K3 either via the agentic `kimi` CLI (recommended when passing a `[repo-dir]` so K3 can inspect files directly) or via the Moonshot Chat Completions API.

## Quick API Config (`~/.config/agent-skills/k3.env`)

Run the built-in setup helper to store `KIMI_API_KEY` in `~/.config/agent-skills/k3.env` (`chmod 600`):

```bash
bash scripts/k3.sh --setup
```

Or export `KIMI_API_KEY` in your shell before invoking `scripts/k3.sh`.

## Agentic `kimi` CLI (`~/.kimi-code/bin/kimi`)

1. Download and inspect the official installer before executing:
   ```bash
   curl -fsSL https://code.kimi.com/kimi-code/install.sh -o /tmp/kc.sh
   less /tmp/kc.sh
   KIMI_NO_MODIFY_PATH=1 bash /tmp/kc.sh
   ```
2. Configure `~/.kimi-code/config.toml` (`chmod 600`):
   - `default_model = "kimi-k3.1-pro"`
   - `[providers.moonshot]`: `type = "kimi"`, `base_url = "https://api.moonshot.ai/v1"`, `api_key = "<YOUR_KIMI_API_KEY>"`
   - `[models.kimi-k3.1-pro]`: `provider = "moonshot"`, `model = "kimi-k3.1-pro"`, `max_context_size = 1048576`
3. Verify: `kimi provider list` shows `moonshot ... Default model: kimi-k3.1-pro`.
4. Surface any printed resume token (`kimi -r session_...`) so the user can continue the conversation.

## Direct Moonshot API Notes

- Endpoint: `https://api.moonshot.ai/v1/chat/completions` (override with `MOONSHOT_BASE_URL` if needed).
- **Critical — omit `temperature`:** K3 fixes `temperature=1` server-side; sending `temperature` (even `1` or `0.7`) returns HTTP 400.
- `scripts/k3.sh` checks `$KIMI_API_KEY` from the environment and `~/.config/agent-skills/k3.env` automatically, and allows a `1500s` read timeout for deep reasoning turns.
