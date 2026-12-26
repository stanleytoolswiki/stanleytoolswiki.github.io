"""Build the published site into a folder (GitHub Actions runs this on every push to main).

    python3 build/site.py _site

Copies the repository's tracked files, then writes one real page per article, redirect,
catalogue section and source (stanley-no-4.html is served as stanleytoolswiki.com/stanley-no-4),
each with its own title, description and text already in it so search engines can read it.
The page script then takes over as usual. Also writes sitemap.xml and robots.txt.
Nothing here is committed: the pages exist only in the published copy.
"""
from urllib.parse import quote
import datetime, hashlib, html, json, math, os, re, shutil, subprocess, sys

SITE = 'https://stanleytoolswiki.com'
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '_site')
SKIP = ('CLAUDE.md', '.gitignore', 'build/', '.github/', 'private-sources/', 'maintenance/')

esc = lambda s: html.escape(str(s), quote=True)
W = json.load(open(os.path.join(ROOT, 'wiki.json'), encoding='utf-8'))
ART, S, RD = W['articles'], W['sources'], W.get('redirects', {})
byId = {a['id']: a for a in ART}
CATS = [(m, json.load(open(os.path.join(ROOT, m['file']), encoding='utf-8'))) for m in W.get('catalogues', [])]
TEMPLATE = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
TODAY = datetime.date.today().isoformat()

# Tool families, read from FAMS in index.html so the two never disagree
FAMS = [{'name': n, 'keys': re.findall(r"'([^']*)'", k), 'img': i, 'blurb': b}
        for n, k, i, b in re.findall(r"\{name:'([^']*)',keys:\[([^\]]*)\],img:'([^']*)',blurb:'([^']*)'\}", TEMPLATE)]
assert FAMS, 'FAMS not found in index.html'
def slug(x): return re.sub(r'^-|-$', '', re.sub(r'\W+', '-', x.lower()))
def fam_of(a): return next((f for f in FAMS if any(k in a.get('cats', []) or a.get('family') == k for k in f['keys'])), FAMS[-1])
def cat_slug(c): return re.sub(r'\W+', '-', c.lower())

# Model numbers, as numsOf() and nums() in index.html
def nums_of(t):
    m = re.search(r'\bNos?\. (.+)$', t)
    out = []
    if not m: return out
    for w in m.group(1).split(' '):
        x = re.sub(r',$', '', w)
        if re.match(r'^[A-Z]*\d[\d½¼¾]*[A-Z]*$', x): out.append(x)
        elif x != 'and': break
    return out
def num_key(n): return int((re.search(r'\d+', n) or [0])[0])
NUMS, _seen = [], set()
for a in ART:
    for n in nums_of(a['title']):
        _seen.add(n + '|' + a['id']); NUMS.append({'n': n, 'title': a['title'], 'href': a['id'], 'to': a['id'], 'what': a.get('short', '')})
for i, r in RD.items():
    if r['to'] not in byId: continue
    for n in nums_of(r['title']):
        if n + '|' + r['to'] in _seen: continue
        _seen.add(n + '|' + r['to']); NUMS.append({'n': n, 'title': r['title'], 'href': i, 'to': r['to'], 'what': r.get('note') or byId[r['to']].get('short', '')})
NUMS.sort(key=lambda x: (num_key(x['n']), x['n'], x['title']))
def neighbours(a):
    if not nums_of(a['title']): return None
    f, ids = fam_of(a), []
    for x in NUMS:
        if x['href'] == x['to'] and fam_of(byId[x['to']]) is f and x['to'] not in ids: ids.append(x['to'])
    if a['id'] not in ids or len(ids) < 2: return None
    k = ids.index(a['id'])
    return (ids[k - 1] if k else None, ids[k + 1] if k + 1 < len(ids) else None)


def git(*args):
    r = subprocess.run(['git', *args], cwd=ROOT, capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ''


def article_dates():
    """When each article was first published and last changed, from the history of wiki.json.
    The workflow checks out the full history (fetch-depth: 0); with less, dates fall back to the newest commit."""
    first, last, prev = {}, {}, {}
    def take(data, day):
        for a in data.get('articles', []):
            h = hashlib.sha1(json.dumps(a, sort_keys=True, ensure_ascii=False).encode()).hexdigest()
            first.setdefault(a['id'], day)
            if prev.get(a['id']) != h: last[a['id']] = day; prev[a['id']] = h
    for line in git('log', '--reverse', '--format=%H %cs', '--', 'wiki.json').split('\n'):
        if not line.strip(): continue
        sha, day = line.split()
        try: take(json.loads(git('show', f'{sha}:wiki.json')), day)
        except ValueError: pass
    take(W, TODAY)  # uncommitted edits count as today
    return first, last
FIRST, LAST = article_dates()
def file_date(path): return git('log', '-1', '--format=%cs', '--', path).strip() or TODAY

# Pages share one stylesheet and one script, written once under assets/ with a hash in the name,
# so each page is a few kilobytes and browsers keep the shared files between pages.
def externalize(t, out):
    os.makedirs(os.path.join(out, 'assets'), exist_ok=True)
    css = ''.join(re.findall(r'<style>(.*?)</style>', t, re.S))
    js_m = max(re.finditer(r'<script>(.*?)</script>', t, re.S), key=lambda m: len(m.group(1)))
    def put(ext, body):
        name = f'assets/site-{hashlib.sha1(body.encode()).hexdigest()[:10]}.{ext}'
        with open(os.path.join(out, name), 'w', encoding='utf-8') as f: f.write(body)
        return name
    cn, jn = put('css', css), put('js', js_m.group(1))
    t = t[:js_m.start()] + f'<script src="/{jn}"></script>' + t[js_m.end():]
    first = True
    def style(m):
        nonlocal first
        if first: first = False; return f'<link rel="stylesheet" href="/{cn}">'
        return ''
    return re.sub(r'<style>.*?</style>', style, t, flags=re.S)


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
        sid, loc = m.group(1), m.group(2) or ''
        if sid not in refs: refs.append(sid); refs.locs[sid] = []
        if loc and loc not in refs.locs[sid]: refs.locs[sid].append(loc)
        n = refs.index(sid) + 1
        return f'<sup><a href="#ref-{n}"' + (f' title="{esc(loc)}"' if loc else '') + f'>[{n}]</a></sup>'
    h = re.sub(r'\{\{r:([\w-]+)(?:\|([^}]*))?\}\}', ref, h)
    h = re.sub(r'\[(https?://[^\s\]]+) ([^\]]+)\]', r'<a href="\1" rel="noopener">\2</a>', h)
    h = re.sub(r'\[\[page:([\w½¼¾-]+)\|([^\]]+)\]\]', r'<a href="/\1">\2</a>', h)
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


class Refs(list):
    """The sources an article cites, in order, with the pages cited for each."""
    def __init__(self): super().__init__(); self.locs = {}


def page_set(locs):
    """Every page a source is cited at, merged and sorted ("pp. 36–38, 47"), as page_set() in index.html; None if not plain page numbers."""
    n = set()
    for l in locs:
        m = re.match(r'^pp?\.\s*(.+)$', l)
        if not m: return None
        for tok in re.split(r',\s*', m.group(1)):
            r = re.match(r'^(\d+)(?:[–-](\d+))?$', tok)
            if not r: return None
            a = int(r.group(1)); b = int(r.group(2) or a)
            if b < a or b - a > 60: return None
            n.update(range(a, b + 1))
    v = sorted(n); out = []; i = 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[j + 1] == v[j] + 1: j += 1
        out.append(f'{v[i]}–{v[j]}' if j > i else str(v[i])); i = j + 1
    return ('pp. ' if len(v) > 1 else 'p. ') + ', '.join(out)


def cite(sid, locs=()):
    s = S.get(sid)
    if not s: return esc(sid)
    c = md(s['cite']).rstrip()
    if len(locs) == 1: c = re.sub(r'\.\s*$', '', c) + ', ' + esc(locs[0]) + '.'
    elif locs: c += ' Pages cited: ' + esc((None if s.get('reader') else page_set(locs)) or '; '.join(locs)) + '.'
    return f'{c} <a href="/source-{sid}">About this source</a>'


def short(text, n=158):
    text = re.sub(r'\s+', ' ', text).strip()
    return text if len(text) <= n else text[:n - 1].rsplit(' ', 1)[0] + '…'


def page(route, title, desc, body, image=None, kind='WebPage', extra_head='', canonical=None, crumbs=None, modified=None, published=None):
    url = SITE + '/' + route if route else SITE + '/'
    canonical = canonical or url
    img = SITE + '/' + (image or 'img/brand/link-preview.jpg')
    full = f'{title} – Stanley Tools Wiki' if route else 'Stanley Tools Wiki: the collectors\' encyclopedia of antique hand tools'
    ld = {'@context': 'https://schema.org', '@type': kind, 'name': title, 'headline': title, 'description': desc, 'url': canonical, 'image': img,
          'isPartOf': {'@type': 'WebSite', 'name': 'Stanley Tools Wiki', 'url': SITE + '/'}}
    if kind == 'Article':
        ld['publisher'] = ld['author'] = {'@type': 'Organization', 'name': 'Stanley Tools Wiki', 'url': SITE + '/'}
    if modified: ld['dateModified'] = modified
    if published: ld['datePublished'] = published
    if crumbs:
        ld = {'@context': 'https://schema.org', '@graph': [dict((k, v) for k, v in ld.items() if k != '@context'),
              {'@type': 'BreadcrumbList', 'itemListElement': [{'@type': 'ListItem', 'position': n, 'name': c, 'item': SITE + u}
                                                              for n, (c, u) in enumerate(crumbs + [(title, '/' + route)], 1)]}]}
    head = (f'<title>{esc(full)}</title>\n<meta name="description" content="{esc(desc)}">\n<link rel="canonical" href="{esc(canonical)}">\n'
            f'<meta property="og:site_name" content="Stanley Tools Wiki">\n<meta property="og:type" content="{"article" if kind == "Article" else "website"}">\n'
            f'<meta property="og:title" content="{esc(title)}">\n<meta property="og:description" content="{esc(desc)}">\n'
            f'<meta property="og:url" content="{esc(canonical)}">\n<meta property="og:image" content="{esc(img)}">\n'
            f'<meta name="twitter:card" content="summary_large_image">\n'
            f'<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>{extra_head}')
    doc = TEMPLATE.replace('<title>Stanley Tools Wiki</title>', head, 1)
    doc = doc.replace('<main id="view"><p class="note">Loading…</p></main>', f'<main id="view" class="pre">{body}</main>', 1)
    assert head in doc and body in doc, route
    assert route not in MADE, 'two pages want the address /' + route
    MADE.add(route)
    name = (route or 'index') + '.html'
    with open(os.path.join(OUT, name), 'w', encoding='utf-8') as f: f.write(doc)
    return route


# 1. copy the tracked files
if os.path.exists(OUT): shutil.rmtree(OUT)
os.makedirs(OUT)
TEMPLATE = externalize(TEMPLATE, OUT)
MADE = set()
IMAGES = {}  # page address -> pictures on it, for the sitemap
files = subprocess.run(['git', 'ls-files'], cwd=ROOT, capture_output=True, text=True, check=True).stdout.split('\n')
for f in files:
    if not f or f.startswith(SKIP) or f in SKIP: continue
    os.makedirs(os.path.join(OUT, os.path.dirname(f)), exist_ok=True)
    shutil.copy2(os.path.join(ROOT, f), os.path.join(OUT, f))

taken = set(os.listdir(OUT))
urls = []
LASTMOD = {}
def crumb_html(cs): return '<div class="crumb">' + ' › '.join(f'<a href="{u}">{esc(c)}</a>' for c, u in cs) + '</div>'

# 2. articles
for a in ART:
    assert a['id'] + '.html' not in taken, a['id']
    refs = Refs()
    info = ''.join(f'<tr><th>{md(k)}</th><td>{md(v, refs)}</td></tr>' for k, v in a.get('info', []))
    body_html = blocks(a['body'], refs)
    see = ''.join(f'<li><a href="/{i}">{esc(title_of(i))}</a></li>' for i in a.get('see', []) if exists(i))
    fam = fam_of(a)
    cs = [('Main page', '/'), (fam['name'], '/fam-' + slug(fam['name']))]
    fig = (f'<figure><img src="/{esc(a["img"])}" alt="{esc(plain(a.get("cap") or a["title"]))}"><figcaption>{md(a.get("cap") or "", refs)}</figcaption></figure>' if a.get('img') else '')
    nb = neighbours(a)
    nbh = ('<nav class="nbr">' + (f'<a href="/{nb[0]}">← {esc(title_of(nb[0]))}</a>' if nb[0] else '<span></span>') + '<a href="/numbers">All model numbers</a>'
           + (f'<a href="/{nb[1]}">{esc(title_of(nb[1]))} →</a>' if nb[1] else '<span></span>') + '</nav>') if nb else ''
    pics = ([a['img']] if a.get('img') else []) + re.findall(r'^\{\{img:([^|}]+)', a['body'], re.M)
    if pics: IMAGES[a['id']] = pics
    body = (crumb_html(cs) + f'<article><h1 class="atitle">{esc(a["title"])}</h1><p class="short">{esc(a.get("short", ""))}</p>'
            + (f'<aside class="ibox">{fig}<table>{info}</table></aside>' if info or fig else '') + body_html
            + (f'<h2>See also</h2><ul>{see}</ul>' if see else '') + nbh
            + (f'<h2>References</h2><ol>' + ''.join(f'<li id="ref-{n}">{cite(k, refs.locs[k])}</li>' for n, k in enumerate(refs, 1)) + '</ol>' if refs else '')
            + '</article>')
    desc = a.get('short', '') or a['title']
    if len(desc) < 110: desc = desc.rstrip('.') + '. ' + plain(a['body'])
    urls.append(page(a['id'], a['title'], short(desc), body, a.get('img'), 'Article', crumbs=cs, modified=LAST.get(a['id']), published=FIRST.get(a['id'])))
    LASTMOD[a['id']] = LAST.get(a['id'])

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
        r = page(f'c{m["key"]}-{c["id"]}', f'{c["title"]} ({m["title"]})', desc, body, None,
                 crumbs=[('Catalogues', '/catalogues'), (m['title'], '/source-' + m['source'])], modified=file_date(m['file']))
        urls.append(r); LASTMOD[r] = file_date(m['file'])

# 4b. every single catalogue page, with its picture and typed text
def cimg(m, pg):
    i = pg.get('i', pg['p']); n = (i - 1) // m['per'] + 1 if m.get('per') else i
    return re.sub(r'\{i:(\d)\}', lambda x: str(n).zfill(int(x.group(1))), m['img'])
def cpos(m, pg):
    if not m.get('per'): return ''
    j = (pg.get('i', pg['p']) - 1) % m['per']
    return f'object-fit:cover;object-position:{(j * 100 / (m["per"] - 1)) if m["per"] > 1 else 0:.2f}% 0;aspect-ratio:{m.get("ar") or "639/905"};max-width:100%;width:420px'
for m, secs in CATS:
    seq = sorted([(pg, c) for c in secs for pg in c["pages"]], key=lambda x: x[0].get("i", x[0]["p"]))
    d = file_date(m['file'])
    for n, (pg, c) in enumerate(seq):
        rid = f'{m["pre"]}-{pg["p"]}'
        if rid in MADE: continue
        lab = pg.get('label') or f'Page {pg["p"]}'
        lab = lab if lab.lower().startswith('page') else f'Page {lab}'
        prv, nxt = (seq[n - 1][0] if n else None), (seq[n + 1][0] if n + 1 < len(seq) else None)
        nav = ('<nav class="nbr">' + (f'<a href="/{m["pre"]}-{prv["p"]}">← Page {esc(prv.get("label") or prv["p"])}</a>' if prv else '<span></span>')
               + f'<a href="/c{m["key"]}-{c["id"]}">{esc(c["title"])}</a>' + (f'<a href="/{m["pre"]}-{nxt["p"]}">Page {esc(nxt.get("label") or nxt["p"])} →</a>' if nxt else '<span></span>') + '</nav>')
        img = '' if pg.get('missing') else f'<p><img src="/{esc(cimg(m, pg))}" style="{cpos(m, pg)}" alt="{esc(lab)} of {esc(m["title"])}" loading="lazy"></p>'
        text = ''.join(f'<p>{esc(t)}</p>' for t in pg.get('t', []))
        cs = [('Catalogues', '/catalogues'), (m['title'], '/source-' + m['source']), (c['title'], f'/c{m["key"]}-{c["id"]}')]
        body = (crumb_html(cs) + f'<h1 class="atitle">{esc(m["title"])}: {esc(lab.lower() if lab.startswith("Page ") else lab)}</h1>'
                + f'<p class="short">In the section {esc(c["title"])}.</p>' + ('<p class="note">This page is missing from the scan.</p>' if pg.get('missing') else '')
                + img + (f'<h2>Typed text of the page</h2>{text}' if text else '') + nav)
        desc = short(f'{lab} of {m["title"]} ({c["title"]}): the scan and its typed text. ' + ' '.join(pg.get('t', [])))
        r = page(rid, f'{m["title"]}, {lab.lower() if lab.startswith("Page ") else lab}', desc, body, None, crumbs=cs[:3], modified=d)
        urls.append(r); LASTMOD[r] = d
        if not pg.get('missing'): IMAGES[r] = [cimg(m, pg)]

# 5. sources
THIN = 0
cites = {}
for a in ART:
    for sid in set(re.findall(r'\{\{r:([\w-]+)', json.dumps(a, ensure_ascii=False))): cites.setdefault(sid, []).append(a)
# a source page with nothing on it but a citation used by one article is kept out of search engines (readers still reach it from the references)
via_of = {s['via'] for s in S.values() if s.get('via')}
def thin(sid, s): return not s.get('reader') and not s.get('pocket') and sid not in via_of and len(cites.get(sid, [])) <= 1
for sid, s in S.items():
    used = ''.join(f'<li><a href="/{a["id"]}">{esc(a["title"])}</a></li>' for a in cites.get(sid, []))
    body = (f'<div class="crumb"><a href="/sources">Sources</a></div><h1 class="atitle">{esc(s["title"])}</h1>'
            f'<p class="short">{esc(s.get("kind", ""))}</p><p><b>Full citation:</b> {md(s["cite"])}</p>'
            + (f'<h2>Articles that cite it</h2><ul>{used}</ul>' if used else ''))
    th = thin(sid, s)
    r = page('source-' + sid, s['title'], short(f'{s["title"]}. {plain(s["cite"])}'), body, (s.get('pocket') or {}).get('cover'), crumbs=[('Sources', '/sources')],
             extra_head='<meta name="robots" content="noindex,follow">' if th else '')
    if not th: urls.append(r); LASTMOD[r] = s.get('added')
    THIN += th

# 6. list pages and the main page
az = sorted(ART, key=lambda a: a['title'])
alist = '<ul>' + ''.join(f'<li><a href="/{a["id"]}">{esc(a["title"])}</a>: {esc(a.get("short", ""))}</li>' for a in az) + '</ul>'
urls.append(page('browse', 'Browse all articles', f'All {len(ART)} articles in the Stanley Tools Wiki, A to Z.', f'<h1 class="atitle">Browse all articles</h1>{alist}'))
CATGROUPS = [('34', 'Catalogue No. 34, every edition'), ('other', 'Other catalogues and price lists'), ('extra', 'Instruction booklets and collected pages')]
clist = ''.join(f'<h2>{esc(h)}</h2><ul>' + ''.join(f'<li><a href="/source-{m["source"]}">{esc(m["title"])}</a>: {esc(m.get("note", ""))}</li>' for m, _ in CATS if m.get('group', 'other') == g) + '</ul>' for g, h in CATGROUPS)
urls.append(page('catalogues', 'Catalogues', "Stanley's own trade catalogues and price lists, scanned page by page, with the typed text of every page.", f'<h1 class="atitle">Catalogues</h1>{clist}'))
# the same groups as SRCGROUPS in index.html
SRCGROUPS = [('stanley', "Stanley's own catalogues, price lists and booklets", ['Trade catalogue', 'Price list', 'Instruction booklet', 'Instruction sheet', 'Pocket catalogue', 'Trade brochure', 'Catalogue extracts']),
             ('books', 'Books, histories and type studies', ['Book', 'Company history', 'Collector publication', 'Type study']),
             ('journals', 'Gristmill and other journal and magazine articles', ['Journal article', 'Magazine article', 'Article', 'Newsletter', 'Magazine', 'Trade journal']),
             ('web', 'Websites', ['Web reference', 'Web article', 'Company website', 'Encyclopedia']),
             ('patents', 'Patents', ['Patent']),
             ('people', "Collectors' posts, discussion comments and emailed corrections", ['Collector post', 'Talk page comment', 'Emailed correction']),
             ('other', 'Other', [])]
def src_group(s): return 'stanley' if s.get('reader') or s.get('pocket') else next((g for g, _, ks in SRCGROUPS if s.get('kind') in ks), 'other')
def src_year(s):
    m = re.search(r'\b(1[89]\d\d|20\d\d)\b', s['title'] + ' ' + plain(s.get('cite', '')))
    return int(m.group(1)) if m else 9999
slist = (f'<p>Every reference on this wiki links to one of these {len(S)} sources. Each source\'s page gives the full citation and lists the articles that use it.</p>'
         + ''.join(f'<h2 id="sg-{g}">{esc(h)} ({len(xs)})</h2><ul>' + ''.join(f'<li><a href="/source-{k}">{esc(s["title"])}</a>: {esc(s.get("kind", ""))}</li>' for k, s in xs) + '</ul>'
                   for g, h, _ in SRCGROUPS
                   for xs in [sorted(((k, s) for k, s in S.items() if src_group(s) == g), key=lambda x: (src_year(x[1]), x[1]['title']))] if xs))
urls.append(page('sources', 'Sources', 'Everything the Stanley Tools Wiki draws on: catalogues, books, research and collectors\' notes.', f'<h1 class="atitle">Sources</h1>{slist}'))
# 6b. families, categories, the type-study list, model numbers and "What do I have?"
def row(a): return f'<li><a href="/{a["id"]}">{esc(a["title"])}</a>' + (' · has an identification tool' if a.get('typestudy') else '') + f'<p>{esc(a.get("short", ""))}</p></li>'
def num_sort(a): return [int(t) if t.isdigit() else t for t in re.split(r'(\d+)', a['title'])]
famgrid = '<ul>' + ''.join(f'<li><a href="/fam-{slug(f["name"])}">{esc(f["name"])}</a>: {esc(f["blurb"])}</li>' for f in FAMS if any(fam_of(a) is f for a in ART)) + '</ul>'
for f in FAMS:
    xs = sorted([a for a in ART if fam_of(a) is f], key=num_sort)
    if not xs: continue
    r = page('fam-' + slug(f['name']), f['name'], short(f'{f["name"]} in the Stanley Tools Wiki: {f["blurb"]}. {len(xs)} articles: ' + ', '.join(a['title'] for a in xs)),
             crumb_html([('Browse by family', '/browse')]) + f'<h1 class="atitle">{esc(f["name"])}</h1><p class="short">{esc(f["blurb"])}</p><ul class="res">' + ''.join(row(a) for a in xs) + '</ul>',
             f['img'] or None, crumbs=[('Browse by family', '/browse')])
    urls.append(r)
catn = {}
for a in ART:
    for c in a.get('cats', []): catn.setdefault(cat_slug(c), (c, []))[1].append(a)
for cs_, (c, xs) in catn.items():
    if 'category-' + cs_ in MADE: continue
    xs = sorted(xs, key=num_sort)
    urls.append(page('category-' + cs_, c, short(f'Articles in the category {c}: ' + ', '.join(a['title'] for a in xs)),
                     f'<div class="crumb">Category</div><h1 class="atitle">{esc(c)}</h1><ul class="res">' + ''.join(row(a) for a in xs) + '</ul>'))
ts = [a for a in ART if a.get('typestudy')]
urls.append(page('type-studies', 'Identify your tool', f'Date and identify your Stanley tool: {len(ts)} interactive type studies, from bench planes to levels. Answer a few questions about what you can see.',
                 '<h1 class="atitle">Identify your tool</h1><p class="short">Pick your tool, then answer a few questions about what you can see on it.</p><ul class="res">'
                 + ''.join(f'<li><a href="/{a["id"]}">{esc(a["typestudy"].get("title") or a["title"])}</a><p>{len(a["typestudy"]["types"])} types · {esc(a["typestudy"].get("range", ""))}</p></li>' for a in ts) + '</ul>'))
ntab = ('<table><thead><tr><th>No.</th><th>Tool</th><th>Family</th></tr></thead><tbody>'
        + ''.join(f'<tr><td>{esc(x["n"])}</td><td><a href="/{x["href"]}">{esc(x["title"])}</a><br><small>{esc(x["what"])}</small></td><td>{esc(fam_of(byId[x["to"]])["name"])}</td></tr>' for x in NUMS) + '</tbody></table>')
urls.append(page('numbers', 'Stanley model numbers', short(f'Every Stanley model number in the wiki, {len(NUMS)} in all, in number order: planes, spoke shaves, levels, squares, gauges and rules. Find the number on your tool and look it up.'),
                 '<h1 class="atitle">Stanley model numbers</h1><p class="short">Every model number on this wiki, in number order. Find the number cast or stamped on your tool, then look it up here.</p>' + ntab))
urls.append(page('what-do-i-have', 'What do I have?', 'How to identify an old Stanley tool: find its model number, look it up, then date it with an identification tool or the catalogues.',
                 '<h1 class="atitle">What do I have?</h1><p class="short">A few steps to find out what your tool is and roughly when it was made.</p><ol>'
                 '<li><b>Find the model number.</b> Look for a number cast or stamped on the tool, then look it up in the <a href="/numbers">list of model numbers</a>.</li>'
                 '<li><b>No number, or can\'t read it?</b> Pick the kind of tool from the families below.</li>'
                 f'<li><b>Date it.</b> {len(ts)} tools have an <a href="/type-studies">identification tool</a>.</li>'
                 '<li><b>Compare it with the catalogues.</b> Stanley\'s own <a href="/catalogues">catalogues</a> show each tool as it was sold.</li>'
                 '<li><b>Still not sure?</b> Ask on the <a href="/discuss">community page</a>.</li></ol><h2>Tool families</h2>' + famgrid))
home_desc = ("An independent encyclopedia of antique hand tools, mostly Stanley planes: dating and identifying them, every model's history, "
             "and Stanley's own catalogues from 1892 to the 1950s, page by page.")
page('', 'Stanley Tools Wiki', short(home_desc), f'<h1 class="atitle">Stanley Tools Wiki</h1><p>{esc(home_desc)}</p><p><a href="/catalogues">Catalogues</a> · <a href="/sources">Sources</a></p>{alist}', kind='WebSite')
urls.insert(0, '')

# 7. sitemap and robots
with open(os.path.join(OUT, 'sitemap.xml'), 'w', encoding='utf-8') as f:
    f.write('<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:image="http://www.google.com/schemas/sitemap-image/1.1">\n')
    for u in urls:
        lm = f'<lastmod>{LASTMOD[u]}</lastmod>' if LASTMOD.get(u) else ''
        im = ''.join(f'<image:image><image:loc>{esc(SITE + "/" + i)}</image:loc></image:image>' for i in IMAGES.get(u, []))
        f.write(f'<url><loc>{esc(SITE + "/" + quote(u))}</loc>{lm}{im}</url>\n')
    f.write('</urlset>\n')
with open(os.path.join(OUT, 'robots.txt'), 'w') as f:
    f.write(f'User-agent: *\nAllow: /\n\nSitemap: {SITE}/sitemap.xml\n')
print(f'built {OUT}: {len(urls)} pages in the sitemap ({THIN} thin source pages left out), {len(os.listdir(OUT))} top-level files')
