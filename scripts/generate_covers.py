#!/usr/bin/env python
"""Generate an editorial cover image for each blog post.

For every markdown post in web/src/content/posts/ that has no `cover_image`
in its front matter, build an English image prompt from the post's title,
tags and summary, call the RemakeFace gateway (Nano Banana Pro by default),
crop/resize the result to 1200x800 webp under web/public/covers/<slug>.webp
and write `cover_image: /covers/<slug>.webp` into the front matter.

Idempotent: a post whose cover file already exists is skipped, and the
front matter is only written when the field is missing.
"""
from __future__ import annotations

import argparse
import base64
import io
import json
import os
import re
import sys
import time
import urllib.error
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
POSTS_DIR = REPO_ROOT / "web" / "src" / "content" / "posts"
COVERS_DIR = REPO_ROOT / "web" / "public" / "covers"

DEFAULT_BASE_URL = os.getenv("COVER_IMAGE_BASE_URL", "http://127.0.0.1:8611")
DEFAULT_MODEL = os.getenv("COVER_IMAGE_MODEL", "banana_pro")
DEFAULT_TOKEN_FILE = os.getenv("COVER_IMAGE_TOKEN_FILE", "~/.secrets/images.token")
TARGET_SIZE = (1200, 800)  # 3:2
REQUEST_SIZE = "1152x896"  # 9:7-ish, gateway maps it to a landscape ratio

FRONT_MATTER_RE = re.compile(r"\A---\n(.*?)\n---\n", re.DOTALL)

# Tag -> short visual theme. Keeps the prompt grounded in the post's topic
# instead of relying on the raw tag slug.
TAG_THEMES = {
    "rag": "retrieval-augmented generation, documents flowing into a glowing answer",
    "retrieval": "search and retrieval, documents flowing into a glowing answer",
    "information-retrieval": "search and retrieval, documents flowing into a glowing answer",
    "search": "search and retrieval, documents flowing into a glowing answer",
    "agents": "autonomous agents, small robots coordinating tasks",
    "agent": "autonomous agents, small robots coordinating tasks",
    "multi-agent": "autonomous agents, small robots coordinating tasks",
    "speech": "speech and voice, sound waves and waveforms",
    "audio": "speech and voice, sound waves and waveforms",
    "asr": "speech recognition, sound waves turning into text",
    "vision": "computer vision, images and visual perception",
    "multimodal": "multimodal AI, text, image and sound together",
    "safety": "AI safety and alignment, balance and guardrails",
    "alignment": "AI safety and alignment, balance and guardrails",
    "eff": "efficient AI, compact models and speed",
    "efficiency": "efficient AI, compact models and speed",
    "quantization": "efficient AI, compact models and speed",
    "did": "digital identity, a credential and a fingerprint",
    "digital-identity": "digital identity, a credential and a fingerprint",
    "identity": "digital identity, a credential and a fingerprint",
    "llm": "large language models, a glowing neural network",
    "large-language-models": "large language models, a glowing neural network",
    "reason": "reasoning, a maze of connected ideas",
    "reasoning": "reasoning, a maze of connected ideas",
    "code": "code and programming, abstract syntax and brackets",
    "coding": "code and programming, abstract syntax and brackets",
    "impact": "social impact, people and community",
    "africa": "Africa, a stylized map of the continent",
    "benin": "Benin, a stylized map of West Africa",
    "fon": "African languages, woven threads of speech",
    "nawiri": "African languages, woven threads of speech",
    "afr-ai": "AI for Africa, a stylized map of the continent",
    "nlp-lr": "low-resource languages, many scripts and alphabets",
    "low-resource": "low-resource languages, many scripts and alphabets",
    "african-languages-nlp": "African languages, woven threads of speech",
    "african languages nlp": "African languages, woven threads of speech",
    "multilingual": "multilingual AI, many scripts and alphabets",
    "nlp": "natural language processing, text and meaning",
    "translation": "translation, two languages bridging",
    "fintech": "fintech, mobile money and trust",
    "blockchain": "blockchain, linked blocks and trust",
    "about": "a writer and engineer, a calm portrait scene",
}

STYLE = (
    "Minimal editorial illustration, absolutely no text, no letters, no words, "
    "no numbers, no labels, no captions, no watermark. Warm paper tones, "
    "indigo accents, flat modern vector style, generous negative space, "
    "clean composition, subtle grain."
)


def parse_front_matter(raw: str) -> tuple[str, str]:
    m = FRONT_MATTER_RE.match(raw)
    if not m:
        return "", raw
    return m.group(1), raw[m.end():]


def fm_value(block: str, key: str) -> str:
    for line in block.splitlines():
        if line.startswith(f"{key}:"):
            val = line.split(":", 1)[1].strip()
            if len(val) >= 2 and val[0] == val[-1] and val[0] in "\"'":
                val = val[1:-1]
            return val
    return ""


def fm_tags(block: str) -> list[str]:
    raw = fm_value(block, "tags")
    if not raw:
        return []
    try:
        parsed = json.loads(raw)
        if isinstance(parsed, list):
            return [str(t) for t in parsed]
    except Exception:
        pass
    inner = raw.strip("[]")
    return [t.strip().strip("\"'") for t in inner.split(",") if t.strip()]


def normalize_tag(tag: str) -> str:
    tag = re.sub(r"^(query|keyword):", "", tag.strip().lower())
    return tag.strip()


def build_prompt(title: str, tags: list[str], summary: str) -> str:
    theme = ""
    for tag in tags:
        theme = TAG_THEMES.get(normalize_tag(tag), "")
        if theme:
            break
    if not theme:
        theme = "abstract AI research, connected ideas and data"
    subject = f"Scene: {theme}."
    if summary:
        subject += f" Context: {summary[:220].strip()}."
    return f"{subject} {STYLE}"


def token() -> str:
    env_token = os.getenv("COVER_IMAGE_TOKEN", "").strip()
    if env_token:
        return env_token
    path = Path(os.path.expanduser(DEFAULT_TOKEN_FILE))
    return path.read_text(encoding="utf-8").strip()


def generate_image(prompt: str, *, base_url: str, model: str, api_token: str,
                   timeout: int = 300) -> bytes:
    body = json.dumps({
        "model": model,
        "prompt": prompt,
        "size": REQUEST_SIZE,
        "n": 1,
        "response_format": "b64_json",
    }).encode("utf-8")
    req = urllib.request.Request(
        f"{base_url.rstrip('/')}/v1/images/generations",
        data=body,
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_token}",
            # Cloudflare in front of the gateway rejects Python-urllib's
            # default User-Agent with a 403; send a plain one.
            "User-Agent": "blog-covers/1.0",
        },
    )
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        data = json.loads(resp.read())
    item = data["data"][0]
    if item.get("b64_json"):
        return base64.b64decode(item["b64_json"])
    url = item.get("url")
    if not url:
        raise RuntimeError("gateway returned neither b64_json nor url")
    with urllib.request.urlopen(url, timeout=timeout) as resp:
        return resp.read()


def to_webp(raw: bytes, out_path: Path) -> None:
    from PIL import Image

    im = Image.open(io.BytesIO(raw)).convert("RGB")
    w, h = im.size
    target_ratio = TARGET_SIZE[0] / TARGET_SIZE[1]
    ratio = w / h
    if ratio > target_ratio:
        new_w = int(h * target_ratio)
        left = (w - new_w) // 2
        im = im.crop((left, 0, left + new_w, h))
    elif ratio < target_ratio:
        new_h = int(w / target_ratio)
        top = (h - new_h) // 2
        im = im.crop((0, top, w, top + new_h))
    im = im.resize(TARGET_SIZE, Image.LANCZOS)
    out_path.parent.mkdir(parents=True, exist_ok=True)
    im.save(out_path, "WEBP", quality=82, method=6)


def write_cover_field(raw: str, cover_value: str) -> str:
    m = FRONT_MATTER_RE.match(raw)
    if not m:
        return raw
    block = m.group(1)
    if re.search(r"^cover_image:", block, flags=re.M):
        return raw
    new_block = block.rstrip("\n") + f"\ncover_image: {cover_value}"
    return f"---\n{new_block}\n---\n" + raw[m.end():]


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate blog post cover images")
    ap.add_argument("--base-url", default=DEFAULT_BASE_URL)
    ap.add_argument("--model", default=DEFAULT_MODEL)
    ap.add_argument("--token-file", default=DEFAULT_TOKEN_FILE)
    ap.add_argument("--token", default="", help="API token (overrides env and file)")
    ap.add_argument("--limit", type=int, default=0, help="max posts to process (0 = all)")
    ap.add_argument("--only", default="", help="comma separated post slugs to process")
    ap.add_argument("--force", action="store_true", help="regenerate existing covers")
    ap.add_argument("--dry-run", action="store_true")
    args = ap.parse_args()

    if not POSTS_DIR.exists():
        print(f"[covers] missing posts dir: {POSTS_DIR}", file=sys.stderr)
        return 1

    if args.token:
        os.environ["COVER_IMAGE_TOKEN"] = args.token
    api_token = token() if not args.dry_run else ""
    only = {s.strip() for s in args.only.split(",") if s.strip()}
    posts = sorted(POSTS_DIR.glob("*.md"))
    done = 0
    skipped = 0
    failed = 0

    for md in posts:
        slug = md.stem
        if only and slug not in only:
            continue
        raw = md.read_text(encoding="utf-8")
        block, _ = parse_front_matter(raw)
        existing = fm_value(block, "cover_image")
        out_name = f"{slug}.webp"
        out_path = COVERS_DIR / out_name
        if existing and out_path.exists() and not args.force:
            skipped += 1
            continue
        if args.limit and done >= args.limit:
            break

        title = fm_value(block, "title") or fm_value(block, "blog_title") or slug
        summary = fm_value(block, "tldr") or fm_value(block, "blog_excerpt") or ""
        prompt = build_prompt(title, fm_tags(block), summary)
        if args.dry_run:
            print(f"[covers][dry] {slug}: {prompt[:140]}")
            done += 1
            continue

        t0 = time.monotonic()
        try:
            img = generate_image(prompt, base_url=args.base_url, model=args.model,
                                 api_token=api_token)
            to_webp(img, out_path)
            updated = write_cover_field(raw, f"/covers/{out_name}")
            if updated != raw:
                md.write_text(updated, encoding="utf-8")
            done += 1
            print(f"[covers] {slug} -> {out_name} ({time.monotonic() - t0:.0f}s)", flush=True)
        except Exception as exc:  # keep going: one failure must not stop the batch
            failed += 1
            print(f"[covers][WARN] {slug}: {exc}", flush=True)

    print(f"[covers] done={done} skipped={skipped} failed={failed} dir={COVERS_DIR}")
    return 0 if failed == 0 or done else 1


if __name__ == "__main__":
    sys.exit(main())
