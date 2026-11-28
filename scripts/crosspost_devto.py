"""Cross-post the latest blog article to Dev.to.

Picks the single newest post (by filename date prefix), builds a Dev.to article
payload with a canonical URL pointing back to the blog, and POSTs it.

Non-fatal: any failure prints a warning and the pipeline keeps going.

Enable by setting DEVTO_API_KEY. Without it the script exits as a no-op.

Env vars:
  DEVTO_API_KEY           — your Dev.to API key (required to post)
  DEVTO_PUBLISH           — "1" to publish immediately, "0" to save as draft (default: "0")
  DEVTO_STATE_FILE        — path to the "already posted" record (default: scripts/.devto_posted.json)
  BLOG_SITE               — overrides https://blog.shadrakbessanh.me
  DEVTO_DISABLE           — "1" to skip even if DEVTO_API_KEY is set
"""

from __future__ import annotations

import json
import os
import pathlib
import re
import sys
import urllib.request
from datetime import datetime, timezone

REPO_ROOT = pathlib.Path(__file__).resolve().parent.parent
POSTS_DIR = REPO_ROOT / "web" / "src" / "content" / "posts"
STATE_PATH = pathlib.Path(
    os.environ.get("DEVTO_STATE_FILE", REPO_ROOT / "scripts" / ".devto_posted.json")
)
SITE = os.environ.get("BLOG_SITE", "https://blog.shadrakbessanh.me").rstrip("/")
DEVTO_ENDPOINT = "https://dev.to/api/articles"
USER_AGENT = "blog-shadrakbessanh-crosspost/1.0"
TIMEOUT = 20


def log(msg: str) -> None:
    ts = datetime.now(timezone.utc).strftime("%H:%M:%S")
    print(f"[crosspost-devto {ts}] {msg}", flush=True)


def load_state() -> dict:
    if STATE_PATH.exists():
        try:
            return json.loads(STATE_PATH.read_text(encoding="utf-8"))
        except Exception:
            return {}
    return {}


def save_state(state: dict) -> None:
    STATE_PATH.parent.mkdir(parents=True, exist_ok=True)
    STATE_PATH.write_text(json.dumps(state, indent=2), encoding="utf-8")


def parse_frontmatter(text: str) -> tuple[dict, str]:
    """Minimal YAML-ish frontmatter parser (handles the shapes our pipeline emits)."""
    if not text.startswith("---"):
        return {}, text
    end = text.find("\n---", 3)
    if end == -1:
        return {}, text
    header = text[3:end].strip()
    body = text[end + 4 :].lstrip("\n")

    data: dict = {}
    current_key: str | None = None
    for line in header.splitlines():
        if not line.strip():
            continue
        if line.startswith("  - ") and current_key:
            data.setdefault(current_key, []).append(line[4:].strip().strip("'\""))
            continue
        m = re.match(r"^([A-Za-z0-9_]+)\s*:\s*(.*)$", line)
        if not m:
            continue
        key, value = m.group(1), m.group(2).strip()
        current_key = key
        if value == "":
            continue
        # Inline list?
        if value.startswith("[") and value.endswith("]"):
            inner = value[1:-1].strip()
            if not inner:
                data[key] = []
            else:
                data[key] = [v.strip().strip("'\"") for v in inner.split(",")]
        else:
            data[key] = value.strip().strip("'\"")
    return data, body


def pick_newest_post() -> pathlib.Path | None:
    if not POSTS_DIR.exists():
        return None
    candidates = sorted(POSTS_DIR.glob("*.md"))
    if not candidates:
        return None
    # Filenames are YYYY-MM-DD-<slug>.md — lexical sort = date sort.
    return candidates[-1]


def build_payload(front: dict, body: str, slug: str) -> dict:
    title = front.get("blog_title") or front.get("title") or slug
    tags_raw = front.get("tags") or []
    if isinstance(tags_raw, str):
        tags_raw = [tags_raw]
    tags = []
    for t in tags_raw:
        clean = re.sub(r"[^a-zA-Z0-9]+", "", str(t).split(":")[-1]).lower()
        if clean and clean not in tags:
            tags.append(clean)
        if len(tags) >= 4:
            break

    canonical = f"{SITE}/{slug}"
    excerpt = front.get("blog_excerpt") or front.get("tldr") or ""

    # Prefix the body with a short intro pointing at the source, and append a
    # footer linking back for canonical clarity.
    footer = (
        f"\n\n---\n\n"
        f"*Originally published at [{canonical}]({canonical}). "
        f"Written by [Shadrak Bessanh]({SITE}/about).*"
    )
    content = (excerpt + "\n\n" if excerpt else "") + body + footer

    return {
        "article": {
            "title": title[:128],
            "published": os.environ.get("DEVTO_PUBLISH") == "1",
            "body_markdown": content,
            "tags": tags,
            "canonical_url": canonical,
            "description": excerpt[:200] if excerpt else None,
        }
    }


def post_devto(api_key: str, payload: dict) -> tuple[int, str]:
    body = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(
        DEVTO_ENDPOINT,
        data=body,
        method="POST",
        headers={
            "Content-Type": "application/json",
            "api-key": api_key,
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


def main() -> int:
    if os.environ.get("DEVTO_DISABLE") == "1":
        log("disabled via DEVTO_DISABLE=1")
        return 0

    api_key = os.environ.get("DEVTO_API_KEY", "").strip()
    if not api_key:
        log("DEVTO_API_KEY not set — skipping (set it to enable cross-posting)")
        return 0

    newest = pick_newest_post()
    if newest is None:
        log("no posts found — nothing to cross-post")
        return 0

    slug = newest.stem.replace(".", "")
    state = load_state()
    if slug in state:
        log(f"{slug} already posted on {state[slug]} — skipping")
        return 0

    try:
        raw = newest.read_text(encoding="utf-8")
    except OSError as e:
        log(f"failed to read {newest.name}: {e}")
        return 0

    front, body = parse_frontmatter(raw)
    payload = build_payload(front, body, slug)

    status, resp = post_devto(api_key, payload)
    if status in (200, 201):
        try:
            data = json.loads(resp)
            url = data.get("url") or data.get("canonical_url") or "unknown"
        except Exception:
            url = "unknown"
        log(f"Dev.to OK ({status}) — {url}")
        state[slug] = datetime.now(timezone.utc).isoformat()
        save_state(state)
    else:
        log(f"Dev.to FAILED status={status} body={resp[:300]}")

    return 0


if __name__ == "__main__":
    sys.exit(main())
