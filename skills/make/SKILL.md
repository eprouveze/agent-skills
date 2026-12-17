---
name: make
description: "Make.com API v2 automation — manage scenarios, blueprints, connections, webhooks, data stores, logs, and Make-to-n8n migrations. Use on 'Make.com', 'Make API', 'Make scenario', 'Make blueprint', or 'migrate Make to n8n'."
allowed-tools: Bash, Read, Write, Edit
user-invocable: true
license: MIT
metadata:
  version: "1.1.0"
  author: Emmanuel Prouveze
  upstream: "Daniel Rudaev @ D1DX (MIT)"
  argument-hint: "<task description>"
---

# Make.com API v2

Complete reference for the Make.com API v2, scenario/blueprint management, and Make-to-n8n migration. Works across Claude Code, Codex CLI, and Antigravity (`agy </dev/null`). Upstream MIT skill by Daniel Rudaev @ D1DX (see `LICENSE`).

## Setup & Configuration

Configure credentials in shell environment variables or `~/.config/agent-skills/make.env` (`chmod 600`):

| Variable | Description |
|---|---|
| `MAKE_API_KEY` | Make.com API token (Profile -> API -> Add token) |
| `MAKE_TEAM_ID` | Numeric team ID (visible in the Make team URL) |
| `MAKE_ZONE` | Hosting zone: `eu1`, `us1`, `eu2`, or `us2` (default: `eu1`) |

```bash
# Load local config if present (create ~/.config/agent-skills/make.env with chmod 600)
[ -f ~/.config/agent-skills/make.env ] && { set -a; . ~/.config/agent-skills/make.env; set +a; }
MAKE_ZONE="${MAKE_ZONE:-eu1}"
BASE="https://${MAKE_ZONE}.make.com/api/v2"
```

All list endpoints accept `?pg[limit]=100&pg[offset]=0` and require `teamId=$MAKE_TEAM_ID`. If your workspace configures the MIT-licensed [D1DX/make-mcp](https://github.com/D1DX/make-mcp) MCP server, you can also run read/write operations through it.

## Scenarios

```bash
# List scenarios
curl -s "$BASE/scenarios?teamId=$MAKE_TEAM_ID&pg[limit]=100" \
  -H "Authorization: Token $MAKE_API_KEY"

# Get scenario details
curl -s "$BASE/scenarios/SCENARIO_ID" \
  -H "Authorization: Token $MAKE_API_KEY"

# Activate / deactivate (confirm with user before mutating live scenarios)
curl -X POST "$BASE/scenarios/SCENARIO_ID/start" -H "Authorization: Token $MAKE_API_KEY"
curl -X POST "$BASE/scenarios/SCENARIO_ID/stop"  -H "Authorization: Token $MAKE_API_KEY"
```

Create or delete a scenario (always confirm destructive deletes with the user):

```bash
curl -X POST "$BASE/scenarios" \
  -H "Authorization: Token $MAKE_API_KEY" \
  -H "Content-Type: application/json" \
  -d "{\"teamId\":$MAKE_TEAM_ID,\"name\":\"My Scenario\",\"blueprint\":\"{\\\"name\\\":\\\"My Scenario\\\",\\\"flow\\\":[]}\",\"scheduling\":{\"type\":\"indefinitely\",\"interval\":900}}"

curl -X DELETE "$BASE/scenarios/SCENARIO_ID?confirmed=true" \
  -H "Authorization: Token $MAKE_API_KEY"
```

## Blueprints

Blueprints define the scenario's module graph. When pushing, the `blueprint` field MUST be a **JSON-encoded string**, never a raw JSON object. Always pull the live blueprint before editing so UI changes are not overwritten.

```bash
# Pull current blueprint
curl -s "$BASE/scenarios/SCENARIO_ID/blueprint" \
  -H "Authorization: Token $MAKE_API_KEY" | jq '.response.blueprint' > blueprint.json

# Push updated blueprint (string-encoded via jq --arg)
blueprint=$(cat blueprint.json)
curl -X PATCH "$BASE/scenarios/SCENARIO_ID" \
  -H "Authorization: Token $MAKE_API_KEY" \
  -H "Content-Type: application/json" \
  --data "$(jq -n --arg bp "$blueprint" '{"blueprint": $bp}')"
```

See [references/blueprints-and-modules.md](references/blueprints-and-modules.md) for full blueprint JSON structure, module IDs, expression functions, router filter operators, and error handlers.

## Connections, Webhooks, Data Stores & Logs

```bash
# Connections
curl -s "$BASE/connections?teamId=$MAKE_TEAM_ID" -H "Authorization: Token $MAKE_API_KEY"
curl -s "$BASE/connections/CONNECTION_ID" -H "Authorization: Token $MAKE_API_KEY"
curl -X POST "$BASE/connections/CONNECTION_ID/test" -H "Authorization: Token $MAKE_API_KEY"

# Webhooks (create returns the live hook URL)
curl -s "$BASE/hooks?teamId=$MAKE_TEAM_ID" -H "Authorization: Token $MAKE_API_KEY"
curl -X POST "$BASE/hooks" -H "Authorization: Token $MAKE_API_KEY" -H "Content-Type: application/json" \
  -d "{\"name\":\"My Webhook\",\"teamId\":$MAKE_TEAM_ID,\"typeName\":\"gateway:CustomWebHook\"}"
curl -X DELETE "$BASE/hooks/12345?confirmed=true" -H "Authorization: Token $MAKE_API_KEY"

# Data Stores (10 MB free-plan limit)
curl -s "$BASE/data-stores?teamId=$MAKE_TEAM_ID" -H "Authorization: Token $MAKE_API_KEY"
curl -s "$BASE/data-stores/12345/data" -H "Authorization: Token $MAKE_API_KEY"
curl -X POST "$BASE/data-stores/12345/data" -H "Authorization: Token $MAKE_API_KEY" \
  -H "Content-Type: application/json" -d '{"data":{"key":"value"}}'

# Execution logs (status: success | warning | error) & Folders
curl -s "$BASE/scenarios/SCENARIO_ID/logs?pg[limit]=10" -H "Authorization: Token $MAKE_API_KEY"
curl -s "$BASE/scenarios-foldertree?teamId=$MAKE_TEAM_ID" -H "Authorization: Token $MAKE_API_KEY"
```

## Make-to-n8n Migration

See [references/n8n-migration.md](references/n8n-migration.md) for module-by-module equivalents and Make-to-n8n expression syntax mappings.

## Gotchas

- **Blueprint payload must be string-encoded:** Passing a raw JSON object in `PATCH /scenarios/{id}` fails; encode with `jq -n --arg bp "$blueprint" '{"blueprint": $bp}'`.
- **Zone prefix is mandatory:** Calling `make.com/api/v2` without `${MAKE_ZONE}` (`eu1`, `us1`, `eu2`, `us2`) returns HTTP 404. Match your account's region.
- **Connection IDs are account-scoped:** Importing a blueprint into another account or team requires relinking every connection ID before starting.
- **Pull before editing:** Always fetch the live blueprint first; someone may have modified the scenario in the Make web editor.
- **Pushing a blueprint does not start it:** Call `POST /scenarios/{id}/start` separately when ready.
- **Router `:else:` fallback toggle:** In Make routers, disabling the fallback toggle silently drops unmatched bundles onto the last route.
- **Scheduling modes & module IDs:** `indefinitely` runs on an interval (webhook triggers ignore it); `once` runs once. Module IDs (`1`, `2`, `3`) are local to the blueprint (`{{1.body}}`).
- **Rate limits & Data Store quota:** Add short pauses in bulk loops to respect team rate limits, and verify the 10 MB free-tier Data Store quota before bulk inserts.
