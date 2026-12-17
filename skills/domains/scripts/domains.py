#!/usr/bin/env python3
"""domains.py -- unified entry point for domain registrars and DNS providers (stdlib only).

  --setup                               write ~/.config/agent-skills/domains.env (mode 0600)
  where <domain>                        registrar (RDAP) + live DNS host (NS) -> provider to use
  snapshot <domain>                     dig common record types into ~/.local/state/domains/
  dns list <domain>                     list records via the DNS host
  dns set <domain> TYPE NAME VALUE [--ttl N] [--priority N] [--yes]
                                        add/replace ONE record (gandi, cloudflare). Dry run unless --yes.
  ns show <domain>                      nameservers at the registrar vs live DNS answers
  ns set <domain> NS1 NS2 ... [--yes]   change nameservers at the registrar (gandi). Dry run unless --yes.
  zone create <domain> [--yes]          create a Cloudflare or Gandi zone

Writes never execute without --yes after explicit user approval.
"""
import argparse
import getpass
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

SKILLS = Path(__file__).resolve().parent.parent.parent
STATE = Path.home() / ".local" / "state" / "domains"
CONFIG_FILE = Path.home() / ".config" / "agent-skills" / "domains.env"
ENV_CANDIDATES = [
    CONFIG_FILE,
    Path.home() / ".config" / "agent-skills" / "muumuu.env",
    Path.home() / ".config" / "agent-skills" / "namecheap.env",
    Path.home() / ".config" / "claude-skills" / "namecheap.env",
    Path.home() / ".config" / "gandi" / "env",
]

NS_HOSTS = [
    ("cloudflare.com", "cloudflare"),
    ("dreamhost.com", "dreamhost"),
    ("gandi.net", "gandi"),
    ("registrar-servers.com", "namecheap"),
    ("namecheaphosting.com", "namecheap"),
    ("dns.muumuu-domain.com", "muumuu"),
    ("muumuu-domain.com", "muumuu"),
    ("onamae.com", "onamae"),
    ("dns.ne.jp", "muumuu"),
]
REGISTRARS = {
    "gandi": "gandi",
    "namecheap": "namecheap",
    "gmo pepabo": "muumuu",
    "gmo internet": "gmo",
    "cloudflare": "cloudflare",
}
GMO_NOTE = "GMO group registrar: check Muumuu Domain or Onamae.com panel"
NO_API = {
    "dreamhost": "DreamHost panel -> Websites -> Manage Websites -> DNS",
    "onamae": "Onamae.com Navi -> Domain -> DNS settings",
}


def run(cmd):
    return subprocess.run(cmd, capture_output=True, text=True, timeout=60).stdout.strip()


def http(method, url, headers, body=None):
    req = urllib.request.Request(
        url,
        method=method,
        headers=headers,
        data=json.dumps(body).encode() if body is not None else None,
    )
    try:
        with urllib.request.urlopen(req, timeout=30) as r:
            raw = r.read()
            return r.status, (json.loads(raw) if raw else {})
    except urllib.error.HTTPError as e:
        raw = e.read()
        try:
            return e.code, json.loads(raw)
        except ValueError:
            return e.code, {"raw": raw[:200].decode("utf-8", "replace")}


def _strip_quotes(val):
    val = val.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
        return val[1:-1]
    return val


def envfile(path, key):
    try:
        for ln in Path(path).expanduser().read_text(encoding="utf-8").splitlines():
            s = ln.strip()
            if not s or s.startswith("#"):
                continue
            if s.startswith("export "):
                s = s[7:].strip()
            if s.startswith(key + "="):
                return _strip_quotes(s.split("=", 1)[1])
    except OSError:
        pass
    return ""


def get_secret(key):
    """Resolve credential from env first, then ~/.config/agent-skills/*.env files."""
    if os.environ.get(key):
        return os.environ[key]
    for cand in ENV_CANDIDATES:
        val = envfile(cand, key)
        if val:
            return val
    return ""


def split_domain(domain):
    parts = domain.lower().strip(".").split(".")
    if len(parts) >= 3 and parts[-2] in ("co", "com", "net", "org", "ac", "ne", "or", "go") and len(parts[-1]) == 2:
        return ".".join(parts[:-2]), ".".join(parts[-2:])
    if len(parts) >= 2:
        return ".".join(parts[:-1]), parts[-1]
    return domain, ""


# ---------------------------------------------------------------- setup
def cmd_setup():
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    print("Domains skill setup (~/.config/agent-skills/domains.env)")
    print("Press Enter to skip any provider you do not use.\n")
    fields = [
        ("GANDI_API_TOKEN", "Gandi Personal Access Token", True),
        ("CLOUDFLARE_API_TOKEN", "Cloudflare API Token", True),
        ("CLOUDFLARE_DNS_TOKEN", "Cloudflare DNS-scoped Token (optional, overrides above for DNS)", True),
        ("CLOUDFLARE_ACCOUNT_ID", "Cloudflare Account ID", False),
        ("MUUMUU_API_TOKEN", "Muumuu Domain PAT (muu_pat_...)", True),
        ("MUUMUU_USE_SANDBOX", "Muumuu sandbox? (true/false) [false]", False),
    ]
    lines = []
    for key, label, secret in fields:
        existing = get_secret(key)
        prompt = f"{label}" + (" [keep existing]" if existing else "") + ": "
        val = getpass.getpass(prompt) if secret else input(prompt)
        val = val.strip() or existing
        if key == "MUUMUU_USE_SANDBOX" and not val:
            val = "false"
        if val:
            lines.append(f'{key}="{val}"')
    old_umask = os.umask(0o077)
    try:
        CONFIG_FILE.write_text("\n".join(lines) + ("\n" if lines else ""), encoding="utf-8")
        os.chmod(CONFIG_FILE, 0o600)
    finally:
        os.umask(old_umask)
    print(f"Wrote {CONFIG_FILE} (mode 0600).")
    return 0


# ---------------------------------------------------------------- where
def ns_of(domain):
    out = run(["dig", "+short", "NS", domain]).lower().splitlines()
    return [x.rstrip(".") for x in out if x]


def dns_provider(domain):
    ns = ns_of(domain)
    for host, prov in NS_HOSTS:
        if any(n.endswith(host) for n in ns):
            return prov, ns
    return "unknown", ns


def registrar_of(domain):
    tld = domain.rsplit(".", 1)[-1]
    d, err = {}, ""
    for _ in range(3):
        try:
            _, boot = http("GET", "https://data.iana.org/rdap/dns.json", {})
            base = next((u for svc in boot["services"] if tld in svc[0] for u in svc[1] if u.startswith("https")), None)
            if not base:
                err = f"no RDAP service for .{tld}"
                break
            code, d = http("GET", base.rstrip("/") + "/domain/" + domain, {"Accept": "application/rdap+json"})
            if code == 200:
                break
            err = f"HTTP {code}"
        except Exception as e:
            err = str(e)
        time.sleep(1)
    else:
        d = {}
    name = ""
    for e in d.get("entities", []):
        if "registrar" in e.get("roles", []):
            try:
                name = e["vcardArray"][1][1][3]
            except (KeyError, IndexError):
                pass
    ev = {x["eventAction"]: x["eventDate"][:10] for x in d.get("events", [])}
    key = next((v for k, v in REGISTRARS.items() if k in name.lower()), "unknown")
    if key == "unknown":
        minfo = muumuu_domain_info(domain)
        if minfo:
            contract = minfo.get("contract") or {}
            if contract.get("end-date"):
                ev["expiration"] = contract["end-date"][:10]
            reg_name = minfo.get("registrar") or "GMO Pepabo"
            return "muumuu", f"Muumuu ({reg_name})", ev
        if not name and err:
            return "unknown", f"RDAP failed: {err}", ev
    return key, name, ev


def cmd_where(a):
    reg, regname, ev = registrar_of(a.domain)
    dns, ns = dns_provider(a.domain)
    print(
        f"{a.domain}\n  registrar : {reg} ({regname or '?'}), expires {ev.get('expiration', '?')}"
        f"\n  DNS host  : {dns} ({', '.join(ns) or 'no NS answer'})"
    )
    for role, p in (("registrar actions (ns, renew)", reg), ("record edits", dns)):
        how = GMO_NOTE if p == "gmo" else NO_API.get(p) or {
            "gandi": "domains (gandi)",
            "cloudflare": "domains (cloudflare)",
            "namecheap": "namecheap skill (nc_api.sh)",
            "muumuu": "muumuu skill (mu_api.sh)",
        }.get(p, "unknown: check manually")
        print(f"  {role:<30}-> {p}: {how}")
    return 0


# ---------------------------------------------------------------- snapshot
def cmd_snapshot(a):
    STATE.mkdir(parents=True, exist_ok=True)
    f = STATE / f"{a.domain}-{time.strftime('%Y%m%dT%H%M%S')}.txt"
    lines = []
    for host in (a.domain, "www." + a.domain, "_dmarc." + a.domain):
        for t in ("A", "AAAA", "CNAME", "MX", "TXT", "CAA", "NS"):
            for r in run(["dig", "+short", t, host]).splitlines():
                lines.append(f"{host}\t{t}\t{r}")
    f.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"snapshot: {len(lines)} records -> {f} (DKIM selectors like google._domainkey cannot be enumerated; check panel too)")
    return 0


# ---------------------------------------------------------------- gandi
def gandi(method, path, body=None):
    tok = get_secret("GANDI_API_TOKEN")
    if not tok:
        raise SystemExit("domains: missing GANDI_API_TOKEN (set env or run scripts/domains.py --setup)")
    h = {"Authorization": "Bearer " + tok, "Content-Type": "application/json"}
    return http(method, "https://api.gandi.net/v5" + path, h, body)


def gandi_list(domain):
    c, d = gandi("GET", f"/livedns/domains/{domain}/records")
    if c != 200:
        raise SystemExit(f"gandi: HTTP {c} {d.get('message', '')} (zone not on Gandi LiveDNS?)")
    return [(r["rrset_type"], r["rrset_name"], r["rrset_ttl"], " | ".join(r["rrset_values"])) for r in d]


# ---------------------------------------------------------------- cloudflare
def cf(method, path, body=None, token_key="CLOUDFLARE_DNS_TOKEN"):
    tok = get_secret(token_key) or get_secret("CLOUDFLARE_API_TOKEN")
    if not tok:
        raise SystemExit("domains: missing CLOUDFLARE_API_TOKEN / CLOUDFLARE_DNS_TOKEN (set env or run --setup)")
    return http(
        method,
        "https://api.cloudflare.com/client/v4" + path,
        {"Authorization": "Bearer " + tok, "Content-Type": "application/json"},
        body,
    )


def cf_zone(domain):
    c, d = cf("GET", f"/zones?name={domain}")
    if c != 200 or not d.get("result"):
        raise SystemExit(f"cloudflare: no zone for {domain} in the configured Cloudflare account")
    return d["result"][0]["id"]


def cf_list(domain):
    z = cf_zone(domain)
    c, d = cf("GET", f"/zones/{z}/dns_records?per_page=100")
    if c != 200:
        raise SystemExit(f"cloudflare: HTTP {c} {[e.get('message') for e in d.get('errors', [])]}")
    return [
        (r["type"], r["name"], r["ttl"], r["content"] + (f" (prio {r['priority']})" if "priority" in r else ""))
        for r in d.get("result", [])
    ]


# ---------------------------------------------------------------- muumuu
def muumuu_base():
    if get_secret("MUUMUU_USE_SANDBOX").lower() == "true":
        return "https://api-sandbox.muumuu-domain.com/api/v2/me"
    return "https://muumuu-domain.com/api/v2/me"


def muumuu_http(method, path):
    tok = get_secret("MUUMUU_API_TOKEN")
    if not tok:
        return 0, {}
    return http(method, muumuu_base() + path, {"Authorization": "Bearer " + tok, "Accept": "application/json"})


def muumuu_script():
    for p in (SKILLS / "muumuu/scripts/mu_api.sh",):
        if p.exists():
            return str(p)
    return ""


def muumuu_domain_info(domain):
    script = muumuu_script()
    if script and get_secret("MUUMUU_API_TOKEN"):
        try:
            out = run(["bash", script, "find", domain])
            data = json.loads(out).get("data", [])
            for item in data:
                if item.get("fqdn") == domain:
                    return item
        except Exception:
            pass
    c, d = muumuu_http("GET", f"/domains?fqdn={domain}")
    if c == 200:
        for item in d.get("data", []):
            if item.get("fqdn") == domain:
                return item
    return None


def muumuu_nameservers(domain_id):
    c, d = muumuu_http("GET", f"/domains/{domain_id}/nameservers")
    if c == 200:
        return d.get("data", {})
    return None


def muumuu_list(domain):
    c, d = muumuu_http("GET", f"/dns-records?domain-fqdn={domain}&page=1&page-size=100")
    if c != 200:
        raise SystemExit(f"muumuu: HTTP {c} (check MUUMUU_API_TOKEN or use muumuu skill)")
    rows = []
    for r in d.get("data", []):
        prio = f" (prio {r['priority']})" if r.get("priority") is not None else ""
        rows.append((r.get("type", "?"), r.get("fqdn", "?"), r.get("ttl", 3600), str(r.get("value", "")) + prio))
    return rows


# ---------------------------------------------------------------- commands
def pick(domain, forced=None):
    return forced or dns_provider(domain)[0]


def cmd_dns_list(a):
    p = pick(a.domain, a.provider)
    if p == "gandi":
        rows = gandi_list(a.domain)
    elif p == "cloudflare":
        rows = cf_list(a.domain)
    elif p == "muumuu":
        rows = muumuu_list(a.domain)
    elif p == "namecheap":
        nc = SKILLS / "namecheap/scripts/nc_api.sh"
        if not nc.exists():
            raise SystemExit(f"domains: sibling script not found at {nc}")
        sld, tld = split_domain(a.domain)
        print(run(["bash", str(nc), "dns-get", sld, tld]))
        return 0
    elif p in NO_API:
        print(f"{p} has no usable API: {NO_API[p]}. Live answers:")
        cmd_snapshot(a)
        return 0
    else:
        raise SystemExit(f"domains: don't know how to list records for provider '{p}'")
    for t, n, ttl, v in sorted(rows):
        print(f"{t:<6}{n:<34}{ttl:<7}{v}")
    return 0


def cmd_dns_set(a):
    p = pick(a.domain, a.provider)
    name = a.name
    print(f"[{p}] set {a.type} {name}.{a.domain} = {a.value!r} ttl={a.ttl}" + (f" prio={a.priority}" if a.priority else ""))
    if p not in ("gandi", "cloudflare"):
        raise SystemExit(f"domains: record writes not wired for '{p}' (use its dedicated skill or panel)")
    if not a.yes:
        print("DRY RUN: nothing changed. Re-run with --yes after explicit user confirmation.")
        return 0
    if p == "gandi":
        val = f"{a.priority} {a.value}" if a.type == "MX" and a.priority is not None else a.value
        c, d = gandi(
            "PUT",
            f"/livedns/domains/{a.domain}/records/{name}/{a.type}",
            {"rrset_values": [val] + list(a.also), "rrset_ttl": a.ttl},
        )
        print("result:", c, d.get("message", ""))
        return 0 if c in (200, 201) else 1
    z = cf_zone(a.domain)
    full = a.domain if name == "@" else f"{name}.{a.domain}"
    body = {"type": a.type, "name": full, "content": a.value, "ttl": a.ttl}
    if a.priority is not None:
        body["priority"] = a.priority
    c, d = cf("POST", f"/zones/{z}/dns_records", body)
    print("result:", c, [e.get("message") for e in d.get("errors", [])])
    return 0 if d.get("success") else 1


def cmd_ns(a):
    minfo = muumuu_domain_info(a.domain)
    is_muumuu = minfo is not None or registrar_of(a.domain)[0] == "muumuu"
    if is_muumuu:
        did = minfo["id"] if minfo else None
        if a.action == "show":
            d = muumuu_nameservers(did) if did else None
            if d:
                print(f"registrar (muumuu): {d.get('setup-type')} ({', '.join(d.get('nameservers', []))})")
            else:
                print("registrar (muumuu): failed to fetch nameservers (check MUUMUU_API_TOKEN)")
            print("live NS          :", ", ".join(ns_of(a.domain)))
            return 0
        if len(a.ns) < 2:
            raise SystemExit("domains: give at least two nameservers")
        print(f"[muumuu] set nameservers of {a.domain} -> {', '.join(a.ns)}")
        print("Note: Muumuu nameserver changes require clearing managed zone records first.")
        if not a.yes:
            print("DRY RUN: nothing changed. Verify the new zone answers every record FIRST (dig @ns).")
            return 0
        raise SystemExit("domains: Muumuu nameserver updates are not automated here; use the Muumuu panel")

    if a.action == "show":
        c, d = gandi("GET", f"/domain/domains/{a.domain}")
        print("registrar (gandi):", d.get("nameservers") if c == 200 else f"HTTP {c}")
        print("live NS          :", ", ".join(ns_of(a.domain)))
        return 0
    if len(a.ns) < 2:
        raise SystemExit("domains: give at least two nameservers")
    print(f"[gandi] set nameservers of {a.domain} -> {', '.join(a.ns)}")
    if not a.yes:
        print("DRY RUN: nothing changed. Verify the new zone answers every record FIRST (dig @ns), then re-run with --yes.")
        return 0
    c, d = gandi("PUT", f"/domain/domains/{a.domain}/nameservers", {"nameservers": a.ns})
    print("result:", c, d.get("message", ""))
    return 0 if c in (200, 201, 202) else 1


def cmd_zone_create(a):
    if a.provider == "gandi":
        print(f"[gandi] create LiveDNS zone for {a.domain} (inert until nameservers change)")
        if not a.yes:
            print("DRY RUN: nothing changed.")
            return 0
        c, d = gandi("POST", "/livedns/domains", {"fqdn": a.domain})
        print("result:", c, d.get("message", ""))
        return 0 if c in (200, 201, 202) else 1
    acct = get_secret("CLOUDFLARE_ACCOUNT_ID")
    if not acct:
        raise SystemExit("domains: missing CLOUDFLARE_ACCOUNT_ID (set env or run --setup)")
    print(f"[cloudflare] create zone {a.domain} in configured account (inert until nameservers change)")
    if not a.yes:
        print("DRY RUN: nothing changed.")
        return 0
    c, d = cf("POST", "/zones", {"name": a.domain, "account": {"id": acct}, "type": "full"}, token_key="CLOUDFLARE_API_TOKEN")
    print("result:", c, [e.get("message") for e in d.get("errors", [])])
    if d.get("success"):
        print("assigned nameservers:", ", ".join(d["result"]["name_servers"]))
    return 0 if d.get("success") else 1


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if "--setup" in argv:
        return cmd_setup()
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    for n in ("where", "snapshot"):
        s = sub.add_parser(n)
        s.add_argument("domain")
    d = sub.add_parser("dns")
    ds = d.add_subparsers(dest="action", required=True)
    s = ds.add_parser("list")
    s.add_argument("domain")
    s.add_argument("--provider")
    s = ds.add_parser("set")
    s.add_argument("domain")
    s.add_argument("type")
    s.add_argument("name")
    s.add_argument("value")
    s.add_argument("--ttl", type=int, default=3600)
    s.add_argument("--priority", type=int)
    s.add_argument("--also", action="append", default=[], help="extra value for the same rrset (gandi)")
    s.add_argument("--provider")
    s.add_argument("--yes", action="store_true")
    n = sub.add_parser("ns")
    n.add_argument("action", choices=["show", "set"])
    n.add_argument("domain")
    n.add_argument("ns", nargs="*")
    n.add_argument("--yes", action="store_true")
    z = sub.add_parser("zone")
    z.add_argument("action", choices=["create"])
    z.add_argument("domain")
    z.add_argument("--provider", default="cloudflare", choices=["cloudflare", "gandi"])
    z.add_argument("--yes", action="store_true")
    a = ap.parse_args(argv)
    if a.cmd == "where":
        return cmd_where(a)
    if a.cmd == "snapshot":
        return cmd_snapshot(a)
    if a.cmd == "dns":
        return cmd_dns_list(a) if a.action == "list" else cmd_dns_set(a)
    if a.cmd == "ns":
        return cmd_ns(a)
    return cmd_zone_create(a)


if __name__ == "__main__":
    sys.exit(main())
