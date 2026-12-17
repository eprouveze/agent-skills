#!/usr/bin/env python3
"""Search Medium and return a ranked list of articles.

Pairs with fetch.py: search to find URLs, then fetch.py <url> to read full text.

Usage:
    python scripts/search.py "<query>" [--limit N] [--json] [--out FILE]

Exit codes:
    0  success
    2  not logged in (run scripts/login.py)
    3  navigation / Cloudflare / extraction error
"""
import argparse
import json
import os
import re
import sys
from urllib.parse import quote

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import _browser as B  # noqa: E402

_EXTRACT_JS = r"""(limit) => {
  const isArt = h => /\/[^\/]+-[0-9a-f]{10,}(\?|$)/.test(h || '');
  const anchors = [...document.querySelectorAll('a[href]')]
    .filter(a => isArt(a.getAttribute('href')));
  const out = [], seen = new Set();
  for (const a of anchors) {
    const url = a.href.split('?')[0];
    let card = a;
    for (let i = 0; i < 7 && card.parentElement; i++) {
      card = card.parentElement;
      if (card.querySelector('h2, h3')) break;
    }
    const h = card.querySelector('h2, h3');
    if (!h) continue;
    const title = (h.innerText || '').trim();
    if (!title) continue;
    const key = title.toLowerCase().replace(/\s+/g, ' ');
    if (seen.has(key)) continue;
    seen.add(key);

    let snippet = '';
    const sub = card.querySelector('h4, p');
    if (sub) snippet = (sub.innerText || '').trim();
    if (!snippet) {
      const ct = (card.innerText || '').replace(/\s+/g, ' ').trim();
      snippet = ct.replace(title, '').trim();
    }

    const links = [...card.querySelectorAll('a[href]')]
      .map(x => ({ t: (x.innerText || '').trim(), h: x.getAttribute('href') || '' }))
      .filter(l => l.t && !isArt(l.h) && /^\/@|^\/[a-z0-9-]+$|medium\.com/i.test(l.h));
    const byline = links.length ? links[0].t : '';

    const member = !!card.querySelector('[aria-label*="ember-only" i]') ||
                   /member-only/i.test(card.innerText || '');

    out.push({ title, url, snippet: snippet.slice(0, 240), byline, memberOnly: member });
    if (out.length >= limit) break;
  }
  return out;
}"""


def _author_from_url(url: str) -> str:
    m = re.search(r"//([^.]+)\.medium\.com/", url)
    if m and m.group(1) not in ("www",):
        return m.group(1)
    m = re.search(r"medium\.com/(@[^/]+)/", url)
    if m:
        return m.group(1)
    m = re.search(r"medium\.com/([^/@][^/]+)/", url)
    if m:
        return m.group(1)
    return ""


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("query")
    ap.add_argument("--limit", type=int, default=15)
    ap.add_argument("--json", action="store_true", help="emit JSON instead of Markdown")
    ap.add_argument("--out", help="write to file instead of stdout")
    ap.add_argument("--headless", action="store_true")
    args = ap.parse_args()

    if not os.path.isdir(B.PROFILE_DIR):
        print(f"ERROR: no Medium profile found at {B.PROFILE_DIR}. Run: python scripts/login.py", file=sys.stderr)
        return 2

    from patchright.sync_api import sync_playwright

    with sync_playwright() as p:
        ctx = B.launch(p, headless=args.headless)
        if not B.has_session_cookies(ctx):
            print("ERROR: profile not logged into Medium. Run: python scripts/login.py", file=sys.stderr)
            ctx.close()
            return 2
        page = ctx.pages[0] if ctx.pages else ctx.new_page()
        url = "https://medium.com/search?q=" + quote(args.query)
        try:
            page.goto(url, wait_until="domcontentloaded", timeout=45000)
        except Exception as e:
            print(f"ERROR: navigation failed: {e}", file=sys.stderr)
            ctx.close()
            return 3
        if not B.wait_for_cloudflare(page, timeout_s=35, require_article=False):
            print("ERROR: Cloudflare did not clear (retry without --headless).", file=sys.stderr)
            ctx.close()
            return 3
        page.wait_for_timeout(1500)
        scrolls = max(3, (args.limit // 10) + 3)
        for _ in range(scrolls):
            page.mouse.wheel(0, 5000)
            page.wait_for_timeout(600)
        try:
            results = page.evaluate(_EXTRACT_JS, args.limit)
        except Exception as e:
            print(f"ERROR: extraction failed: {e}", file=sys.stderr)
            ctx.close()
            return 3
        ctx.close()

    for r in results:
        if not r.get("byline"):
            r["byline"] = _author_from_url(r["url"])

    if args.json:
        output = json.dumps({"query": args.query, "count": len(results), "results": results}, ensure_ascii=False, indent=2)
    else:
        lines = [f'# Medium search: "{args.query}"  ({len(results)} results)', ""]
        for i, r in enumerate(results, 1):
            tag = " [member]" if r.get("memberOnly") else ""
            meta = r.get("byline") or ""
            lines.append(f"{i}. **{r['title']}**{tag}")
            if meta:
                lines.append(f"   _{meta}_")
            if r.get("snippet"):
                lines.append(f"   {r['snippet']}")
            lines.append(f"   {r['url']}")
            lines.append("")
        output = "\n".join(lines)

    if args.out:
        with open(args.out, "w", encoding="utf-8") as f:
            f.write(output + "\n")
        print(f"wrote {len(results)} results -> {args.out}")
    else:
        sys.stdout.write(output + "\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
