#!/usr/bin/env python
"""Transform pipeline-generated markdown into editorial flow for the blog.

The pipeline writes sections like:
  ## Resume                <- French translation of the abstract
  ## Abstract              <- original English abstract
  ## Detailed summary (auto-generated)
  # <paper title duplicate>
  ## 1. Problem...
  ## 2. Method...
  ...
  (fin)

For a blog reader that structure reads like a technical report. This script
rewrites each .md inside web/src/content/posts/ to flow editorially:

  ## Resume                <- French translation renamed cleanly
  (then the long French body, with its own ## 1. / ## 2. subsections kept,
   but WITHOUT the "Detailed summary (auto-generated)" wrapper heading and
   WITHOUT the duplicate H1 inside)
  ## Original abstract (EN)  <- moved to the end

It also drops trailing (fin) markers.
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent
POSTS_DIR = REPO_ROOT / 'web' / 'src' / 'content' / 'posts'

FRONT_MATTER_RE = re.compile(r'\A(---\n.*?\n---\n)', re.DOTALL)


def extract_block(lines: list[str], heading: str) -> tuple[list[str], list[str]]:
    """Return (rest, block) where block is the lines UNDER `## {heading}`
    up to the next `## ` or EOF, and rest is the lines with that block
    (plus its heading) removed.
    """
    target = f'## {heading}'
    i = 0
    while i < len(lines):
        if lines[i].strip() == target:
            start = i
            j = i + 1
            while j < len(lines) and not lines[j].startswith('## '):
                j += 1
            block = lines[start + 1 : j]
            # trim surrounding blanks
            while block and not block[0].strip():
                block.pop(0)
            while block and not block[-1].strip():
                block.pop()
            rest = lines[:start] + lines[j:]
            return rest, block
        i += 1
    return lines, []


def strip_wrapper_heading(lines: list[str], heading: str) -> list[str]:
    """Remove the `## {heading}` line itself but keep all following content.
    Useful for "Detailed summary (auto-generated)" where the body is what we
    want but the heading is ugly."""
    target = f'## {heading}'
    return [ln for ln in lines if ln.strip() != target]


def strip_inner_h1(lines: list[str]) -> list[str]:
    """Drop `# ...` h1 lines in the body (duplicates the post title)."""
    return [ln for ln in lines if not ln.startswith('# ') or ln.startswith('## ')]


def drop_fin_marker(lines: list[str]) -> list[str]:
    out = list(lines)
    while out and re.fullmatch(r'\s*\(?\s*fin\s*\)?\s*', out[-1], flags=re.IGNORECASE):
        out.pop()
    while out and re.fullmatch(r'\s*（?\s*完\s*）?\s*', out[-1]):
        out.pop()
    return out


def rename_heading(lines: list[str], old: str, new: str) -> list[str]:
    old_full = f'## {old}'
    new_full = f'## {new}'
    return [new_full if ln.strip() == old_full else ln for ln in lines]


def normalize_blanks(lines: list[str]) -> list[str]:
    """Collapse 3+ blank lines into max 2. Trim leading/trailing blanks."""
    out = []
    blank_run = 0
    for ln in lines:
        if ln.strip() == '':
            blank_run += 1
            if blank_run <= 2:
                out.append('')
        else:
            blank_run = 0
            out.append(ln)
    while out and out[0].strip() == '':
        out.pop(0)
    while out and out[-1].strip() == '':
        out.pop()
    return out


def transform(raw: str) -> str:
    m = FRONT_MATTER_RE.match(raw)
    if not m:
        return raw
    fm = m.group(1)
    body = raw[m.end():]

    # Normalize line endings and split
    body = body.replace('\r\n', '\n').replace('\r', '\n')
    lines = body.split('\n')

    # Lift the "Abstract" block out so we can move it to the end
    lines, abstract_block = extract_block(lines, 'Abstract')

    # Strip the "Detailed summary (auto-generated)" and
    # "Glance summary (auto-generated)" wrapper headings (keep bodies)
    lines = strip_wrapper_heading(lines, 'Detailed summary (auto-generated)')
    lines = strip_wrapper_heading(lines, 'Glance summary (auto-generated)')

    # Remove duplicated inner H1 lines
    lines = strip_inner_h1(lines)

    # Rename "Resume (FR)" to "Resume"
    lines = rename_heading(lines, 'Resume (FR)', 'Resume')
    # Legacy from older runs
    lines = rename_heading(lines, '摘要', 'Resume')
    # Glance block: the pipeline now emits `## Glance`; older files used `## 速览`
    lines = rename_heading(lines, '速览', 'Glance')

    # Drop trailing (fin) markers
    lines = drop_fin_marker(lines)

    # Reappend English abstract at the end, under a cleaner heading
    if abstract_block:
        if lines and lines[-1].strip() != '':
            lines.append('')
        lines.append('## Original abstract (EN)')
        lines.append('')
        lines.extend(abstract_block)

    lines = normalize_blanks(lines)

    body = '\n'.join(lines).rstrip() + '\n'
    return fm + '\n' + body


def main(dry: bool = False) -> int:
    if not POSTS_DIR.exists():
        print(f'[transform] missing: {POSTS_DIR}', file=sys.stderr)
        return 1
    count = 0
    for md in sorted(POSTS_DIR.glob('*.md')):
        raw = md.read_text(encoding='utf-8')
        new = transform(raw)
        if new == raw:
            continue
        if dry:
            print(f'[dry] would rewrite {md.name}')
        else:
            md.write_text(new, encoding='utf-8')
        count += 1
    print(f'[transform] rewrote {count} posts in {POSTS_DIR}')
    return 0


if __name__ == '__main__':
    sys.exit(main(dry='--dry' in sys.argv))
