---
name: print-ready
description: "Preflight and fix a print-shop PDF (bleed, trim, CMYK, DPI, fonts, ink coverage, QR) and render cut-line overlays. Use on '/print-ready', 'check this PDF for the printer', 'Accea', '入稿', or 'bleed'."
allowed-tools: Bash, Read
user-invocable: true
metadata:
  version: "1.1.0"
  author: Emmanuel Prouveze
  requires: "uv, poppler (pdfimages/pdftoppm)"
  argument-hint: "<file.pdf> [--trim 91x55|88.9x50.8] [--bleed 3]"
---

# Print-Ready PDF Preflight

Verify and repair print-shop PDFs (business cards, flyers, postcards) across bleed, trim boxes, CMYK color separation, effective DPI, font embedding, ink coverage, and QR readability. Works identically from Claude Code, Codex CLI, and Antigravity (`agy </dev/null`).

## Gather Print-Shop Rules First

Check the printer's data-submission spec and order details (finished trim size, sides, stock, quantity) before inspecting the file. Common card defaults:
- **Standard sizes:** `91x55 mm` (Japan, e.g. Accea Express `https://ex.accea.co.jp/usersguide/about_data_bizcard`) or `3.5x2 in` (`88.9x50.8 mm`, US/North America).
- **Typical press rules:** Bleed `>= 3 mm`, safe margin `>= 3 mm` inside trim, CMYK only, raster images `>= 300 ppi` (`350 ppi` recommended for cards), total ink coverage `<= 350%`, fonts outlined or embedded, no overprint flags, flattened transparency, no PDF password, line weight `>= 0.1 mm`, body text `>= 6 pt`, QR code `>= 10 mm` (`12 mm` for dense payloads).

Never sign into a print vendor's upload portal on behalf of the user — hand the verified PDF back for upload.

## Run Automated Preflight

```bash
uv run scripts/preflight.py FILE.pdf --trim 91x55 [--bleed 3] [--safe 3] [--min-ppi 300] [--max-ink 350] [--out DIR]
```

Use `--trim 88.9x50.8` for US `3.5x2 in` cards. The script outputs `PASS`/`WARN`/`FAIL` lines (exiting `1` on any `FAIL`) and renders `pageN_overlay.png` (red = trim/cut line, blue = safe zone) plus `pageN_as_cut.png`.

## Visually Inspect Every Overlay

Automated box checks pass even when artwork is broken. Open `pageN_overlay.png` and `pageN_as_cut.png` and check:
- **Art stretched over the bleed:** Borders or frames sitting on the red line or inside the bleed get sliced off or look uneven when cutting drifts by ~1 mm.
- **Clipped source edges:** Moving inset art inward can reveal missing border edges hidden in the original bleed.
- **Text outside the blue safe line** or glyphs smaller than `6 pt`.
- **Asymmetric margins:** Measure each edge separately before scaling.

## Layout & Bleed Repair Rules

- Keep outer frames and border lines inside the safe zone (`>= 3 mm` inside trim), never in the bleed.
- Never mirror edge artwork into visible margins. Extend solid background color or edge pixels straight outward into the bleed only.
- Scale uniformly whenever possible (and report exact percentages if adjusted).
- Show both the bleed view (`pageN_overlay.png`) and cropped view (`pageN_as_cut.png`), noting clearly what gets trimmed off.
- Write a new versioned output file each iteration; never overwrite the source PDF.

## Technical Conversion Recipe

- Extract embedded rasters with `pdfimages -png`; if resolution is below 300 ppi at print size, upscale locally (e.g., Real-ESRGAN, Upscayl, or equivalent) and compose at `600–800 ppi`.
- Convert sRGB to CMYK with a press ICC profile (e.g., Japan Color 2001 Coated or GRACoL/SWOP depending on region/stock) using relative colorimetric intent + black point compensation (`<= 350%` ink limit). Verify the K channel is non-empty.
- Write clean `DeviceCMYK` PDFs (Flate compression, explicit `MediaBox`/`BleedBox`/`TrimBox`, no unembedded font references, no attachments). Note when rebuilding strips C2PA metadata.
- Render QR codes as pure-K vector rectangles (`0 0 0 1 k`) with a 4-module quiet zone at the lowest QR version fitting the URL, and confirm decode at half resolution.

## Report Format

Provide the output PDF path, a `PASS`/`WARN`/`FAIL` table against the shop's rules, exact edits made, and items outside automated verification (press calibration, physical cut tolerance).

## Gotchas

- **Passing `TrimBox` checks do not prove safe layout:** Always visually inspect `pageN_overlay.png` and `pageN_as_cut.png`.
- **Empty K channel (`WARN`):** Naive RGB-to-CMYK conversions leave black at zero and print muddy shadows; re-separate through an ICC profile.
- **ReportLab font leak:** PDF libraries like ReportLab can inject an unembedded `Helvetica` reference on every page even without drawing text — verify `fonts: 0 referenced` in preflight output.
