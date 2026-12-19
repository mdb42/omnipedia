"""File-based pages: Markdown in app/content/library/, served at /library/<slug>. Slugs are unique, so
[[slug]] links work from any page to any other. (Until the tree migration of 2026-12 the course pages were a
second section, app/content/wiki/ at /wiki/<slug>; `section` is still each page's physical directory, so after the
migration it is `library` for every page, and the old URLs redirect: app/routes.py.)

Each page is `<slug>.md` with a simple frontmatter block:

    ---
    title: Okapi BM25
    summary: One-sentence description shown in listings.
    tags: information retrieval, ranking
    parent: probabilistic-retrieval
    ---

Optional keys:
  - type: topic      marks a topic page: an overview plus a curated list of pages, written as [[links]] in the
                     body. A topic page without a parent is a collection (listed on /library by `order:`); one with
                     a parent is a unit.
  - parent: <slug>   the topic page the page sits under, used for the breadcrumb (Library / collection / unit /
                     page) and the collection's reading order. Pages can still be linked from any number of pages.
  - order: <n>       on a collection, its position on /library.
  - listed: false    on a collection: kept off /library and the per-collection tables (app/tree_rules.py).
  - date, authors, source: on a reading note, the paper it discusses
                     (shown in a header; `source` is the URL of the original).
The shape of the tree (one parent, no cycles, every page reaching a collection) is checked by app/tree_rules.py.

Body syntax: Markdown, plus
  - [[slug]] or [[slug|link text]] links to another article. Links to articles
    that do not exist yet render as muted, unlinked text (.wikilink-new), so
    the page never links to a 404.
  - $inline$ and $$display$$ math, rendered client-side by KaTeX.
  - Block shortcodes, each alone on its own line:
        {{figure: name.svg | Caption}}    image in app/static/wiki/<slug>/
        {{video: <YouTube id> | Caption}} privacy-enhanced YouTube embed
        {{demo: name | Caption}}          interactive demo, app/static/wiki/demos/<name>.js
        {{artifact: name.html | Caption}} standalone page in app/static/artifacts/ (section parked; see tools/artifacts/), shown in a
                                          sandboxed frame with a link to open it full screen
    Captions take inline Markdown, math and [[links]]. A figure's alt text is
    its caption as plain text. CI checks that every referenced file exists.
Articles are loaded once at startup. A page whose rendering is in the render cache built at deploy
(app/render_cache.py) and still matches is taken from it instead of being rendered again.
"""
import html as htmllib
import re
import sys
import time
from pathlib import Path

import markdown
from markdown.extensions.toc import slugify as toc_slugify
from markupsafe import Markup

from . import render_cache
from .static_media import media

CONTENT_DIR = Path(__file__).parent / 'content' / 'wiki'
SECTIONS = {'wiki': CONTENT_DIR, 'library': Path(__file__).parent / 'content' / 'library'}
_HEADING = re.compile(r'<h([23]) id="([^"]+)">(.*?)</h\1>', re.S)
_TAG = re.compile(r'<[^>]+>')


def _passages(html, title):
    """An article's rendered HTML split at its h2/h3 headings into plain-text
    passages: [{'heading', 'anchor', 'text'}]. The text before the first heading
    is the introduction, under the article's title. Math stays as TeX source."""
    parts, pos, heading, anchor = [], 0, title, ''
    for m in _HEADING.finditer(html):
        parts.append((heading, anchor, html[pos:m.start()]))
        heading, anchor, pos = htmllib.unescape(_TAG.sub('', m.group(3))).strip(), m.group(2), m.end()
    parts.append((heading, anchor, html[pos:]))
    out = []
    for heading, anchor, chunk in parts:
        chunk = re.sub(r'<script.*?</script>', ' ', chunk, flags=re.S)
        chunk = re.sub(r'</(p|li|tr|h4|figcaption|pre|blockquote)>', '\n', chunk)
        text = htmllib.unescape(_TAG.sub(' ', chunk))
        text = '\n'.join(re.sub(r'[ \t]+', ' ', line).strip() for line in text.splitlines())
        text = re.sub(r'\n{2,}', '\n', text).strip()
        if text:
            out.append({'heading': heading, 'anchor': anchor, 'text': text})
    return out

_FRONTMATTER = re.compile(r'\A---\s*\n(.*?)\n---\s*\n', re.S)
_WIKILINK = re.compile(r'\[\[([^\]|]+)(?:\|([^\]]+))?\]\]')
_DISPLAY_MATH = re.compile(r'\$\$(.+?)\$\$', re.S)
_INLINE_MATH = re.compile(r'(?<![\\$])\$(?!\s)([^$\n]+?)(?<!\s)\$(?!\d)')
_DOLLAR = chr(1)  # stands for a literal $ until the HTML is built
_FENCE = re.compile(r'^```.*?^```[^\n]*$', re.S | re.M)
_INLINE_CODE = re.compile(r'(?<!`)(`+)(?!`)[^\n]+?(?<!`)\1(?!`)')
SHORTCODE = re.compile(
    r'^\{\{\s*(figure|video|demo|artifact)\s*:\s*([^|}\n]+?)\s*(?:\|\s*([^\n]*?))?\s*\}\}[ \t]*$', re.M)
_ASSET_NAME = re.compile(r'^[A-Za-z0-9][A-Za-z0-9._-]*$')
_YOUTUBE_ID = re.compile(r'^[A-Za-z0-9_-]{11}$')


def _parse(text):
    meta, body = {}, text
    m = _FRONTMATTER.match(text)
    if m:
        body = text[m.end():]
        for line in m.group(1).splitlines():
            if ':' in line:
                key, value = line.split(':', 1)
                meta[key.strip()] = value.strip()
    meta['tags'] = [t.strip() for t in meta.get('tags', '').split(',') if t.strip()]
    return meta, body


def _protect(body):
    """Swap code blocks and math out before Markdown so it cannot mangle them
    (underscores, asterisks, backslashes). Returns (body, restore_fn)."""
    stash = []

    def keep(m):
        stash.append(m.group(0))
        return f'\x00{len(stash) - 1}\x00'

    def keep_math(m):
        # Escape for HTML; KaTeX reads the text content.
        stash.append(m.group(0).replace('&', '&amp;').replace('<', '&lt;').replace('>', '&gt;'))
        return f'\x00{len(stash) - 1}\x00'

    # Fenced code first, so $ inside code is left alone; then math.
    body = _FENCE.sub(lambda m: keep(m), body)
    # Inline code too, so `$b` and `d$` in one line are not read as math.
    body = _INLINE_CODE.sub(lambda m: keep(m), body)
    code_count = len(stash)
    body = _DISPLAY_MATH.sub(keep_math, body)
    body = _INLINE_MATH.sub(keep_math, body)
    # A $ left over is not math (a price, say). Mark it so KaTeX's auto-render,
    # which pairs any two dollar signs on the page, cannot read it as a delimiter.
    body = body.replace('$', _DOLLAR)

    def restore(html, code_pass):
        def put(m):
            i = int(m.group(1))
            return stash[i] if (i < code_count) == code_pass else m.group(0)
        return re.sub(r'\x00(\d+)\x00', put, html)

    return body, restore, stash


def _attr(text):
    return (text.replace('&', '&amp;').replace('"', '&quot;')
            .replace('<', '&lt;').replace('>', '&gt;'))


def _plain_caption(caption, stash):
    """A caption as plain text for alt and title attributes: math as its TeX
    source without dollar signs, [[links]] as their text, Markdown marks dropped."""
    def math(m):
        src = stash[int(m.group(1))]
        return src.replace('&lt;', '<').replace('&gt;', '>').replace('&amp;', '&').strip('$').strip()
    text = _WIKILINK.sub(lambda m: m.group(2) or m.group(1), caption)
    text = re.sub(r'[*_`]', '', text)  # math is still stashed here, so its _ and * survive
    text = re.sub(r'\x00(\d+)\x00', math, text).replace(_DOLLAR, '$')
    return re.sub(r'\s+', ' ', text).strip()


def _caption_html(caption):
    if not caption:
        return ''
    html = markdown.markdown(caption).strip()
    html = re.sub(r'\A<p>(.*)</p>\Z', r'\1', html, flags=re.S)
    return f'<figcaption>{html}</figcaption>'


def _shortcode_html(kind, arg, caption, stash, slug, assets):
    alt = _attr(_plain_caption(caption, stash))
    cap = _caption_html(caption)
    if kind == 'video':
        if not _YOUTUBE_ID.match(arg):
            raise ValueError(f'{slug}: bad YouTube id {arg!r}')
        return ('<figure class="wiki-video"><div class="video-frame">'
                f'<iframe src="https://www.youtube-nocookie.com/embed/{arg}" title="{alt}" loading="lazy" '
                'allow="accelerometer; clipboard-write; encrypted-media; gyroscope; picture-in-picture; web-share" '
                'referrerpolicy="strict-origin-when-cross-origin" allowfullscreen></iframe></div>'
                f'{cap}</figure>')
    if not _ASSET_NAME.match(arg):
        raise ValueError(f'{slug}: bad {kind} name {arg!r}')
    if kind == 'artifact':
        src = f'artifacts/{arg}'
        assets.append(src)
        return (f'<figure class="wiki-artifact"><div class="artifact-frame">'
                f'<iframe src="/static/{src}" title="{alt}" loading="lazy" sandbox="allow-scripts"></iframe>'
                f'</div>{cap}<p class="artifact-open"><a href="/static/{src}">Open full screen</a></p>'
                '</figure>')
    if kind == 'figure':
        src = f'wiki/{slug}/{arg}'
        assets.append(src)
        return f'<figure class="wiki-figure"><img src="{media.url(src)}" alt="{alt}" loading="lazy">{cap}</figure>'
    src = f'wiki/demos/{arg}.js'
    assets.append(src)
    return (f'<figure class="wiki-demo"><div class="demo" data-demo="{arg}">'
            '<noscript>This interactive demo needs JavaScript.</noscript></div>'
            f'{cap}</figure><script src="{media.url(src)}" defer></script>')


class Wiki:
    def __init__(self, content_dir=None, cache=render_cache.DEFAULT, sections=None):
        """content_dir: a single directory, loaded as the wiki section (tests);
        sections: {section: directory} of another tree (app/tree.py); by default both
        sections in SECTIONS. cache: the render cache file to take matching pages from
        (None for none); by default render_cache.CACHE_PATH for the site's own content
        and none for a content_dir or other sections."""
        if cache is render_cache.DEFAULT:
            cache = render_cache.CACHE_PATH if content_dir is None and sections is None else None
        t0 = time.perf_counter()
        dirs = ({'wiki': Path(content_dir)} if content_dir is not None else
                {k: Path(v) for k, v in sections.items()} if sections is not None else SECTIONS)
        self.articles = {}
        for section, directory in dirs.items():
            for path in sorted(Path(directory).glob('*.md')):
                if path.stem in self.articles:
                    raise ValueError(f'duplicate slug {path.stem!r} in {section} and '
                                     f'{self.articles[path.stem]["section"]}')
                meta, body = _parse(path.read_text(encoding='utf-8'))
                self.articles[path.stem] = {
                    'slug': path.stem,
                    'section': section,
                    'url': f'/library/{path.stem}',   # one URL form, whatever the directory
                    'title': meta.get('title', path.stem.replace('-', ' ').title()),
                    'summary': meta.get('summary', ''),
                    'tags': meta['tags'],
                    'type': meta.get('type', 'article'),
                    'parent': meta.get('parent') or None,
                    'listed': meta.get('listed', '').lower() != 'false',
                    'order': int(meta['order']) if meta.get('order', '').isdigit() else 999,
                    'date': meta.get('date', ''),
                    'authors': meta.get('authors', ''),
                    'source': meta.get('source', ''),
                    'body': body,
                    'links': {m.group(1).strip() for m in _WIKILINK.finditer(body)},
                }
        cached = render_cache.load(cache)
        self.cache_hits = 0
        for a in self.articles.values():
            a['backlinks'] = sorted(
                (b for b in self.articles.values() if a['slug'] in b['links']),
                key=lambda b: b['title'].lower())
            hit = cached and render_cache.lookup(cached, a['slug'], render_cache.page_key(a, self.articles))
            if hit:
                a['assets'], a['html'], a['passages'] = list(hit['assets']), Markup(hit['html']), hit['passages']
                self.cache_hits += 1
                continue
            a['assets'] = []
            a['html'] = self._render(a['body'], a['slug'], a['assets'])
            a['passages'] = _passages(str(a['html']), a['title'])
        if cache is not None:
            print(f'wiki: {len(self.articles)} pages, {self.cache_hits} from the render cache, '
                  f'{len(self.articles) - self.cache_hits} rendered, {time.perf_counter() - t0:.1f} s', file=sys.stderr)

    def _render(self, body, slug='', assets=None):
        """Article Markdown to HTML. Static files referenced by shortcodes are
        appended to `assets` (paths relative to app/static)."""
        body, restore, stash = _protect(body)
        assets = [] if assets is None else assets
        # Shortcodes are expanded while code is stashed, so code blocks keep them literal.
        body = SHORTCODE.sub(
            lambda m: '\n\n' + _shortcode_html(m.group(1), m.group(2).strip(), (m.group(3) or '').strip(),
                                               stash, slug, assets) + '\n\n',
            body)
        def link(m):
            slug, text = m.group(1).strip(), m.group(2)
            target = self.articles.get(slug)
            label = (text or (target['title'] if target else slug)).strip()
            if target:
                return f'<a class="wikilink" href="{target["url"]}">{label}</a>'
            return f'<span class="wikilink-new" title="Article not written yet">{label}</span>'

        # Links are resolved while code is still stashed, so [[...]] inside code
        # (a pandas column list, say) stays literal.
        body = _WIKILINK.sub(link, body)
        # Code goes back in before Markdown so it renders as code blocks.
        body = restore(body, code_pass=True)

        def slugify(value, separator):
            # Headings with math hold stash placeholders here; use the TeX source instead.
            value = re.sub(r'\x00(\d+)\x00', lambda m: ' ' + re.sub(r'[\\${}^_]', ' ', stash[int(m.group(1))]) + ' ', value)
            return toc_slugify(value, separator)

        html = markdown.markdown(body, extensions=['fenced_code', 'tables', 'toc', 'footnotes', 'sane_lists'],
                                 extension_configs={'toc': {'permalink': False, 'slugify': slugify}})
        # Wide tables scroll inside their own box instead of widening the page on phones.
        html = html.replace('<table>', '<div class="table-wrap"><table>').replace('</table>', '</table></div>')
        html = html.replace(_DOLLAR, '<span class="nomath">$</span>')
        return Markup(restore(html, code_pass=False))

    def get(self, slug):
        return self.articles.get(slug)

    def all(self, section=None):
        return sorted((a for a in self.articles.values() if section is None or a['section'] == section),
                      key=lambda a: a['title'].lower())
