---
name: design-dna
description: "Extract a design system (colors, type, spacing) from a URL or project CSS into portable tokens. Use on 'extract the design system from X', 'codify our brand', or 'pull the design DNA from this site'."
allowed-tools: Read, Write, Edit, Glob, Grep, Bash, WebFetch
user-invocable: true
metadata:
  version: "1.1.0"
  author: Emmanuel Prouveze
  argument-hint: "<url-or-repo-path> [--out dir]"
---

# Design DNA — Extract a Brand & Design System

Turns "make it look like X" into concrete, reusable artifacts: `design-tokens.json` (colors, typography, spacing), a ready-to-paste `theme.css` (`@theme` / CSS custom properties), and a one-page `SUMMARY.md`. Works across Claude Code, Codex CLI, and Antigravity (`agy </dev/null`).

## When to Use

- Bootstrapping a new web app or landing page that should share structural visual language with an existing product UI.
- Extracting the underlying token system (not a pixel clone) from a reference site.
- Auditing an existing project's CSS to reveal color or font-size drift from the intended system.

## Two Input Modes

**Mode A — Source-grounded (preferred, high confidence).** You have local checkout access to `globals.css`, `tailwind.config.*`, a `@theme` block, or an existing `design-tokens.json`. Read the actual CSS/config files directly with `Grep`/`Read` rather than screenshotting rendered pages.

**Mode B — Visual/live extraction (URL only).** No local checkout exists:
1. If browser automation (Playwright MCP or browser dev tools) is available: navigate and evaluate `getComputedStyle` on body, headings, cards, and buttons for exact hex values and font stacks.
2. If only HTTP/Markdown fetch (`WebFetch` / `curl`) is available: fetch the HTML, grep for inline `style=`, `<style>` blocks, and linked `.css` URLs, then fetch those stylesheets directly.
3. If neither CSS nor computed styles are reachable: report the blocker explicitly rather than eyeballing screenshots and inventing hex codes.

Tag every extracted value with its mode and confidence (`"css" | "computed" | "visual-estimate"`) so downstream consumers know whether a token is verified or approximate.

## Extraction Targets

### 1. Color Palette
Classify every actually used color by role:
- **Background**: base surface, raised/card surface, deepest/darkest surface
- **Accent/primary**: primary accent plus `-light`/`-dark` variants if present
- **Semantic**: success, warning, danger
- **Text**: primary, muted/secondary, on-accent
- **Border/divider**

Record values as hex (`#rrggbb`). Preserve semantic variable names (`--acme-bg`, `--brand-accent`) when the source defines them (see [references/examples.md](references/examples.md)).

### 2. Typography
- Full font family stacks (including fallback fonts) for body, headings, and monospace.
- Ordered type scale (`font-size` steps from smallest to largest), weight range actually used, and body `line-height` convention.

### 3. Spacing System
- Base unit and progression (e.g., `4px` / `0.25rem` steps: `4/8/12/16/24/32/48/64`), border-radius tokens (`sm/md/lg/full`), and whether spacing is `rem`-based or `px`-based.

## Output Artifacts

Write three files to `docs/design-dna/<name>/` (or the user-specified path):

1. **`design-tokens.json`** — structured tokens (`colors`, `typography`, `spacing`), each carrying `source: "css" | "computed" | "visual-estimate"` and the origin file/URL.
2. **`theme.css`** — ready-to-paste Tailwind v4 `@theme` block (or standard `:root` CSS custom properties).
3. **`SUMMARY.md`** — concise one-page reference: hex color table, type scale list, and spacing/radius scale.

## Worked Examples

See [references/examples.md](references/examples.md) for two grounded walkthroughs:
- **Mode A (source-grounded):** extracting Acme Analytics' Tailwind v4 `@theme` tokens (`--color-acme-*`).
- **Empty/no-CSS source:** handling an Editorial Blog project before any stylesheet is committed without fabricating tokens.

## Process

1. **Identify inputs** and choose Mode A vs Mode B per reference. When merging multiple references, extract each separately first and surface divergences before combining.
2. **Extract** colors, typography, and spacing with explicit `source` confidence tags.
3. **Write** `design-tokens.json`, `theme.css`, and `SUMMARY.md`.
4. **Report** what was extracted, the mode used, any unextractable items, and output file paths.

## Gotchas

- **Never fabricate missing tokens:** If a site has only one font family, state "single font family, no heading/body split" instead of inventing a display font; if CSS is blocked, report the blocker instead of guessing hex values.
- **Avoid verbatim palette cloning across products:** Borrow structural relationships (surface elevation steps, semantic triad, scale rhythm) while letting a new brand choose its own accent hue.
- **Remember `--light`/`--dark` and hover states:** Inspect CSS custom properties and interactive button/link styles, not just static body text.

## Non-Goals

- Not a logo generator (`logo-creator` handles that).
- Not a chart-palette picker or pixel-perfect screenshot clone.
