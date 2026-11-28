import { defineConfig } from 'astro/config';

export default defineConfig({
  site: 'https://blog.shadrakbessanh.me',
  trailingSlash: 'never',
  build: {
    assets: 'assets',
  },
});
