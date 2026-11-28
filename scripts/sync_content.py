#!/usr/bin/env python
"""Copy pipeline-generated .md files from docs/ into web/src/content/posts/.

The pipeline writes to docs/<YYYYMM>/<DD>/<slug>.md. Astro Content Collections
read from web/src/content/posts/. We flatten the structure and preserve the
original slug (plus date prefix for stable ordering).
"""
from __future__ import annotations

import re
import shutil
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
SRC_DIR = REPO_ROOT / 'docs'
DEST_DIR = REPO_ROOT / 'web' / 'src' / 'content' / 'posts'

SKIP_NAMES = {'README.md', '_sidebar.md', '_daily_state.json', 'papers.meta.json'}

def find_posts(src_dir: Path):
    for md in src_dir.rglob('*.md'):
        if md.name in SKIP_NAMES:
            continue
        # Expect structure docs/YYYYMM/DD/<slug>.md
        rel = md.relative_to(src_dir)
        parts = rel.parts
        if len(parts) < 3:
            continue
        year_month, day, filename = parts[0], parts[1], parts[-1]
        if not re.fullmatch(r'\d{6}', year_month) or not re.fullmatch(r'\d{1,2}', day):
            continue
        yield md, year_month, day

def sync(dry: bool = False) -> int:
    if not SRC_DIR.exists():
        print(f'[sync] source missing: {SRC_DIR}', file=sys.stderr)
        return 1
    DEST_DIR.mkdir(parents=True, exist_ok=True)
    count = 0
    for src, ym, dd in find_posts(SRC_DIR):
        # Flatten: YYYY-MM-DD-<slug>.md so Astro id becomes the slug we want.
        year = ym[:4]
        month = ym[4:]
        day = dd.zfill(2)
        slug = src.stem
        dest_name = f'{year}-{month}-{day}-{slug}.md'
        dest = DEST_DIR / dest_name
        if dry:
            print(f'[sync][dry] {src} -> {dest}')
        else:
            shutil.copy2(src, dest)
        count += 1
    print(f'[sync] {count} posts synced into {DEST_DIR}')
    return 0

def run_transform(dry: bool = False) -> int:
    """Chain: run the editorial transform right after sync, so Astro reads
    blog-ready markdown (no "Detailed summary" wrapper, clean sections)."""
    try:
        import transform_content  # type: ignore
    except ImportError:
        sys.path.insert(0, str(Path(__file__).resolve().parent))
        import transform_content  # type: ignore
    return transform_content.main(dry=dry)

if __name__ == '__main__':
    dry = '--dry' in sys.argv
    rc = sync(dry=dry)
    if rc == 0 and '--no-transform' not in sys.argv:
        rc = run_transform(dry=dry)
    sys.exit(rc)
