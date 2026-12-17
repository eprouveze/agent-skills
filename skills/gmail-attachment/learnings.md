# gmail-attachment — learnings log

Append-only. Dated entries. Each entry gets one of three fates on consolidation: **apply**
(promote into SKILL.md body), **capture** (keep here), **dismiss**.

Consolidate weekly OR when this file exceeds ~100 bullets.

## Format

```
## YYYY-MM-DD — <one-line context>
- <observation>
- <natural-language critique: "When X, naive approach produces Y because Z — do W instead">
```

## 2026-06-17 — seeded from the failed-send incident

- First publication after a 26 KB Markdown file was sent with truncated base64 because the
  model summarized the payload into a placeholder; recovery required a follow-up "Correction" email.
- The MCP `path` field was tried with host-absolute, `/tmp`, and project-relative paths; all
  failed with "Path does not exist" due to the MCP container sandbox.
- Persona send (`from_name = "Assistant (for Alice)"`) worked on the first attempt and survived
  the recovery flow.
- Validated MIME: `text/markdown` accepted by Gmail and rendered properly.

## 2026-06-17 — AppleScript Mail.app: `true` != delivered, and account-context matters -> APPLY

- AppleScript `Mail.app` `send` returning `true` only confirms the script ran — messages can
  sit in Outbox if auth is stale or offline. Verify sent mail before claiming success.
- On managed work laptops where Mail.app only holds a personal account (e.g. `alice@icloud.com`),
  never route work-context mail through the personal client; fall back to work webmail compose.

## 2026-06-17 — `draft_gmail_message` may be absent in MCP -> APPLY

- Some `google-workspace` MCP versions expose only `send_gmail_message` (no `draft_gmail_message`).
  When unavailable or attachments exceed 30 KB, hand the user To/Subject/Body/file path to attach
  directly in Gmail web UI.

## 2026-06-17 — empirical size envelope is smaller than expected -> APPLY

- Retrying a 26 KB Markdown file (34.5 KB encoded) timed out via MCP inline send.
  - `<= 15 KB` original (`<= 20 KB` encoded) -> reliable inline via MCP
  - `15–30 KB` original (`20–40 KB` encoded) -> may time out; use CLI or verify sent mail
  - `> 30 KB` original -> compose manually in Gmail web UI or share via Drive
