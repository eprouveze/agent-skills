"""Shared browser launch and session helpers for the medium-reader skill.

Uses patchright + real Google Chrome (channel="chrome") in headed mode so
Cloudflare's challenge clears cleanly and cf_clearance remains valid across
login, search, and fetch runs.

Profile location defaults to ~/.config/agent-skills/medium-profile and can be
overridden with MEDIUM_PROFILE_DIR.
"""
import os
import time

DEFAULT_PROFILE_DIR = os.path.expanduser("~/.config/agent-skills/medium-profile")
PROFILE_DIR = os.path.expanduser(os.environ.get("MEDIUM_PROFILE_DIR", DEFAULT_PROFILE_DIR))


def launch(p, headless=False, offscreen=True):
    os.makedirs(PROFILE_DIR, mode=0o700, exist_ok=True)
    args = ["--window-size=1280,900"]
    win_pos = os.environ.get("MEDIUM_WINDOW_POS", "").strip()
    if offscreen and win_pos:
        args.append(f"--window-position={win_pos}")
    try:
        return p.chromium.launch_persistent_context(
            PROFILE_DIR,
            channel="chrome",
            headless=headless,
            no_viewport=True,
            ignore_default_args=["--no-sandbox", "--enable-automation"],
            args=args,
        )
    except Exception as e:  # noqa: BLE001
        m = str(e).lower()
        if (
            "singletonlock" in m
            or "process_singleton" in m
            or "processsingleton" in m
            or "already in use" in m
            or "user data directory" in m
            or "failed to start" in m
        ):
            raise SystemExit(
                f"medium-reader: browser profile ({PROFILE_DIR}) is already in use by another run. "
                f"Close the active window and retry (or remove {PROFILE_DIR}/Singleton* if no Chrome process is running)."
            ) from e
        if "executable doesn't exist" in m or "channel" in m or "no such file" in m:
            raise SystemExit(
                "medium-reader: could not find Google Chrome. This skill needs the real "
                "Chrome browser (Cloudflare flags bundled Chromium). Install it from "
                "https://www.google.com/chrome/ and retry."
            ) from e
        raise


def has_session_cookies(ctx) -> bool:
    """Check whether Medium session cookies are present (necessary, not sufficient)."""
    return any(
        c["name"] in ("sid", "uid") and c.get("value")
        for c in ctx.cookies()
        if "medium.com" in c.get("domain", "")
    )


_SIGNED_OUT_JS = """() => {
    const els = [...document.querySelectorAll('a,button')];
    const norm = e => (e.innerText || e.textContent || '').trim().toLowerCase();
    return els.some(e => {
        const t = norm(e);
        return t === 'sign in' || t === 'sign up' || t === 'get started';
    });
}"""


def dom_signed_in(page) -> bool:
    """Non-navigating check of the current page's nav controls."""
    try:
        return not page.evaluate(_SIGNED_OUT_JS)
    except Exception:
        return False


def is_authenticated(page) -> bool:
    """Navigate to Medium's homepage and verify signed-in navigation state."""
    try:
        page.goto("https://medium.com/", wait_until="domcontentloaded", timeout=45000)
    except Exception:
        return False
    wait_for_cloudflare(page, timeout_s=25, require_article=False)
    page.wait_for_timeout(1200)
    return dom_signed_in(page)


def wait_for_cloudflare(page, timeout_s=30, require_article=True) -> bool:
    """Wait until Cloudflare's interstitial clears."""
    for _ in range(timeout_s):
        try:
            title = page.title()
            passed = "just a moment" not in title.lower() and "moment" not in title.lower()
            if passed and (not require_article or page.query_selector("article")):
                return True
        except Exception:  # noqa: BLE001
            pass
        time.sleep(1)
    try:
        return "just a moment" not in page.title().lower()
    except Exception:  # noqa: BLE001
        return False
