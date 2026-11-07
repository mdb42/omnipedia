"""File-based wiki: Markdown articles in app/content/wiki/, served at /wiki/<slug>.

Each article is `<slug>.md` with a simple frontmatter block:

    ---
    title: Okapi BM25
    summary: One-sentence description shown in listings.
    tags: information retrieval, ranking
    topic: probabilistic-retrieval
    ---

Optional keys:
  - type: topic      marks a topic landing page (an overview plus a curated list
                     of articles, written as [[links]] in the body).
  - topic: <slug>    the article's primary topic page, used for the breadcrumb.
                     Articles can still be linked from any number of pages.
  - course: <slug>   on a topic page, the course it belongs to (see COURSES).

Body syntax: Markdown, plus
  - [[slug]] or [[slug|link text]] links to another article. Links to articles
    that do not exist yet render as muted, unlinked text (.wikilink-new), so
    the page never links to a 404.
  - $inline$ and $$display$$ math, rendered client-side by KaTeX.
Articles are loaded once at startup.
"""
import re
from pathlib import Path

import markdown
from markupsafe import Markup

CONTENT_DIR = Path(__file__).parent / 'content' / 'wiki'

_FRONTMATTER = re.compile(r'\A---\s*\n(.*?)\n---\s*\n', re.S)
_WIKILINK = re.compile(r'\[\[([^\]|]+)(?:\|([^\]]+))?\]\]')
_DISPLAY_MATH = re.compile(r'\$\$(.+?)\$\$', re.S)
_INLINE_MATH = re.compile(r'(?<![\\$])\$(?!\s)([^$\n]+?)(?<!\s)\$(?!\d)')
_FENCE = re.compile(r'^```.*?^```[^\n]*$', re.S | re.M)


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
    code_count = len(stash)
    body = _DISPLAY_MATH.sub(keep_math, body)
    body = _INLINE_MATH.sub(keep_math, body)

    def restore(html, code_pass):
        def put(m):
            i = int(m.group(1))
            return stash[i] if (i < code_count) == code_pass else m.group(0)
        return re.sub(r'\x00(\d+)\x00', put, html)

    return body, restore


class Wiki:
    def __init__(self, content_dir=CONTENT_DIR):
        self.articles = {}
        for path in sorted(content_dir.glob('*.md')):
            meta, body = _parse(path.read_text(encoding='utf-8'))
            self.articles[path.stem] = {
                'slug': path.stem,
                'title': meta.get('title', path.stem.replace('-', ' ').title()),
                'summary': meta.get('summary', ''),
                'tags': meta['tags'],
                'type': meta.get('type', 'article'),
                'topic': meta.get('topic'),
                'course': meta.get('course'),
                'body': body,
                'links': {m.group(1).strip() for m in _WIKILINK.finditer(body)},
            }
        for a in self.articles.values():
            a['backlinks'] = sorted(
                (b for b in self.articles.values() if a['slug'] in b['links']),
                key=lambda b: b['title'].lower())
            a['html'] = self._render(a['body'])

    def _render(self, body):
        body, restore = _protect(body)
        # Code fences go back in before Markdown so they render as code blocks.
        body = restore(body, code_pass=True)

        def link(m):
            slug, text = m.group(1).strip(), m.group(2)
            target = self.articles.get(slug)
            label = (text or (target['title'] if target else slug)).strip()
            if target:
                return f'<a class="wikilink" href="/wiki/{slug}">{label}</a>'
            return f'<span class="wikilink-new" title="Article not written yet">{label}</span>'

        body = _WIKILINK.sub(link, body)
        html = markdown.markdown(body, extensions=['fenced_code', 'tables', 'toc', 'footnotes', 'sane_lists'],
                                 extension_configs={'toc': {'permalink': False}})
        return Markup(restore(html, code_pass=False))

    def get(self, slug):
        return self.articles.get(slug)

    def all(self):
        return sorted(self.articles.values(), key=lambda a: a['title'].lower())
