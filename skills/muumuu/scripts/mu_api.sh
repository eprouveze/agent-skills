#!/usr/bin/env bash
# SPDX-License-Identifier: MIT
# Muumuu Domain API v2 wrapper script.
# All requests go through this script for consistent auth and error handling.
#
# Required env vars:
#   MUUMUU_API_TOKEN     - Personal Access Token (muu_pat_... or muu_pat_sandbox_...)
#   MUUMUU_USE_SANDBOX   - "true" for sandbox (default: false)
#
# Config file (auto-loaded if present): ~/.config/agent-skills/muumuu.env
# Run `mu_api.sh --setup` to create it interactively.
# Write/purchase operations require an explicit "--confirm" final argument.

set -euo pipefail

CONFIG_FILE="${HOME}/.config/agent-skills/muumuu.env"
if [[ -f "$CONFIG_FILE" ]]; then
  # shellcheck disable=SC1090
  set -a; source "$CONFIG_FILE"; set +a
fi

usage() {
  cat <<'EOF'
mu_api.sh — Muumuu Domain API v2 CLI

Usage:
  mu_api.sh --help                           Show this help
  mu_api.sh --setup                          Interactive config (writes ~/.config/agent-skills/muumuu.env)
  mu_api.sh check-env                        Verify credentials are loaded
  mu_api.sh list [page] [page-size]          List owned domains
  mu_api.sh info <domain-id>                 Get domain detail (MU00000001)
  mu_api.sh find <fqdn>                      Look up domain by FQDN
  mu_api.sh nameservers <domain-id>          Show nameservers for domain ID
  mu_api.sh dns-list <domain-id> [type]      List DNS records
  mu_api.sh dns-list-fqdn <fqdn> [type]      List DNS records by FQDN
  mu_api.sh quote <fqdn> [term]              Availability + price quote (no charge)
  mu_api.sh purchase-status <purchase-id>    Poll purchase progress
  mu_api.sh pat-list                         List own PATs (JWT-only)
  mu_api.sh payments [page] [page-size]      Payment history

Write (require --confirm as last arg):
  mu_api.sh dns-add <domain-id> <fqdn> <type> <value> [ttl] [priority] --confirm
  mu_api.sh dns-update <domain-id> <record-id> <value> [ttl] [priority] --confirm
  mu_api.sh dns-delete <domain-id> <record-id> --confirm
  mu_api.sh purchase <purchase-token> --confirm
  mu_api.sh purchase-direct <purchase-token> --confirm
  mu_api.sh pat-revoke <id> --confirm

Env vars (or ~/.config/agent-skills/muumuu.env):
  MUUMUU_API_TOKEN     muu_pat_... or muu_pat_sandbox_...
  MUUMUU_USE_SANDBOX   "true" for api-sandbox.muumuu-domain.com (default false)
EOF
}

case "${1:-}" in
  --help|-h|help)
    usage
    exit 0
    ;;
  --setup)
    mkdir -p "${HOME}/.config/agent-skills"
    echo "Muumuu Domain API v2 setup"
    echo "=========================="
    echo "Issue a Personal Access Token (PAT) in the Muumuu Domain console."
    echo ""
    read -rsp "MUUMUU_API_TOKEN: " TOKEN_IN
    echo ""
    read -rp "Use sandbox? (true/false) [false]: " SANDBOX_IN
    SANDBOX_IN="${SANDBOX_IN:-false}"

    umask 077
    cat > "$CONFIG_FILE" <<EOF
MUUMUU_API_TOKEN="${TOKEN_IN}"
MUUMUU_USE_SANDBOX="${SANDBOX_IN}"
EOF
    chmod 600 "$CONFIG_FILE"
    echo "Wrote $CONFIG_FILE (mode 600)."
    echo "Run 'scripts/mu_api.sh check-env' to verify."
    exit 0
    ;;
esac

if [[ "${MUUMUU_USE_SANDBOX:-false}" == "true" ]]; then
  API_BASE="https://api-sandbox.muumuu-domain.com/api/v2/me"
else
  API_BASE="https://muumuu-domain.com/api/v2/me"
fi

API_TOKEN="${MUUMUU_API_TOKEN:-}"

require_token() {
  if [[ -z "$API_TOKEN" ]]; then
    echo "ERROR: Missing MUUMUU_API_TOKEN." >&2
    echo "Run 'scripts/mu_api.sh --setup' to write ~/.config/agent-skills/muumuu.env, or export MUUMUU_API_TOKEN." >&2
    exit 1
  fi
}

check_env() {
  if [[ -z "$API_TOKEN" ]]; then
    echo "ERROR: Missing required environment variable: MUUMUU_API_TOKEN"
    echo ""
    echo "Run 'scripts/mu_api.sh --setup' to write ~/.config/agent-skills/muumuu.env,"
    echo "or export MUUMUU_API_TOKEN in your shell."
    exit 1
  fi
  if [[ "${MUUMUU_USE_SANDBOX:-false}" == "false" && "$API_TOKEN" == muu_pat_sandbox_* ]]; then
    echo "WARNING: Sandbox token in use against PRODUCTION base. Set MUUMUU_USE_SANDBOX=true or rotate the token."
  fi
  if [[ "${MUUMUU_USE_SANDBOX:-false}" == "true" && "$API_TOKEN" == muu_pat_* && "$API_TOKEN" != muu_pat_sandbox_* ]]; then
    echo "WARNING: Production token in use against SANDBOX base. Check MUUMUU_USE_SANDBOX."
  fi
  echo "OK: Credential configured. Environment: $([ "${MUUMUU_USE_SANDBOX:-false}" = "true" ] && echo "SANDBOX" || echo "PRODUCTION")"
}

_format() {
  if command -v jq >/dev/null 2>&1; then
    jq .
  else
    cat
  fi
}

_json_encode() {
  python3 - "$@" <<'PY'
import json, sys
pairs = sys.argv[1:]
obj = {}
i = 0
while i + 2 < len(pairs):
    kind, key, val = pairs[i], pairs[i+1], pairs[i+2]
    i += 3
    if val == "" and kind.endswith("?"):
        continue
    if kind.startswith("int"):
        obj[key] = int(val)
    else:
        obj[key] = val
print(json.dumps(obj))
PY
}

api_get() {
  require_token
  local path="$1"
  local query="${2:-}"
  local url="${API_BASE}${path}"
  [[ -n "$query" ]] && url="${url}?${query}"

  curl -sS --max-time 30 \
    -H "Authorization: Bearer ${API_TOKEN}" \
    -H "Accept: application/json" \
    "$url" 2>&1 | _format
}

api_post() {
  require_token
  local path="$1"
  local body="$2"
  local url="${API_BASE}${path}"

  curl -sS --max-time 30 -X POST \
    -H "Authorization: Bearer ${API_TOKEN}" \
    -H "Accept: application/json" \
    -H "Content-Type: application/json" \
    -d "$body" \
    "$url" 2>&1 | _format
}

api_patch() {
  require_token
  local path="$1"
  local body="$2"
  local url="${API_BASE}${path}"

  curl -sS --max-time 30 -X PATCH \
    -H "Authorization: Bearer ${API_TOKEN}" \
    -H "Accept: application/json" \
    -H "Content-Type: application/json" \
    -d "$body" \
    "$url" 2>&1 | _format
}

api_delete() {
  require_token
  local path="$1"
  local url="${API_BASE}${path}"

  curl -sS --max-time 30 -X DELETE \
    -w "\nHTTP_STATUS:%{http_code}\n" \
    -H "Authorization: Bearer ${API_TOKEN}" \
    -H "Accept: application/json" \
    "$url" 2>&1
}

require_confirm() {
  local op="$1"
  local flag="${2:-}"
  if [[ "$flag" != "--confirm" ]]; then
    echo "ERROR: '$op' requires explicit confirmation." >&2
    echo "Re-run with --confirm as the final argument." >&2
    exit 2
  fi
}

cmd_list_domains() {
  local page="${1:-1}"
  local page_size="${2:-20}"
  api_get "/domains" "page=${page}&page-size=${page_size}"
}

cmd_get_domain() {
  api_get "/domains/${1}"
}

cmd_find_domain() {
  api_get "/domains" "fqdn=${1}"
}

cmd_nameservers() {
  api_get "/domains/${1}/nameservers"
}

cmd_dns_list() {
  local domain_id="$1"
  local type_filter="${2:-}"
  local query="page=1&page-size=100"
  [[ -n "$type_filter" ]] && query="${query}&type=${type_filter}"
  api_get "/domains/${domain_id}/dns-records" "$query"
}

cmd_dns_list_by_fqdn() {
  local fqdn="$1"
  local type_filter="${2:-}"
  local query="domain-fqdn=${fqdn}&page=1&page-size=100"
  [[ -n "$type_filter" ]] && query="${query}&type=${type_filter}"
  api_get "/dns-records" "$query"
}

cmd_dns_add() {
  local domain_id="$1"
  local fqdn="$2"
  local type="$3"
  local value="$4"
  local ttl="${5:-3600}"
  local priority="${6:-}"
  local confirm="${7:-}"
  require_confirm "dns-add" "$confirm"

  local body
  body=$(_json_encode str fqdn "$fqdn" str type "$type" str value "$value" int ttl "$ttl" "int?" priority "$priority")
  api_post "/domains/${domain_id}/dns-records" "$body"
}

cmd_dns_update() {
  local domain_id="$1"
  local record_id="$2"
  local value="$3"
  local ttl="${4:-}"
  local priority="${5:-}"
  local confirm="${6:-}"
  require_confirm "dns-update" "$confirm"

  local body
  body=$(_json_encode str value "$value" "int?" ttl "$ttl" "int?" priority "$priority")
  api_patch "/domains/${domain_id}/dns-records/${record_id}" "$body"
}

cmd_dns_delete() {
  local domain_id="$1"
  local record_id="$2"
  local confirm="${3:-}"
  require_confirm "dns-delete" "$confirm"
  api_delete "/domains/${domain_id}/dns-records/${record_id}"
}

cmd_quote() {
  local fqdn="$1"
  local term="${2:-1}"
  local body
  body=$(_json_encode str fqdn "$fqdn" int term "$term")
  api_post "/domain-purchase/quote" "$body"
}

cmd_purchase() {
  local purchase_token="$1"
  local confirm="${2:-}"
  require_confirm "purchase" "$confirm"
  local body
  body=$(_json_encode str "purchase-token" "$purchase_token")
  api_post "/domain-purchase" "$body"
}

cmd_purchase_direct() {
  local purchase_token="$1"
  local confirm="${2:-}"
  require_confirm "purchase-direct" "$confirm"
  local body
  body=$(_json_encode str "purchase-token" "$purchase_token")
  api_post "/domain-purchase/direct" "$body"
}

cmd_purchase_status() {
  api_get "/domain-purchase/${1}/status"
}

cmd_pat_list() {
  api_get "/personal-access-tokens"
}

cmd_pat_revoke() {
  local id="$1"
  local confirm="${2:-}"
  require_confirm "pat-revoke" "$confirm"
  api_delete "/personal-access-tokens/${id}"
}

cmd_payments() {
  local page="${1:-1}"
  local page_size="${2:-20}"
  api_get "/payment-history" "page=${page}&page-size=${page_size}"
}

case "${1:-help}" in
  check-env)
    check_env
    ;;
  list)
    cmd_list_domains "${2:-1}" "${3:-20}"
    ;;
  info)
    cmd_get_domain "$2"
    ;;
  find)
    cmd_find_domain "$2"
    ;;
  nameservers)
    cmd_nameservers "$2"
    ;;
  dns-list)
    cmd_dns_list "$2" "${3:-}"
    ;;
  dns-list-fqdn)
    cmd_dns_list_by_fqdn "$2" "${3:-}"
    ;;
  dns-add)
    cmd_dns_add "$2" "$3" "$4" "$5" "${6:-3600}" "${7:-}" "${8:-}"
    ;;
  dns-update)
    cmd_dns_update "$2" "$3" "$4" "${5:-}" "${6:-}" "${7:-}"
    ;;
  dns-delete)
    cmd_dns_delete "$2" "$3" "${4:-}"
    ;;
  quote)
    cmd_quote "$2" "${3:-1}"
    ;;
  purchase)
    cmd_purchase "$2" "${3:-}"
    ;;
  purchase-direct)
    cmd_purchase_direct "$2" "${3:-}"
    ;;
  purchase-status)
    cmd_purchase_status "$2"
    ;;
  pat-list)
    cmd_pat_list
    ;;
  pat-revoke)
    cmd_pat_revoke "$2" "${3:-}"
    ;;
  payments)
    cmd_payments "${2:-1}" "${3:-20}"
    ;;
  *)
    echo "Unknown command: $1" >&2
    echo "Run: scripts/mu_api.sh --help" >&2
    exit 1
    ;;
esac
