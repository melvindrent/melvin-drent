import {defineConfig} from 'astro/config';

// The Pages workflow supplies the active URL (including a project prefix).
const url = new URL(process.env.SITE_URL || 'https://www.melvindrent.com');
export default defineConfig({
  site: url.origin,
  base: url.pathname.replace(/\/+$/,'') || '/',
  output: 'static',
  build: {format:'directory'},
  trailingSlash: 'always',
  devToolbar: {enabled: false}
});
