import { defineCollection, z } from 'astro:content';
import { glob } from 'astro/loaders';

// Posts come from the Python pipeline output. The pipeline writes to
// ../docs/<year><month>/<day>/*.md. We mirror that layout 1:1 inside this
// Astro project via a sync script (scripts/sync_content.py in the repo root).
// Astro reads from src/content/posts/, and the sync keeps it fresh.

const posts = defineCollection({
  loader: glob({
    pattern: '**/*.md',
    base: './src/content/posts',
  }),
  schema: z.object({
    title: z.string(),
    // The pipeline historically used title_zh as the field name but the
    // content inside is French after our prompt changes.
    title_zh: z.string().optional(),
    title_fr: z.string().optional(),
    authors: z.string().optional(),
    date: z.coerce.date(),
    pdf: z.string().url().optional(),
    tags: z.array(z.string()).default([]),
    // score is kept in the schema for ranking, but NEVER rendered on the page
    score: z.coerce.number().optional(),
    evidence: z.string().optional(),
    tldr: z.string().optional(),
    source: z.string().default('arxiv'),
    selection_source: z.string().optional(),
    id: z.string().optional(),
    motivation: z.string().optional(),
    method: z.string().optional(),
    result: z.string().optional(),
    conclusion: z.string().optional(),
    // Optional editorial overrides that the pipeline will fill (new fields
    // we'll add in the prompt): a real blog-style title and excerpt.
    blog_title: z.string().optional(),
    blog_title_fr: z.string().optional(),
    blog_excerpt: z.string().optional(),
    blog_excerpt_fr: z.string().optional(),
    cover_image: z.string().optional(),
  }),
});

export const collections = { posts };
