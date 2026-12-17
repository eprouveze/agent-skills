---
name: gmail-attachment
description: "Send Gmail messages with file attachments via inline base64 (<=15 KB) or CLI/MCP fallback because host paths fail in MCP sandboxes. Use on 'email this file', 'send by mail with doc attached', or 'envoie ce fichier par mail'."
allowed-tools: Bash, Read, mcp__google-workspace__send_gmail_message
user-invocable: true
effort: low
metadata:
  author: Emmanuel Prouveze
  version: "1.1.0"
  last-updated: "2026-12-17"
  last-consolidated: "2026-06-17"
  priority: 50
---

# /gmail-attachment — Send Gmail with File Attachments

Send (or draft) Gmail messages with file attachments reliably via `gws` CLI (when available) or the `google-workspace` MCP using inline base64 `content`.

## Why Host Paths Fail

The `google-workspace` MCP runs inside an isolated container sandbox (`~/docs/report.pdf`, `/tmp/...`, and project-relative `path` arguments all fail with `"Path does not exist"`). Always pass inline base64 **`content`** instead of `path` when using the MCP.

## Size Envelope & Transport Choice

| Original File | Base64 (~1.37x) | Route |
|---|---|---|
| `<= 15 KB` | `<= 20 KB` | Inline base64 `content` via MCP works reliably |
| `15–30 KB` | `20–40 KB` | May time out at ~60s on MCP; prefer `gws` CLI or verify sent mail |
| `> 30 KB` | `> 40 KB` | **Do NOT inline via MCP** — use `gws` CLI, Drive sharing, or compose manually in Gmail web UI |

## Procedure

1. **Confirm intent:** Recipient(s), Subject, Body, exact host file path(s), and optional `from_name` persona (e.g. `"Assistant (for Alice)"`). Sending is irreversible — default to drafting/confirming unless the user explicitly requested `"send"`.
2. **Encode cleanly (standard base64, single line):**
   ```bash
   base64 -i "<absolute-host-path>" | tr -d '\n' > /tmp/__attach_<slug>.b64
   wc -c /tmp/__attach_<slug>.b64
   ```
   (`tr -d '\n'` strips macOS 76-char line wrapping, which Gmail rejects; use standard base64, never URL-safe `-_`.)
3. **Read and strip prefix:** Read `/tmp/__attach_<slug>.b64` and strip the Read tool's leading `<line-number>\t` prefix before embedding (actual base64 starts right after the tab). **Never truncate or replace base64 with placeholders.**
4. **Execute call:**
   ```text
   mcp__google-workspace__send_gmail_message(
     to = "...",
     subject = "...",
     body = "...",
     from_name = "...",   # optional persona, e.g. "Assistant (for Alice)"
     attachments = [{
       "filename":  "<filename-with-ext>",
       "content":   "<full single-line base64 string>",
       "mime_type": "<mime>"
     }]
   )
   ```
   *(Note: some `google-workspace` MCP builds omit `draft_gmail_message`; if unavailable or file `> 30 KB`, give the user To/Subject/Body/file path to attach in Gmail web UI, or share via `mcp__google-workspace__manage_drive_access`.)*
5. **Verify:** Check the returned message ID (and search Sent mail on high-stakes sends). Remove `/tmp/__attach_*.b64` afterward.

## Common MIME Types & Multi-File Pattern

| Extension | MIME Type |
|---|---|
| `.pdf` | `application/pdf` |
| `.md` / `.txt` / `.csv` | `text/markdown` / `text/plain` / `text/csv` |
| `.docx` / `.xlsx` / `.pptx` | `application/vnd.openxmlformats-officedocument.{wordprocessingml.document,spreadsheetml.sheet,presentationml.presentation}` |
| `.png` / `.jpg` / `.zip` | `image/png` / `image/jpeg` / `application/zip` |
| Other | `application/octet-stream` |

For multiple attachments, pass discrete `{filename, content, mime_type}` objects in `attachments` — never zip files silently.

## Gotchas & Recovery

- **Never fall back to `path` or mix `path` + `content`:** Both fail inside the MCP sandbox.
- **Separate work vs personal mail accounts:** On managed work laptops, never route work emails through a personal Mail.app account; remember AppleScript Mail.app returning `true` only means queued, not delivered.
- **Corrupt attachment recovery:** Send `"Correction — <original subject>"`, note the prior email should be ignored, and resend with verified un-truncated base64.
