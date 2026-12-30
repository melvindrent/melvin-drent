"""Check the generated pages, images, CV, paper counts and in-site links before publishing."""
from pathlib import Path
from xml.etree import ElementTree
from html.parser import HTMLParser
from urllib.parse import urlsplit, unquote
import re
from collections import Counter
import json
import os

class Parser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.ids=set()
        self.targets=[]
        self.cnt=Counter()
        self.indexable=True
        self.actions={}
        self.paper=None
        self.contact=[]
    def handle_starttag(self,tag,attrs):
        self.cnt[tag]+=1
        attrs=dict(attrs)
        classes=attrs.get('class','').split()
        if tag=='meta' and (attrs.get('http-equiv','').lower()=='refresh' or
                (attrs.get('name','').lower() in ('robots','bingbot','googlebot') and
                 re.search(r'\b(noindex|none)\b',attrs.get('content',''),re.I))):
            self.indexable=False
        if 'contact-button' in classes:self.contact.append(attrs.get('href'))
        if tag=='article' and 'data-doi' in attrs:
            self.paper=attrs['id']
            self.actions[self.paper]={}
        if 'abstract-button' in classes and self.paper:
            assert tag=='summary' and 'abstract' not in self.actions[self.paper]
            self.actions[self.paper]['abstract']=True
        if tag=='a' and 'publication-title' in classes and self.paper:
            assert 'title' not in self.actions[self.paper]
            self.actions[self.paper]['title']=attrs['href']
        if tag=='a' and 'paper-link' in classes and self.paper:
            kind='dataset' if 'paper-dataset' in classes else 'pdf'
            assert 'paper-'+kind in classes and kind not in self.actions[self.paper]
            self.actions[self.paper][kind]=attrs['href']
        if tag=='img': assert 'alt' in attrs
        if 'id' in attrs:
            assert attrs['id'] not in self.ids, 'Duplicate ID: '+attrs['id']
            self.ids.add(attrs['id'])
        for key in ('href','src'):
            if key in attrs:
                value=attrs[key]
                assert value
                url=urlsplit(value)
                if not url.scheme:self.targets.append(url)
                else: assert url.scheme in ('https','http','mailto')

profile=json.loads(Path('content/profile.json').read_text(encoding='utf-8'))
files={}
dist=Path('dist')
base=urlsplit(os.environ.get('SITE_URL','')).path.rstrip('/')
for path in dist.rglob('*.html'):
    p=Parser()
    html=path.read_text(encoding='utf-8')
    p.feed(html)
    files[path]=p
    if path in [dist/'home/index.html',dist/'cv/index.html']:
        assert 'content="0;url='+base+'/"' in html,path
    else:
        assert p.cnt['h1']==1,path
        assert p.contact==['mailto:'+profile['email']],path
        assert 'data-page="cv"' not in html,path
for source,p in files.items():
    for url in p.targets:
        if url.path:assert url.path.startswith(base+'/'),(source,url.path,base)
        dest=(dist/unquote(url.path[len(base):].lstrip('/'))) if url.path else source
        if dest.is_dir():dest=dest/'index.html'
        assert dest.is_file(),(source,dest)
        if url.fragment:assert url.fragment in files[dest].ids, (source,dest,url)
papers={p.stem:json.loads(p.read_text(encoding='utf-8')) for p in Path('content/papers').glob('*.json')}
papers={slug:p for slug,p in papers.items() if not p.get('draft')}
research=files[dist/'research/index.html']
assert research.cnt['article']==len(papers)
assert research.actions.keys()==papers.keys()
for slug,p in papers.items():
    actions=research.actions[slug]
    show_pdf=bool(p.get('show_pdf') and ((p.get('pdf_url') or '').strip() or (p.get('pdf') or '').strip()))
    doi=re.sub(r'^(?:https?://(?:dx\.)?doi\.org/|doi:\s*)','',(p.get('doi') or '').strip().lower())
    is_preprint=doi.startswith(('10.2139/ssrn.', '10.48550/arxiv.'))
    expected_title_url=None
    if p.get('link_title',True) and p.get('category')!='working' and not is_preprint:
        if re.fullmatch(r'10\.\d{4,9}/\S+',doi):
            expected_title_url='https://doi.org/'+doi
        elif p.get('category')=='professional' and not (p.get('doi') or '').strip():
            expected_title_url=(p.get('url') or '').strip()
    show_abstract=bool(p.get('show_abstract') and (p.get('abstract') or '').strip())
    dataset=(p.get('dataset_url') or '').strip()
    if not dataset and re.search(r'\bdata\s?set(?:\s*\(zip\))?$',(p.get('extra') or '').strip(),re.I):
        dataset=(p.get('extra_url') or '').strip()
    assert ('dataset' in actions)==bool(dataset and not p.get('hide_dataset')),slug
    if 'dataset' in actions:
        target=urlsplit(actions['dataset'])
        assert target.scheme in ('https','http') and target.hostname==urlsplit(dataset).hostname,slug
    assert ('abstract' in actions)==show_abstract,slug
    assert ('pdf' in actions)==show_pdf,slug
    assert ('title' in actions)==bool(expected_title_url),slug
    if show_pdf:assert actions['pdf'].startswith(('https://',base+'/')),slug
    if expected_title_url:
        if doi:
            assert unquote(actions['title'])==expected_title_url,slug
        else:
            actual=urlsplit(actions['title'])
            expected=urlsplit(expected_title_url)
            assert actual.scheme==expected.scheme and actual.hostname==expected.hostname,slug
            assert actual.port==expected.port and unquote(actual.path)==unquote(expected.path or '/'),slug
            assert (actual.query,actual.fragment)==(expected.query,expected.fragment),slug
assert (dist/'cv.pdf').read_bytes().startswith(b'%PDF')
honors=json.loads(Path('content/academic.json').read_text(encoding='utf-8'))
assert files[dist/'awards-and-grants/index.html'].cnt['article']==sum(len(honors.get(key) or []) for key in ['awards','grants'])
print(len(files),'pages and',sum(len(p.targets) for p in files.values()),'internal references OK')
print(Counter(p['category'] for p in papers.values()))

# Verify public metadata against the actual build location, including project sites.
root=(os.environ.get('SITE_URL') or 'https://www.melvindrent.com').rstrip('/')+'/'
urls=[item.text for item in ElementTree.parse(dist/'sitemap.xml').iterfind('.//{*}loc')]
expected={root+page.relative_to(dist).as_posix().removesuffix('index.html')
          for page,doc in files.items() if page.name=='index.html' and doc.indexable}
assert set(urls)==expected and len(urls)==len(expected),urls
assert ('Sitemap: '+root+'sitemap.xml') in (dist/'robots.txt').read_text(encoding='utf-8')
home=(dist/'index.html').read_text(encoding='utf-8').split('</head>',1)[0]
schema=json.loads(re.search(r'<script type="application/ld\+json">(.*?)</script>',home,re.S)[1])
person=schema['mainEntity']
assert schema['@type']=='ProfilePage' and person['@type']=='Person'
assert schema['url']==person['url']==root and person['name']==profile['name']
assert person['image']==root+profile['portrait'].lstrip('/')
assert person['worksFor']['name']==profile['university']
assert person['jobTitle']==profile['role']
assert f'property="og:image" content="{root}social-card.jpg"' in home
assert f'name="twitter:image" content="{root}social-card.jpg"' in home
assert (dist/'social-card.jpg').read_bytes().startswith(b'\xff\xd8')
code=(profile.get('google_site_verification') or '').strip()
should_verify=bool(code) and urlsplit(root).hostname==urlsplit(profile['website']).hostname
assert re.findall(r'name="google-site-verification" content="([^"]*)"',home)==([code] if should_verify else [])
print('Academic profile, social card, verification settings and sitemap OK')
