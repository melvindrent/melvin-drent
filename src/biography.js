import MarkdownIt from 'markdown-it';

// The CMS stores one Markdown string. Raw HTML is always text, including
// when somebody edits the JSON directly on GitHub.
const md = new MarkdownIt({html:false, linkify:false, typographer:false})
  .disable(['image','table','heading','lheading','hr']);
const allowed = md.validateLink;
md.validateLink = href => {
  if (!href || !allowed(href) || /[\s\\\u0000-\u001f]/u.test(href) || href.startsWith('//')) return false;
  if (/^mailto:/i.test(href) || /^[#?]/.test(href)) return true;
  try {
    const url = new URL(href, 'https://homepage.invalid/');
    return ['https:','http:'].includes(url.protocol) && !url.username && !url.password;
  } catch { return false; }
};

// Relative links in the biography start at the website's homepage. A GitHub
// Pages preview uses a project subdirectory, the custom domain uses /.
md.renderer.rules.link_open = (tokens, index, options, env, renderer) => {
  const token=tokens[index];
  const href=token.attrGet('href');
  if (href && !/^(?:https?:|mailto:|#|\?)/i.test(href)) {
    const {pathname,search,hash}=new URL(href,'https://homepage.invalid/');
    token.attrSet('href',env.base+pathname+search+hash);
  }
  return renderer.renderToken(tokens,index,options);
};

export function biography(markdown, base='/') {
  return md.render(markdown || '',{base:base.replace(/\/+$/,'')}).trim();
}
