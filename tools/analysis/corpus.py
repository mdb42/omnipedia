"""The shared corpus model: every page of the site as the site renders it.

The model is built from `app.wiki.Wiki`, so frontmatter, rendered HTML and
assets are exactly what the server produces. `app/wiki.py` is loaded straight
from its file rather than imported as `app.wiki`, which would run
`app/__init__.py` (create the Flask app, read the environment, build the search
index) for no benefit here.

Each page is a JSON-friendly dict; see `PAGE_KEYS` below for the fields.
Two sources are combined:
  - the rendered HTML, walked with `html.parser`, for headings, sections,
    paragraphs, links (`a.wikilink` hrefs, `span.wikilink-new` labels),
    tables and prose word counts;
  - the Markdown body, masked the way `app/wiki.py` masks it (code first, then
    math), for line numbers, math spans, shortcodes, code blocks, planned link
    slugs and the raw References entries.

API:
    corpus = load()            # Corpus, cached per process
    corpus.pages['okapi-bm25'] # one page dict
    corpus.raw['okapi-bm25']   # {'body', 'html', 'masked', 'masked_code', 'line_offset', 'path'}
    corpus.to_json(path, text=True)
"""
import importlib.util
import json
import re
import subprocess
from html.parser import HTMLParser
from pathlib import Path

from . import textstats

REPO = Path(__file__).resolve().parents[2]
FILL = '\x02'  # stands for masked characters, so masking keeps every offset
_DOLLAR_PH = ''  # a literal (non-math) dollar inside extracted text

# Page fields (all JSON-serializable):
#   slug section url path title summary tags type topic course order date authors source
#   frontmatter_keys      keys as written in the frontmatter, in order
#   sections              [{level, heading, anchor, line, references, words, blocks}]; [0] is the intro
#   paragraphs            [{kind: p|item|quote|caption|cell|reference, section, words, text}]
#   links                 resolved targets (from a.wikilink hrefs); link_occurrences counts repeats
#   planned_links         unresolved [[slug]] targets; planned_link_lines [(slug, line)]
#   list_links            first link of each list item (a topic page's curated list), in order
#   links_in              pages linking here; links_raw_only: in Wiki.links but not rendered (in code/math)
#   other_internal_links  /wiki/ or /library/ targets of plain Markdown/HTML links
#   math                  [{kind: inline|display, line}]
#   figures videos demos artifacts   [{name, caption, line, asset?, exists?, bytes?}]
#   code_blocks           [{language, lines, chars, line}]; tables [{rows, cols}]
#   references_heading    the h2 text, or None; references [{raw, line, kind: item|text, subsection}]
#   corrections_heading   first heading starting "Correction(s)", or None
#   counts                numeric summary (words exclude code, math and References)
#   reading               sentence statistics (see textstats.reading_stats)
#   last_commit           date of the file's last commit; course_resolved: own or topic's course

_TEMPLATE_SLUG = re.compile(r"slug='([a-z0-9-]+)'")
_TEMPLATE_OUTLINE = re.compile(r"^\s*\('([a-z0-9-]+)',\s*'", re.M)
_HEADING_MD = re.compile(r'^(#{1,6})\s+(.*?)\s*#*\s*$')
_LIST_ITEM = re.compile(r'^\s*(?:[-*+]|\d+[.)])\s+(.*)$')
REFERENCES_TITLES = {'references'}
CORRECTIONS = re.compile(r'^corrections?\b', re.I)


def load_wiki_module(repo=REPO):
    """app/wiki.py as a module, without importing the `app` package."""
    spec = importlib.util.spec_from_file_location('omnipedia_app_wiki', Path(repo) / 'app' / 'wiki.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


# ---------------------------------------------------------------- Markdown side

def _blank(m):
    """Replace a match with FILL characters, keeping newlines."""
    return re.sub(r'[^\n]', FILL, m.group(0))


def mask(body, w):
    """Mask a Markdown body the way app/wiki.py's _protect stashes it.

    Returns (masked_code, masked, math) where masked_code has fenced and inline
    code replaced by FILL, masked also has the recognised math replaced, and
    math is a list of (kind, start, end) spans in body coordinates. A `$` left
    in `masked` is one the server shows as a literal dollar sign."""
    code = w._FENCE.sub(_blank, body)
    code = w._INLINE_CODE.sub(_blank, code)
    math = []

    def keep(kind):
        def f(m):
            math.append((kind, m.start(), m.end()))
            return _blank(m)
        return f

    masked = w._DISPLAY_MATH.sub(keep('display'), code)
    masked = w._INLINE_MATH.sub(keep('inline'), masked)
    math.sort(key=lambda t: t[1])
    return code, masked, math


def line_of(text, pos):
    return text.count('\n', 0, pos) + 1


def fenced_blocks(body, w):
    """Fenced code blocks: [{'language', 'lines', 'chars', 'line'}] (line is 1-based in the body)."""
    out = []
    for m in w._FENCE.finditer(body):
        lines = m.group(0).split('\n')
        out.append({'language': lines[0].strip('`').strip() or None,
                    'lines': max(len(lines) - 2, 0),
                    'chars': sum(len(x) for x in lines[1:-1]),
                    'line': line_of(body, m.start())})
    return out


def references_block(body_masked_code, body):
    """The raw entries of the References section, read from the Markdown.

    Returns (heading, entries) where heading is the h2 text found (None when
    absent) and each entry is {'raw', 'line', 'kind', 'subsection'}: kind is
    'item' for a list item, 'text' for a loose paragraph. Continuation lines
    of an item are joined to it with a space."""
    lines_m = body_masked_code.split('\n')
    lines = body.split('\n')
    heading, entries, inside, sub, current = None, [], False, None, None
    for i, (lm, line) in enumerate(zip(lines_m, lines)):
        h = _HEADING_MD.match(lm)
        if h and len(h.group(1)) <= 2:
            if inside:
                break
            if h.group(2).strip().lower() in REFERENCES_TITLES:
                heading, inside = h.group(2).strip(), True
            continue
        if not inside:
            continue
        if h:
            sub, current = h.group(2).strip(), None
            continue
        if not line.strip():
            current = None
            continue
        item = _LIST_ITEM.match(line)
        if item and not line.startswith('    '):
            current = {'raw': item.group(1).strip(), 'line': i + 1, 'kind': 'item', 'subsection': sub}
            entries.append(current)
        elif current is not None:
            current['raw'] += ' ' + line.strip()
        else:
            current = {'raw': line.strip(), 'line': i + 1, 'kind': 'text', 'subsection': sub}
            entries.append(current)
    return heading, entries


# ---------------------------------------------------------------- HTML side

class _HtmlWalker(HTMLParser):
    """Walks rendered article HTML into headings, text blocks, links and tables.

    Blocks are p, li, figcaption, td/th and blockquote paragraphs, each tagged
    with the index of the section it falls in (0 is the introduction). Text
    inside <pre> is skipped (code blocks are counted from the Markdown); inline
    <code> is kept with any `$` protected, and a literal dollar
    (span.nomath) becomes a placeholder, so every `$` left in a block's text is
    a math delimiter."""
    BLOCKS = {'p', 'li', 'figcaption', 'td', 'th'}

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.sections = [{'level': 1, 'text': None, 'anchor': '', 'line': None}]
        self.blocks, self.links, self.new_links, self.anchors = [], [], [], []
        self.tables, self.tags, self.nested_lists = [], set(), 0
        self._stack, self._buf, self._heading = [], [], None
        self._pre = self._script = self._code = self._nomath = 0
        self._new_label = None
        self._list_depth = 0

    def _context(self, *tags):
        return any(t in tags for t, _ in self._stack)

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        self.tags.add(tag)
        if tag in ('br', 'img', 'hr', 'input', 'meta', 'link'):
            return
        self._stack.append((tag, a))
        cls = a.get('class', '') or ''
        if tag == 'pre':
            self._pre += 1
        elif tag == 'script':
            self._script += 1
        elif tag == 'code':
            self._code += 1
        elif tag == 'span' and 'nomath' in cls:
            self._nomath += 1
        elif tag == 'span' and 'wikilink-new' in cls:
            self._new_label = []
        elif tag == 'a':
            href = a.get('href', '')
            if 'wikilink' in cls:
                self.links.append(href)
                if self._buf and self._buf[-1][0] == 'item' and len(self._buf[-1]) == 2:
                    self._buf[-1].append(href)  # the first link of a list item
            else:
                self.anchors.append(href)
        elif tag in ('ul', 'ol'):
            if self._list_depth:
                self.nested_lists += 1
            self._list_depth += 1
        elif tag == 'table':
            self.tables.append({'rows': 0, 'cols': 0})
        elif tag == 'tr' and self.tables:
            self.tables[-1]['rows'] += 1
            self._cells = 0
        elif tag in ('h2', 'h3', 'h4', 'h5', 'h6'):
            self._heading = (int(tag[1]), a.get('id', ''), [])
        if tag in self.BLOCKS:
            kind = {'li': 'item', 'figcaption': 'caption', 'td': 'cell', 'th': 'cell'}.get(tag, 'p')
            if tag == 'p' and self._context('blockquote'):
                kind = 'quote'
            elif tag == 'p' and self._context('li'):
                kind = 'item'
            self._buf.append([kind, []])
            if tag in ('td', 'th') and self.tables:
                self._cells = getattr(self, '_cells', 0) + 1
                self.tables[-1]['cols'] = max(self.tables[-1]['cols'], self._cells)

    def handle_endtag(self, tag):
        # Pop to the matching tag (HTML from Markdown is well nested; be lenient anyway).
        idx = next((i for i in range(len(self._stack) - 1, -1, -1) if self._stack[i][0] == tag), None)
        if idx is None:
            return
        for t, a in reversed(self._stack[idx:]):
            self._close(t, a)
        del self._stack[idx:]

    def _close(self, tag, a):
        cls = a.get('class', '') or ''
        if tag == 'pre':
            self._pre -= 1
        elif tag == 'script':
            self._script -= 1
        elif tag == 'code':
            self._code -= 1
        elif tag == 'span' and 'nomath' in cls:
            self._nomath -= 1
        elif tag == 'span' and 'wikilink-new' in cls and self._new_label is not None:
            self.new_links.append(''.join(self._new_label).strip())
            self._new_label = None
        elif tag in ('ul', 'ol'):
            self._list_depth -= 1
        elif tag in ('h2', 'h3', 'h4', 'h5', 'h6') and self._heading:
            level, anchor, parts = self._heading
            self.sections.append({'level': level, 'text': _clean(''.join(parts)), 'anchor': anchor})
            self._heading = None
        if tag in self.BLOCKS and self._buf:
            kind, parts, *first = self._buf.pop()
            text = _clean(''.join(parts))
            if text:
                self.blocks.append({'kind': kind, 'section': len(self.sections) - 1, 'text': text,
                                    'first_link': first[0] if first else None})

    def handle_data(self, data):
        if self._script or self._pre:
            return
        if self._nomath:
            data = data.replace('$', _DOLLAR_PH)
        if self._code:
            data = data.replace('$', _DOLLAR_PH)
        if self._new_label is not None:
            self._new_label.append(data)
        if self._heading:
            self._heading[2].append(data)
        elif self._buf:
            self._buf[-1][1].append(data)


def _clean(text):
    return re.sub(r'\s+', ' ', text).strip()


def _public(text):
    """Block text for output: literal dollars restored."""
    return text.replace(_DOLLAR_PH, '$')


# ---------------------------------------------------------------- the model

def git_dates(repo=REPO):
    """Last commit date (YYYY-MM-DD) for each file under app/content, from one git log pass."""
    try:
        out = subprocess.run(['git', 'log', '--format=%x00%cs', '--name-only', '--', 'app/content'],
                             cwd=repo, capture_output=True, text=True, encoding='utf-8', check=True).stdout
    except (OSError, subprocess.CalledProcessError):
        return {}
    dates, current = {}, None
    for line in out.splitlines():
        if line.startswith('\x00'):
            current = line[1:]
        elif line.strip() and current:
            dates.setdefault(line.strip(), current)
    return dates


def template_entry_points(repo=REPO):
    """Slugs linked directly from the site's templates (course outlines, course pages)."""
    found = set()
    for path in sorted((Path(repo) / 'app' / 'templates').rglob('*.html')):
        text = path.read_text(encoding='utf-8')
        found.update(_TEMPLATE_SLUG.findall(text))
        found.update(_TEMPLATE_OUTLINE.findall(text))
    return found


def _slug_from_href(href):
    m = re.match(r'^/(?:wiki|library)/([^/#?]+)', href)
    return m.group(1) if m else None


def build_page(a, w, articles, repo=REPO):
    """One page dict (and its raw sources) from a Wiki article."""
    path = Path(repo) / 'app' / 'content' / a['section'] / f"{a['slug']}.md"
    text = path.read_text(encoding='utf-8')
    raw_meta, _ = w._parse(text)
    fm = w._FRONTMATTER.match(text)
    line_offset = text[:fm.end()].count('\n') if fm else 0
    body = a['body']
    masked_code, masked, math = mask(body, w)

    walker = _HtmlWalker()
    walker.feed(str(a['html']))
    walker.close()

    # Sections: mark the References section and its subsections.
    sections, in_refs = [], False
    for s in walker.sections:
        if s['level'] == 2:
            in_refs = (s['text'] or '').strip().lower() in REFERENCES_TITLES
        sections.append({'level': s['level'], 'heading': s['text'], 'anchor': s['anchor'],
                         'references': in_refs and s['level'] >= 2, 'words': 0, 'blocks': 0})
    # Line numbers of headings in the Markdown, in order (headings in code are masked).
    md_heads = [(i + 1, len(m.group(1)), m.group(2)) for i, line in enumerate(masked_code.split('\n'))
                for m in [_HEADING_MD.match(line)] if m and len(m.group(1)) >= 2]
    for s, (ln, _, _) in zip(sections[1:], md_heads):
        s['line'] = ln + line_offset

    paragraphs, prose = [], []
    for b in walker.blocks:
        sec = sections[b['section']]
        n = textstats.word_count(b['text'])
        kind = 'reference' if sec['references'] else b['kind']
        if kind != 'reference':
            sec['words'] += n
            if kind in ('p', 'item', 'quote'):
                prose.append(b['text'])
        sec['blocks'] += 1
        paragraphs.append({'kind': kind, 'section': b['section'], 'words': n, 'text': _public(b['text'])})

    # Links: resolved from hrefs, planned from the masked Markdown (the HTML shows only labels).
    resolved = [s for s in (_slug_from_href(h) for h in walker.links) if s]
    # Curated lists (a topic page's article list): the first link of each list item outside References.
    list_links = []
    for b in walker.blocks:
        slug = _slug_from_href(b['first_link'] or '')
        if slug and b['kind'] == 'item' and not sections[b['section']]['references'] and slug not in list_links:
            list_links.append(slug)
    md_links = [(m.group(1).strip(), line_of(masked, m.start()) + line_offset)
                for m in w._WIKILINK.finditer(masked)]
    planned = [(slug, ln) for slug, ln in md_links if slug not in articles]
    other_internal = [s for s in (_slug_from_href(h) for h in walker.anchors) if s]

    shortcodes = {'figure': [], 'video': [], 'demo': [], 'artifact': []}
    for m in w.SHORTCODE.finditer(masked_code):
        kind, arg = m.group(1), m.group(2).strip()
        caption = (body[m.start(3):m.end(3)] if m.group(3) is not None else '').strip()
        item = {'name': arg, 'caption': caption, 'line': line_of(body, m.start()) + line_offset}
        if kind == 'figure':
            item['asset'] = f"wiki/{a['slug']}/{arg}"
        elif kind == 'demo':
            item['asset'] = f'wiki/demos/{arg}.js'
        elif kind == 'artifact':
            item['asset'] = f'artifacts/{arg}'
        if 'asset' in item:
            asset = Path(repo) / 'app' / 'static' / item['asset']
            item['exists'] = asset.is_file()
            item['bytes'] = asset.stat().st_size if item['exists'] else None
        shortcodes[kind].append(item)

    code_blocks = fenced_blocks(body, w)
    for c in code_blocks:
        c['line'] += line_offset
    ref_heading, ref_entries = references_block(masked_code, body)
    for e in ref_entries:
        e['line'] += line_offset
    corrections = [s['heading'] for s in sections[1:] if CORRECTIONS.match(s['heading'] or '')]

    prose_words = sum(s['words'] for s in sections if not s['references'])
    code_chars = sum(c['chars'] for c in code_blocks)
    prose_chars = sum(len(p['text']) for p in paragraphs if p['kind'] != 'reference')
    counts = {
        'words': prose_words,
        'words_all': sum(p['words'] for p in paragraphs),
        'sections': len(sections) - 1,
        'paragraphs': sum(p['kind'] == 'p' for p in paragraphs),
        'list_items': sum(p['kind'] == 'item' for p in paragraphs),
        'math_inline': sum(k == 'inline' for k, _, _ in math),
        'math_display': sum(k == 'display' for k, _, _ in math),
        'figures': len(shortcodes['figure']),
        'videos': len(shortcodes['video']),
        'demos': len(shortcodes['demo']),
        'artifacts': len(shortcodes['artifact']),
        'missing_assets': sum(not i.get('exists', True) for v in shortcodes.values() for i in v),
        'code_blocks': len(code_blocks),
        'code_lines': sum(c['lines'] for c in code_blocks),
        'code_share': round(code_chars / (code_chars + prose_chars), 3) if code_chars + prose_chars else 0.0,
        'tables': len(walker.tables),
        'references': sum(e['kind'] == 'item' for e in ref_entries),
        'nested_lists': walker.nested_lists,
    }
    raw_links = a['links']
    html_links = set(resolved) | {s for s, _ in planned}
    page = {
        'slug': a['slug'], 'section': a['section'], 'url': a['url'],
        'path': path.relative_to(repo).as_posix(),
        'title': a['title'], 'summary': a['summary'], 'tags': a['tags'], 'type': a['type'],
        'topic': a['topic'], 'course': a['course'],
        'order': int(raw_meta['order']) if str(raw_meta.get('order', '')).isdigit() else None,
        'date': a['date'], 'authors': a['authors'], 'source': a['source'],
        'frontmatter_keys': [line.split(':', 1)[0].strip() for line in (fm.group(1).splitlines() if fm else [])
                             if ':' in line],
        'sections': sections,
        'paragraphs': paragraphs,
        'links': sorted(set(resolved)),
        'link_occurrences': len(resolved),
        'planned_links': sorted({s for s, _ in planned}),
        'planned_link_lines': planned,
        'list_links': list_links,
        'other_internal_links': sorted(set(other_internal)),
        'links_in': [],
        'links_raw_only': sorted(raw_links - html_links),
        'html_new_link_labels': walker.new_links,
        'math': [{'kind': k, 'line': line_of(body, s) + line_offset} for k, s, _ in math],
        'figures': shortcodes['figure'], 'videos': shortcodes['video'],
        'demos': shortcodes['demo'], 'artifacts': shortcodes['artifact'],
        'code_blocks': code_blocks,
        'tables': walker.tables,
        'references_heading': ref_heading,
        'references': ref_entries,
        'corrections_heading': corrections[0] if corrections else None,
        'html_tags': sorted(walker.tags),
        'counts': counts,
        'reading': textstats.reading_stats(prose),
    }
    raw = {'body': body, 'html': str(a['html']), 'masked': masked, 'masked_code': masked_code,
           'line_offset': line_offset, 'path': path, 'text': text}
    return page, raw


class Corpus:
    """All pages, keyed by slug, plus derived site-level facts."""

    def __init__(self, repo=REPO):
        self.repo = Path(repo)
        w = load_wiki_module(self.repo)
        wiki = w.Wiki()  # sections resolve relative to app/wiki.py
        self.wiki_module, self.wiki = w, wiki
        self.pages, self.raw = {}, {}
        for slug in sorted(wiki.articles):
            self.pages[slug], self.raw[slug] = build_page(wiki.articles[slug], w, wiki.articles, self.repo)
        for p in self.pages.values():
            for target in p['links']:
                if target in self.pages and p['slug'] not in self.pages[target]['links_in']:
                    self.pages[target]['links_in'].append(p['slug'])
        for p in self.pages.values():
            p['links_in'].sort()
            p['counts']['links_out'] = len(p['links'])
            p['counts']['links_in'] = len(p['links_in'])
            p['counts']['planned_out'] = len(p['planned_links'])
        dates = git_dates(self.repo)
        for p in self.pages.values():
            p['last_commit'] = dates.get(p['path'])
            p['course_resolved'] = self.course_of(p)
        self.entry_points = sorted(template_entry_points(self.repo) & set(self.pages))

    def course_of(self, page):
        """The course a page belongs to: its own `course:`, else its topic page's.
        Library pages return None."""
        if page['course']:
            return page['course']
        topic = self.pages.get(page['topic']) if page['topic'] else None
        return topic['course'] if topic and topic['course'] else None

    def group_of(self, page):
        """A coarse group for summaries: the course slug, 'library', or 'wiki (no course)'."""
        if page['section'] == 'library':
            return 'library'
        return page['course_resolved'] or 'wiki (no course)'

    def articles(self):
        return [p for p in self.pages.values() if p['type'] != 'topic']

    def get(self, slug):
        return self.pages.get(slug)

    def to_json(self, path, text=True):
        """Write corpus.json; text=False drops paragraph text to keep the file small."""
        pages = []
        for p in self.pages.values():
            q = dict(p)
            if not text:
                q['paragraphs'] = [{k: v for k, v in b.items() if k != 'text'} for b in p['paragraphs']]
            pages.append(q)
        doc = {'repo_head': git_head(self.repo), 'entry_points': self.entry_points, 'pages': pages}
        write_json(path, doc)


def git_head(repo=REPO):
    try:
        return subprocess.run(['git', 'rev-parse', '--short', 'HEAD'], cwd=repo, capture_output=True,
                              text=True, check=True).stdout.strip()
    except (OSError, subprocess.CalledProcessError):
        return None


def write_json(path, data):
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(json.dumps(data, ensure_ascii=False, indent=1, sort_keys=False) + '\n',
                          encoding='utf-8', newline='\n')


_CACHE = {}


def load(repo=REPO):
    """The corpus for a repository, built once per process."""
    key = str(Path(repo).resolve())
    if key not in _CACHE:
        _CACHE[key] = Corpus(repo)
    return _CACHE[key]
