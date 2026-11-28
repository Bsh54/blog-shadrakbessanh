// Shared tag utilities: normalization, slugify, and collection-level stats.
// Keep this logic in ONE place so the article page, the /topics index, and
// each /topics/[tag] route agree on what a tag means.

import { coverFor } from './covers';

export interface PostLike {
  id: string;
  data: {
    tags?: string[];
    date: Date;
    score?: number;
  };
}

export interface TagStat {
  slug: string;
  label: string;
  rawKey: string;
  count: number;
  latest: Date;
  className: string;
}

/** Normalize a raw tag from the pipeline (strips query:/keyword: prefixes). */
export function normalizeTag(raw: string): string {
  return raw
    .replace(/^query:/i, '')
    .replace(/^keyword:/i, '')
    .trim()
    .toLowerCase();
}

/** Turn a raw tag into a URL-safe slug. */
export function tagSlug(raw: string): string {
  return normalizeTag(raw)
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '');
}

/** Build a human label from a slug (falls back to Title Case). */
export function tagLabel(slug: string): string {
  // If the normalized tag matches a known cover label, use it.
  const cover = coverFor([slug]);
  if (cover.label !== 'Reading') return cover.label;
  return slug
    .split('-')
    .map((w) => (w ? w[0].toUpperCase() + w.slice(1) : ''))
    .join(' ');
}

/** Collect tag stats across a collection of posts. */
export function collectTagStats(posts: PostLike[]): TagStat[] {
  const map = new Map<string, TagStat>();
  for (const post of posts) {
    const tags = post.data.tags ?? [];
    const seen = new Set<string>();
    for (const raw of tags) {
      const slug = tagSlug(raw);
      if (!slug || seen.has(slug)) continue;
      seen.add(slug);
      const normalized = normalizeTag(raw);
      const existing = map.get(slug);
      if (existing) {
        existing.count += 1;
        if (post.data.date > existing.latest) existing.latest = post.data.date;
      } else {
        const cover = coverFor([normalized]);
        map.set(slug, {
          slug,
          rawKey: normalized,
          label: tagLabel(normalized),
          count: 1,
          latest: post.data.date,
          className: cover.className,
        });
      }
    }
  }
  return [...map.values()].sort((a, b) => {
    if (b.count !== a.count) return b.count - a.count;
    return b.latest.getTime() - a.latest.getTime();
  });
}

/** Return posts matching a given slug, newest first. */
export function postsForTag<T extends PostLike>(posts: T[], slug: string): T[] {
  return posts
    .filter((p) =>
      (p.data.tags ?? []).some((raw) => tagSlug(raw) === slug)
    )
    .sort((a, b) => b.data.date.getTime() - a.data.date.getTime());
}

/** Compute related posts for an article, smarter than same-tag-first:
 *  score = tag_intersection_count * 10 + recency_bonus, fallback to newest. */
export function relatedPosts<T extends PostLike>(
  allPosts: T[],
  current: T,
  limit = 3,
): T[] {
  const currentSlugs = new Set((current.data.tags ?? []).map(tagSlug));
  const scored = allPosts
    .filter((p) => p.id !== current.id)
    .map((p) => {
      const slugs = (p.data.tags ?? []).map(tagSlug);
      const overlap = slugs.filter((s) => currentSlugs.has(s)).length;
      const ageDays =
        (current.data.date.getTime() - p.data.date.getTime()) /
        (1000 * 60 * 60 * 24);
      const recencyBonus = Math.max(0, 5 - Math.abs(ageDays) / 60);
      return { post: p, score: overlap * 10 + recencyBonus };
    })
    .sort((a, b) => b.score - a.score || b.post.data.date.getTime() - a.post.data.date.getTime());
  return scored.slice(0, limit).map((s) => s.post);
}
