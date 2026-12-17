# Update-Machine Reference: Trap Guards (A–P), Capability Probe & Vuln Scan

Detailed checks split out from `SKILL.md` for progressive disclosure.

## Step 3 — Trap Guards (Verify After Upgrade)

These are accumulated, real-world failures. Each check turns a past surprise into a permanent guard. When an upgrade silently breaks something on your machine, add a new guard here.

**Trap A — `uv tool upgrade` silently removes a tool that drops its CLI entrypoint.**
A package whose newer version no longer exposes a console script gets uninstalled by `uv tool upgrade --all` (e.g. `crewai`: "No executables are provided... removing tool"). Diff `uv tool list` against Step 1; if a tool vanished, reinstall pinned to the last working version:

```bash
uv tool install 'crewai==0.119.0'   # substitute vanished tool & version
uv tool list
```

**Trap B — a Homebrew cask re-links a binary that collides with a same-named CLI elsewhere on PATH.**
A GUI app installed via cask can drop a binary into `/opt/homebrew/bin/` that shadows a standalone CLI in `~/.local/bin/` (observed when a desktop app's `agy` binary shadowed the standalone `agy` CLI). Confirm the expected binary still wins on PATH:

```bash
which agy && agy --version
```

Fix via PATH ordering, not deletion.

**Trap C — an interrupted npm global install leaves a broken/staging symlink.**
When `npm update -g` hits ENOSPC mid-write, the global bin can keep a dangling link or temp staging name (e.g. `.codex-2dE5FEfu`). Confirm each updated CLI actually runs:

```bash
export PATH="/opt/homebrew/bin:$(npm prefix -g)/bin:$PATH"
npm ls -g --depth=0
ls -la "$(npm prefix -g)/bin" | grep -iE '\.[a-z-]+-[A-Za-z0-9]{6,}$'
for c in codex claude vercel; do command -v "$c" >/dev/null && "$c" --version || echo "MISSING: $c"; done
```

Watch for two harness false positives:
1. **PATH:** Non-interactive `ssh host '...'` does not inherit `~/.npm-global/bin`. Export the full PATH first (hardcode the prefix in remote one-liners).
2. **Version flags differ:** Some binaries take `-version` (e.g. `ffmpeg`) rather than `--version`. Verify invocation syntax before assuming a binary is broken.

If a CLI is genuinely broken or points at a staging leftover, remove the leftover and run `npm install -g <pkg>@latest`.

**Trap D — a stale staged copy in the Caskroom wastes GBs and blocks upgrades.**
Brew keeps staged `.app` bundles under `/opt/homebrew/Caskroom/<cask>/<version>/`. When a cask upgrade fails partway or an app self-updates outside brew (e.g. Chrome), the old staged copy is orphaned:

```bash
du -sm /opt/homebrew/Caskroom/* 2>/dev/null | sort -rn | head -10
brew list --cask --versions <cask>
defaults read "/Applications/<App>.app/Contents/Info.plist" CFBundleShortVersionString
```

If the on-disk version is ahead of brew's record, the app self-updates; removing the orphaned Caskroom copy reclaims disk space (note: `brew uninstall --cask` will no longer remove that app without it).

**Trap E — a failed cask upgrade needs triage, not a retry.**

| Message | Meaning | Fix |
|---|---|---|
| `It seems there is already an App at '.../Caskroom/<cask>/<old-version>/X.app'` | Orphaned staged copy from a dead run or self-update (Trap D) | Remove stale staged dir, then upgrade |
| `It seems the App source '/Applications/X.app' is not there` | App was deleted or moved outside brew (ghost record) | Either reinstall the cask or run `brew uninstall --cask X --force` |

Before dropping a ghost record, grep local projects for the binary name (not the app name) to make sure nothing shells out to it (e.g. a worker shelling out to `soffice --headless`):

```bash
grep -rlniE "soffice|<binary>" ~/projects ~/workspace --include="*.{ts,js,py,sh,json,yml}" 2>/dev/null | grep -v node_modules
```

**Step 0b — post-ENOSPC forensics.**
A past near-full disk leaves corrupt, implausibly small husks (e.g. 1 MB browser dirs with 0 executables) that break later installs even after disk space is freed:

```bash
for d in ~/.cache/puppeteer/*/*; do
  [ -d "$d" ] && printf "%s MB %s executables  %s\n" "$(du -sm "$d" | cut -f1)" "$(find "$d" -type f -perm -u+x | wc -l)" "$d"
done
```

Delete corrupt husks so the tool re-downloads cleanly on demand, then re-run the failed manager.

**Trap G — `npm update -g` is ONE transaction: one postinstall failure silently rolls back every package.**
Even when `npm` exits `0`, one package's postinstall failure (such as a puppeteer husk) rolls the whole global tree back to old versions. Diff `npm ls -g --depth=0` against Step 1 instead of trusting exit code `0`. If versions didn't move, inspect `npm error` lines, fix the offending package, or upgrade fragile packages separately.

**Trap H — a root-owned cask displaces the live app BEFORE discovering it needs sudo.**
Apps with privileged updaters (Chrome via Keystone) end up `root:wheel` in `/Applications`. `brew upgrade` moves `/Applications/<App>.app` to Caskroom backup before testing write permissions, then aborts when non-interactive `sudo` cannot prompt:

```bash
ls -d "/Applications/<App>.app" || echo "DISPLACED — recover from Caskroom backup"
"/Applications/<App>.app/Contents/MacOS/<App>" --version
sudo -n true 2>/dev/null && echo "sudo OK" || echo "sudo NEEDS password — defer to user"
```

When `sudo -n true` fails, do not attempt the cask upgrade; surface it so the user can run `brew reinstall --cask <cask>` interactively if needed.

**Trap I — pipx/uv tools break when their underlying `python@3.x` formula moves.**
After a Python formula upgrade, rebuild shims:

```bash
command -v pipx >/dev/null && pipx reinstall-all
command -v uv   >/dev/null && uv tool upgrade --all --reinstall
```

**Trap J — a self-updating cask drifts out of sync and blocks its own brew upgrade.**
Compare `defaults read "/Applications/Google Chrome.app/Contents/Info.plist" CFBundleShortVersionString` with `ls /opt/homebrew/Caskroom/google-chrome/`. If on-disk version >= brew's record, do not force-reinstall while running; flag the drift and re-adopt only when closed (`brew reinstall --cask google-chrome`) or set `HOMEBREW_NO_UPGRADE_AUTO_UPDATES_CASKS=1`.

**Trap K (Linux) — Pending reboot / kernel upgrade (`/var/run/reboot-required`).**
On headless servers, jump hosts, or remote VPS nodes, **never reboot automatically**. Check `/var/run/reboot-required` after APT upgrades and flag for planned maintenance:

```bash
if [ -f /var/run/reboot-required ]; then
  echo "REBOOT REQUIRED: $(cat /var/run/reboot-required.pkgs 2>/dev/null | tr '\n' ' ')"
fi
```

**Trap L (Linux) — Daemon and tunnel continuity.**
Verify critical daemons and scheduled watchdog timers/crons remain active after package upgrades (e.g. `openssh`, `glibc`, networking):

```bash
for s in cloudflared docker tailscaled; do
  systemctl is-active "$s" 2>/dev/null && echo "$s: ACTIVE" || true
done
```

**Trap M (Remote SSH) — Non-interactive SSH PATH starvation.**
Non-interactive `ssh host '...'` skips `.zprofile` / `.bash_profile`. Prepend PATH in every remote one-liner:

```bash
export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.npm-global/bin:$HOME/.local/bin:$HOME/.cargo/bin:$PATH"
```

**Trap N — brew upgrading `node` races a parallel `npm update -g` job.**
If `brew outdated` lists `node` or `node@*`, brew unlinks the old node keg before linking the new one, causing concurrent npm postinstall scripts to fail with `sh: node: command not found` and roll back silently (Trap G). Always run `brew upgrade --formula` **before** `npm update -g` when `node` is outdated. Also snapshot `readlink /opt/homebrew/bin/node` in Step 1 and verify afterward so an unexpected major-version jump (e.g. off `node@22`) does not silently flip runtime defaults.

**Trap O — the `tailscale-app` cask upgrade deletes `/usr/local/bin/tailscale`.**
A bare symlink to the app bundle fails (`Fatal error: bundleIdentifier is unknown`). Scripts relying on `tailscale` in `/usr/local/bin` need a small wrapper recreated interactively with `sudo` by the user:

```bash
sudo mkdir -p /usr/local/bin && printf '#!/bin/sh\nexec /Applications/Tailscale.app/Contents/MacOS/Tailscale "$@"\n' | sudo tee /usr/local/bin/tailscale >/dev/null && sudo chmod 755 /usr/local/bin/tailscale
```

**Trap P — run-time cask & npm surprises.**
1. Plain `brew upgrade` upgrades non-greedy casks (`slack`, `claude`, `libreoffice`) live — always pass `--formula` in unattended runs.
2. If an environment hook blocks commands mentioning a sensitive SDK package name, drop it from bulk `npm update -g` and hand that single command to the user.
3. If a cask fails with `Cask reports different checksum`, upstream replaced the artifact; do not bypass checksum verification — retry later.
4. Watch for `npm` `allow-scripts` warnings: test native modules directly rather than blindly enabling `puppeteer` postinstall scripts (Step 0b).

## Step 3.5 — Auth-Gated & Self-Hosting CLIs

- **Self-hosted CLI running this session** (`@anthropic-ai/claude-code`): Do not run competing installers concurrently against an active install. Exclude it from bulk `npm update -g`, update via its single dedicated updater between sessions, and report mid-session updates as **next-launch** (`claude --version`).
- **Auth-token CLIs** (`codex`, `vercel`, `gh`, cloud CLIs): Upgrade mechanically; never run interactive login flows unattended — flag if re-auth may be required.

## Step 3.6 — Capability-Surface Probe

A version bump alone misses **gained or removed flags/subcommands** (for instance, `agy` gaining headless `-p` / `--model` flags in newer releases while stale notes still claimed headless mode was unsupported).

Run this self-contained Python probe after CLI upgrades to snapshot each managed CLI (`which`, `--version`, and `--help` flags/subcommands) under `~/.cli-capability/` and diff against the prior snapshot:

```bash
python3 - <<'PY'
import json, pathlib, re, shutil, subprocess

clis = ["agy", "claude", "codex", "vercel", "supabase", "gh"]
state = pathlib.Path.home() / ".cli-capability"
state.mkdir(parents=True, exist_ok=True)

for cli in clis:
    path = shutil.which(cli)
    if not path:
        continue
    ver = subprocess.run([path, "--version"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    hlp = subprocess.run([path, "--help"], capture_output=True, text=True, stdin=subprocess.DEVNULL)
    txt = hlp.stdout + "\n" + hlp.stderr
    flags = sorted(set(re.findall(r"(?<![\w-])(--[a-zA-Z][\w-]*)", txt)))
    cur = {"path": path, "version": (ver.stdout or ver.stderr).strip().splitlines()[0] if (ver.stdout or ver.stderr).strip() else None, "flags": flags}
    snap = state / f"{cli}.json"
    if snap.exists():
        prev = json.loads(snap.read_text())
        added = sorted(set(cur["flags"]) - set(prev.get("flags", [])))
        removed = sorted(set(prev.get("flags", [])) - set(cur["flags"]))
        if cur["path"] != prev.get("path") or cur["version"] != prev.get("version") or added or removed:
            print(f"{cli}: SURFACE CHANGED ({prev.get('version')} -> {cur['version']})")
            if cur["path"] != prev.get("path"): print(f"  path: {prev.get('path')} -> {cur['path']} (PATH SHADOW RISK)")
            if added: print(f"  + flags: {' '.join(added)}")
            if removed: print(f"  - flags: {' '.join(removed)}")
    else:
        print(f"{cli}: baseline captured ({cur['version']})")
    snap.write_text(json.dumps(cur, indent=2) + "\n")
PY
```

### Reconciliation

When a CLI surface changes:
- **Gained flag/subcommand:** Grep local docs, skills, and project notes (`grep -ril '<cli>' ~/.claude/skills/ ~/.agents/skills/ ./docs/ ~/projects/ 2>/dev/null`) for outdated claims that the capability is absent, re-test against the live binary (e.g. `agy -p 'reply with OK' --model <id> </dev/null`), and update stale notes in the same session.
- **Removed flag:** Grep project scripts for callers passing the removed flag before finishing.
- **Changed path:** Investigate Trap B (cask binary shadowing your CLI).

## Step 6 — Vulnerability Scan (`brew vulns`)

Homebrew 6.0+ provides `brew vulns` via the official `homebrew/brew-vulns` tap to check installed formulae and casks against known CVE advisories:

```bash
brew tap | grep -qx 'homebrew/brew-vulns' || brew tap homebrew/brew-vulns
brew vulns
brew vulns 2>&1 | grep -E '^[a-z0-9@._+-]+ \('   # compact summary
```

- **Clean scan:** Note `vulns: 0 known CVEs` in Step 5.
- **Hits:** Surface each vulnerable package, whether a patched formula exists, and recommended action (`brew upgrade <pkg>` or user review if unpatched). Never auto-uninstall.
- Safe and read-only for scheduled maintenance scripts across workstations and servers.
