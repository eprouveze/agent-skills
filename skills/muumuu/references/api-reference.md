# Muumuu Domain API v2 — Reference

Base wrapper: `scripts/mu_api.sh` (auto-loads `~/.config/agent-skills/muumuu.env` if present).

## Base URLs, Auth & Rate Limits

| Environment | Base URL | Token Prefix | `MUUMUU_USE_SANDBOX` |
|---|---|---|---|
| Production | `https://muumuu-domain.com/api/v2/me/` | `muu_pat_…` | `false` (default) |
| Sandbox | `https://api-sandbox.muumuu-domain.com/api/v2/me/` | `muu_pat_sandbox_…` | `true` |

**PAT scopes:**
- `domains:read` — `list`, `info`, `find`, `nameservers`
- `domains:search` — `quote` (availability + price)
- `dns:read` — `dns-list`, `dns-list-fqdn`
- `dns:write` — `dns-add`, `dns-update`, `dns-delete`
- `domains:purchase` — `domain-purchase/*` endpoints (`quote`/`purchase` may require OAuth2 on standard accounts; `purchase-direct` requires pre-approved `muu_pat_` with `domains:purchase`)

**PAT limits & expiry:** default 7 days, max **30 days** (no infinite tokens — set a calendar reminder); max **20 simultaneous tokens** per `muu_id`, **10 new tokens per 24h**.

**Rate limits:**
- **1,000 req/hour** authenticated (100 req/hour unauthenticated)
- `purchase-direct` / `purchase`: **10 calls/day per user**
- On `429`, honour the `Retry-After` header.

---

## Subcommands & Endpoint Reference

### Domain Inspection

| Command | HTTP Endpoint | Output / Notes |
|---|---|---|
| `mu_api.sh check-env` | — | Verifies `MUUMUU_API_TOKEN` & checks sandbox prefix mismatch |
| `mu_api.sh list [page] [page-size]` | `GET /domains?page=…&page-size=…` | Domain ID (`MU########`), FQDN, State, Setup, Registrar, Auto-Renew, WHOIS Proxy, Term, Ends; plus `meta.total / meta.page / meta.page-size` |
| `mu_api.sh find <fqdn>` | `GET /domains?fqdn=<fqdn>` | Resolves domain name to `data[0].id` (`MU########`); empty = no owned domain matches |
| `mu_api.sh info <domain-id>` | `GET /domains/<domain-id>` | ID, FQDN, SLD/TLD, State, setup-state, registrar, WHOIS proxy, auto-renew, `is-japanese-domain`, contract (ID, state, term, start/end) |
| `mu_api.sh nameservers <domain-id>` | `GET /domains/<domain-id>/nameservers` | Returns `{"setup-type": "muumuu_dns"\|"custom", "nameservers": [...]}` |

### DNS Records (`dns:read` / `dns:write`)

Record types: `A`, `AAAA`, `CNAME`, `MX`, `TXT`, `NS`, `ALIAS`, `SRV`, `CAA`.

| Command | HTTP Endpoint | Notes |
|---|---|---|
| `mu_api.sh dns-list <domain-id> [type]` | `GET /domains/<domain-id>/dns-records?page=1&page-size=100` | Display ID, FQDN, Type, Value, TTL, Priority, Updated |
| `mu_api.sh dns-list-fqdn <fqdn> [type]` | `GET /dns-records?domain-fqdn=<fqdn>` | Alternate lookup when `domain_id` is not yet resolved |
| `mu_api.sh dns-add <domain-id> <fqdn> <type> <value> [ttl] [priority] --confirm` | `POST /domains/<domain-id>/dns-records` | Trailing `.` required on `fqdn` and CNAME/NS/MX/ALIAS `value`; `ttl` must be `3600`; `MX` requires separate `priority` (`0–65535`). Expect `201` (`409` duplicate, `422` validation). |
| `mu_api.sh dns-update <domain-id> <record-id> <value> [ttl] [priority] --confirm` | `PATCH /domains/<domain-id>/dns-records/<record-id>` | **Prefer `dns-delete` + `dns-add` instead.** `PATCH` rejects `ttl` (`400 Unknown attributes: ttl`) and cannot mutate `fqdn`/`type`. If calling `dns-update` for `value`/`priority` only, pass empty `ttl` (`""`). |
| `mu_api.sh dns-delete <domain-id> <record-id> --confirm` | `DELETE /domains/<domain-id>/dns-records/<record-id>` | SOA cannot be deleted. List records first and confirm exact record. Expect `204 No Content`. |

**Validation rules by type:**
- `A`: dotted-quad IPv4
- `AAAA`: IPv6 (full or `::` short form)
- `CNAME`, `NS`, `ALIAS`: FQDN ending in `.` (`CNAME` cannot coexist with other types on same FQDN per RFC 1034 — use `ALIAS` at apex with `MX`/`TXT`)
- `MX`: target FQDN ending in `.` plus separate numeric `priority` (`0–65535`)
- `TXT`: free string; escape inner double-quotes

### Quotes, Purchases & Account Billing

| Command | HTTP Endpoint | Flow & Notes |
|---|---|---|
| `mu_api.sh quote <fqdn> [term]` | `POST /domain-purchase/quote` | Safe read-only pre-flight (`term` 1–10, default 1). Shows `availability`, `domain-price`, `service-fee`, `tax`, `total` (JPY), `credit-card-registered` (`credit-card-registration-url` if false), and `purchase-token` (**10-min TTL**). |
| `mu_api.sh purchase <purchase-token> --confirm` | `POST /domain-purchase` | Shows quote total and confirms JPY charge first. On `201`, opens `checkout-url` (10-min TTL) for user 3DS/consent, then polls `purchase-status`. Daily cap: 10/user. |
| `mu_api.sh purchase-direct <purchase-token> --confirm` | `POST /domain-purchase/direct` | **Pre-approved accounts only** (unapproved PAT returns `403`). On `201`, `status: completed` with `domain-id` & `contract-id`. **On `504`, DO NOT replay token** — check `payments` and `list` first. |
| `mu_api.sh purchase-status <purchase-id>` | `GET /domain-purchase/<purchase-id>/status` | Poll every 3–5s: `pending` -> `processing` -> `completed` \| `failed`. |
| `mu_api.sh pat-list` | `GET /personal-access-tokens` | **JWT-only** — PAT auth returns `403 insufficient_scope`. |
| `mu_api.sh pat-revoke <id> --confirm` | `DELETE /personal-access-tokens/<id>` | **JWT-only** — rotate/revoke via Muumuu web console when using PAT. |
| `mu_api.sh payments [page] [page-size]` | `GET /payment-history` | Paid-at (desc), service-type, target-name, description, amount (incl. tax), payment-method, refunded. |

---

## HTTP Error Handling

| Status | Meaning / Action |
|---|---|
| `400` | Bad params (e.g., non-3600 TTL, `ttl` sent on `PATCH`) or expired `purchase-token`. Surface body verbatim. |
| `401` | `unauthorized` (missing creds) or `invalid_token` (revoked/expired PAT). Re-issue in the Muumuu console and update `~/.config/agent-skills/muumuu.env` via `scripts/mu_api.sh --setup`. |
| `403` | `forbidden`, `insufficient_scope`, or `context_mismatch` (e.g. `pat-list`/`pat-revoke` with PAT, missing `domains:search`, unapproved `purchase-direct`). |
| `404` | Resource not found, or PAT belongs to another account (IDOR guard). |
| `409` | Conflict — `dns-add` record already exists, or `purchase-direct` token replay. |
| `422` | Validation failure (missing trailing `.` on FQDN, invalid type/value). Surface field error. |
| `429` | Rate limited — sleep `Retry-After` seconds and retry once. |
| `500` | Server error — do not retry blindly. |
| `502` | Upstream registrar failure on purchase flows — retry after backoff. |
| `504` | `purchase-direct` uncertain outcome — verify `payments` + `list` before retrying; never replay `purchase-token`. |
