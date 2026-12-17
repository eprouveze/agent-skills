#!/usr/bin/env python3
"""Generate one image from a prompt. Multi-provider router.

Providers (routed by model-id prefix):
  OpenAI  gpt-image-*, dall-e-*   POST /v1/images/generations            -> data[0].b64_json
  Google  gemini-*, imagen-*      POST .../models/{model}:generateContent  -> inlineData (base64)

Reads keys from environment variables first, then ~/.config/agent-skills/image.env.
Keys are never printed. Prints only the save path (or URL).
"""
import argparse
import base64
import getpass
import json
import os
import sys
import urllib.error
import urllib.request
from pathlib import Path

DEFAULT_MODEL = "gpt-image-2.6-sunburst"
CONFIG_FILE = Path.home() / ".config" / "agent-skills" / "image.env"

KEY_NAMES = {
    "openai": ["OPENAI_API_KEY"],
    "google": ["GEMINI_API_KEY", "GOOGLE_AI_API_KEY", "GEMINI_API_KEY_BACKUP"],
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


def detect_provider(model):
    m = (model or "").lower()
    if m.startswith("gpt-image-") or m.startswith("dall-e-"):
        return "openai"
    if m.startswith("gemini-") or m.startswith("imagen-"):
        return "google"
    return None


def get_key(provider):
    names = KEY_NAMES.get(provider, [])
    file_env = _read_env_file(CONFIG_FILE)
    for name in names:
        if os.environ.get(name):
            return os.environ[name]
        if file_env.get(name):
            return file_env[name]
    return None


def cmd_setup() -> int:
    CONFIG_FILE.parent.mkdir(parents=True, exist_ok=True)
    existing = _read_env_file(CONFIG_FILE)
    print(f"Image skill setup ({CONFIG_FILE})")
    print("Press Enter to skip or keep an existing value.\n")
    lines = []
    for key in ("OPENAI_API_KEY", "GEMINI_API_KEY"):
        prev = os.environ.get(key) or existing.get(key, "")
        prompt = f"{key}" + (" [keep existing]" if prev else "") + ": "
        val = getpass.getpass(prompt).strip() or prev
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


def _http(url, headers, body, timeout=180):
    req = urllib.request.Request(
        url,
        data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json", **headers},
    )
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.status, json.loads(r.read())
    except urllib.error.HTTPError as e:
        return e.code, {"_error": e.code, "_body": e.read().decode("utf-8", "replace")[:400]}


def generate_openai(key, model, prompt, size):
    status, data = _http(
        "https://api.openai.com/v1/images/generations",
        {"Authorization": f"Bearer {key}"},
        {"model": model, "prompt": prompt, "size": size},
    )
    if status != 200 or "_error" in data:
        return None, data
    d = (data.get("data") or [{}])[0]
    return d.get("b64_json") or d.get("url"), None


def generate_google(key, model, prompt, aspect_ratio, image_size):
    gen = {"responseModalities": ["IMAGE"]}
    imgcfg = {}
    if aspect_ratio:
        imgcfg["aspectRatio"] = aspect_ratio
    if image_size:
        imgcfg["imageSize"] = image_size
    if imgcfg:
        gen["imageConfig"] = imgcfg
    body = {"contents": [{"parts": [{"text": prompt}]}], "generationConfig": gen}
    status, data = _http(
        f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent",
        {"x-goog-api-key": key},
        body,
    )
    if status != 200 or "_error" in data:
        return None, data
    for c in data.get("candidates", []) or []:
        for part in c.get("content", {}).get("parts", []) or []:
            inline = part.get("inlineData") or part.get("inline_data")
            if inline and inline.get("data"):
                return inline["data"], None
    return None, {"_body": "no inline image in response"}


def generate_image(model, prompt, size=None, aspect_ratio=None, image_size=None):
    """Return (base64_or_url, error_dict)."""
    provider = detect_provider(model)
    if not provider:
        return None, {"_body": f"unknown provider for model {model!r}"}
    key = get_key(provider)
    if not key:
        return None, {
            "_body": (
                f"no key found for {provider!r}; set { '/'.join(KEY_NAMES[provider]) } "
                f"or run scripts/generate.py --setup ({CONFIG_FILE})"
            )
        }
    if provider == "openai":
        return generate_openai(key, model, prompt, size or "1024x1024")
    return generate_google(key, model, prompt, aspect_ratio or "1:1", image_size or "1K")


def main():
    if "--setup" in sys.argv[1:]:
        return cmd_setup()
    ap = argparse.ArgumentParser(description="Generate an image from a prompt (multi-provider)")
    ap.add_argument("prompt")
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--size", default=None, help="OpenAI size, e.g. 1024x1024, 1536x1024")
    ap.add_argument("--aspect-ratio", default=None, help="Google aspect, e.g. 1:1, 16:9, 3:4")
    ap.add_argument("--image-size", default=None, help="Google resolution, e.g. 1K, 2K, 4K")
    ap.add_argument("--out", default=os.path.expanduser("~/Downloads/image.png"))
    a = ap.parse_args()

    b64, err = generate_image(a.model, a.prompt, a.size, a.aspect_ratio, a.image_size)
    if err:
        print(f"generation failed: {err.get('_error', '')} {err.get('_body', '')}", file=sys.stderr)
        return 1

    out = os.path.expanduser(a.out)
    if str(b64).startswith("http"):
        print(f"url: {b64}")
        return 0
    os.makedirs(os.path.dirname(out) or ".", exist_ok=True)
    with open(out, "wb") as f:
        f.write(base64.b64decode(b64))
    print(f"saved: {out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
