import rss from '@astrojs/rss';
import { getCollection } from 'astro:content';

const SITE = 'https://blog.shadrakbessanh.me';

export async function GET(context) {
  const posts = await getCollection('posts');
  const sorted = posts.sort((a, b) => b.data.date.getTime() - a.data.date.getTime());

  return rss({
    title: 'Shadrak Bessanh — Writing on AI',
    description:
      'Daily AI research notes and personal essays by Shadrak Bessanh — retrieval, agents, multilingual systems, and what matters for the Global South.',
    site: context.site ?? SITE,
    items: sorted.map((post) => {
      const titleEn = post.data.blog_title || post.data.title;
      const excerpt =
        post.data.blog_excerpt ||
        post.data.tldr ||
        post.data.motivation ||
        '';
      return {
        title: titleEn,
        pubDate: post.data.date,
        description: excerpt,
        link: `${SITE}/${post.id}`,
        categories: post.data.tags || [],
        author: 'Shadrak Bessanh',
        customData: [
          post.data.pdf
            ? `<source url="${post.data.pdf}">Original paper</source>`
            : '',
          post.data.blog_title_fr || post.data.title_fr
            ? `<dc:title xml:lang="fr">${
                post.data.blog_title_fr || post.data.title_fr
              }</dc:title>`
            : '',
        ]
          .filter(Boolean)
          .join(''),
      };
    }),
    customData:
      `<language>en-us</language>` +
      `<copyright>© ${new Date().getFullYear()} Shadrak Bessanh</copyright>` +
      `<managingEditor>contact@shadrakbessanh.me (Shadrak Bessanh)</managingEditor>` +
      `<webMaster>contact@shadrakbessanh.me (Shadrak Bessanh)</webMaster>` +
      `<ttl>60</ttl>`,
    xmlns: {
      dc: 'http://purl.org/dc/elements/1.1/',
    },
    stylesheet: false,
  });
}
