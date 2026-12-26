# Stanley Tools Wiki: instructions for Claude

This repository is a Wikipedia-style encyclopedia of antique hand tools. It is a static site: `index.html` renders everything from two data files. GitHub Pages serves the repository as-is, so there is no build step.

The repository is github.com/stanleytoolswiki/stanleytoolswiki.github.io and the live site is https://stanleytoolswiki.com/ (a Porkbun domain; its DNS points at GitHub Pages, and the `CNAME` file in the repository names the domain, so keep that file). The old address https://stanleytoolswiki.github.io/ redirects there. Commits go out as "Stanley Tools Wiki" <stanleytoolswiki@gmail.com> through the `stanleytoolswiki` GitHub account, set in this repository's local git config. Never commit or push under any other name, email or account.

## Addresses and publishing
- **The site is closed for now (owner's decision, 26 December 2026)** while the owner gathers sources and asks permission. `.github/workflows/pages.yml` has `MAINTENANCE: "on"`, so only the work-in-progress page in `maintenance/` is published: every address shows it (with a 404 status for all but the main page), it carries `noindex`, and robots.txt allows crawling so search engines see that and drop the old pages. Keep working on `wiki.json` and the rest as usual; nothing else goes live. To reopen, set `MAINTENANCE` to `"off"` only when the owner asks.
- Every page has a real address: stanleytoolswiki.com/stanley-no-4, /c1914-bench-planes, /source-walter, /page-69. Inside `index.html` links are written `href="/id"`; the script catches clicks and shows the page without reloading. Old `#id` links still work and are turned into the new form.
- A GitHub Action (`.github/workflows/pages.yml`) publishes the site on every push to main. It runs `build/site.py`, which copies the tracked files (leaving out CLAUDE.md, build/ and .github/) and writes one HTML file per article, redirect, catalogue section, single catalogue page (`page-69`, `p1902-41`), source, tool family (`fam-planes`), category, and the Identify, Model numbers and What do I have? pages, each with its own title, description, link-preview tags, breadcrumbs, dates and the text and pictures already in it, plus `sitemap.xml` (with last-changed dates and images) and `robots.txt`. Those files are never committed. To keep 4,000-odd pages small, the build moves the page's styles and script into shared files, `assets/site-<hash>.css` and `.js`. Article dates come from `git log` of wiki.json, so the Action checks out the full history (`fetch-depth: 0`). The build reads `FAMS` out of `index.html` with a regular expression: keep its one-family-per-line format. Run `python3 build/site.py /tmp/_site` to check a build (about 40 seconds); a page id that clashes with a real file stops the build.
- Addresses without their own file (a search) fall through to `404.html`, which sends the reader to the main page with the address, and the script shows the right page.
- Finding aids: `/numbers` lists every model number (articles and redirects) with jump links by hundreds, `/what-do-i-have` walks a newcomer from markings to the right article, and each article ends with previous/next links to the neighbouring model numbers in its family. Titles name the tool type as well as the number ("Stanley No. 4 smooth plane").
- Google Search Console was set up by the owner on 24 December 2026 as a Domain property, verified by a `google-site-verification` TXT record at Porkbun (keep that record), and the sitemap https://stanleytoolswiki.com/sitemap.xml was submitted (a Domain property needs the full sitemap address). Bing Webmaster Tools is not set up yet; it can import the site from Search Console.

## Working in Claude Code
- Preview the site locally with `python3 -m http.server 8000` in this folder, then open http://localhost:8000. Pages open from the links; reloading a page other than the main page needs the published-style server, so for that build the site (`python3 build/site.py /tmp/_site`) and serve that folder with a server that tries `<path>.html`. Opening `index.html` directly from disk won't load the data files.
- `wiki.json` is the source of truth: edit it directly. Keep it valid JSON (check with `python3 -m json.tool wiki.json > /dev/null`) before committing.
- `private-sources/` holds full copies of sources for fact-checking: Patrick Leach's Blood and Gore pages (`leach/stanN.htm` and `.txt`, part N of his guide). It is listed in `.gitignore` and must never be committed or published. Save new web pages and PDFs the owner wants checked there too.
- When finished with a change, commit with a short message saying what changed, and push only when the owner asks.

## Files

- `wiki.json` holds the encyclopedia: `sources` (an object keyed by source id) and `articles` (an array). **This is the file you edit when new material comes in.**
- `wiki.json` also holds `catalogues`, the list of scanned catalogues. Each entry names its data file, its source id, its page-image pattern and the prefix for page links.
- `articles.json` holds the 1914 Stanley Catalogue No. 34 and `catalogue-1902.json` the 1902 Catalogue No. 28 excerpt, each split into sections with machine-read text. Change them only to fix catalogue data.
- `catalogue-1934.json` and `img/c1934/` (four pages per image file, `per: 4`): Stanley Catalogue No. 34, text copyright 1929, April 1934 edition, with a lettered supplement (pages A–V, link as `#p1934-A`). Printed pages 18–19 are missing from the scan. The owner confirmed the scans may be published.
- `catalogue-1958.json` and `img/c1958/` (four pages side by side per image file, `per: 4` in the registry): Stanley Catalog No. 34 of about 1958 (undated; year from the scan's source), 228 pages, page number = image number. Its page text is machine-read and messy, so check facts against the page image. The owner supplied the scan; it carries no copyright notice.
- `wiki.json` → `redirects` maps other model numbers to the article that covers them (see House rules).
- `img/cat/` holds catalogue figures cropped for article infoboxes.
- `img/c<key>/` holds each catalogue's page scans packed side by side in strips (`s01.jpg`…, `per` pages per file in the registry; 8 for the 1902, 1914 and newer catalogues). `img/` also holds article figures (`fig-*.jpg`).
- `catalogue-1909.json`, `-1916` (the scan labelled 1915; its title page says copyright 1916), `-1929`, `-1940` (Industrial Catalog No. 50), `-1941`, `-1949`, `-1953`, `-1955` (Catalog No. 55A) and `-1957` (Combined Price Book): added December 2026 from the owner's scans. Their sections were grouped by machine from page headings or page text, so section titles are rough; the page images are the authority.
- `index.html` is the site itself. Change it only when the owner asks for a new feature or a change to the layout. Many readers are older collectors: keep text at 15px or larger (body 18px), links in reading text underlined, labels in plain words ("Discussion", not "Talk"; "typed text read by computer", not "OCR"), and every page with an obvious next step.

## Brand
The owner's brand kit (December 2026): logos in `img/brand/`. The header is `plane-icon.svg` (`plane-icon-dark.svg`, with its ivory outline, in dark mode) beside the name and tagline set as real text in Lora and Inter, loaded only for those letters, so the tagline can stay at 15 px; on screens 520 px or narrower the tagline is dropped. On the main page the header search is hidden on wide screens because the welcome box has its own. `horizontal-logo.svg` is used on the 404 page, `collector-seal.svg` in the footer, `link-preview.jpg` as the default link-preview picture), and the favicons, home-screen icons and `site.webmanifest` at the top of the repository. Colours are CSS variables near the top of `index.html`: forest green `--brand` #173A29 (header bars, panels, infobox titles, buttons, footer, headings), ivory `--ivory` #F7F2E7 (header and shaded boxes), antique brass `--brass` #B08C51 and rosewood `--rose` #603523 for thin accents. Links stay blue and red links red. Don't stretch, recolour or add effects to the logos.

## Source format (in `wiki.json` → `sources`)

```json
"fb-circular": {
  "title": "Facebook post: early iron circular planes and the No. 13",
  "kind": "Collector post",
  "cite": "Full citation. ''Italics'' use double single-quotes.",
  "url": "optional link",
  "via": "optional id of the source this one is known through",
  "added": "YYYY-MM-DD"
}
```

When a post mentions a book, article or catalogue, add that work as its own source with `"via"` pointing to the post.

The Sources page (`/sources`) groups sources by `kind` (Stanley's own catalogues and booklets, books, journal articles, websites, patents, collectors' posts and corrections, other), oldest first, with a filter box. The groups are `SRCGROUPS` in `index.html` and the same list in `build/site.py`: when you use a new `kind`, add it to both. A source page with nothing but its citation (no page reader or pictures, no works known through it, cited by at most one article) is built with `noindex` and left out of the sitemap; readers still reach it from the references.

## Article format (in `wiki.json` → `articles`)

```json
{
  "id": "stanley-no-13",
  "title": "Stanley No. 13",
  "type": "Tool | Tool type | Person | Company | Topic",
  "short": "One-line description",
  "info": [["Maker", "[[stanley-rule-and-level|Stanley]]"], ["First sold", "1869{{r:vanpernis}}"]],
  "img": "img/fig-....jpg or null",
  "cap": "Image caption, with a footnote if needed",
  "body": "Paragraphs separated by blank lines.\n\n## Heading\nText...",
  "aka": "other names, model numbers, spellings (used by search)",
  "cats": ["Tools", "Planes"],
  "see": ["related-article-id"]
}
```

Markup inside `info`, `cap` and `body`:

- `[[article-id]]` or `[[article-id|link text]]` links to an article. Linking to an id that doesn't exist yet is fine: it shows as a red link and appears under Articles not yet written (`/articles-not-yet-written`; the old address `/wanted` still works).
- `[[cat:section-id|text]]` links to a 1914 catalogue section. `[[source:id|text]]` links to a source page.
- `{{r:source-id}}` or `{{r:source-id|p. 71}}` adds a numbered footnote.
  Footnotes are numbered by source, as on Wikipedia: every citation of one source shares one entry in the reference list, which gives the citation once and then "Pages cited" (merged and sorted, such as "pp. 36–38, 47"; for a catalogue with a page reader, each page is a link to its scan). Each footnote still keeps its own page, which shows when the reader clicks it. So keep the page in every `{{r:…|p. N}}`.
- `{{cn}}` marks a statement that needs a source.
- `{{img:path|caption}}` on its own line (with blank lines around it) shows a picture inside the article text; `[[page:catalogues|text]]` links to a site page such as the Catalogues list.
- `### ` starts a sub-heading inside a section.
- A table: a block whose every line starts with `| `, cells separated by ` | ` (spaces around the bar), the first line the header. Use it for a tool's catalogue listings (year with footnote, cutters or sizes, weight, price, and a `[[page:p1902-41|p. 41]]` link to the scan) instead of long dated bullets; put the extras in a few bullets under it.
- A row of page pictures: a block whose every line is `{{pg:<catalogue key>:<printed page>|caption}}`, such as `{{pg:1914:86|1914 catalogue}}` or `{{pg:b45:8|Its cutter list}}`. Each picture opens that page in its reader. Captions are plain text (no links or footnotes). Use a row under a catalogue table or an instructions paragraph, rather than retelling the pages in the text.
- `''text''` for italics, `- ` at the start of a line for a bullet, `## ` for a section heading.
- A paragraph starting with `!! Sources differ.` is shown as a highlighted box. Use it whenever sources disagree.

## When the owner pastes new material

1. Add the material as a source, plus any works it cites (with `via`).
2. Find every subject it touches: tools, models, people, companies, tool types, events.
3. Add the new facts to existing articles, with footnotes, in the right sections. Create new articles where a subject has enough material to stand alone.
4. Link generously. Link the first mention of each subject in every article, add `see` entries, and use red links for subjects worth writing about later.
5. If the 1914 catalogue (`articles.json`) covers the same tool, cite the page and say what it shows.
6. Give the owner a short summary of what changed, then commit with a clear message and push when the owner says to.

## House rules
- Pictures: catalogue engravings and photos are cropped from the catalogue scans into `img/cat/<year>-<name>.jpg`, captioned with the catalogue and page. When one engraving stands for a group of sizes, the caption says so ("pictured with the Nos. 5 to 8"). Photos of real examples must be the owner's own or given with permission; never take pictures from other collectors' sites, dealers or auctions. Catalogue page scans are packed eight to a file in strips; article pictures are ordinary separate files. There is no limit on the number of files (the owner dropped the old 512-file limit in December 2026).
- Read sources in full, not from summaries. Download web pages and save the full text in `private-sources/` (listed in `.gitignore`, never pushed or published, since the copies belong to their authors). Check every date, number and claim against that full text before it goes into an article.
- When one article covers several model numbers (Nos. 9½, 15, 16 and 17; Nos. 51 and 52), every other number gets a redirect in `wiki.json` under `redirects`: `{"stanley-no-15-block-plane": {"title": "Stanley No. 15 block plane", "to": "stanley-no-9-half", "note": "The 7-inch version of the No. 9½."}}`. Redirects show in search, open the target article with a "Redirected from" line, and make `[[stanley-no-15-block-plane]]` a working link. Only give a number its own article when there's enough to say that differs.
- Patrick Leach's Blood and Gore (supertool.com): his entry page says the content is copyrighted but free to use for educational purposes, as long as you give proper reference and credit to Patrick Leach and www.supertool.com. (His older preface says no part may be reproduced without written permission, so stay modest.) So: summarize specific points from his entries in the wiki's own words, each footnoted to the right part of his guide, and keep the "Further reading" links. Never paste or closely reword whole entries, never mirror his guide page by page, and never use his photos. Build plane listings from the catalogues first and add Leach where he adds something.
- Every plane in Leach's guide now has an article or a redirect. Starter articles built from his entry headers carry a `leach` field (`{"page": 12, "num": "110"}`) naming the part of his guide (stanN.htm) and the entry. To finish one, read that entry in full and add "Dates and changes" and "For collectors" sections in the wiki's own words, footnoted to `leach-bg-N` (part 2 is `leach-bg`), then add the 1902 and 1914 catalogue listings, and remove the matching items from `needs`.
- Each article has at most one `## In Stanley's catalogues` section: add new catalogues to its dated list, never a second section.
- Article layout (set December 2026 after a readability review; about 60% of readers use phones or tablets):
  - The opening paragraph summarizes the article in 2–4 sentences: what the tool is, who designed it, when it was made, and the one thing a collector should know. On phones it shows above the infobox, so it carries the article. Every fact in it must be footnoted. A sentence giving the catalogue price span ("Its catalogue price went from $1.50 in 1892 to $9.20 in 1955.") is fine when both prices are for this model.
  - Standard section order: any background sections (How it works, Design, Origins), then Dates and changes, Identify your …, In Stanley's catalogues, Stanley's instructions, For collectors, then See also. Further reading is shown after References automatically. Topic articles whose type-study tool sits in a background section keep their own order.
  - Catalogue listings are a table: `| Catalogue | What it lists | Price | Page`. The Catalogue cell holds the year and its footnote, Price only a single price for this model (rows that list several models keep their prices in the text and show "–"), and Page a `[[page:p1902-41|p. 41]]` link. Details shared by every row go in one line under the table: "In every listing above: …". On phones each row shows as a small card.
  - Infobox rows are never named after a year: put list prices in one "Prices" row ("1902: $2.75; 1914: $3.10").
- The site's layout on phones (700 px wide or less): each `##` section folds closed under its heading with an "Open all sections" button, and a footnote opens in a panel at the bottom of the screen instead of jumping to the reference list. On a type-study page the tool's own heading is hidden when the section heading above it says the same.
- Don't name an article section or infobox row after a single catalogue ("In the 1914 catalogue", "1914 listing"). When a tool appears in several catalogues, give one dated list or timeline under "In Stanley's catalogues", and add each new catalogue to it.

- Write like Wikipedia: state facts plainly and let the footnote say where they come from ("Stanley made it from 1898 to 1977.{{r:walter|p. 276}}", not "John Walter dates it from 1898 to 1977"). Name a source or person in the text only for an opinion ("Leach finds it awkward to hold"), inside a `!! Sources differ.` box, or for a named piece of research (Sheffield's type study, Kaune's Bed Rock study). Don't merge differing figures into one; when a fact rests on a single collector's observation, say so in the wording ("one collector reports…"). Footnotes carry the credit: one source per discussion thread, listing the people whose comments were used.
- Write every article in your own words. Never paste the source's text. Short quotes (under 15 words) are fine for key wording, like a memo.
- Every fact needs a footnote. Anything you know but can't source gets `{{cn}}`. Don't add facts from memory without marking them.
- Credit researchers by name when the owner provides it. Facts from a single collector are that collector's findings: say so when they are opinions ("arguably the best ever made").
- When sources disagree, keep both versions, each with its footnote, in a `!! Sources differ.` box.
- Keep ids lowercase with hyphens. Never rename an existing id: other articles link to it.
- In the US, works published in 1930 or earlier are public domain as of 2026, and the cutoff moves forward one year every January 1 (1931 in 2027, and so on). The owner decided (December 2026) that Stanley's trade catalogues and price lists of every year are published in full, scans and text: US works from 1931 to 1963 kept copyright only if it was renewed, and trade catalogues were almost never renewed. The owner extended this (December 2026) to Stanley's own instruction booklets, such as ''Stanley Rafter and Framing Squares'', when they are useful to collectors and woodworkers: publish their scans with a page reader too. Books by others, magazine articles and collectors' photos keep their own rules.

## Discussions (Talk pages)

Each article has a Talk tab, and `#discuss` is a general community page. `config.js` chooses the comment service:

- **giscus** (the default): comments are stored in this repository's GitHub Discussions, and commenters need a free GitHub account. Each article's thread is titled `Talk: <article title> [<article id>]`; the community page uses `Community discussion`.
- **Cusdis**: deprecated by its maker in July 2026 (repository archived). The code path remains in `index.html` but don't use it for new setups.

Readers without a GitHub account use the "Email a correction" link at the foot of every article (and in starter-article boxes). It opens an email to stanleytoolswiki@gmail.com with the subject `Correction: <article title> [<article id>]`. Until giscus is set up, the Talk tabs show a note pointing to that email address.

giscus setup: Discussions is on for this repository, and `config.js` uses the built-in **Announcements** category (announcement type, so only maintainers and the giscus app start threads; GitHub's API can't create categories). The repo ID and category ID are filled in. The giscus app (github.com/apps/giscus) must be installed on this repository for Talk pages to work.

After changing `index.html`, or moving, renaming or deleting any image or data file that pages point to, raise `SITE_VERSION` near the top of its script and `site_version` at the top of `wiki.json` to the same new number: browsers holding an older copy of the page then reload it once by themselves.

After changing `config.js`, bump the `?v=` date on its `<script>` tag in `index.html` so browsers don't keep the old copy (GitHub Pages lets them cache it for 10 minutes).

When the owner pastes in Talk page comments or emailed corrections, or asks you to check the Talk pages (read them with the `gh` CLI):

1. Treat each useful comment as a new source: add it to `sources` with `"kind": "Talk page comment"` (or `"Emailed correction"`), the commenter's name, the date and the article it was posted on.
2. Propose article changes the same way as for pasted material, and apply them once the owner approves. Never post, approve or delete comments yourself.

## Pocket catalogues

Small catalogues known only from a few pictures are sources with a `pocket` object: `year`, `sort` (number for ordering), `blurb`, `article` (the article that tells their story), and optionally `cover` and `pages` (`[[image, caption], …]`). They are listed under "Pocket catalogues" on the Catalogues page, and each source page shows its pictures. Pictures live in `img/pocket/`. The owner decided that flat photos of catalogue pages published in 1930 or earlier may be taken from collector publications, credited in the source's `cite`; later Stanley pocket catalogues are covered by the owner's decision on trade catalogues (see House rules).

## Adding a new catalogue

1. Render every page to a JPEG (about 780 px wide, quality ~62) in `img/c<year>/`, numbered by position in the scan (`p01.jpg`, `p02.jpg`, …).
2. Write `catalogue-<year>.json`: an array of sections like the existing files. Each section has `id`, `title`, `cat`, `pp` (first and last printed page), `aka`, `intro` (in your own words), `models`, and `pages`. Each page has `p` (printed page number), `i` (image number), `t` (cleaned machine-read paragraphs), and optionally `label`, `"missing": true`, or `also` (other printed page numbers shown in the same image, as in the two-page spreads of the steel square booklet, `catalogue-fs.json`). Reuse section ids from other catalogues for the same subject, so the reader can link between years.
3. Add the catalogue to `wiki.json` → `catalogues` (with `group`: `"34"` for any edition of Catalogue No. 34, `"extra"` for instruction booklets and collected pages, left out for other catalogues; the Catalogues page lists the three groups under their own headings) (key, source id, file, title, page prefix such as `p1902`, image pattern such as `img/c1902/p{i:2}.jpg`, and a short note), and add its source with `"reader": "<key>"`.
4. Read prices and dimensions from the page images, not the machine-read text, before putting them in articles. Cite them as `{{r:<source-id>|p. N}}` with the printed page number. Link sections with `[[c<year>:<section-id>|text]]` (`[[cat:…]]` still means 1914).
5. Update every article the catalogue touches: add dated prices, sizes and descriptions alongside the other years, so articles show how each model changed.
6. Every Stanley trade catalogue gets a page reader with its scans, whatever its year (the owner's decision; see House rules).

## Type studies (identification tool)

An article can carry a `typestudy` object, rendered as an interactive "Identify your …" tool where `{{typestudy}}` appears in the body: readers answer questions and non-matching types fade out. Fields: `title`, `intro`, `source` (source id), `credit`, `features` (each with `id`, `short`, `q`, optional `help`, and `opts` of `{v, label}`), and `types` (each with `name`, `dates`, `points`, an optional `photo`, and `f`, mapping feature ids to a value, a list of values, or `"?"` when not recorded). A type never fades out on a feature it has no value for.

- Write questions about things a person can see on the tool in their hands, in plain words. Put the most telling features first.
- Prefer body features over parts that were often swapped (blades, fences, screws), and say so in `credit`.
- Give each feature about an often-swapped part (cap, cutter, knob, lateral, adjuster nut, fence, screws, handle) `"swap": true`. The tool counts body features double when no type fits every answer and names the closest types, with the swappable misfits flagged as possible replacements. Once a question about a swappable part can no longer change the result, it moves into a dimmed group further down; body questions always stay in view, since they are what reveals a swap. `points` must be a list of short strings.
- Photos: save the owner's photos of real examples as `img/types/<article-id>/<type>.jpg` (about 800 px wide) and set `photo` on the type. Use only photos the owner took or has permission to use.
- Guided extras (so far only on `bailey-planes`, turned on with `"guided": true`): buttons for one question at a time (with Back and Skip), all questions at once, and browsing the types; each type card gets an address (`/bailey-planes#type-11`), previous/next links and a Copy link button. Optional data: a feature's `img` (`{src, cap}`, a small "where to look" picture, cropped from a public-domain Stanley catalogue into `img/ts/<article-id>/`), `parts` (`{img, page, list: [[name, plain-word explanation], …]}`, a labelled parts drawing shown above the questions), and on each type a short `tag` and `"major": true` for a "Big change" marker. Never use drawings from other people's type studies (such as John Wells's).
- When two type studies disagree, keep one tool, note the disagreement in a `!! Sources differ.` box, and use `"?"` or a list of values where they conflict.

## Main page: featured article and "Did you know"

Both rotate weekly from lists in `wiki.json`. `featured` is a list of `{id, img, alt, text}`: `text` is a short summary in the wiki's markup (`'''bold'''` for the title, `[[links]]`), and every fact in it must already be footnoted in the article itself. `dyk` is a list of one-line facts starting "…that" and ending "?", each linking the article that sources it. The page shows one featured article and four facts a week, the same for every visitor. When an article is finished or a new find comes in, add it to these lists.

## Visit counts

GoatCounter (no cookies) counts visits; the dashboard is stanleytoolswiki.goatcounter.com, owned by the owner's account. The script tag sits under `config.js` in `index.html` with `no_onload`, and `countView()` counts each `#page` (article, catalogue page, search) as its own view a moment after the reader settles on it. GoatCounter ignores localhost, so the preview server never adds counts. The owner turns off counting for their own browsers at `#dont-count-me` (stored per browser in `localStorage` as `skipgc`). GoatCounter records each page as a path without the `#` (`/stanley-no-1`), and its dashboard links to that address; `404.html` sends any such address to `/#stanley-no-1`, so keep it. The About page's Privacy section describes this; keep it accurate if analytics change.

## Tool families and navigation

The sidebar has three groups: Find your tool, Catalogues and sources, Help the wiki. It marks the page being read (catalogue, source and family pages mark their list), and on wide screens it stays on screen while the page scrolls.

The main page, Browse and each article's breadcrumb group articles into tool families. The list is `FAMS` near the top of the script in `index.html`: each family has a name, the categories (`cats`) that put an article in it, a picture and a one-line blurb. An article belongs to the first family whose categories it has. When you start a new kind of tool (saws, braces, rules…), give its articles a shared category and add a family for it with a catalogue picture. Articles with a `typestudy` appear automatically under "Identify your tool"; give the type study a `range` such as "1883–1971".
