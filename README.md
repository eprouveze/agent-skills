# Agent Skills

> 🇯🇵 日本語版: [README.ja.md](README.ja.md) ・ かんたんインストール手順（git不要）: [INSTALL.ja.md](INSTALL.ja.md)

A collection of **56 cross-harness AI agent skills** following the open
[Agent Skills](https://agentskills.io) format — compatible with
[Claude Code](https://docs.claude.com/en/docs/claude-code/overview),
[OpenAI Codex CLI](https://developers.openai.com/codex/skills), and
[Google Antigravity](https://antigravity.google). Built around multi-LLM workflows,
plan/coverage verification, writing quality, visual/media pipelines, and daily ops. MIT licensed.

These are practical skills used daily and cleaned up for public release. Most ship as
standalone instructions; several include self-contained helper scripts and a `learnings.md` /
`golden/` feedback loop so edge cases get hardened over time.

## New here?

A **skill** is a folder containing a `SKILL.md` instruction file (plus optional `references/`
or `scripts/`). You trigger one by typing `/name` (Claude Code / Antigravity) or `$name`
(Codex CLI), or simply by asking in natural language matching its `description`.

Prompt-only skills work immediately with zero terminal setup or API keys. Skills marked `◑` or
`—` in [What each skill needs](#what-each-skill-needs) optionally use extra model CLIs, local
packages, or API keys.

## What's inside (56 skills)

### Workflow, Planning & Quality Gates (12)

| Skill | What it does |
| --- | --- |
| [`ai-native-check`](skills/ai-native-check/SKILL.md) | 4-stage / 12-question AI-native alignment check before starting non-trivial work. |
| [`auto-validate`](skills/auto-validate/SKILL.md) | Gate-first build loop: write a binary proof-of-done validation gate before coding. |
| [`brainstorm`](skills/brainstorm/SKILL.md) | Explore requirements and options (WHAT and WHY, not HOW) before planning. |
| [`brief`](skills/brief/SKILL.md) | Session briefing loading project context, decisions, and deferred actions. |
| [`dev`](skills/dev/SKILL.md) | Unified 7-stage feature lifecycle tracked in `docs/plans/<slug>.state.json`. |
| [`evaluate-implementation`](skills/evaluate-implementation/SKILL.md) | Audit delivered code and diffs against specs/plans for wiring, tests, and fidelity. |
| [`evaluate-plan`](skills/evaluate-plan/SKILL.md) | Audit an implementation plan against its source spec across 3 independent gates. |
| [`feature-branch-workflow`](skills/feature-branch-workflow/SKILL.md) | Set up a clean Git feature branch workflow before new implementation work. |
| [`perf-loop`](skills/perf-loop/SKILL.md) | Disciplined measure -> ONE change -> remeasure -> keep/revert optimization loop. |
| [`plan`](skills/plan/SKILL.md) | Research-first planning: parallel codebase exploration into a validated plan doc. |
| [`tldr`](skills/tldr/SKILL.md) | Concise catch-up digest: TL;DR, what needs you, and whether to close the session. |
| [`visualize-gaps`](skills/visualize-gaps/SKILL.md) | Single-file HTML coverage dashboard built from an `evaluate-plan` result. |

### Multi-Model Workflows & Code Review (10)

| Skill | What it does |
| --- | --- |
| [`battle`](skills/battle/SKILL.md) | Benchmark AI model combos (Claude, agy, Codex, Kimi, DeepSeek) on identical tasks. |
| [`codex-write`](skills/codex-write/SKILL.md) | Delegate heavy code generation (50+ lines, tests, refactors) to Codex CLI. |
| [`council`](skills/council/SKILL.md) | 5-model strategic advisory with role-locked seats and a synthesis pass. |
| [`fusion`](skills/fusion/SKILL.md) | Consolidate two model outputs into Consensus / Divergence / Discarded (no winner). |
| [`k3`](skills/k3/SKILL.md) | Fast second opinion from Kimi K3 via Kimi CLI or Moonshot API. |
| [`mode`](skills/mode/SKILL.md) | Toggle single-LLM vs multi-LLM routing and inspect delegation usage stats. |
| [`model-scan`](skills/model-scan/SKILL.md) | Scan provider APIs and docs for current models, specs, pricing, and deprecations. |
| [`pair-session`](skills/pair-session/SKILL.md) | AI pair programming with a second-model advisor in Standard, TDD, or Strong-Style. |
| [`review`](skills/review/SKILL.md) | Cross-family multi-model code review with P1/P2/P3 triage. |
| [`second-opinion`](skills/second-opinion/SKILL.md) | Independent cross-model code review, adversarial challenge, or consult via Codex/agy. |

### Safety, Workspace & Meta-Skills (8)

| Skill | What it does |
| --- | --- |
| [`careful`](skills/careful/SKILL.md) | Guardrails warning before destructive commands (`rm -rf`, `DROP TABLE`, force-push). |
| [`freeze`](skills/freeze/SKILL.md) | Lock `Edit` and `Write` calls to a single directory for the active session. |
| [`learn`](skills/learn/SKILL.md) | Capture session corrections into persistent memory and deterministic guardrails. |
| [`retro`](skills/retro/SKILL.md) | Mine merged PRs and session transcripts for doc gaps, standards, and tool waste. |
| [`skill-audit`](skills/skill-audit/SKILL.md) | Audit installed skills for usage, broken symlinks, frontmatter schema, and seams. |
| [`skill-creator`](skills/skill-creator/SKILL.md) | Scaffold and strictly validate `SKILL.md` skills with executable structure checks. |
| [`unfreeze`](skills/unfreeze/SKILL.md) | Remove the directory edit restriction activated by `/freeze`. |
| [`workspace-cleanup`](skills/workspace-cleanup/SKILL.md) | Clean temporary scripts, scratch caches, and test outputs before commits. |

### Writing, Research & Web Intelligence (8)

| Skill | What it does |
| --- | --- |
| [`crawl`](skills/crawl/SKILL.md) | Fetch web pages (including JS SPAs / HTTP 403) to markdown via direct fetch + CF. |
| [`deep-research`](skills/deep-research/SKILL.md) | Run Perplexity Deep Research via Playwright browser automation or Agent API. |
| [`deslop`](skills/deslop/SKILL.md) | Strip 27 AI writing tells across phrasing, rhythm, authenticity, and structure. |
| [`keyword-research`](skills/keyword-research/SKILL.md) | Google Trends interest, related queries, and regional demand for SEO prioritization. |
| [`medium-reader`](skills/medium-reader/SKILL.md) | Fetch or search Medium articles (including member-only) via an isolated profile. |
| [`socratic`](skills/socratic/SKILL.md) | Questions-only thinking-partner mode (never drafts or proposes solutions). |
| [`writer`](skills/writer/SKILL.md) | End-to-end 6-stage writing pipeline: research -> 1-by-1 interview -> draft & QA. |
| [`youtube`](skills/youtube/SKILL.md) | Fetch YouTube transcripts and metadata as clean Markdown via `yt-dlp`. |

### Visual Design, Presentations, Video & Print (7)

| Skill | What it does |
| --- | --- |
| [`camera-movements`](skills/camera-movements/SKILL.md) | 46 AI cinematography moves with 5-slot prompt grammar and first-frame lock helpers. |
| [`design-dna`](skills/design-dna/SKILL.md) | Extract color, typography, and spacing design tokens from a URL or stylesheet. |
| [`hands-on-deck`](skills/hands-on-deck/SKILL.md) | Build, patch, reorder, merge, and visually verify `.pptx` decks cleanly. |
| [`image`](skills/image/SKILL.md) | Generate or edit images via OpenAI (`gpt-image-2.6-sunburst`) or Gemini APIs. |
| [`logo-creator`](skills/logo-creator/SKILL.md) | Design logos as editable SVG or raster with interactive preview and size exports. |
| [`print-ready`](skills/print-ready/SKILL.md) | Preflight and fix print PDFs (bleed, trim, CMYK, DPI, fonts, ink, QR overlays). |
| [`video-review`](skills/video-review/SKILL.md) | Post-render visual quality audit (Hook, Readability, Motion continuity, Duration). |

### Infrastructure, Domains & Automation (6)

| Skill | What it does |
| --- | --- |
| [`domains`](skills/domains/SKILL.md) | Unified router across domain registrars and DNS hosts (Cloudflare, Gandi, etc.). |
| [`make`](skills/make/SKILL.md) | Make.com API v2 automation: scenarios, blueprints, webhooks, and n8n migration. |
| [`muumuu`](skills/muumuu/SKILL.md) | Manage `.jp` / Japanese-market domains and DNS via Muumuu Domain REST API v2. |
| [`namecheap`](skills/namecheap/SKILL.md) | Domain checks, registration, DNS, transfers, and pricing via Namecheap XML API. |
| [`update-machine`](skills/update-machine/SKILL.md) | Safe package upgrades (brew/npm/pipx/uv/apt) with APFS headroom + trap guards. |
| [`warmkeeper`](skills/warmkeeper/SKILL.md) | Session prompt-cache keep-alive with budgeted periodic wakeups. |

### Business, Meetings & Communication (5)

| Skill | What it does |
| --- | --- |
| [`gmail-attachment`](skills/gmail-attachment/SKILL.md) | Send Gmail messages with attachments via inline base64 or `gws`/MCP fallback. |
| [`interactive-workshop-builder`](skills/interactive-workshop-builder/SKILL.md) | Local browser workspace for live decision workshops, reviews, and readbacks. |
| [`meeting-prep`](skills/meeting-prep/SKILL.md) | Research upcoming external attendees from `.ics`/calendars using public web only. |
| [`salesforce-reports`](skills/salesforce-reports/SKILL.md) | Create, clone, read, run, and delete Salesforce Reports via REST API + `sf` CLI. |
| [`week-ahead`](skills/week-ahead/SKILL.md) | Plan an AE's sales week across Salesforce pipeline + Workspace and deliver via Slack. |

## What each skill needs

| Skill | Zero-setup? | Extra tools, CLIs, or keys for full mode |
| --- | --- | --- |
| `ai-native-check`, `auto-validate`, `brainstorm`, `brief`, `careful`, `deslop`, `dev`, `evaluate-implementation`, `evaluate-plan`, `feature-branch-workflow`, `freeze`, `learn`, `perf-loop`, `plan`, `retro`, `skill-audit`, `skill-creator`, `socratic`, `tldr`, `unfreeze`, `visualize-gaps`, `warmkeeper`, `workspace-cleanup`, `writer` | ✅ | — |
| `camera-movements`, `design-dna`, `meeting-prep`, `update-machine` | ✅ | Python 3 built-in; `update-machine` uses installed `brew`/`apt`/`npm`/`pipx`/`uv` |
| `crawl` | ✅ basic | Node (`npx tsx`); `CLOUDFLARE_*` env vars for JS-heavy / Cloudflare-blocked pages |
| `fusion`, `mode` | ◑ partial | Saved outputs work standalone; live mode calls additional model CLIs/APIs |
| `battle`, `council`, `pair-session`, `review`, `second-opinion` | ◑ partial | Second model CLI (`codex`, `agy`, etc.) or provider API keys |
| `codex-write`, `k3` | — | `codex` CLI (for `codex-write`) or `kimi` CLI / `KIMI_API_KEY` (for `k3`) |
| `hands-on-deck`, `interactive-workshop-builder`, `print-ready`, `video-review` | — | Node/Python media libs listed per skill (LibreOffice/Poppler/Playwright/PyMuPDF/ffmpeg) |
| `deep-research`, `medium-reader` | — | Playwright / isolated Chromium profile (or `PERPLEXITY_API_KEY`) |
| `keyword-research`, `model-scan`, `youtube` | — | Node + `google-trends-api` (`keyword-research`); provider keys (`model-scan`); `yt-dlp` + `jq` (`youtube`) |
| `image`, `logo-creator` | — | `OPENAI_API_KEY` and/or `GEMINI_API_KEY` |
| `domains`, `make`, `muumuu`, `namecheap` | — | Registrar/DNS/Make API token via env or `--setup` |
| `gmail-attachment`, `salesforce-reports`, `week-ahead` | — | Workspace MCP / `gws` (`gmail-attachment`), `sf` CLI (`salesforce-reports`), Slack+Salesforce (`week-ahead`) |

✅ works standalone &middot; ◑ partial standalone value, richer with extra models &middot; — requires listed setup

## Installation

All skills use the portable `SKILL.md` convention so the same folder works across **Claude Code**, **OpenAI Codex CLI**, and **Antigravity**:

| Harness | Global skills directory | Project-local directory | Invocation |
| --- | --- | --- | --- |
| **Claude Code** | `~/.claude/skills/` | `.claude/skills/` | `/skill-name` |
| **OpenAI Codex CLI** | `~/.agents/skills/` | `.agents/skills/` | `$skill-name` |
| **Google Antigravity** | `~/.gemini/config/skills/` | `.agent/skills/` | `/skill-name` or natural language |

### Option A — Ask your agent to install it

Open Claude Code, Codex CLI, or Antigravity and ask:

> Install the `council` skill from https://github.com/eprouveze/agent-skills into my skills directory.

### Option B — Download ZIP (no git required)

1. Download [main.zip](https://github.com/eprouveze/agent-skills/archive/refs/heads/main.zip) and unzip `agent-skills-main`.
2. Copy the desired `skills/<name>/` folder into `~/.claude/skills/`, `~/.agents/skills/`, or `~/.gemini/config/skills/`.
3. Restart your session or CLI so the skill catalog reloads.

### Option C — With git (for developers)

```bash
git clone https://github.com/eprouveze/agent-skills.git ~/.config/agent-skills-src
# Link any skill cleanly into your harness directory:
ln -s ~/.config/agent-skills-src/skills/council ~/.claude/skills/council
ln -s ~/.config/agent-skills-src/skills/council ~/.agents/skills/council
```

Helper scripts with interactive credential setup accept `--help` and `--setup` (writing mode `0600` files under `~/.config/agent-skills/<skill>.env`, or `~/.config/claude-skills/<skill>.env` for earlier scripts, never into git):

```bash
~/.claude/skills/domains/scripts/domains.py --setup
~/.claude/skills/muumuu/scripts/mu_api.sh --setup
~/.claude/skills/namecheap/scripts/nc_api.sh --setup
~/.claude/skills/k3/scripts/k3.sh --setup
```

## Before you run

Several skills can spend money or mutate live infrastructure:

- `domains`, `muumuu`, `namecheap` can **purchase/renew domains** and modify live DNS records.
- `image` / `logo-creator` / `k3` (API mode) call metered paid APIs when keys are configured.
- `salesforce-reports` can **delete** reports in your Salesforce org; `make` can update/run live scenarios.
- `update-machine` upgrades packages on your OS.

Inspect each skill's `SKILL.md` and `scripts/` before running. Run `python3 scripts/validate-public-skills.py --strict` to verify schema conformance across all skills.

## How these skills self-improve

Most skills ship a lightweight sidecar feedback loop that works across harnesses with plain text files:

1. **`learnings.md` sidecar** — append-only dated observations whenever an agent hits an edge case or correction.
2. **Consolidation pass (`/learn`)** — promote durable lessons into `SKILL.md` or `references/` and delete noise.
3. **`golden/` test cases** — deterministic fixtures (`battle`, `council`, `evaluate-plan`, `model-scan`, `namecheap`, `salesforce-reports`) catching regressions.

## Related

- **[heartbeat](https://github.com/eprouveze/heartbeat)** — an autonomous work loop runtime for AI coding sessions (tick-protocol skill, launcher, durable board state, and off-machine watchdog).

## License

MIT License. See [LICENSE](LICENSE).
Copyright (c) 2026 Emmanuel Prouveze.

## Credits

The `learnings.md` self-improvement pattern builds on public prior art (MindStudio, ChristopherA's bootstrap-skill notes, Reflexion, DSPy, GEPA). Upstream MIT-licensed skills bundled cleanly with attribution include `hands-on-deck` (`Copyright (c) 2026 Every Consulting`) and `make` (`Copyright (c) 2026 Daniel Rudaev @ D1DX`).
