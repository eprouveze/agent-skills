---
name: muumuu
description: "Manage .jp and Japanese-market domains and DNS records via Muumuu Domain REST API v2 (quote, purchase, list, DNS add/delete). Use on 'muumuu', 'ムームー', 'check domain on muumuu', 'register .jp', or 'muumuu DNS'."
allowed-tools: Read, Write, Edit, Bash, Glob, Grep, WebFetch
user-invocable: true
metadata:
  version: "1.1.0"
  author: Emmanuel Prouveze
  argument-hint: "[subcommand] [args]"
---

# Muumuu Domain Manager

Manage `.jp` and Japanese-market domains via the Muumuu Domain REST API v2 (`/api/v2/me/...`) using `scripts/mu_api.sh`. Works identically from Claude Code, Codex CLI, and Antigravity (`agy </dev/null`).

## Setup & Authentication

| Variable | Description |
|---|---|
| `MUUMUU_API_TOKEN` | Personal Access Token (`muu_pat_…` for production, `muu_pat_sandbox_…` for sandbox) |
| `MUUMUU_USE_SANDBOX` | `"true"` for sandbox, `"false"` for production (default) |

Store credentials in environment variables or `~/.config/agent-skills/muumuu.env` (`chmod 600`, auto-loaded by `scripts/mu_api.sh`):

```bash
bash scripts/mu_api.sh --setup       # interactive setup -> ~/.config/agent-skills/muumuu.env
bash scripts/mu_api.sh check-env     # verify token & sandbox/prod prefix parity
```

Or export directly in your shell:

```bash
export MUUMUU_API_TOKEN="muu_pat_..."
export MUUMUU_USE_SANDBOX="false"
```

## Subcommands & API Endpoints

Full request formats, response tables, PAT scopes, rate limits, and HTTP error codes live in [references/api-reference.md](references/api-reference.md).

| Subcommand | Purpose | Confirmation |
|---|---|---|
| `check-env` | Verify `MUUMUU_API_TOKEN` & sandbox/prod prefix parity | Read-only |
| `list [page] [page-size]` | List owned domains and `MU########` IDs | Read-only |
| `find <fqdn>` | Resolve domain name -> `MU########` `domain_id` | Read-only |
| `info <domain-id>` | Get domain status, registrar, WHOIS proxy, contract | Read-only |
| `nameservers <domain-id>` | Read nameserver setup type and nameserver list | Read-only |
| `dns-list <domain-id> [type]` / `dns-list-fqdn <fqdn>` | List DNS records (`A`, `AAAA`, `CNAME`, `MX`, `TXT`, `NS`, `ALIAS`, `SRV`, `CAA`) | Read-only |
| `dns-add <domain-id> <fqdn> <type> <value> [ttl] [priority] --confirm` | Create one DNS record | `--confirm` + user OK |
| `dns-delete <domain-id> <record-id> --confirm` | Delete one DNS record (SOA protected) | `--confirm` + user OK |
| `dns-update <domain-id> <record-id> <value> [ttl] [priority] --confirm` | Limited PATCH (prefer `dns-delete` + `dns-add`, see Gotchas) | `--confirm` + user OK |
| `quote <fqdn> [term]` | Check availability + JPY total; returns 10-min `purchase-token` | Read-only |
| `purchase <purchase-token> --confirm` | Checkout-URL billable registration + `purchase-status` poll | `--confirm` + user OK |
| `purchase-direct <purchase-token> --confirm` | 1-call billable purchase (pre-approved accounts only) | `--confirm` + user OK |
| `purchase-status <purchase-id>` / `payments` | Poll purchase (`pending`->`completed`\|`failed`) or list payments | Read-only |
| `pat-list` / `pat-revoke <id> --confirm` | PAT management (JWT-only; returns `403` with PAT auth) | `--confirm` |

## Gotchas

- **DNS updates: use delete + add, not `PATCH`:** Muumuu API v2 `PATCH` rejects `ttl` (`400 Unknown attributes: ttl`) and cannot change `fqdn` or `type`. Always read existing records (`dns-list`), confirm with the user, then **delete + recreate** (`dns-delete` + `dns-add`) rather than relying on `PATCH` (`dns-update` works only for `value`/`priority` with empty `ttl` `""`).
- **Separate `priority` field:** For `MX` (and `SRV`), pass `priority` (`0–65535`) as its own argument/JSON field (`"priority": 10`), NOT concatenated into `value`.
- **Domain name -> `domain_id` resolution first:** Endpoints require the `MU########` ID, not the domain string. Run `scripts/mu_api.sh find "<fqdn>"` first (or use `dns-list-fqdn <fqdn>` for read-only listing).
- **Trailing dot & TTL=3600:** DNS `fqdn` values and `CNAME`/`NS`/`MX`/`ALIAS` target `value`s MUST end with `.` (bare FQDNs return `422`). `POST /dns-records` only accepts `ttl: 3600` (other values return `400`).
- **`CNAME` exclusivity (RFC 1034):** `CNAME` cannot share an FQDN with any other record type; use `ALIAS` for apex aliasing alongside `MX`/`TXT`.
- **10-min `purchase-token` & `504` replay trap:** `quote` tokens expire in 10 minutes (`400`) and cannot be replayed (`409`). On `504` from `purchase-direct`, **never retry the same token** — inspect `payments` and `list` first.
- **PAT expiry, scopes & sandbox mismatch:** PATs expire in at most **30 days** (re-run `scripts/mu_api.sh --setup` when rotating). `muu_pat_sandbox_*` fails against production; `pat-list`/`pat-revoke` are JWT-only (`403` with PAT).

## Hard Rules

- **Never** run `dns-add`, `dns-update`, `dns-delete`, `purchase`, `purchase-direct`, or `pat-revoke` without explicit `--confirm` and showing the user the exact diff or JPY price first.
- **Never** store PATs in skill files, scripts, or committed repositories — use environment variables or `~/.config/agent-skills/muumuu.env` (`chmod 600`).
- **Never** assume bulk atomic DNS writes — Muumuu processes one record per HTTP request.
