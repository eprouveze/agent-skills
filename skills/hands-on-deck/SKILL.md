---
name: hands-on-deck
description: "Create, read, edit, reorder, merge, or visually verify .pptx PowerPoint decks via atomic JSON patches and HTML-to-PPTX compilation. Use on any mention of a deck, slides, presentation, or .pptx file."
allowed-tools: Bash, Read, Write
user-invocable: true
metadata:
  version: "3.1.0"
  upstream: "https://github.com/EveryInc/hands-on-deck"
  license: "MIT"
---

# hands-on-deck — Agent-Native PPTX Manipulation

One tool does everything: `scripts/deck.py`. You write a JSON *patch* describing your edits; `deck.py` validates and executes it atomically, then lints the result. You never need to open slide XML for routine work.

**Golden rules** (enforced by the CLI):
- ALL slide indices are **0-based**, everywhere. Shapes are addressed by stable native IDs (`s12`) or unique shape name.
- Positions and sizes are **inches** from the slide's top-left.
- Patches are **atomic**: every op is pre-validated (errors report the slide's real shape listing), then applied all-or-nothing.

**Full reference:** `python3 scripts/deck.py docs` prints every op with semantics and recipes without needing a `.pptx` file. Read it before writing your first patch.

## Setup

Run `bash setup.sh` once per machine to create a local `.venv` in `scripts/` with `python-pptx`, `Pillow`, and `playwright` (+ Chromium). Visual `render` and thumbnails also require LibreOffice (`soffice`) and Poppler (`pdftoppm`).

## The Edit Loop

```bash
# 1. READ — brief orientation first, full JSON only when writing a patch
python3 scripts/deck.py deck.pptx inspect --slide 3 --brief
python3 scripts/deck.py deck.pptx inspect --slide 3
python3 scripts/deck.py deck.pptx inspect --issues

# 2. WRITE — one atomic patch; chain repair + render of touched slides
python3 scripts/deck.py deck.pptx apply patch.json -o out.pptx --fix --render img/

# 3. VERIFY — inspect rendered slide-<0-based-index>.jpg and structural diff
python3 scripts/deck.py deck.pptx diff out.pptx
```

`--fix` runs deterministic geometry repair on touched slides only (grows/shrinks/nudges overflowing text; never auto-moves pictures) and reports unresolved items as *residue*.

## Patch Ops at a Glance

```json
{"ops": [
  {"op":"set-text",     "slide":3, "shape":"s12", "text":["Title", "Subtitle"]},
  {"op":"swap-image",   "slide":3, "shape":"s9",  "image":"/abs/new.png"},
  {"op":"swap-image",   "media":"image13.png",    "image":"/abs/logo.png"},
  {"op":"replace-text", "scope":"deck", "from":"Old Name", "to":"New Name"},
  {"op":"replace-color","scope":"deck", "from":"E8A33D", "to":"F8DE6E"},
  {"op":"set-theme",    "colors":{"accent1":"BB7B19"}, "fonts":{"major":"Georgia"}},
  {"op":"set-props",    "title":"Q3 Review", "author":"Acme"},
  {"op":"set-slide",    "slide":3, "hidden":true, "background":"0F5258"},
  {"op":"set-notes",    "slide":3, "notes":"speaker notes"},
  {"op":"move",         "slide":3, "shape":"s12", "to":[1.0,2.5]},
  {"op":"resize",       "slide":3, "shape":"s12", "size":[4.0,1.5]},
  {"op":"set-style",    "slide":3, "shape":"s12", "font_size":18, "fill":"0B3D3A", "anchor":"MIDDLE"},
  {"op":"delete",       "slide":3, "shape":"s12"},
  {"op":"duplicate",    "slide":3, "shape":"s12", "offset":[0,1.2], "text":["Fourth pillar"]},
  {"op":"copy-shape",   "from_slide":8, "shape":"s12", "slide":3, "at":[1.0,2.0]},
  {"op":"reorder",      "slide":3, "shape":"s12", "z":"back"},
  {"op":"add-shape",    "slide":3, "kind":"textbox", "at":[1,2], "size":[4,1.5], "text":["..."], "name":"card"},
  {"op":"add-picture",  "slide":3, "image":"/abs/img.png", "at":[1,2], "width":4},
  {"op":"add-table",    "slide":3, "at":[1,2], "size":[8,3], "rows":[["A","B"],["1","2"]]},
  {"op":"add-slide",    "layout":"Blank", "at":5},
  {"op":"add-row",      "slide":3, "shape":"s12", "cells":["a","b"]},
  {"op":"delete-col",   "slide":3, "shape":"s12", "col":1}
]}
```

Key semantics:
- **Vertical centering is `anchor`, not `alignment`:** `alignment` is horizontal; set `"anchor":"MIDDLE"` (`TOP|MIDDLE|BOTTOM`) on `set-style` or `set-text`.
- **`set-text` inherits formatting:** paragraph `i` inherits all formatting of old paragraph `i`; pass objects (`{"text":"Big","font_size":28}`) or `"runs"` to override.
- **Prefer `duplicate` / `copy-shape` over `add-shape`** when a styled donor exists.
- **Transitions only on request:** never add slide transitions unless explicitly requested.

## Creating Slides from HTML (`html2patch`)

When designing a slide from scratch, write HTML/CSS and compile it into a `deck.py` patch. **Before writing any slide HTML, read [references/designing-slides.md](references/designing-slides.md)** for palette, typography, projection sizes, and compiler constraints.

```bash
python3 scripts/html2patch.py slide.html --deck deck.pptx --layout Blank -o patch.json
python3 scripts/deck.py deck.pptx apply patch.json -o out.pptx --render img/
```

- `<body>` is the slide at `96px/in` (`1280px x 720px` for 16:9). Overflowing `<body>` is a compile error.
- Apply compiled patches **without `--fix` first** — inspect the render before repairing.
- Never dismiss an overflow or `covered_by` flag on display-size text without zooming that exact shape: `render --slide N --crop l,t,w,h --scale 2`.

## Deck Structure, Verification & XML Escape Hatch

```bash
python3 scripts/deck.py deck.pptx slides 0,3,3,5 -o out.pptx
python3 scripts/deck.py deck.pptx merge module.pptx --slides 0,2 --at 12 -o out.pptx
python3 scripts/deck.py deck.pptx merge --list-layouts
python3 scripts/thumbnail.py deck.pptx --cols 4
python3 scripts/deck.py deck.pptx xml get --slide 5 -o slide5.xml
python3 scripts/deck.py deck.pptx xml set slide5.xml --slide 5 -o out.pptx
```

When reviewing more than 2 slides visually, fan out per-slide subagents (giving each only the deck path, that one slide render, and `inspect --slide N` so it returns a crisp pass/defect verdict) rather than hoarding slide images in one context.

## Cross-Harness Notes

- **Claude Code:** Run `scripts/deck.py` via Bash; use parallel `Agent` calls when visually reviewing multi-slide renders.
- **Codex:** Invoke `scripts/deck.py` directly via shell and review slide renders in small batches so context stays bounded.
- **Antigravity (`agy`):** Works identically via `run_command` and `read_file` on rendered JPGs; if invoking `agy -p` headlessly for text drafting, pass `</dev/null`.

## Gotchas

- **All indices are 0-based:** Slide `0` is slide 1, and `render` outputs `slide-0.jpg` — never mix 1-based PowerPoint slide numbers into patches.
- **Always scope `fix --slides`:** Never run `fix --all` on template-derived decks; missing fonts cause fallback-font overflow estimates on untouched template slides.
- **Serif display wrap drift:** Serif headings wrap slightly differently in PowerPoint than in Chromium; always zoom `covered_by` and overflow flags before declaring a false positive.
- **`.venv` bootstrap:** `html2patch.py` needs Playwright + Chromium installed (`bash setup.sh`).

## Upstream License

Adapted from [EveryInc/hands-on-deck](https://github.com/EveryInc/hands-on-deck) (`Copyright (c) 2026 Every Consulting`), distributed under the MIT License — see [`LICENSE`](LICENSE).
