"""Content lint: style-guide and formatting checks over every page.

Each check is a function taking (page, raw, ctx) and yielding findings
(rule, severity, line, message). Severity is 'error' (the page is broken or
CI would fail), 'warn' (breaks a site convention) or 'info' (worth a look).
Line numbers are 1-based lines of the Markdown file, frontmatter included.

Prose checks run on the body with code and math masked (see corpus.mask),
so `$x$`, fenced code and inline code never trigger them. The References
section is excluded from the language checks, since titles of cited works are
quoted as published.

The term list for `term-variant` lives in lint_terms.json.
Two checks also run in CI, through check_text.py, and fail the build: `control-characters` (a tab, a lone CR or any other
character below 0x20, the mark of a LaTeX escape such as \\to or \\rvert mangled by a shell) and
`split-inline-math` (a line with an odd number of single $ delimiters, as when \\neq became a newline).
"""
import json
import re
from collections import Counter, defaultdict
from pathlib import Path

from . import textstats
from .corpus import FILL, REFERENCES_TITLES

TERMS_FILE = Path(__file__).with_name('lint_terms.json')
KNOWN_KEYS = {'title', 'summary', 'tags', 'type', 'parent', 'listed', 'order', 'date', 'authors', 'source'}
CORRECTIONS_HEADING = 'Corrections to the course notes'
SVG_LIMIT_KB = 350
RENDERED_TAGS = {'a', 'blockquote', 'br', 'code', 'del', 'div', 'em', 'figcaption', 'figure', 'h2', 'h3', 'h4',
                 'h5', 'h6', 'hr', 'iframe', 'img', 'li', 'noscript', 'ol', 'p', 'pre', 'script', 'span', 'strong',
                 'sub', 'sup', 'table', 'tbody', 'td', 'th', 'thead', 'tr', 'ul', 'dl', 'dt', 'dd', 'b', 'i', 'kbd',
                 'abbr', 'details', 'summary', 'caption'}
BANNED = re.compile(r'\b(delv(?:e|es|ed|ing)|realms?|landscapes?|journeys?|tapestr(?:y|ies)|crucial(?:ly)?|'
                    r'pivotal|moreover|furthermore)\b', re.I)
BANNED_OK = re.compile(r'(?:fitness|adaptive)[\s-]+$', re.I)  # technical terms allowed by the style guide
_URL = re.compile(r'https?://\S+|\]\([^)]*\)')
_LINK_TARGET = re.compile(r'\[\[[^\]|]*')
_CONTROL = re.compile(rb'[\x00-\x08\x0b\x0c\x0e-\x1f\t]|\r(?!\n)')
_CONTROL_NAMES = {0x08: 'backspace', 0x09: 'tab', 0x0c: 'form feed', 0x0d: 'lone carriage return'}
# A $ that can open or close inline math: not escaped (\$) and not a price ($5). The renderer
# (app/wiki.py, _INLINE_MATH) never opens math at \$ and never closes it before a digit.
_SINGLE_DOLLAR = re.compile(r'(?<!\\)\$(?!\d)')
_LIST_SHALLOW = re.compile(r'^ {1,3}(?:[-*+]|\d+\.) ')
_SHORTCODE_START = re.compile(r'\{\{\s*(?:figure|video|demo|artifact)\b')
_RAW_TAG = re.compile(r'<(/?)([A-Za-z][A-Za-z0-9]*)\b[^<>]*>')
_SENTENCE_START = re.compile(r'(?:^\s*(?:[-*+]|\d+\.|#+|>)?\s*(?:\*\*|\*|_)?|[.!?:]\s+(?:\*\*|\*)?|\|\s*|\(\s*|"\s*|“\s*)$')


def _in_quotes(line, pos):
    before = line[:pos]
    return before.count('"') % 2 == 1 or before.rfind('“') > before.rfind('”')


def zones(raw):
    """Per body line: True when the line is in the References section."""
    out, inside = [], False
    for line in raw['masked_code'].split('\n'):
        m = re.match(r'^(#{1,2})\s+(.*?)\s*#*\s*$', line)
        if m:
            inside = m.group(2).strip().lower() in REFERENCES_TITLES
        out.append(inside)
    return out


def _lines(raw):
    """(file line number, masked line, in_references) for every body line (cached on raw)."""
    if '_lint_lines' in raw:
        return raw['_lint_lines']
    refs = zones(raw)
    off = raw['line_offset']
    masked = _URL.sub(lambda m: FILL * len(m.group(0)), raw['masked'])
    raw['_lint_lines'] = [(i + 1 + off, line, refs[i]) for i, line in enumerate(masked.split('\n'))]
    return raw['_lint_lines']


# ---------------------------------------------------------------- checks

def check_assets(page, raw, ctx):
    for kind in ('figures', 'demos', 'artifacts'):
        for item in page[kind]:
            if not item.get('exists', True):
                yield 'missing-asset', 'error', item['line'], f"{kind[:-1]} file app/static/{item['asset']} does not exist"
            elif item.get('bytes') and kind == 'figures' and item['bytes'] > SVG_LIMIT_KB * 1024:
                yield 'oversize-svg', 'warn', item['line'], f"{item['name']} is {item['bytes'] // 1024} KB (limit {SVG_LIMIT_KB} KB)"


def check_shortcodes(page, raw, ctx):
    off = raw['line_offset']
    for i, line in enumerate(raw['masked_code'].split('\n')):
        if _SHORTCODE_START.search(line) and not ctx['shortcode'].match(line):
            yield ('unexpanded-shortcode', 'error', i + 1 + off,
                   'shortcode is not alone on its line or is malformed, so it renders as literal text')
    if re.search(r'\{\{\s*(figure|video|demo|artifact)', re.sub(r'<pre>.*?</pre>|<code>.*?</code>', '', raw['html'], flags=re.S)):
        yield 'unexpanded-shortcode', 'error', None, 'rendered HTML contains an unexpanded shortcode'
    for kind in ('figures', 'videos', 'demos', 'artifacts'):
        for item in page[kind]:
            cap = item['caption']
            if not cap:
                yield 'caption', 'warn', item['line'], f"{kind[:-1]} {item['name']} has no caption (it is also the alt text)"
                continue
            if not re.search(r'[.?!)]["”*_]*$', cap):
                yield 'caption', 'info', item['line'], f"caption of {item['name']} does not end with a full stop"
            if cap[0].islower():
                yield 'caption', 'info', item['line'], f"caption of {item['name']} starts with a lowercase letter"


def control_characters(data):
    """(line, code) for every tab, lone CR (a CR not followed by LF) and other character below 0x20 except
    LF and CR, in a file's bytes (or a str, encoded as UTF-8). Lines are 1-based and counted by LF.
    A byte scan: no UTF-8 multibyte sequence contains a byte below 0x80, and reading text would turn
    a lone CR into a newline."""
    if isinstance(data, str):
        data = data.encode('utf-8')
    out, line, pos = [], 1, 0
    for m in _CONTROL.finditer(data):
        line += data.count(b'\n', pos, m.start())
        pos = m.start()
        out.append((line, m.group(0)[0]))
    return out


def describe_control(code):
    return f"{_CONTROL_NAMES.get(code, 'control character')} (0x{code:02X})"


def check_control_chars(page, raw, ctx):
    data = Path(raw['path']).read_bytes() if raw.get('path') else raw['text']
    for line, code in control_characters(data):
        yield ('control-characters', 'error', line,
               f'{describe_control(code)}, usually a LaTeX escape (\\to, \\theta, \\rvert, \\beta) mangled by a shell')


def split_inline_math(masked):
    """(0-based line index, count) for every line of a body whose count of single $ delimiters is odd,
    outside code, $$ display math and the inline math the renderer pairs. `masked` is corpus.mask's
    second value: the body with code, display math and inline math masked exactly as app/wiki.py
    stashes them, so a $ left in it is one the renderer shows as a literal dollar. Escaped \\$ and a $
    before a digit (a price) are not delimiters. A pair of $ always masks together, so an odd count
    left on a line is one the renderer could not pair: inline math never spans a line (_INLINE_MATH
    excludes \\n), so it is a formula split across lines or a stray $."""
    out = []
    for i, line in enumerate(masked.split('\n')):
        n = len(_SINGLE_DOLLAR.findall(line))
        if n % 2:
            out.append((i, n))
    return out


def check_split_math(page, raw, ctx):
    lines = raw['body'].split('\n')
    for i, n in split_inline_math(raw['masked']):
        yield ('split-inline-math', 'warn', i + 1 + raw['line_offset'],
               f'{n} unpaired $ on the line (a formula split across lines?): {lines[i].strip()[:80]!r}')


def check_language(page, raw, ctx):
    # Where the page discusses fitness or adaptive landscapes, a bare "landscape" is that technical term.
    technical = bool(re.search(r'(?:fitness|adaptive)[\s-]+landscape', raw['body'], re.I))
    for ln, line, in_refs in _lines(raw):
        for m in re.finditer('—', line):
            if in_refs:
                yield 'em-dash', 'info', ln, 'em-dash in a reference entry'
            else:
                yield 'em-dash', 'warn', ln, 'em-dash (the style guide uses none)'
        if in_refs:
            continue
        for m in BANNED.finditer(line):
            if BANNED_OK.search(line[:m.start()]) or _in_quotes(line, m.start()):
                continue
            if technical and m.group(0).lower().startswith('landscape'):
                continue
            yield 'banned-word', 'warn', ln, f'"{m.group(0)}" is on the style guide\'s list'


# Two people's names joined: the site writes them with an en dash (owner, 2026-12-23). A hyphen joins one
# person's double surname (Shalev-Shwartz, Legate-Yang), so only known pairs are flagged.
EPONYM_PAIRS = set("""Agresti-Coull Anderson-Darling Backus-Naur Baum-Welch Begg-Greenes Behrens-Fisher Benjamini-Hochberg
Benjamini-Yekutieli Bergmann-Hommel Berlekamp-Massey Bonferroni-Holm Box-Cox Bradley-Terry Breslow-Greenland Calabi-Yau
Cauchy-Schwarz Chapman-Kolmogorov Clopper-Pearson Cochran-Armitage Cohn-Elkies Cox-Snell Damerau-Levenshtein
Darmon-Diamond Davenport-Heilbronn Diamond-Taylor Diffie-Hellman Efron-Stein Elias-Fano Fisher-Neyman Fleming-Harrington
Gauss-Markov Greenland-Robins Hanley-McNeil Hawking-Page Held-Karp Hodges-Lehmann Hodgkin-Huxley Holm-Bonferroni
Horvitz-Thompson Hu-Tucker Iman-Davenport James-Stein Jelinek-Mercer Jensen-Shannon Johnson-Lindenstrauss
Kahneman-Tversky Kaplan-Meier Karush-Kuhn Kolmogorov-Smirnov Kruskal-Wallis Kuhn-Tucker Kullback-Leibler Lin-Kernighan
Lotka-Volterra Mann-Whitney Mantel-Haenszel Navier-Stokes Nelder-Mead Nelson-Aalen Newton-Raphson Neyman-Pearson
Peto-Peto Plackett-Luce Rao-Blackwell Reed-Solomon Robertson-Sparck Robins-Breslow Rogan-Gladen Runge-Kutta Sauer-Shelah
Schreier-Sims Sen-Yates Shapiro-Wilk Sherman-Morrison Taylor-Wiles Vapnik-Chervonenkis Vargha-Delaney Wade-Giles
Wright-Fisher Yang-Mills Yates-Grundy""".split())
_EPONYM = re.compile(r'(?<![\w-])(' + '|'.join(sorted(EPONYM_PAIRS, key=len, reverse=True)) + r')(?![\w])')


def check_eponym_dash(page, raw, ctx):
    for ln, line, in_refs in _lines(raw):
        if in_refs:
            continue
        for m in _EPONYM.finditer(line):
            if not _in_quotes(line, m.start()):
                yield 'eponym-dash', 'warn', ln, f'"{m.group(0)}": two people\'s names take an en dash'


def check_lists(page, raw, ctx):
    off = raw['line_offset']
    for i, line in enumerate(raw['masked_code'].split('\n')):
        if _LIST_SHALLOW.match(line):
            yield 'list-indent', 'warn', i + 1 + off, 'list item indented 1 to 3 spaces renders as a top-level item, not nested'
    if page['counts']['nested_lists']:
        yield 'nested-list', 'info', None, f"{page['counts']['nested_lists']} nested list(s)"


def check_headings(page, raw, ctx):
    prev = 1
    seen = Counter()
    for s in page['sections'][1:]:
        if s['level'] > prev + 1:
            yield 'heading-jump', 'warn', s.get('line'), f"h{prev} to h{s['level']}: \"{s['heading']}\""
        prev = s['level']
        seen[(s['heading'] or '').strip().lower()] += 1
    for h, n in sorted(seen.items()):
        if n > 1:
            yield 'duplicate-heading', 'warn', None, f'heading "{h}" appears {n} times (anchors get suffixes)'
    off = raw['line_offset']
    for i, line in enumerate(raw['masked_code'].split('\n')):
        if re.match(r'^#\s', line):
            yield 'h1-in-body', 'warn', i + 1 + off, 'level-1 heading in the body (the title is the page h1)'
    for s in page['sections'][1:]:
        if re.match(r'^corrections?\b', s['heading'] or '', re.I) and s['heading'] != CORRECTIONS_HEADING:
            yield 'corrections-heading', 'warn', s.get('line'), f"\"{s['heading']}\" (usual form: \"{CORRECTIONS_HEADING}\")"


def check_references(page, raw, ctx):
    h2 = [s for s in page['sections'][1:] if s['level'] == 2]
    if page['references_heading'] is None:
        alt = [s['heading'] for s in h2 if re.match(r'(bibliography|sources|works cited|further reading|reading|citations)\b',
                                                     s['heading'] or '', re.I)]
        if alt:
            yield 'references-misnamed', 'warn', None, f'no "References" section; found "{alt[0]}"'
        else:
            yield 'references-missing', 'warn', None, 'no References section'
        return
    if not any(e['kind'] == 'item' for e in page['references']):
        yield 'references-empty', 'warn', None, 'References section has no list items'
    names = [s['heading'] for s in h2]
    idx = next(i for i, s in enumerate(h2) if (s['heading'] or '').strip().lower() in REFERENCES_TITLES)
    if idx != len(h2) - 1:
        yield 'references-not-last', 'info', None, f"sections after References: {', '.join(names[idx + 1:])}"


def check_summary(page, raw, ctx):
    n = len(page['summary'])
    if not n:
        yield 'summary-missing', 'error', None, 'frontmatter has no summary'
    elif n < ctx['summary_low'] or n > ctx['summary_high']:
        yield 'summary-length', 'info', None, (f'summary is {n} characters (site middle half '
                                               f"{ctx['summary_q1']}-{ctx['summary_q3']})")


def check_frontmatter(page, raw, ctx):
    for k in page['frontmatter_keys']:
        if k not in KNOWN_KEYS:
            yield 'frontmatter-key', 'warn', None, f'unknown frontmatter key "{k}"'
    if page['type'] not in ('article', 'topic'):
        yield 'frontmatter-type', 'warn', None, f"type \"{page['type']}\" is not 'topic'"
    if page['parent']:
        t = ctx['pages'].get(page['parent'])
        if not t:
            yield 'topic-target', 'error', None, f"parent: {page['parent']} names no page"
        elif t['type'] != 'topic':
            yield 'topic-target', 'error', None, f"parent: {page['parent']} is not a topic page"
    elif page['type'] != 'topic':
        yield 'topic-target', 'info', None, 'no parent: (no breadcrumb)'
    if page['date'] and not (page['authors'] and page['source']):
        yield 'frontmatter-reading-note', 'warn', None, 'reading note has date but is missing authors or source'
    if not page['tags']:
        yield 'frontmatter-tags', 'info', None, 'no tags'
    if ctx['title_count'][page['title'].strip().lower()] > 1:
        yield 'duplicate-title', 'warn', None, f"title \"{page['title']}\" is used by another page"


def check_math_and_links(page, raw, ctx):
    off = raw['line_offset']
    w = ctx['wiki_module']
    for ln, line, in_refs in _lines(raw):
        for m in re.finditer(r'\$', line):
            near = line[max(0, m.start() - 1):m.end() + 1]
            if re.search(r'\$\d|\d\$', near):
                yield 'literal-dollar', 'info', ln, f'literal $ next to a digit (shown as a dollar sign): {line[max(0, m.start() - 20):m.end() + 20].strip(FILL)!r}'
            else:
                yield 'unrecognised-math', 'warn', ln, f'$ not paired as math (a space inside the delimiters?): {line[max(0, m.start() - 20):m.end() + 20]!r}'
    masked = w._WIKILINK.sub(lambda m: FILL * len(m.group(0)), raw['masked'])
    for i, line in enumerate(masked.split('\n')):
        if '[[' in line or ']]' in line:
            yield 'stray-brackets', 'warn', i + 1 + off, 'unmatched [[ or ]] (not a valid [[slug]] link)'
    if page['links_raw_only']:
        yield 'link-in-code', 'info', None, f"[[...]] inside code or math, counted by Wiki.links but not rendered: {', '.join(page['links_raw_only'])}"
    if page['other_internal_links']:
        yield 'markdown-internal-link', 'info', None, f"plain Markdown link to a site page (use [[slug]]): {', '.join(page['other_internal_links'])}"


def check_html(page, raw, ctx):
    # html.parser names a tag by everything up to whitespace, so <r^4, s> arrives as "r^4,".
    unknown = sorted({re.match(r'[a-z0-9]*', t).group(0) or t for t in page['html_tags']} - RENDERED_TAGS)
    off = raw['line_offset']
    raw_lines = []
    for i, line in enumerate(raw['masked'].split('\n')):
        for m in _RAW_TAG.finditer(line):
            raw_lines.append((i + 1 + off, m.group(2).lower()))
    for tag in unknown:
        lines = [ln for ln, t in raw_lines if t == tag]
        yield ('html-swallowed', 'warn', lines[0] if lines else None,
               f'<{tag}> in the text is read as an HTML tag and disappears from the page (write &lt; or use math)')
    for ln, tag in raw_lines:
        if tag in RENDERED_TAGS:
            yield 'raw-html', 'info', ln, f'raw HTML <{tag}> in Markdown'


def check_terms(page, raw, ctx):
    page_counts = {}
    for group in ctx['terms']:
        counts = Counter()
        for ln, line, in_refs in _lines(raw):
            if in_refs:
                continue
            line = _LINK_TARGET.sub(lambda m: FILL * len(m.group(0)), line)  # [[tf-idf|...]]: a slug, not prose
            for v, pat in group['patterns']:
                for m in pat.finditer(line):
                    if group['case_only'].get(v) and _SENTENCE_START.search(line[:m.start()]):
                        continue
                    counts[v] += 1
        page_counts[group['name']] = counts
        if len([v for v in counts if counts[v]]) > 1:
            yield 'term-variant', 'warn', None, f"{group['name']}: mixes " + ', '.join(f'"{v}" x{n}' for v, n in counts.most_common())
    ctx['term_counts'][page['slug']] = page_counts


OPENING_LIMIT = 150   # words in the first body paragraph (style guide: the first paragraph states what the page establishes)
_OPENING_SKIP = re.compile(r'^\s*(?:#{1,6}\s|\{\{\s*(?:figure|video|demo|artifact)\b|\||(?:[-*+]|\d+[.)])\s|<!--)')
_MATH_SPAN = re.compile(r'\$\$.+?\$\$|(?<![\\$])\$(?!\s)[^$\n]+?(?<!\s)\$', re.S)
_WORD = re.compile(r"[^\W_](?:[\w'’.,-]*[^\W_])?")


def opening_paragraph(body):
    """(text, 0-based line index) of the first body paragraph that is not a heading, figure, video, demo,
    table or list (nor a code block or an HTML comment); (None, None) if there is none."""
    lines = body.split('\n')
    i, fence = 0, False
    while i < len(lines):
        line = lines[i]
        if line.lstrip().startswith('```'):
            fence = not fence
            i += 1
            continue
        if fence or not line.strip():
            i += 1
            continue
        start = i
        while i < len(lines) and lines[i].strip() and not lines[i].lstrip().startswith('```'):
            i += 1
        block = lines[start:i]
        if _OPENING_SKIP.match(block[0]):
            continue
        return '\n'.join(block), start
    return None, None


def opening_words(text):
    """Words in a paragraph, each $...$ or $$...$$ math span counting as one; link targets and
    [[slug|text]] link slugs are not counted."""
    text = _MATH_SPAN.sub(' MATH ', text)
    text = re.sub(r'\]\([^)]*\)', ']', text)
    text = re.sub(r'\[\[[^\]|]*\|', '[[', text)
    return len(_WORD.findall(text))


def check_opening(page, raw, ctx):
    text, i = opening_paragraph(raw['body'])
    if text is None:
        return
    n = opening_words(text)
    if n > OPENING_LIMIT:
        yield 'opening-length', 'warn', i + 1 + raw['line_offset'], (
            f'first paragraph is {n} words (limit {OPENING_LIMIT}; math spans count as one word)')


CHECKS = [check_assets, check_shortcodes, check_control_chars, check_split_math, check_language, check_eponym_dash,
          check_lists, check_headings, check_references, check_summary, check_frontmatter, check_math_and_links,
          check_html, check_terms, check_opening]


def load_terms(path=TERMS_FILE):
    groups = json.loads(Path(path).read_text(encoding='utf-8'))['groups']
    for g in groups:
        suffix = r'(?:s)?' if g.get('plural') else ''
        g['patterns'] = [(v, re.compile(r'(?<![\w-])' + re.escape(v) + suffix + r'(?![\w-])')) for v in g['variants']]
        lower = Counter(v.lower() for v in g['variants'])
        g['case_only'] = {v: lower[v.lower()] > 1 for v in g['variants']}
    return groups


def run(corpus, terms_path=TERMS_FILE):
    """All findings over the corpus, plus summary counts."""
    lengths = [len(p['summary']) for p in corpus.pages.values() if p['summary']]
    q1, _, q3 = textstats.quartiles(lengths)
    iqr = q3 - q1
    ctx = {
        'pages': corpus.pages, 'wiki_module': corpus.wiki_module,
        'shortcode': re.compile(corpus.wiki_module.SHORTCODE.pattern),
        'summary_q1': q1, 'summary_q3': q3,
        'summary_low': max(40, q1 - 1.5 * iqr), 'summary_high': q3 + 1.5 * iqr,
        'title_count': Counter(p['title'].strip().lower() for p in corpus.pages.values()),
        'terms': load_terms(terms_path), 'term_counts': {},
    }
    findings = []
    for slug, page in corpus.pages.items():
        raw = corpus.raw[slug]
        for check in CHECKS:
            for rule, severity, line, message in check(page, raw, ctx):
                findings.append({'rule': rule, 'severity': severity, 'page': slug, 'path': page['path'],
                                 'line': line, 'message': message})
    totals = defaultdict(Counter)
    for slug, groups in ctx['term_counts'].items():
        for name, counts in groups.items():
            totals[name].update(counts)
    by_rule = Counter((f['rule'], f['severity']) for f in findings)
    return {
        'summary': {
            'pages': len(corpus.pages),
            'findings': len(findings),
            'by_severity': dict(sorted(Counter(f['severity'] for f in findings).items())),
            'by_rule': [{'rule': r, 'severity': s, 'count': n} for (r, s), n in sorted(by_rule.items())],
        },
        'term_totals': {name: dict(c.most_common()) for name, c in totals.items()},
        'findings': findings,
    }


SEVERITY_ORDER = {'error': 0, 'warn': 1, 'info': 2}


def markdown_report(data, limit=60):
    s = data['summary']
    L = ['# Lint report', '',
         f"{s['findings']} findings over {s['pages']} pages: " +
         ', '.join(f'{n} {k}' for k, n in sorted(s['by_severity'].items(), key=lambda kv: SEVERITY_ORDER[kv[0]])) + '.', '',
         '| Rule | Severity | Findings | Pages |', '|---|---|---:|---:|']
    groups = defaultdict(list)
    for f in data['findings']:
        groups[(f['rule'], f['severity'])].append(f)
    keys = sorted(groups, key=lambda k: (SEVERITY_ORDER[k[1]], k[0]))
    for k in keys:
        L.append(f"| {k[0]} | {k[1]} | {len(groups[k])} | {len({f['page'] for f in groups[k]})} |")
    L += ['', '## Spelling variants across the site', '',
          'Counts outside code, math and References (lint_terms.json).', '']
    for name, counts in data['term_totals'].items():
        if len(counts) > 1:
            L.append(f'- {name}: ' + ', '.join(f'"{v}" {n}' for v, n in counts.items()))
    for k in keys:
        items = sorted(groups[k], key=lambda f: (f['page'], f['line'] or 0))
        L += ['', f'## {k[0]} ({k[1]}, {len(items)})', '']
        for f in items[:limit]:
            where = f"{f['path']}:{f['line']}" if f['line'] else f['path']
            L.append(f"- {where}: {f['message']}")
        if len(items) > limit:
            L.append(f'- ... and {len(items) - limit} more in lint.json')
    return '\n'.join(L) + '\n'
