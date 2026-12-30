// Run after Astro. Only self-canonical, indexable HTML pages enter the sitemap.
// The build has already filtered out unpublished papers and research projects.
import { readFile, readdir, writeFile } from 'node:fs/promises';
import { join, sep } from 'node:path';
import { fileURLToPath } from 'node:url';

const dist = fileURLToPath(new URL('../dist/', import.meta.url));
const entities = { amp: '&', lt: '<', gt: '>', apos: "'", quot: '"' };
const unescape = s => s.replace(/&(amp|lt|gt|apos|quot|#39|#x27);/gi,
  (_, name) => entities[name.toLowerCase()] ?? "'");
const xml = s => s.replace(/[&<>'"]/g, c =>
  ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', "'": '&apos;', '"': '&quot;' })[c]);

// Inspect only Astro's generated head, never markup inside the page content.
function canonical(html) {
  const head = html.split(/<\/head\s*>/i, 1)[0]
    .replace(/<!--[\s\S]*?-->|<script\b[^>]*>[\s\S]*?<\/script\s*>/gi, '');
  let href;
  for (const [, tag, fields] of head.matchAll(/<(meta|link)\b((?:"[^"]*"|'[^']*'|[^'">])*)>/gi)) {
    const attrs = {};
    for (const [, key, double, single, bare] of fields.matchAll(/([\w-]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>"']+))/g)) {
      attrs[key.toLowerCase()] = unescape(double ?? single ?? bare);
    }
    if (tag.toLowerCase() === 'meta') {
      if (/^refresh$/i.test(attrs['http-equiv'])) return;
      if (/^(robots|googlebot|bingbot)$/i.test(attrs.name) && /\b(noindex|none)\b/i.test(attrs.content)) return;
      if (/^draft$/i.test(attrs.name) && /^(true|1)$/i.test(attrs.content)) return;
    } else if (/\bcanonical\b/i.test(attrs.rel)) {
      if (href) return; // Ambiguous canonical declarations.
      href = attrs.href;
    }
  }
  return href;
}

const readCanonical = async file => canonical(await readFile(join(dist, file), 'utf8'));
const home = new URL(await readCanonical('index.html'));
if (!['https:', 'http:'].includes(home.protocol) || home.search || home.hash ||
    home.username || home.password || !home.pathname.endsWith('/')) {
  throw new Error('Expected an absolute canonical homepage URL ending in /');
}
if (process.env.SITE_URL) {
  const configured = new URL(process.env.SITE_URL);
  configured.pathname = configured.pathname.replace(/\/+$/, '') + '/';
  if (configured.href !== home.href) throw new Error('SITE_URL and built homepage canonical disagree');
}
const urls = [home.href];
for (const file of (await readdir(dist, { recursive: true })).sort()) {
  const path = file.split(sep).join('/');
  if (!path.endsWith('/index.html') || /^(cv|home|404|drafts?)\//i.test(path)) continue;
  const href = await readCanonical(file);
  if (!href) continue;
  const route = path.slice(0, -'index.html'.length);
  // A page pointing at a different canonical URL is an alias, not a result.
  const expected = new URL(route, home);
  if (new URL(href, expected).href === expected.href) urls.push(expected.href);
}

const sitemap = [
  '<?xml version="1.0" encoding="UTF-8"?>',
  '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">',
  ...urls.map(url => '  <url><loc>' + xml(url) + '</loc></url>'),
  '</urlset>', ''
].join('\n');
const robots = 'User-agent: *\nAllow: /\n\nSitemap: ' + new URL('sitemap.xml', home).href + '\n';
await writeFile(join(dist, 'sitemap.xml'), sitemap);
await writeFile(join(dist, 'robots.txt'), robots);
console.log('Generated robots.txt and sitemap.xml with ' + urls.length + ' canonical pages.');
