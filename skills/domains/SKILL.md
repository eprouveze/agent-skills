---
name: domains
description: "Unified router across domain registrars and DNS hosts (Gandi, Cloudflare, Namecheap, Muumuu, DreamHost). Use on 'domains', 'dns record', 'nameservers', 'who hosts DNS for', or 'where is <domain>'."
allowed-tools: Read, Bash, Glob, Grep
user-invocable: true
metadata:
  version: "1.1.0"
  author: Emmanuel Prouveze
  argument-hint: "where|snapshot|dns list|dns set|ns show|ns set|zone create <domain> ..."
---

# /domains — Multi-Registrar & DNS Router

Unified router over domain registrars and DNS providers using `scripts/domains.py` (Python stdlib only). Works identically from Claude Code, Codex CLI, and Antigravity (`agy </dev/null`). Companion deep backends (`namecheap`, `muumuu`) handle registration, renewals, and pricing.

```bash
python3 scripts/domains.py <command>
```

| Command | What | Writes? |
|---|---|---|
| `where <domain>` | Registrar (RDAP) + live DNS host (`NS`) -> which provider to use | No |
| `snapshot <domain>` | `dig` common record types into `~/.local/state/domains/` | Local file |
| `dns list <domain>` | List records via the provider hosting DNS (`gandi`, `cloudflare`, `namecheap`, `muumuu`) | No |
| `dns set <domain> TYPE NAME VALUE [--ttl N --priority N]` | Add/replace one record (`gandi`, `cloudflare`) | **Dry run unless `--yes`** |
| `ns show <domain>` | Compare nameservers at registrar vs live DNS | No |
| `ns set <domain> NS1 NS2` | Update nameservers at registrar (`gandi`) | **Dry run unless `--yes`** |
| `zone create <domain>` | Create Cloudflare or Gandi zone (inert until NS change) | **Dry run unless `--yes`** |

## Provider Map & Credentials

| Provider | Registrar | DNS | Credentials (`~/.config/agent-skills/domains.env` or env) |
|---|---|---|---|
| Gandi | Yes | LiveDNS | `GANDI_API_TOKEN` |
| Cloudflare | No | Yes | `CLOUDFLARE_API_TOKEN` (or `CLOUDFLARE_DNS_TOKEN`), `CLOUDFLARE_ACCOUNT_ID` |
| Namecheap | Yes | Yes | Uses sibling `namecheap` skill (`nc_api.sh` + `~/.config/agent-skills/namecheap.env` or `claude-skills/namecheap.env`) |
| Muumuu (GMO Pepabo) | Yes (`.jp` / `.tokyo`) | Yes | `MUUMUU_API_TOKEN` (`~/.config/agent-skills/muumuu.env` or `domains.env`) |
| DreamHost, Onamae.com | — | — | No API: `where` prints the control-panel path; give the user the exact record |

Run interactive credential setup (writes `~/.config/agent-skills/domains.env` with mode `0600`):

```bash
python3 scripts/domains.py --setup
```

## Rules

1. **Reads are free; every write requires explicit user approval** after showing the dry-run output.
2. **Snapshot before any write**, and before a DNS-host migration: rebuild the target zone, verify every record with `dig @<new-ns>`, and only then switch nameservers. Mail records (`MX`, SPF, DKIM selectors such as `google._domainkey`, DMARC) are the highest-risk items.
3. **Never pass secrets in CLI arguments or commit them** — read only from environment variables or mode-`0600` files under `~/.config/agent-skills/`.
4. **Live RDAP and `NS` lookups beat stale inventory docs** whenever they disagree.

## Gotchas

- **DNS cannot be enumerated automatically:** Zone transfers (`AXFR`) are disabled on modern hosts, and guessing common subdomains (`www`, `mail`, `blog`) misses custom subdomains, verification TXT records, and DKIM selectors. Before migrating nameservers, always export or copy the full record table from the old provider's control panel and diff it against the new zone.
- **Namecheap `setHosts` replaces the entire zone:** Never run Namecheap DNS writes without taking a full snapshot first.
- **Scoped Cloudflare tokens:** A zone-read token may fail on DNS record writes with `403`. Set `CLOUDFLARE_DNS_TOKEN` if you keep DNS write tokens separate from account-level `CLOUDFLARE_API_TOKEN`.
- **Muumuu trailing dots & TTL:** Muumuu API v2 requires trailing dots on FQDN targets (`CNAME`, `MX`, `NS`, `ALIAS`) and fixes `ttl=3600`.
