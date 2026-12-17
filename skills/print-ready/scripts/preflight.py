# /// script
# requires-python = ">=3.10"
# dependencies = ["pymupdf", "pillow", "numpy", "opencv-python-headless"]
# ///
"""Preflight a print PDF and write cut-line overlays.

usage: uv run scripts/preflight.py FILE.pdf [--trim 91x55] [--bleed 3] [--safe 3]
                                            [--min-ppi 300] [--max-ink 350] [--out DIR]
Exit 0 = no FAIL lines, 1 = at least one FAIL, 2 = bad args / unreadable file.
"""
import argparse
import os
import re
import sys

import cv2
import numpy as np
import pymupdf
from PIL import Image, ImageDraw

ap = argparse.ArgumentParser()
ap.add_argument("pdf")
ap.add_argument("--trim")
ap.add_argument("--bleed", type=float, default=3.0)
ap.add_argument("--safe", type=float, default=3.0)
ap.add_argument("--min-ppi", type=float, default=300)
ap.add_argument("--max-ink", type=float, default=350)
ap.add_argument("--out")
a = ap.parse_args()
try:
    doc = pymupdf.open(a.pdf)
    raw = open(a.pdf, "rb").read()
except Exception as e:
    print("cannot open:", e)
    sys.exit(2)
out = a.out or os.path.splitext(a.pdf)[0] + "_preflight"
os.makedirs(out, exist_ok=True)
MM = 25.4 / 72
fails = 0


def line(level, msg):
    global fails
    fails += level == "FAIL"
    print(f"{level:4} {msg}")


line(
    "INFO",
    f"{os.path.basename(a.pdf)}: {doc.page_count} page(s), PDF {doc.metadata.get('format', '?')}, {len(raw) / 1e6:.1f} MB",
)
line(
    "FAIL" if doc.is_encrypted or (doc.permissions != -1 and doc.permissions & 4 == 0) else "PASS",
    "no password / print restriction",
)
n_emb = doc.embfile_count()
line(
    "WARN" if n_emb else "PASS",
    f"embedded attachments: {n_emb}" + (" (e.g. C2PA content credentials; strip for print)" if n_emb else ""),
)
has_op = bool(re.search(rb"/OP\s+true|/op\s+true", raw))
line("WARN" if has_op else "PASS", "overprint flags: " + ("present" if has_op else "none"))

want = tuple(float(v) for v in a.trim.lower().split("x")) if a.trim else None
for i, page in enumerate(doc, 1):
    mb, tb = page.mediabox, page.trimbox
    mw, mh, tw, th = mb.width * MM, mb.height * MM, tb.width * MM, tb.height * MM
    has_trim = abs(tw - mw) > 0.05 or abs(th - mh) > 0.05
    bl = min(tb.x0 - mb.x0, tb.y0 - mb.y0, mb.x1 - tb.x1, mb.y1 - tb.y1) * MM
    print(f"--- page {i}: media {mw:.1f}x{mh:.1f} mm, trim {tw:.1f}x{th:.1f} mm")
    if not has_trim:
        line("FAIL", "no TrimBox distinct from the page: no bleed declared")
    else:
        line("PASS" if bl >= a.bleed - 0.05 else "FAIL", f"bleed {bl:.2f} mm (need {a.bleed})")
    if want:
        ok = abs(tw - want[0]) < 0.2 and abs(th - want[1]) < 0.2
        line("PASS" if ok else "FAIL", f"trim size vs ordered {want[0]:g}x{want[1]:g} mm")
    fonts = page.get_fonts(full=True)
    bad = [f[3] for f in fonts if f[1] in ("n/a", "")]
    line("FAIL" if bad else "PASS", f"fonts: {len(fonts)} referenced, not embedded: {bad or 'none'}")
    for img in page.get_images(full=True):
        xref, smask, w, h, _bpc, cs = img[0], img[1], img[2], img[3], img[4], img[5]
        rects = page.get_image_rects(xref)
        if not rects:
            continue
        r = rects[0]
        ppi = min(w / (r.width / 72), h / (r.height / 72))
        cover = r.width * r.height / (mb.width * mb.height)
        line("PASS" if cs == "DeviceCMYK" else "FAIL", f"image {w}x{h} colour space {cs}")
        line("PASS" if ppi >= a.min_ppi else "FAIL", f"image effective resolution {ppi:.0f} ppi (need {a.min_ppi:g})")
        if smask:
            line("WARN", "image has a soft mask (transparency); flatten it")
        if cs == "DeviceCMYK":
            pm = pymupdf.Pixmap(doc, xref)
            arr = np.frombuffer(pm.samples, np.uint8).reshape(pm.h, pm.w, pm.n).astype(np.int32)
            tac = arr.sum(2) / 2.55
            line(
                "PASS" if tac.max() <= a.max_ink else "FAIL",
                f"ink coverage max {tac.max():.0f}%, p99 {np.percentile(tac, 99):.0f}% (limit {a.max_ink:g})",
            )
            if arr[:, :, 3].max() == 0:
                line("WARN", "black channel is empty: naive RGB->CMYK, darks will print muddy. Re-separate with an ICC profile")
        if cover > 0.9:
            line("INFO", "one raster covers the page: check overlay to confirm art is not stretched over bleed")
    pm = page.get_pixmap(dpi=400)
    rgb = np.ascontiguousarray(np.frombuffer(pm.samples, np.uint8).reshape(pm.h, pm.w, pm.n)[:, :, :3])
    det = cv2.QRCodeDetector()
    val, pts, _ = det.detectAndDecode(cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR))
    if val:
        p = pts.reshape(-1, 2)
        side = (np.ptp(p[:, 0]) + np.ptp(p[:, 1])) / 2 / 400 * 25.4
        ok150 = bool(det.detectAndDecode(cv2.resize(rgb, None, fx=0.5, fy=0.5, interpolation=cv2.INTER_AREA))[0])
        line("PASS" if side >= 10 else "WARN", f"QR decodes to {val!r}, {side:.1f} mm wide (10 mm min, 12 dense)")
        line("PASS" if ok150 else "WARN", "QR decodes at half resolution" if ok150 else "QR fails at half resolution: enlarge or lower version")
    im = Image.fromarray(rgb)
    px = im.width / mw
    d = ImageDraw.Draw(im)
    if has_trim:
        x0, y0 = (tb.x0 - mb.x0) * MM * px, (tb.y0 - mb.y0) * MM * px
        x1, y1 = x0 + tw * px, y0 + th * px
        d.rectangle([x0, y0, x1, y1], outline=(255, 0, 0), width=2)
        s = a.safe * px
        d.rectangle([x0 + s, y0 + s, x1 - s, y1 - s], outline=(0, 200, 255), width=2)
        im.crop((round(x0), round(y0), round(x1), round(y1))).save(f"{out}/page{i}_as_cut.png")
    im.save(f"{out}/page{i}_overlay.png")
print(f"overlays in {out}/ (red = cut, blue = safe zone). Visually inspect them.")
sys.exit(1 if fails else 0)
