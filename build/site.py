"""Build the published site into a folder (GitHub Actions runs this on every push to main).

    python3 build/site.py _site

Copies the repository's tracked files, then writes one real page per article, redirect,
catalogue section and source (stanley-no-4.html is served as stanleytoolswiki.com/stanley-no-4),
each with its own title, description and text already in it so search engines can read it.
The page script then takes over as usual. Also writes sitemap.xml and robots.txt.
Nothing here is committed: the pages exist only in the published copy.
"""
import html, json, os, re, shutil, subprocess, sys

SITE = 'https://stanleytoolswiki.com'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '_site')
SKIP = ('CLAUDE.md', '.gitignore', 'build/', '.github/', 'private-sources/')

esc = lambda s: html.escape(str(s), quote=True)
W = json.load(open(os.path.join(ROOT, 'wiki.json'), encoding='utf-8'))
ART, S, RD = W['articles'], W['sources'], W.get('redirects', {})
byId = {a['id']: a for a in ART}
CATS = [(m, json.load(open(os.path.join(ROOT, m['file']), encoding='utf-8'))) for m in W.get('catalogues', [])]
TEMPLATE = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()


def exists(i): return i in byId or (i in RD and RD[i]['to'] in byId)
def title_of(i):
    if i in byId: return byId[i]['title']
    if i in RD: return RD[i]['title']
    return i.replace('-', ' ').title()


def md(src, refs=None):
    """The wiki's markup to HTML, matching md() in index.html, with links as real addresses."""
    h = esc(src).replace('&#x27;', '&#39;')
    h = re.sub(r"&#39;&#39;&#39;(.+?)&#39;&#39;&#39;", r'<b>\1</b>', h)
    h = re.sub(r"&#39;&#39;(.+?)&#39;&#39;", r'<i>\1</i>', h)
    h = h.replace('{{cn}}', '<sup>[citation needed]</sup>')
    def ref(m):
        if refs is None: return ''
        key = m.group(1) + '|' + (m.group(2) or '')
        if key not in refs: refs.append(key)
        n = refs.index(key) + 1
        return f'<sup><a href="#ref-{n}">[{n}]</a></sup>'
    h = re.sub(r'\{\{r:([\w-]+)(?:\|([^}]*))?\}\}', ref, h)
    h = re.sub(r'\[(https?://[^\s\]]+) ([^\]]+)\]', r'<a href="\1" rel="noopener">\2</a>', h)
    h = re.sub(r'\[\[page:([\w-]+)\|([^\]]+)\]\]', r'<a href="/\1">\2</a>', h)
    def cat(m):
        k, i, t = m.group(1), m.group(2), m.group(3)
        if k == 'source': return f'<a href="/source-{i}">{t or i}</a>'
        key = '1914' if k == 'cat' else k[1:]
        return f'<a href="/c{key}-{i}">{t or i}</a>'
    h = re.sub(r'\[\[(cat|c\d{4}|source):([\w-]+)(?:\|([^\]]+))?\]\]', cat, h)
    h = re.sub(r'\[\[([\w-]+)(?:\|([^\]]+))?\]\]', lambda m: f'<a href="/{m.group(1)}">{m.group(2) or esc(title_of(m.group(1)))}</a>' if exists(m.group(1)) else (m.group(2) or esc(title_of(m.group(1)))), h)
    return h


def plain(src):
    t = re.sub(r'\{\{[^}]*\}\}', '', src)
    t = re.sub(r'\[\[(?:[^\]|]*\|)?([^\]]*)\]\]', r'\1', t)
    t = re.sub(r"'''?", '', t)
    t = re.sub(r'^#+ |^- |^!! ', '', t, flags=re.M)
    return re.sub(r'\s+', ' ', t).strip()


def blocks(body, refs):
    out = []
    for b in re.split(r'\n\s*\n', body):
        b = b.strip()
        if not b or b == '{{typestudy}}': continue
        if b.startswith('{{img:'):
            src, *cap = b[6:-2].split('|')
            out.append(f'<figure><img src="/{esc(src)}" alt="{esc(plain("|".join(cap)))}" loading="lazy"><figcaption>{md("|".join(cap), refs)}</figcaption></figure>')
            continue
        lines = b.split('\n')
        pg = [re.match(r'^\{\{pg:(\w+):([\w-]+)\|(.*)\}\}$', l.strip()) for l in lines]
        if all(pg):
            pre = {c['key']: c['pre'] for c in W.get('catalogues', [])}
            out.append('<ul>' + ''.join(f'<li><a href="/{pre.get(m.group(1), m.group(1))}-{m.group(2)}">{md(m.group(3))}</a></li>' for m in pg) + '</ul>')
            continue
        if all(l.startswith('| ') for l in lines):
            R = [l[2:].split(' | ') for l in lines]
            out.append('<table><thead><tr>' + ''.join(f'<th>{md(c, refs)}</th>' for c in R[0]) + '</tr></thead><tbody>' + ''.join('<tr>' + ''.join(f'<td>{md(c, refs)}</td>' for c in r) + '</tr>' for r in R[1:]) + '</tbody></table>')
            continue
        if lines[0].startswith('### ') or lines[0].startswith('## '):
            lvl = 3 if lines[0].startswith('### ') else 2
            out.append(f'<h{lvl}>{md(lines[0][lvl + 1:], refs)}</h{lvl}>')
            rest = '\n'.join(lines[1:]).strip()
            if rest: out.append(blocks(rest, refs))
            continue
        if b.startswith('!! '): b = b[3:]
        para, items = [], []
        for l in lines:
            if l.startswith('- '):
                if para: out.append('<p>' + md(' '.join(para), refs) + '</p>'); para = []
                items.append(l[2:])
            else:
                if items: out.append('<ul>' + ''.join('<li>' + md(x, refs) + '</li>' for x in items) + '</ul>'); items = []
                para.append(l)
        if para: out.append('<p>' + md(' '.join(para), refs) + '</p>')
        if items: out.append('<ul>' + ''.join('<li>' + md(x, refs) + '</li>' for x in items) + '</ul>')
    return ''.join(out)


def cite(key):
    sid, _, loc = key.partition('|')
    s = S.get(sid)
    if not s: return esc(sid)
    c = md(s['cite']).rstrip()
    if loc: c = re.sub(r'\.\s*$', '', c) + ', ' + esc(loc) + '.'
    return f'{c} <a href="/source-{sid}">About this source</a>'


def short(text, n=158):
    text = re.sub(r'\s+', ' ', text).strip()
    return text if len(text) <= n else text[:n - 1].rsplit(' ', 1)[0] + '…'


def page(route, title, desc, body, image=None, kind='WebPage', extra_head='', canonical=None):
    url = SITE + '/' + route if route else SITE + '/'
    canonical = canonical or url
    img = SITE + '/' + (image or 'img/fig-bailey-1914.jpg')
    full = f'{title} – Stanley Tools Wiki' if route else 'Stanley Tools Wiki: the collectors\' encyclopedia of antique hand tools'
    ld = {'@context': 'https://schema.org', '@type': kind, 'name': title, 'headline': title, 'description': desc, 'url': canonical, 'image': img,
          'isPartOf': {'@type': 'WebSite', 'name': 'Stanley Tools Wiki', 'url': SITE + '/'}}
    head = (f'<title>{esc(full)}</title>\n<meta name="description" content="{esc(desc)}">\n<link rel="canonical" href="{esc(canonical)}">\n'
            f'<meta property="og:site_name" content="Stanley Tools Wiki">\n<meta property="og:type" content="{"article" if kind == "Article" else "website"}">\n'
            f'<meta property="og:title" content="{esc(title)}">\n<meta property="og:description" content="{esc(desc)}">\n'
            f'<meta property="og:url" content="{esc(canonical)}">\n<meta property="og:image" content="{esc(img)}">\n'
            f'<meta name="twitter:card" content="summary_large_image">\n'
            f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>{extra_head}')
    doc = TEMPLATE.replace('<title>Stanley Tools Wiki</title>', head, 1)
    doc = doc.replace('<main id="view"><p class="note">Loading…</p></main>', f'<main id="view">{body}</main>', 1)
    assert head in doc and body in doc, route
    name = (route or 'index') + '.html'
    with open(os.path.join(OUT, name), 'w', encoding='utf-8') as f: f.write(doc)
    return route


# 1. copy the tracked files
if os.path.exists(OUT): shutil.rmtree(OUT)
files = subprocess.run(['git', 'ls-files'], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split('\n')
for f in files:
    if not f or f.startswith(SKIP) or f in SKIP: continue
    os.makedirs(os.path.join(OUT, os.path.dirname(f)), exist_ok=True)
    shutil.copy2(os.path.join(ROOT, f), os.path.join(OUT, f))

taken = set(os.listdir(OUT))
urls = []

# 2. articles
for a in ART:
    assert a['id'] + '.html' not in taken, a['id']
    refs = []
    info = ''.join(f'<tr><th>{md(k)}</th><td>{md(v, refs)}</td></tr>' for k, v in a.get('info', []))
    body_html = blocks(a['body'], refs)
    see = ''.join(f'<li><a href="/{i}">{esc(title_of(i))}</a></li>' for i in a.get('see', []) if exists(i))
    body = (f'<article><h1 class="atitle">{esc(a["title"])}</h1><p class="short">{esc(a.get("short", ""))}</p>'
            + (f'<table class="ibox">{info}</table>' if info else '') + body_html
            + (f'<h2>See also</h2><ul>{see}</ul>' if see else '')
            + (f'<h2>References</h2><ol>' + ''.join(f'<li id="ref-{n}">{cite(k)}</li>' for n, k in enumerate(refs, 1)) + '</ol>' if refs else '')
            + '</article>')
    desc = a.get('short', '') or a['title']
    if len(desc) < 110: desc = desc.rstrip('.') + '. ' + plain(a['body'])
    urls.append(page(a['id'], a['title'], short(desc), body, a.get('img'), 'Article'))

# 3. redirects: a page that sends readers (and search engines) on to the article that covers that number
for i, r in RD.items():
    if i in byId or r['to'] not in byId: continue
    t = byId[r['to']]
    page(i, r['title'], short(r.get('note') or t.get('short', '')), f'<p>{esc(r["title"])} is covered in <a href="/{r["to"]}">{esc(t["title"])}</a>.</p>',
         t.get('img'), extra_head=f'\n<meta http-equiv="refresh" content="0; url=/{r["to"]}">', canonical=SITE + '/' + r['to'])

# 4. catalogue sections, with their machine-read page text
for m, secs in CATS:
    for c in secs:
        lo, hi = c['pp']
        pp = ('unnumbered pages' if lo is None else
              f'pages {lo}–{hi}' if hi > lo else f'page {lo}')
        pages = ''.join(f'<section class="page"><h2>{esc(p.get("label") or "Page " + str(p["p"]))}</h2>'
                        + ('<p class="note">This page is missing from the scan.</p>' if p.get('missing') else '')
                        + ''.join(f'<p>{esc(t)}</p>' for t in p.get('t', [])) + '</section>' for p in c['pages'])
        body = (f'<div class="crumb"><a href="/catalogues">Catalogues</a> › <a href="/source-{m["source"]}">{esc(m["title"])}</a></div>'
                f'<h1 class="atitle">{esc(c["title"])}</h1><p class="short">{esc(m["title"])}, {pp}</p><p>{esc(c.get("intro", ""))}</p>{pages}')
        desc = short(f'{c["title"]} in {m["title"]}, {pp}: scans and text. {c.get("intro", "")}')
        urls.append(page(f'c{m["key"]}-{c["id"]}', f'{c["title"]} ({m["title"]})', desc, body, None))

# 5. sources
cites = {}
for a in ART:
    for sid in set(re.findall(r'\{\{r:([\w-]+)', json.dumps(a, ensure_ascii=False))): cites.setdefault(sid, []).append(a)
for sid, s in S.items():
    used = ''.join(f'<li><a href="/{a["id"]}">{esc(a["title"])}</a></li>' for a in cites.get(sid, []))
    body = (f'<div class="crumb"><a href="/sources">Sources</a></div><h1 class="atitle">{esc(s["title"])}</h1>'
            f'<p class="short">{esc(s.get("kind", ""))}</p><p><b>Full citation:</b> {md(s["cite"])}</p>'
            + (f'<h2>Articles that cite it</h2><ul>{used}</ul>' if used else ''))
    urls.append(page('source-' + sid, s['title'], short(f'{s["title"]}. {plain(s["cite"])}'), body, (s.get('pocket') or {}).get('cover')))

# 6. list pages and the main page
az = sorted(ART, key=lambda a: a['title'])
alist = '<ul>' + ''.join(f'<li><a href="/{a["id"]}">{esc(a["title"])}</a>: {esc(a.get("short", ""))}</li>' for a in az) + '</ul>'
urls.append(page('browse', 'Browse all articles', f'All {len(ART)} articles in the Stanley Tools Wiki, A to Z.', f'<h1 class="atitle">Browse all articles</h1>{alist}'))
CATGROUPS = [('34', 'Catalogue No. 34, every edition'), ('other', 'Other catalogues and price lists'), ('extra', 'Instruction booklets and collected pages')]
clist = ''.join(f'<h2>{esc(h)}</h2><ul>' + ''.join(f'<li><a href="/source-{m["source"]}">{esc(m["title"])}</a>: {esc(m.get("note", ""))}</li>' for m, _ in CATS if m.get('group', 'other') == g) + '</ul>' for g, h in CATGROUPS)
urls.append(page('catalogues', 'Catalogues', "Stanley's own trade catalogues and price lists, scanned page by page, with the typed text of every page.", f'<h1 class="atitle">Catalogues</h1>{clist}'))
slist = '<ul>' + ''.join(f'<li><a href="/source-{k}">{esc(s["title"])}</a></li>' for k, s in S.items()) + '</ul>'
urls.append(page('sources', 'Sources', 'Everything the Stanley Tools Wiki draws on: catalogues, books, research and collectors\' notes.', f'<h1 class="atitle">Sources</h1>{slist}'))
home_desc = ("An independent encyclopedia of antique hand tools, mostly Stanley planes: dating and identifying them, every model's history, "
             "and Stanley's own catalogues from 1892 to the 1950s, page by page.")
page('', 'Stanley Tools Wiki', short(home_desc), f'<h1 class="atitle">Stanley Tools Wiki</h1><p>{esc(home_desc)}</p><p><a href="/catalogues">Catalogues</a> · <a href="/sources">Sources</a></p>{alist}', kind='WebSite')
urls.insert(0, '')

# 7. sitemap and robots
with open(os.path.join(OUT, 'sitemap.xml'), 'w', encoding='utf-8') as f:
    f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n')
    for u in urls: f.write(f'<url><loc>{esc(SITE + "/" + u)}</loc></url>\n')
    f.write('</urlset>\n')
with open(os.path.join(OUT, 'robots.txt'), 'w') as f:
    f.write(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n')
print(f'built {OUT}: {len(urls)} pages in the sitemap, {len(os.listdir(OUT))} top-level files')
