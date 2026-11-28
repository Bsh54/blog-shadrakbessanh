import { defineConfig } from 'astro/config';
import sitemap from '@astrojs/sitemap';

export default defineConfig({
  site: 'https://blog.shadrakbessanh.me',
  trailingSlash: 'never',
  build: {
    assets: 'assets',
  },
  integrations: [
    sitemap({
      changefreq: 'daily',
      priority: 0.7,
      lastmod: new Date(),
      i18n: {
        defaultLocale: 'en',
        locales: {
          en: 'en',
          fr: 'fr',
        },
      },
      serialize(item) {
        if (item.url === 'https://blog.shadrakbessanh.me/') {
          item.priority = 1.0;
          item.changefreq = 'daily';
        } else {
          item.priority = 0.8;
          item.changefreq = 'weekly';
        }
        return item;
      },
    }),
  ],
});
