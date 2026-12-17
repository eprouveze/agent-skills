#!/usr/bin/env python3
"""Nano Banana 3 (gemini-nano-banana-3) Asset Kit — shared CLI & library.

Capabilities:
  unstack    Split a flat photo into pixel-aligned foreground (alpha PNG) + infilled background.
  multi-ref  Generate consistent angles/scenes from 1-4 reference photos of the same subject.
  localize   In-place text localization (e.g. EN -> JA/FR/ES) preserving layout and brand hexes.
  svg        Generate editable vector SVG output.

Keys are resolved from environment variables (GEMINI_API_KEY -> GOOGLE_AI_API_KEY ->
GEMINI_API_KEY_BACKUP) or ~/.config/agent-skills/image.env; keys are never printed.
"""
import argparse
import base64
import json
import os
import re
import struct
import sys
import urllib.error
import urllib.request
from pathlib import Path

MODEL = "gemini-nano-banana-3"
KEY_NAMES = ["GEMINI_API_KEY", "GOOGLE_AI_API_KEY", "GEMINI_API_KEY_BACKUP"]
CONFIG_FILE = Path.home() / ".config" / "agent-skills" / "image.env"

MIME_BY_EXT = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
}


def _strip_quotes(val: str) -> str:
    val = val.strip()
    if len(val) >= 2 and val[0] == val[-1] and val[0] in ('"', "'"):
        return val[1:-1]
    return val


def _read_env_file(path: Path) -> dict[str, str]:
    values: dict[str, str] = {}
    try:
        for raw_line in path.read_text(encoding="utf-8").splitlines():
            line = raw_line.strip()
            if not line or line.startswith("#"):
                continue
            if line.startswith("export "):
                line = line[7:].strip()
            if "=" not in line:
                continue
            k, v = line.split("=", 1)
            values[k.strip()] = _strip_quotes(v)
    except OSError:
        pass
    return values


def get_gemini_keys() -> list[tuple[str, str]]:
    file_env = _read_env_file(CONFIG_FILE)
    found: list[tuple[str, str]] = []
    seen: set[str] = set()
    for name in KEY_NAMES:
        val = os.environ.get(name) or file_env.get(name)
        if val and val not in seen:
            seen.add(val)
            found.append((name, val))
    if not found:
        raise RuntimeError(
            f"No Gemini key found in env or {CONFIG_FILE} ({', '.join(KEY_NAMES)})"
        )
    return found


def inspect_image_bytes(raw: bytes) -> dict:
    """Pure-Python PNG/JPEG header probe returning width, height, format, and has_alpha."""
    if raw[:8] == b"\x89PNG\r\n\x1a\n" and len(raw) >= 26:
        w, h, _bit_depth, color_type = struct.unpack(">IIBB", raw[16:26])
        return {
            "format": "png",
            "width": w,
            "height": h,
            "has_alpha": color_type in (4, 6),
        }
    if raw[:2] == b"\xff\xd8":
        i = 2
        while i + 9 < len(raw):
            if raw[i] != 0xFF:
                i += 1
                continue
            marker = raw[i + 1]
            if marker in (0xC0, 0xC1, 0xC2):
                h, w = struct.unpack(">HH", raw[i + 5 : i + 9])
                return {"format": "jpeg", "width": w, "height": h, "has_alpha": False}
            if marker in (0xD8, 0xD9) or (0xD0 <= marker <= 0xD7):
                i += 2
                continue
            if i + 4 > len(raw):
                break
            seg_len = struct.unpack(">H", raw[i + 2 : i + 4])[0]
            i += 2 + seg_len
        return {"format": "jpeg", "width": 0, "height": 0, "has_alpha": False}
    return {"format": "unknown", "width": 0, "height": 0, "has_alpha": False}


def image_part(path: Path) -> dict:
    mime = MIME_BY_EXT.get(path.suffix.lower(), "image/jpeg")
    return {
        "inlineData": {
            "mimeType": mime,
            "data": base64.b64encode(path.read_bytes()).decode("ascii"),
        }
    }


def call_nb3(
    parts: list[dict],
    *,
    image_size: str | None = "2K",
    aspect_ratio: str | None = None,
    modalities: list[str] | None = None,
    timeout: int = 180,
) -> dict:
    keys = get_gemini_keys()
    gen_cfg: dict = {"responseModalities": modalities or ["TEXT", "IMAGE"]}
    img_cfg: dict = {}
    if image_size:
        img_cfg["imageSize"] = image_size.upper()
    if aspect_ratio:
        img_cfg["aspectRatio"] = aspect_ratio
    if img_cfg:
        gen_cfg["imageConfig"] = img_cfg

    payload = {
        "contents": [{"role": "user", "parts": parts}],
        "generationConfig": gen_cfg,
    }
    encoded = json.dumps(payload).encode("utf-8")
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{MODEL}:generateContent"
    last_err: Exception | None = None
    for idx, (key_name, key) in enumerate(keys):
        req = urllib.request.Request(
            url,
            data=encoded,
            headers={"Content-Type": "application/json", "x-goog-api-key": key},
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8"))
        except urllib.error.HTTPError as e:
            body = e.read().decode("utf-8", "replace")[:500]
            last_err = RuntimeError(f"NB3 HTTP {e.code} ({key_name}): {body}")
            if e.code in (401, 402, 403) and idx + 1 < len(keys):
                print(
                    f"[nb3] {key_name} returned HTTP {e.code}; falling back to {keys[idx + 1][0]}",
                    file=sys.stderr,
                )
                continue
            raise last_err from e
    assert last_err is not None
    raise last_err


def extract_images(resp: dict) -> tuple[list[tuple[str, bytes]], list[str]]:
    images: list[tuple[str, bytes]] = []
    texts: list[str] = []
    for cand in resp.get("candidates", []) or []:
        for part in cand.get("content", {}).get("parts", []) or []:
            if "text" in part:
                texts.append(part["text"])
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                mime = inline.get("mimeType") or inline.get("mime_type") or "image/png"
                images.append((mime, base64.b64decode(inline["data"])))
    return images, texts


def cmd_unstack(args: argparse.Namespace) -> int:
    src = Path(args.image).expanduser().resolve()
    out_dir = Path(args.out_dir).expanduser().resolve()
    out_dir.mkdir(parents=True, exist_ok=True)
    img_in = image_part(src)

    fg_desc = args.fg_desc or "the primary foreground subject"
    bg_desc = args.bg_desc or "the background scene"

    if args.two_pass:
        fg_prompt = (
            f"Isolate ONLY {fg_desc} from this photograph on a fully transparent background "
            "(PNG with real alpha transparency). Keep pixel alignment, colors, exposure, and grain "
            "100% identical to the input photograph. Do not retouch or enhance anything."
        )
        bg_prompt = (
            f"Remove {fg_desc} and its cast shadow from this photograph, leaving ONLY {bg_desc} "
            "cleanly infilled. Keep pixel alignment, colors, exposure, and grain 100% identical "
            "to the input photograph. Do not retouch or enhance anything."
        )
        r_fg = call_nb3([img_in, {"text": fg_prompt}], image_size=args.size)
        r_bg = call_nb3([img_in, {"text": bg_prompt}], image_size=args.size)
        fg_imgs, _ = extract_images(r_fg)
        bg_imgs, _ = extract_images(r_bg)
        if not fg_imgs or not bg_imgs:
            print("ERROR: two-pass unstack did not return both layers", file=sys.stderr)
            return 1
        fg_mime, fg_raw = fg_imgs[0]
        bg_mime, bg_raw = bg_imgs[0]
    else:
        prompt = (
            "Unstack this photograph into two separate pixel-aligned image layers for parallax web "
            "presentation without altering the photographer's colors, exposure, or grain: "
            f"(1) ONLY {fg_desc} on a fully transparent background (PNG with alpha transparency), and "
            f"(2) ONLY {bg_desc} with {fg_desc} and its cast shadow cleanly removed and infilled."
        )
        resp = call_nb3([img_in, {"text": prompt}], image_size=args.size)
        imgs, _ = extract_images(resp)
        if len(imgs) < 2:
            print(f"ERROR: expected 2 layers, got {len(imgs)} (retry with --two-pass)", file=sys.stderr)
            return 1
        fg_mime, fg_raw = imgs[0]
        bg_mime, bg_raw = imgs[1]

    fg_ext = "png" if "png" in fg_mime else "jpg"
    bg_ext = "png" if "png" in bg_mime else "jpg"
    fg_path = out_dir / f"fg.{fg_ext}"
    bg_path = out_dir / f"bg.{bg_ext}"
    fg_path.write_bytes(fg_raw)
    bg_path.write_bytes(bg_raw)

    fg_meta = inspect_image_bytes(fg_raw)
    bg_meta = inspect_image_bytes(bg_raw)
    aligned = (
        fg_meta["width"] > 0
        and fg_meta["width"] == bg_meta["width"]
        and fg_meta["height"] == bg_meta["height"]
    )
    report = {
        "source": str(src),
        "requested_size": args.size,
        "two_pass": args.two_pass,
        "fg": {"path": str(fg_path), **fg_meta},
        "bg": {"path": str(bg_path), **bg_meta},
        "gate": {
            "has_alpha": fg_meta["has_alpha"],
            "pixel_aligned": aligned,
            "passed": bool(fg_meta["has_alpha"] and aligned),
        },
    }
    print(json.dumps(report, indent=2))
    return 0 if report["gate"]["passed"] else 2


def cmd_multi_ref(args: argparse.Namespace) -> int:
    parts = [image_part(Path(p).expanduser().resolve()) for p in args.images]
    parts.append({"text": args.prompt})
    resp = call_nb3(parts, image_size=args.size, aspect_ratio=args.aspect_ratio)
    imgs, _ = extract_images(resp)
    if not imgs:
        print("ERROR: no image returned", file=sys.stderr)
        return 1
    out = Path(args.out).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(imgs[0][1])
    meta = inspect_image_bytes(imgs[0][1])
    print(json.dumps({"saved": str(out), **meta}, indent=2))
    return 0


def cmd_localize(args: argparse.Namespace) -> int:
    src = Path(args.image).expanduser().resolve()
    extra = f" {args.extra}" if args.extra else ""
    prompt = (
        f"Translate all visible text in this image naturally into {args.lang}. "
        "Keep the exact layout, icons, illustrations, proportions, typography hierarchy, "
        f"and exact brand hex colors unchanged.{extra}"
    )
    resp = call_nb3([image_part(src), {"text": prompt}], image_size=args.size)
    imgs, _ = extract_images(resp)
    if not imgs:
        print("ERROR: no localized image returned", file=sys.stderr)
        return 1
    out = Path(args.out).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(imgs[0][1])
    meta = inspect_image_bytes(imgs[0][1])
    print(json.dumps({"saved": str(out), "lang": args.lang, **meta}, indent=2))
    return 0


def cmd_svg(args: argparse.Namespace) -> int:
    prompt = (
        f"Return a clean, self-contained, editable SVG (<svg ...>...</svg>) for: {args.prompt}. "
        "Output raw valid SVG markup with crisp live <text> elements."
    )
    resp = call_nb3([{"text": prompt}], image_size=None, modalities=["TEXT"])
    _, texts = extract_images(resp)
    joined = "\n".join(texts)
    m = re.search(r"<svg[\s\S]*?</svg>", joined, re.IGNORECASE)
    if not m:
        print("ERROR: no <svg> block found in response", file=sys.stderr)
        return 1
    out = Path(args.out).expanduser().resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(m.group(0), encoding="utf-8")
    print(json.dumps({"saved": str(out), "bytes": out.stat().st_size}, indent=2))
    return 0


def main() -> int:
    ap = argparse.ArgumentParser(description="Nano Banana 3 Asset Kit")
    sub = ap.add_subparsers(dest="cmd", required=True)

    p_un = sub.add_parser("unstack", help="Split photo into alpha PNG foreground + infilled background")
    p_un.add_argument("image")
    p_un.add_argument("--out-dir", required=True)
    p_un.add_argument("--size", default="4K", choices=["1K", "2K", "4K"])
    p_un.add_argument("--fg-desc", default=None)
    p_un.add_argument("--bg-desc", default=None)
    p_un.add_argument("--two-pass", action="store_true", help="Run 2 separate single-layer calls for max resolution")
    p_un.set_defaults(fn=cmd_unstack)

    p_mr = sub.add_parser("multi-ref", help="Generate consistent scene from 1-4 reference photos")
    p_mr.add_argument("images", nargs="+")
    p_mr.add_argument("--prompt", required=True)
    p_mr.add_argument("--out", required=True)
    p_mr.add_argument("--size", default="2K", choices=["1K", "2K", "4K"])
    p_mr.add_argument("--aspect-ratio", default=None)
    p_mr.set_defaults(fn=cmd_multi_ref)

    p_loc = sub.add_parser("localize", help="In-place text localization preserving layout & brand hexes")
    p_loc.add_argument("image")
    p_loc.add_argument("--lang", required=True)
    p_loc.add_argument("--out", required=True)
    p_loc.add_argument("--size", default="2K", choices=["1K", "2K", "4K"])
    p_loc.add_argument("--extra", default=None)
    p_loc.set_defaults(fn=cmd_localize)

    p_svg = sub.add_parser("svg", help="Generate editable vector SVG")
    p_svg.add_argument("prompt")
    p_svg.add_argument("--out", required=True)
    p_svg.set_defaults(fn=cmd_svg)

    args = ap.parse_args()
    return args.fn(args)


if __name__ == "__main__":
    sys.exit(main())
