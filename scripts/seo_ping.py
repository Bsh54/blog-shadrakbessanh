"""SEO ping — notifies search engines that the blog has fresh URLs.

Runs AFTER sync_content.py in the daily pipeline (Step 8). Idempotent and
non-fatal: any network failure prints a warning but never breaks the build.

What it does:
  1. Reads the Astro content collection to list every current post URL.
  2. Submits the URL batch to IndexNow (Bing + Yandex, no OAuth).
  3. Pings Google and Bing with the sitemap URL (legacy, still works).

IndexNow key file must exist at web/public/<key>.txt (one line = the key).
The key is a stable 32-hex string — generated once, committed to the repo.

Env vars (all optional):
  INDEXNOW_KEY            — overrides the key file content
  INDEXNOW_KEY_LOCATION   — overrides https://<host>/<key>.txt
  BLOG_SITE               — overrides https://blog.shadrakbessanh.me
  SEO_PING_DISABLE        — set to "1" to skip (useful for local dev)
"""

from __future__ import annotations

import json
import os
import pathlib
import sys
import urllib.parse
import urllib.request
from datetime import datetime, timezone
from typing import Iterable

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
POSTS_DIR = REPO_ROOT / "web" / "src" / "content" / "posts"
PUBLIC_DIR = REPO_ROOT / "web" / "public"

SITE = os.environ.get("BLOG_SITE", "https://blog.shadrakbessanh.me").rstrip("/")
HOST = urllib.parse.urlparse(SITE).netloc
SITEMAP_URL = f"{SITE}/sitemap-index.xml"
INDEXNOW_ENDPOINT = "https://api.indexnow.org/IndexNow"
USER_AGENT = "blog-shadrakbessanh-seo-ping/1.0"
TIMEOUT = 15


def log(msg: str) -> None:
    ts = datetime.now(timezone.utc).strftime("%H:%M:%S")
    print(f"[seo-ping {ts}] {msg}", flush=True)


def load_indexnow_key() -> tuple[str | None, str | None]:
    """Return (key, key_location). key_location is the public URL of the key file."""
    env_key = os.environ.get("INDEXNOW_KEY", "").strip()
    env_loc = os.environ.get("INDEXNOW_KEY_LOCATION", "").strip()

    if env_key:
        location = env_loc or f"{SITE}/{env_key}.txt"
        return env_key, location

    # Look for any *.txt file in public/ whose stem looks like an IndexNow key
    # (8-128 hex chars). Falls back to the first candidate found.
    for candidate in sorted(PUBLIC_DIR.glob("*.txt")):
        stem = candidate.stem
        if 8 <= len(stem) <= 128 and all(c in "0123456789abcdefABCDEF" for c in stem):
            try:
                content = candidate.read_text(encoding="utf-8").strip()
            except OSError:
                continue
            if content == stem:
                location = env_loc or f"{SITE}/{candidate.name}"
                return stem, location

    return None, None


def collect_post_urls() -> list[str]:
    """Return absolute URLs for every post in the Astro collection.

    Mirrors Astro's slug derivation: file stem with dots stripped (Astro IDs
    strip the dots from arXiv IDs, e.g. 2611.26514v1 → 261126514v1).
    """
    urls: list[str] = [SITE + "/"]
    if not POSTS_DIR.exists():
        return urls
    for md in sorted(POSTS_DIR.glob("*.md")):
        slug = md.stem.replace(".", "")
        urls.append(f"{SITE}/{slug}")
    return urls


def post_json(url: str, payload: dict) -> tuple[int, str]:
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        url,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json; charset=utf-8",
            "User-Agent": USER_AGENT,
        },
    )
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode("utf-8", errors="replace") if e.fp else str(e)
    except Exception as e:
        return 0, str(e)


def get_url(url: str) -> tuple[int, str]:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
    try:
        with urllib.request.urlopen(req, timeout=TIMEOUT) as resp:
            return resp.status, resp.read().decode("utf-8", errors="replace")[:200]
    except urllib.error.HTTPError as e:
        return e.code, str(e)
    except Exception as e:
        return 0, str(e)


def submit_indexnow(urls: Iterable[str], key: str, key_location: str) -> None:
    url_list = list(urls)
    if not url_list:
        log("IndexNow: no URLs to submit, skipping")
        return
    # IndexNow caps at 10 000 URLs per request; we are nowhere near that.
    payload = {
        "host": HOST,
        "key": key,
        "keyLocation": key_location,
        "urlList": url_list,
    }
    status, body = post_json(INDEXNOW_ENDPOINT, payload)
    if status in (200, 202):
        log(f"IndexNow OK ({status}) — {len(url_list)} URLs submitted")
    else:
        log(f"IndexNow FAILED status={status} body={body[:300]}")


def ping_sitemap() -> None:
    encoded = urllib.parse.quote(SITEMAP_URL, safe="")
    for name, url in (
        ("Google", f"https://www.google.com/ping?sitemap={encoded}"),
        ("Bing", f"https://www.bing.com/ping?sitemap={encoded}"),
    ):
        status, body = get_url(url)
        if status == 200:
            log(f"{name} sitemap ping OK")
        else:
            log(f"{name} sitemap ping status={status} body={body}")


def main() -> int:
    if os.environ.get("SEO_PING_DISABLE") == "1":
        log("disabled via SEO_PING_DISABLE=1")
        return 0

    urls = collect_post_urls()
    log(f"collected {len(urls)} URLs")

    key, key_location = load_indexnow_key()
    if key and key_location:
        log(f"IndexNow key loaded (location: {key_location})")
        submit_indexnow(urls, key, key_location)
    else:
        log("IndexNow key NOT found — skipping IndexNow submission")
        log("  (generate one with: python -c \"import secrets; print(secrets.token_hex(16))\")")
        log(f"  then save as web/public/<key>.txt containing the key itself")

    ping_sitemap()
    log("done")
    return 0


if __name__ == "__main__":
    sys.exit(main())
