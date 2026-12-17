#!/usr/bin/env python3
"""Fetch a Medium article (including member-only) as clean Markdown.

Usage:
    python scripts/fetch.py <url> [--out FILE] [--html] [--no-images] [--keep-open]

Exit codes:
    0  success
    2  not logged in (run scripts/login.py) OR article still paywalled
    3  navigation / Cloudflare / content-extraction error
"""
import argparse
import os
import re
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _browser as B  # noqa: E402


def _clean_markdown(md: str, title: str) -> str:
    md = re.sub(r"[ \t]+\n", "\n", md)
    md = re.sub(r"\n{3,}", "\n\n", md)
    junk = re.compile(
        r"^\s*(Follow|Share|Listen|Sign up|Sign in|Open in app|"
        r"Member-only story|Press enter or click.*|"
        r"·|\d+\s*min read|\d+\s*(?:min|minute|hour|day|week|month|year)s?\s+ago|"
        r"--\s*)\s*$",
        re.I,
    )
    lines = []
    for ln in md.split("\n"):
        if junk.match(ln):
            continue
        if "source=post_page---byline" in ln:
            continue
        lines.append(ln)
    md = "\n".join(lines).strip()
    md = re.sub(r"^#+\s+" + re.escape(title) + r"\s*\n+", "", md, count=1)
    md = re.sub(r"\A#+\s+.+?\n+", "", md, count=1)
    return md.strip() + "\n"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("url")
    ap.add_argument("--out", help="write markdown to this file instead of stdout")
    ap.add_argument("--html", action="store_true", help="also dump raw article HTML next to --out")
    ap.add_argument("--no-images", action="store_true", help="strip images")
    ap.add_argument("--keep-open", action="store_true", help="don't close browser (debug)")
    ap.add_argument("--headless", action="store_true", help="try headless (usually blocked by Cloudflare)")
    args = ap.parse_args()

    if not os.path.isdir(B.PROFILE_DIR):
        print(f"ERROR: no Medium profile found at {B.PROFILE_DIR}. Run: python scripts/login.py", file=sys.stderr)
        return 2

    from bs4 import BeautifulSoup
    from markdownify import markdownify as md
    from patchright.sync_api import sync_playwright

    with sync_playwright() as p:
        ctx = B.launch(p, headless=args.headless)
        if not B.has_session_cookies(ctx):
            print("ERROR: profile is not logged into Medium. Run: python scripts/login.py", file=sys.stderr)
            ctx.close()
            return 2

        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        try:
            page.goto(args.url, wait_until="domcontentloaded", timeout=45000)
        except Exception as e:
            print(f"ERROR: navigation failed: {e}", file=sys.stderr)
            ctx.close()
            return 3

        if not B.wait_for_cloudflare(page, timeout_s=35, require_article=True):
            print(
                "ERROR: Cloudflare challenge did not clear (stuck on 'Just a moment'). "
                "Retry without --headless.",
                file=sys.stderr,
            )
            ctx.close()
            return 3

        try:
            for _ in range(10):
                page.mouse.wheel(0, 4000)
                page.wait_for_timeout(200)
            page.evaluate("window.scrollTo(0, 0)")
            page.wait_for_timeout(400)
        except Exception:
            pass

        meta = page.evaluate(
            """() => {
                const out = {};
                const ld = document.querySelector('script[type="application/ld+json"]');
                if (ld) { try { out.ld = JSON.parse(ld.textContent); } catch(e){} }
                const g = (s,a='content') => { const e=document.querySelector(s); return e?e.getAttribute(a):null; };
                out.title = g('meta[property="og:title"]') || document.title;
                out.author = g('meta[name="author"]');
                out.published = g('meta[property="article:published_time"]');
                out.url = g('meta[property="og:url"]') || location.href;
                out.paywalled = !!document.querySelector('[data-test-id="paywall"], .meteredContent');
                out.locked = /create an account to read the full story|sign up to read the full|member-only access to this story/i.test(document.body.innerText);
                const art = document.querySelector('article');
                out.articleHTML = art ? art.innerHTML : null;
                out.bodyTextLen = art ? art.innerText.length : 0;
                return out;
            }"""
        )
        if not args.keep_open:
            ctx.close()

    if not meta.get("articleHTML"):
        print("ERROR: could not locate article content.", file=sys.stderr)
        return 3

    ld = meta.get("ld") or {}
    title = (ld.get("headline") or meta.get("title") or "Untitled").strip()
    author = meta.get("author")
    a = ld.get("author")
    if not author and isinstance(a, dict):
        author = a.get("name")
    if not author and isinstance(a, list) and a:
        author = a[0].get("name")
    published = (ld.get("datePublished") or meta.get("published") or "")[:10]

    if meta.get("locked"):
        print(
            "ERROR: article is locked — Medium served the member paywall, so the profile "
            "is logged out or lacks membership. Run: python scripts/login.py",
            file=sys.stderr,
        )
        return 2

    soup = BeautifulSoup(meta["articleHTML"], "lxml")
    for sel in ["nav", "footer", "button", "[role=button]", "[data-testid=audioPlayButton]"]:
        for el in soup.select(sel):
            el.decompose()
    for img in soup.find_all("img"):
        srcset = img.get("srcset")
        if srcset:
            best = srcset.split(",")[-1].strip().split(" ")[0]
            if best:
                img["src"] = best

    body_md = md(str(soup), heading_style="ATX", strip=(["img"] if args.no_images else []))
    body_md = _clean_markdown(body_md, title)

    header = [f"# {title}", ""]
    sub = []
    if author:
        sub.append(f"**{author}**")
    if published:
        sub.append(published)
    if sub:
        header.append(" · ".join(sub))
    header.append(f"\n[Original]({meta.get('url', args.url)})\n")
    output = "\n".join(header) + "\n" + body_md

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(output)
        if args.html:
            with open(args.out + ".html", "w", encoding="utf-8") as f:
                f.write(meta["articleHTML"])
        print(f"wrote {len(output)} chars ({meta.get('bodyTextLen', 0)} body) -> {args.out}")
    else:
        sys.stdout.write(output)
    return 0


if __name__ == "__main__":
    sys.exit(main())
