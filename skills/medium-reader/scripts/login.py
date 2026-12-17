#!/usr/bin/env python3
"""One-time Medium login for the medium-reader skill.

Opens Google Chrome using an isolated profile (~/.config/agent-skills/medium-profile
or $MEDIUM_PROFILE_DIR). Sign into Medium normally; session cookies persist so
fetch.py and search.py work afterward.

Usage:
    python scripts/login.py            # open browser and wait for sign-in
    python scripts/login.py --status   # report whether the profile is logged in
"""
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _browser as B  # noqa: E402


def status() -> int:
    from patchright.sync_api import sync_playwright

    with sync_playwright() as p:
        ctx = B.launch(p, headless=False, offscreen=True)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        ok = B.is_authenticated(page)
        ctx.close()
    print("logged_in" if ok else "not_logged_in")
    return 0 if ok else 1


def login() -> int:
    from patchright.sync_api import Error as PWError
    from patchright.sync_api import sync_playwright

    os.makedirs(B.PROFILE_DIR, mode=0o700, exist_ok=True)
    os.chmod(B.PROFILE_DIR, 0o700)
    print(f"Opening a dedicated Chrome window (profile: {B.PROFILE_DIR}).")
    print("-> Sign into Medium in that window (using the account with your Medium membership).")
    print("-> Leave it on the signed-in homepage; login is detected automatically.\n")

    with sync_playwright() as p:
        ctx = B.launch(p, headless=False, offscreen=False)
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        page.goto("https://medium.com/m/signin", wait_until="domcontentloaded")
        B.wait_for_cloudflare(page, timeout_s=20, require_article=False)
        print("Waiting for sign-in (up to 8 minutes)...")
        logged = False
        closed = False
        for _ in range(160):
            try:
                pages = [pg for pg in ctx.pages if not pg.is_closed()]
                if not pages:
                    closed = True
                    break
                if B.has_session_cookies(ctx):
                    for pg in pages:
                        try:
                            url = pg.url
                        except PWError:
                            continue
                        off_signin = "signin" not in url and "callback" not in url and "/m/" not in url
                        if off_signin and "medium.com" in url and B.dom_signed_in(pg):
                            logged = True
                            break
                    if logged:
                        break
            except PWError:
                pass
            time.sleep(3)
        if logged:
            time.sleep(2)
            print("\nLogged in. Session saved; fetch.py and search.py are ready.")
        elif closed:
            print("\nBrowser window closed before sign-in completed. Re-run and stay on the signed-in homepage.")
        else:
            print("\nTimed out waiting for sign-in after 8 minutes. Re-run when ready.")
        try:
            ctx.close()
        except PWError:
            pass
    return 0 if logged else 1


if __name__ == "__main__":
    sys.exit(status() if "--status" in sys.argv else login())
