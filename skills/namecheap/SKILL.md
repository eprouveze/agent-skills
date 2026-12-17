---
name: namecheap
description: "Manage Namecheap domains, DNS records, nameservers, transfers, renewals, email forwarding, and pricing via XML API. Use on 'namecheap', 'check domain', 'register domain', 'DNS records', or 'domain pricing'."
allowed-tools: Read, Write, Edit, Bash, Glob, Grep, WebFetch, AskUserQuestion
user-invocable: true
effort: medium
metadata:
  author: Emmanuel Prouveze
  version: "0.2.0"
  last-updated: "2026-12-17"
  last-consolidated: "2026-06-04"
  argument-hint: "[subcommand] [args]"
---

# /namecheap — Namecheap Domain & DNS Manager

Manage Namecheap domains via the XML API using `scripts/nc_api.sh`. Detailed subcommand walkthroughs, contact fields, TXT/DKIM curl templates, and XML error codes live in [references/commands-and-gotchas.md](references/commands-and-gotchas.md).

## Setup & Authentication

Run `scripts/nc_api.sh --setup` once to write `~/.config/claude-skills/namecheap.env` (`chmod 600`), or export variables in your shell:

| Variable | Description |
|---|---|
| `NAMECHEAP_API_USER` | Namecheap account username |
| `NAMECHEAP_API_KEY` | API key (`Profile -> Tools -> API Access`) |
| `NAMECHEAP_USERNAME` | Usually identical to `NAMECHEAP_API_USER` |
| `NAMECHEAP_CLIENT_IP` | Whitelisted IPv4 address |
| `NAMECHEAP_USE_SANDBOX` | `true` for sandbox (`api.sandbox.namecheap.com`), default `false` |

Verify with `scripts/nc_api.sh check-env`. **Production API requires** 20+ domains, `$50+` balance, or `$50+` in 2-year purchases (sandbox has no minimum). Rate limit: `20 req/min`, `700/hr`, `8,000/day`.

## Subcommands

| Command | Purpose |
|---|---|
| `namecheap check <d1,d2,...>` | Check availability (`scripts/nc_api.sh check`) |
| `namecheap search <keyword> [tlds]` | Check across `com,net,org,io,co,dev,app,ai` |
| `namecheap register <domain> [years]` | Check price, **confirm cost explicitly with user**, register |
| `namecheap list [all\|expiring\|expired]` | List account domains |
| `namecheap info <domain>` | Status, dates, WhoisGuard, DNS/nameservers |
| `namecheap dns <domain>` | Read current DNS host records (`dns-get`) |
| `namecheap dns-set <domain> <add\|remove\|replace\|reset>` | Update DNS records (see Critical DNS Gotchas) |
| `namecheap ns <domain> <get\|set\|reset\|create>` | Manage nameservers (custom NS disables email/URL forwarding) |
| `namecheap renew <domain> [years]` | Check renewal price, **confirm with user**, renew |
| `namecheap transfer <domain>` | Pricing + EPP code transfer |
| `namecheap pricing <tld> [action]` | Check `REGISTER`/`RENEW`/`TRANSFER`/`REACTIVATE` pricing |
| `namecheap email <domain> [get\|set]` | Read or set email forwarding rules |
| `namecheap balance` | Available, account, earned, withdrawable balances |

Full workflows and curl examples live in [references/commands-and-gotchas.md](references/commands-and-gotchas.md).

## Critical DNS Gotchas

1. **`setHosts` is DESTRUCTIVE:** Every write **replaces ALL records** on the domain. Always call `dns-get` first and send the complete merged record set.
2. **MX records silently drop under `EmailType=FWD`:** Include `EmailType=MX` in the `setHosts` payload whenever any MX record is present (disables forwarding).
3. **Special characters (`+`, `/`, `=`, spaces, `~`) in TXT/DKIM/SPF values break `nc_api.sh`'s plain `curl -d`:** Send TXT/DKIM/SPF writes with `curl --data-urlencode` directly — see [references/commands-and-gotchas.md](references/commands-and-gotchas.md).
4. **Settings files don't export env vars automatically:** Ensure env vars are exported in the calling shell or stored via `--setup` in `~/.config/claude-skills/namecheap.env`.

## Guardrails

- **Never register, transfer, or renew without showing the price and receiving explicit user confirmation.**
- **Test new DNS/automation scripts against the sandbox API first.**
- **Never hardcode API keys or contact details** inside skill files or repos.
