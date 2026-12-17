---
name: update-machine
description: "Update and verify macOS (Homebrew, npm globals, pipx, uv) or Linux (APT, npm, pipx, uv) packages locally or via SSH. Use on 'update packages', 'upgrade the machine', 'clean up homebrew/npm', or 'update-machine'."
allowed-tools: Bash, Read
user-invocable: true
effort: medium
metadata:
  author: Emmanuel Prouveze
  version: "0.8.0"
  last-updated: "2026-12-17"
  last-consolidated: "2026-06-13"
---

# /update-machine — Machine Package Update & Upgrade

Safe package updates on **macOS** (Homebrew formulae/casks, npm globals, pipx, uv) or **Linux** (APT, npm globals, pipx, uv), locally or via SSH. Works identically across Claude Code, Codex CLI, and Antigravity (`agy`).

Full Trap Guards (A–P), Step 3.6 capability-surface probe snippet, and `brew vulns` workflow live in [references/traps-and-hosts.md](references/traps-and-hosts.md).

## Principles

- **Survey before mutating.** Print outdated packages before upgrading.
- **Gate on boot-volume free space first.** ENOSPC corrupts installs mid-write and leaves husks or staging symlinks.
- **Never auto-update session-critical or greedy casks.** Terminal apps, VPNs (`tailscale-app`), and root-owned Chrome/Electron casks require user confirmation.
- **Verify live trees and CLI capabilities after upgrading** — exit code `0` from `npm` or `brew` proves nothing by itself.

## Step 0 — Preflight Disk Check (macOS & Linux)

On macOS APFS, gate on **`Capacity Not Allocated`**, not `df -h` alone (even if workspace folders are symlinked to an external disk, brew and npm unpack onto the boot volume):
```bash
diskutil apfs list | grep -E "Capacity Not Allocated" | head -1   # macOS gate
df -h / | tail -1                                               # Linux / secondary
```
- `< 6 GB` free (or `>= 95%` used): **STOP.** Reclaim caches first (`du -sh ~/Library/Caches/* 2>/dev/null | sort -rh | head -10`, `brew cleanup -s`, `npm cache verify`) before upgrading.
- `6–10 GB` free: Reclaim caches before large downloads (`ffmpeg`, `imagemagick`, `postgres`, multiple `python@3.x`).
- `>= 10 GB` free: Proceed.

## Step 1 — Survey (Parallel, Read-Only)

Run surveys concurrently with an explicit PATH:
```bash
export PATH="/opt/homebrew/bin:/usr/local/bin:$HOME/.npm-global/bin:$HOME/.local/bin:$PATH"
# macOS:
brew --version && brew outdated && brew outdated --greedy --cask
# Linux:
sudo apt-get update && apt list --upgradable
# Shared:
node --version; readlink /opt/homebrew/bin/node 2>/dev/null; npm --version; npm outdated -g
command -v pipx >/dev/null && pipx list --short
command -v uv   >/dev/null && uv tool list
```
Flag greedy casks separately; do **not** update them in Step 2. Check `~/.cache/puppeteer/*/*` for `< 2 MB` post-ENOSPC husks if disk was recently tight.

## Step 2 — Safe Upgrades

Check Trap N first: if `node` is in `brew outdated`, run `brew` **before** `npm update -g` so npm postinstall scripts never hit an unlinked `node` binary.
Exclude `@anthropic-ai/claude-code` if running inside an active Claude Code session (update via its own native updater between sessions; mid-session bumps take effect on next launch) and keep any SDK package guarded by your environment out of bulk upgrades.

```bash
# Job C (macOS formulae ONLY — mandatory --formula flag so casks don't upgrade unattended):
brew upgrade --formula && brew cleanup

# Job A+B (npm explicit outdated names, then pipx / uv):
npm update -g <pkg1> <pkg2> ...
command -v pipx >/dev/null && pipx upgrade-all
command -v uv   >/dev/null && uv tool upgrade --all
```
On Linux SSH targets, prepend full PATH (Trap M) and run `sudo apt-get upgrade -y && sudo apt-get autoremove -y`, checking `/var/run/reboot-required` afterward without rebooting.

## Step 3 — Mandatory Post-Upgrade Verification

See [references/traps-and-hosts.md](references/traps-and-hosts.md) for full remediation details. Run checks in order before claiming success:
1. Diff `npm ls -g --depth=0` and `uv tool list` against Step 1 (Trap A/G — a single npm postinstall failure silently rolls back every package while exiting `0`).
2. Check for staging leftovers (`ls -la "$(npm prefix -g)/bin" | grep -E '\.[a-z-]+-[A-Za-z0-9]{6,}$'`) and verify `which agy`, `which codex`, and `readlink /opt/homebrew/bin/node` (Trap B/C/N).
3. If `python@3.x` moved, run `pipx reinstall-all` / `uv tool upgrade --all --reinstall` (Trap I).
4. On Linux hosts, verify `cloudflared`, `docker`, `tailscaled` via `systemctl is-active` and check `/var/run/reboot-required` (Trap K/L).
5. Run a CLI capability-surface diff (see [references/traps-and-hosts.md](references/traps-and-hosts.md)) after upgrading AI or cloud CLIs (`agy`, `claude`, `codex`, `vercel`, `supabase`, `gh`) and reconcile stale notes/skills.
6. Run `brew vulns` (`brew tap homebrew/brew-vulns` once) to report any unpatched CVEs (Step 6).

## Step 4 — Greedy / Interactive Casks (Confirm Before Running)

Present outdated greedy/disruptive casks to the user; never touch root-owned Chrome (`sudo -n true` fails -> displaced `/Applications` app, Trap H) or `tailscale-app` (deletes `/usr/local/bin/tailscale` wrapper, Trap O) unattended. Check local project references (`grep -rni <bin> ~/projects`) before dropping ghost casks (Trap E).

## Step 5 — Final Report & Self-Improvement

Show a concise table: **manager | result | notable bumps**, plus any next-launch-only CLIs (`claude`), capability probe deltas, held casks, `brew vulns` summary, or restored shims. Record every newly discovered silent breakage as a named Trap in [references/traps-and-hosts.md](references/traps-and-hosts.md).

## Gotchas

- Always pass `--formula` to `brew upgrade`; bare `brew upgrade` mutates live GUI apps mid-session.
- Non-interactive `ssh host '...'` lacks `/opt/homebrew/bin` and `~/.npm-global/bin` — without exporting PATH (Trap M), version checks report false `MISSING` errors.
- Probe live CLI behavior before trusting stale notes: headless flags like `agy -p` / `--model` change across releases.
