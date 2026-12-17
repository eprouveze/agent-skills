# Namecheap Reference: Detailed Commands, Curl Pattern & Errors

## API Endpoints

| Environment | URL |
|---|---|
| Production | `https://api.namecheap.com/xml.response` |
| Sandbox | `https://api.sandbox.namecheap.com/xml.response` |

## Subcommand Details

- **`check` / `search`:** Batch comma-separated domains via `scripts/nc_api.sh check "example.com,example.net"` to save rate-limit quota; present a table (`Domain | Available | Premium | Price | ICANN Fee`).
- **`register`:** Confirm availability, check `scripts/nc_api.sh pricing "<tld>" "REGISTER"`, display total cost and get explicit confirmation, then call `scripts/nc_api.sh register "<domain>" "<years>" "<contact_params>"` (use `get-address-list` for saved addresses). Required contact fields for Registrant, Tech, Admin, and AuxBilling: `FirstName, LastName, Address1, City, StateProvince, PostalCode, Country, Phone (+1.2125551234 format), EmailAddress` (optional: `OrganizationName, Address2`). Pass `AddFreeWhoisguard=yes` and `WGEnabled=yes` where eligible.
- **`list` / `info` / `balance` / `pricing`:** `nc_api.sh list [all|expiring|expired] [search]`, `nc_api.sh info "<domain>"`, `nc_api.sh pricing "<tld>" "<action>"`, `nc_api.sh balance`.
- **`dns` / `dns-set`:** Split domain into SLD + TLD (`example`, `com`). Run `nc_api.sh dns-get "<sld>" "<tld>"`, merge additions/removals into the full existing list, and write back. Use `nc_api.sh dns-default "<sld>" "<tld>"` after user confirmation to reset.
- **`ns`:** `nc_api.sh ns-set "<sld>" "<tld>" "ns1.example.com,ns2.example.com"` or `nc_api.sh ns-create "<sld>" "<tld>" "<nameserver>" "<ip>"`. Warn that custom nameservers disable URL forwarding, email forwarding, and dynamic DNS.
- **`renew` / `transfer`:** Always check `pricing` first and confirm charge with user before calling `nc_api.sh renew` or `nc_api.sh transfer "<domain>" "<years>" "<epp_code>"` (transfers take ~5–7 days).
- **`email`:** `nc_api.sh email-set "<domain>" "<mailbox1>=<forward1>,<mailbox2>=<forward2>"`.

## Safe `curl --data-urlencode` Pattern for TXT / DKIM / SPF Records

`nc_api.sh` uses plain `curl -d`, which corrupts `+`, `/`, `=`, spaces, and `~` in TXT/DKIM values. Load env vars (`source ~/.config/claude-skills/namecheap.env` or export from your shell/agent settings) and POST with `--data-urlencode`:

```bash
curl -sS -X POST "https://api.namecheap.com/xml.response" \
  --data-urlencode "ApiUser=${NAMECHEAP_API_USER}" \
  --data-urlencode "ApiKey=${NAMECHEAP_API_KEY}" \
  --data-urlencode "UserName=${NAMECHEAP_USERNAME}" \
  --data-urlencode "ClientIp=${NAMECHEAP_CLIENT_IP}" \
  --data-urlencode "Command=namecheap.domains.dns.setHosts" \
  --data-urlencode "SLD=example" \
  --data-urlencode "TLD=com" \
  --data-urlencode "EmailType=MX" \
  --data-urlencode "HostName1=@" \
  --data-urlencode "RecordType1=A" \
  --data-urlencode "Address1=1.2.3.4" \
  --data-urlencode "TTL1=1800" \
  --data-urlencode "HostName2=resend._domainkey" \
  --data-urlencode "RecordType2=TXT" \
  --data-urlencode "Address2=p=MIGfMA0GCSqGSIb3DQEB..." \
  --data-urlencode "TTL2=1800"
```

## Common XML Error Codes

| Code | Meaning | Action |
|---|---|---|
| `2011150` | Missing required parameter | Verify all required fields (`SLD`, `TLD`, contact params) |
| `2030280` | Domain not available | Surface availability result to user |
| `2011170` | Invalid domain name | Validate SLD/TLD split |
| `2016166` | Domain locked / cannot modify | Unlock domain before transfer/update |
| `4022288` | API access disabled | Enable API access and whitelist caller IPv4 in Namecheap UI |
| `5050900` | Rate limited | Wait 60 seconds, then retry once |
