# Design DNA — Worked Examples

## Worked Example 1 — Mode A (Source-Grounded): Acme Analytics

A project stylesheet like `web/src/app/globals.css` with an explicit Tailwind v4 `@theme` block is an ideal Mode-A source:

```css
@theme {
  --color-acme-bg: #0a0d16;
  --color-acme-bg-raised: #111827;
  --color-acme-bg-surface: #1f2937;
  --color-acme-indigo: #6366f1;        /* primary accent */
  --color-acme-indigo-light: #818cf8;
  --color-acme-indigo-dark: #4f46e5;
  --color-acme-emerald: #10b981;       /* success */
  --color-acme-emerald-light: #34d399;
  --color-acme-amber: #f59e0b;         /* warning */
  --color-acme-amber-light: #fbbf24;
  --color-acme-slate-100: #e2e8f0;     /* primary text on dark */
  --color-acme-slate-300: #cbd5e1;
  --color-acme-slate-400: #94a3b8;
  --color-acme-slate-500: #64748b;     /* muted text */
  --color-acme-slate-700: #334155;     /* borders / subtle text */
  --color-acme-danger: #ef4444;

  --font-sans: "Inter", "Segoe UI", system-ui, -apple-system, sans-serif;
  --font-mono: "JetBrains Mono", "Fira Code", ui-monospace, monospace;
}
```

Extraction against this file is mechanical (`source: "css"`, high confidence):
- `colors.background`: `{ base: "#0a0d16", raised: "#111827", surface: "#1f2937" }`
- `colors.accent`: `{ base: "#6366f1", light: "#818cf8", dark: "#4f46e5" }`
- `colors.semantic`: `{ success: "#10b981", warning: "#f59e0b", danger: "#ef4444" }`
- `colors.text`: `{ primary: "#e2e8f0", secondary: "#cbd5e1", muted: "#64748b" }`
- `typography.sans`: `["Inter", "Segoe UI", "system-ui", "-apple-system", "sans-serif"]`
- `typography.mono`: `["JetBrains Mono", "Fira Code", "ui-monospace", "monospace"]`

When another project wants "the Acme Analytics structure," extract the **architecture** (dark base + two raised surfaces, one primary accent with light/dark variants, green/amber/red semantic triad, sans + mono font stacks) and swap the accent hue so the new site keeps its own identity.

---

## Worked Example 2 — Empty / No-CSS Source: Editorial Blog Starter

Suppose you are pointed at a fresh `editorial-blog/` repository that only contains Markdown drafts, a `package.json` scaffold, and static assets — no `globals.css`, no `tailwind.config.*`, and no deployed URL yet.

In this state, neither Mode A nor Mode B can extract stylesheet tokens from the repo itself. The right response is to surface the gap clearly and redirect extraction to real inputs:

1. Check whether visual brand assets already exist in the project (for example, `assets/branding/` hero graphics, newsletter headers, or PDF media kits) and confirm with the user if color swatches should be sampled from those images (`source: "visual-estimate"`).
2. Otherwise ask for 1–2 live editorial reference URLs (e.g., an existing publication or typography reference) so Mode B can run against real computed styles.
3. Never invent a plausible serif/cream palette and label it as extracted from the project — report honestly: *"No committed CSS or deployed site found in `editorial-blog/`; point me at reference URLs or existing brand graphics to derive `design-tokens.json`."*
