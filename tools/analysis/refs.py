"""References: parse every References entry, group entries into works, check in-text citations.

The site's reference style is roughly APA:

    Surname, I. I., Surname, I., and Surname, I. (2004). Title of paper. *Journal*, 12(3), 45–67. https://doi.org/...
    Surname, I. (2015). *Book Title* (2nd ed.), chapter 4. Publisher.
    Organisation. *Page Title*, §1.2. Publisher. https://...

with variations. `parse_entry` is tolerant: it takes what it can recognise
and reports what is missing. Entries that are not references at all (a link to
the article's code, "Studies cited above only as the paper describes them")
are classified as notes.

Works: entries are clustered by DOI, arXiv id, or (first author, year, main
title). The main title is the title before any colon, so a subtitle omitted in
one place does not split a work. Each work gets a stable id:
`<first-author>-<year>-<first words of title>`, slugified.

Near matches between works (same first author and similar title but a
different year, or the same title under different first authors) are reported
for human review, as are works whose renderings disagree on venue, volume or
pages.
"""
import json
import re
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

from .textstats import fold

_URL = re.compile(r'https?://[^\s<>\]]+|(?<![\w/@.])(?:www\.)?[a-z0-9-]+(?:\.[a-z0-9-]+)*\.(?:org|com|edu|gov|net|io|pub)/[^\s<>\]]*', re.I)
_MDLINK = re.compile(r'\[([^\]]+)\]\((https?://[^)\s]+)\)')
_DOI = re.compile(r'(?:\bdoi:\s*|https?://(?:dx\.)?doi\.org/)(10\.\d{4,9}/\S+)', re.I)
_ARXIV = re.compile(r'(?:arXiv:\s*|arxiv\.org/(?:abs|pdf)/)(\d{4}\.\d{4,5})(v\d+)?', re.I)
_YEAR_PAREN = re.compile(r'\((?P<yp>(?:(?:\d{1,2} )?(?:[A-Z][a-z]+\.? )?(?:1[5-9]|20)\d{2}[a-z]?\b|n\.\s?d\.)[^()]*)\)')
_NAME = r"(?:[^\W\d][\w'’ .-]*?), (?:[A-Z][a-z]?\.(?:[ -]?[A-Z][a-z]?\.)*)"
_PERSONAL_AUTHORS = re.compile(rf"^{_NAME}(?:,? (?:and |& )?{_NAME})*(?:,? et al\.)?(?=\s)")
_EDITORS = re.compile(r'\s*\((?:Eds?|eds?)\.\)')
_ITALIC = re.compile(r'(?<![*\w])\*(?!\s)([^*]+?)(?<!\s)\*(?![*\w])')
_VOLUME = re.compile(r'^\s*,?\s*(?P<volume>\d+)(?:\((?P<issue>[^)]+)\))?(?:,\s*(?:pp?\.\s*)?(?P<pages>[A-Za-z]?\d+(?:\s*[–—-]\s*[A-Za-z]?\d+)?))?')
_PAGES = re.compile(r'(?:pp?\.\s*)?\b(\d+\s*[–-]\s*\d+)\b')
_EDITION = re.compile(r'\(?(\d+(?:st|nd|rd|th)|annual|revised) ed(?:ition|\.)\)?', re.I)
_LOCATOR = re.compile(r'(?:\b(?:chapters?|ch\.|sections?|sec\.|appendix|appendices|pp?\.)\s*§?(?:[\d]|[IVXA-H]\b)[\w.§]*(?:\s*(?:,|and|to|[–-])\s*§?\d[\w.§]*)*|§\s?[\d.]+(?:\s*(?:,|and|to|[–-])\s*§?\s?[\d.]+)*)', re.I)
_NOTE_LABEL = re.compile(r'^(?:[A-Z][\w\' ]{0,40}):\s')
_PROCEEDINGS = re.compile(r'proceedings|conference|workshop|symposium|companion|\bICML\b|NeurIPS|\bGECCO\b|\bACL\b|\bSIGIR\b|\bCIKM\b|\bTREC\b', re.I)
_READ_NOTES = [
    ('not read', re.compile(r'\bnot (?:been )?read\b|\bnot consulted\b|\bunread\b', re.I)),
    ('abstract only', re.compile(r'\babstract only\b|\bonly the abstract\b', re.I)),
    ('secondary', re.compile(r'\bas (?:quoted|cited|described|reported) (?:by|in)\b|\bquoted (?:by|in)\b|\bcited (?:by|in|via)\b|\bsecondary source\b', re.I)),
]
_NOTE_PHRASES = re.compile(r'\((?:[^()]*\b(?:not read|abstract only|quoted|cited|visited|accessed|retrieved|via)\b[^()]*)\)|\b(?:visited|accessed|retrieved) [A-Z][a-z]+ \d{4}', re.I)
# Entries that describe the reference list rather than cite a work.
_NOTE_ENTRY = re.compile(r"^[A-Z][^:()*\[`.]{0,70}:\s|"  # "Code for this article: ...", "Dataset: ..."
                         r"\bcited (?:above|in the (?:post|paper|report|card))\b|"
                         r"\bnot (?:read|reviewed) for this note\b|"
                         r"\bare listed in (?:full in )?the\b|\bas the (?:paper|report|post|card|update) describes (?:them|it)\b", re.I)
STOP_TITLE = {'a', 'an', 'the', 'of', 'and', 'on', 'in', 'for', 'to', 'with'}


def _strip_url_punct(url):
    return url.rstrip('.,;:)')


def _slug(text, words=None):
    toks = re.findall(r'[a-z0-9]+', fold(text))
    if words:
        toks = [t for t in toks if t not in STOP_TITLE][:words] or toks[:words]
    return '-'.join(toks)


def norm_title(title):
    """Title for matching: folded, punctuation and leading articles dropped."""
    toks = re.findall(r'[a-z0-9]+', fold(title or ''))
    while toks and toks[0] in ('a', 'an', 'the'):
        toks = toks[1:]
    return ' '.join(toks)


def main_title(title):
    """The title before a subtitle colon (or question mark followed by more
    text), when that leaves at least four words; otherwise the whole title, so
    that "Model Card Addendum: Claude 3.5 Sonnet" and "...: Claude 3.5 Haiku"
    stay apart."""
    t = norm_title(re.split(r':\s|\?\s(?=[A-Z])', title or '', maxsplit=1)[0])
    return t if len(t.split()) >= 4 else norm_title(title)


def _container_key(container):
    """A container name for comparison: its first clause, normalised."""
    if not container:
        return None
    return norm_title(re.split(r'[(.;]|,\s', container, maxsplit=1)[0]) or None


def split_authors(text):
    """'Manning, C. D., Raghavan, P., and Schütze, H.' -> ['Manning, C. D.', 'Raghavan, P.', 'Schütze, H.'].
    Corporate names stay whole; 'et al.' is dropped (see the `et_al` flag)."""
    t = _EDITORS.sub('', text).strip().rstrip(',')
    t = re.sub(r',?\s*et al\.?$', '', t)
    if not re.search(r',\s*[A-Z][a-z]?\.', t):
        # No "Surname, I." pair: a corporate author such as "National Institute of Standards and Technology".
        return [t.rstrip('.')] if t else []
    t = re.sub(r',?\s+(?:and|&)\s+', ', ', t)
    parts = [p.strip() for p in t.split(',') if p.strip()]
    out, i = [], 0
    initials = re.compile(r'^(?:[A-Z][a-z]?\.(?:[ -]?[A-Z][a-z]?\.)*|[A-Z]{1,3})$')
    while i < len(parts):
        if i + 1 < len(parts) and initials.match(parts[i + 1]):
            out.append(f'{parts[i]}, {parts[i + 1]}')
            i += 2
        else:
            out.append(parts[i] if initials.match(parts[i]) else parts[i].rstrip('.'))
            i += 1
    return out


def surname(author):
    """The surname (or whole corporate name) of one author, folded."""
    return fold(author.split(',')[0].strip())


def parse_entry(raw):
    """Parse one References entry (Markdown, without the list marker).

    Returns a dict with authors, et_al, year (int or None), year_label (as
    written, e.g. '2026a' or 'n.d.'), title, container, container_type,
    volume, issue, pages, edition, locator, doi, arxiv, urls, notes,
    read_status, kind ('reference' or 'note') and problems (a list of what
    could not be found)."""
    rec = {'raw': raw, 'authors': [], 'et_al': False, 'year': None, 'year_label': None,
           'title': None, 'container': None, 'container_type': None, 'volume': None, 'issue': None,
           'pages': None, 'edition': None, 'locator': None, 'doi': None, 'arxiv': None,
           'urls': [], 'notes': [], 'read_status': None, 'kind': 'reference', 'problems': []}
    text = raw.strip()
    if _NOTE_ENTRY.search(text) and not _YEAR_PAREN.search(text[:300]):
        rec['kind'] = 'note'
    urls = [u for _, u in _MDLINK.findall(text)]
    text = _MDLINK.sub(r'\1', text)
    urls += [_strip_url_punct(u) for u in _URL.findall(text)]
    rec['urls'] = sorted(set(urls), key=urls.index)
    m = _DOI.search(raw)
    if m:
        rec['doi'] = _strip_url_punct(m.group(1)).lower()
    m = _ARXIV.search(raw)
    if m:
        rec['arxiv'] = m.group(1)
    rec['notes'] = [n.strip('() ') for n in _NOTE_PHRASES.findall(text)]
    for status, pat in _READ_NOTES:
        if pat.search(text):
            rec['read_status'] = status
            break
    body = _URL.sub(' ', re.sub(r'\bdoi:\s*\S+', ' ', text, flags=re.I))
    body = _NOTE_PHRASES.sub(' ', body)  # "(not read ...)", "(cited by ...)" are notes, not title text
    body = re.sub(r'\s+', ' ', body).strip()

    # Authors and year.
    rest = None
    m = _YEAR_PAREN.search(body)
    if m and '*' not in body[:m.start()].strip().strip('*') and 0 < m.start() < 3000:
        authors_text = body[:m.start()].strip().strip('*')
        rest = body[m.end():].lstrip('.').strip()
        yp = m.group('yp').strip()
        rec['year_label'] = yp
        y = re.search(r'\b((?:1[5-9]|20)\d{2})([a-z]?)\b', yp)
        rec['year'] = int(y.group(1)) if y else None
    else:
        pm = _PERSONAL_AUTHORS.match(body)
        if pm:
            authors_text, rest = pm.group(0), body[pm.end():].strip()
        else:
            # A corporate author: "NIST/SEMATECH. *e-Handbook...*", "ISO/IEC 9899:2011. *...*".
            cm = re.match(r'^((?:[^*.:]|[.:](?=\S)){2,120}?)\.\s+(?=\S)', body)
            if cm and not _NOTE_LABEL.match(body):
                authors_text, rest = cm.group(1), body[cm.end():]
            elif rec['kind'] != 'note':
                authors_text, rest = None, body
            else:
                authors_text = None
        rec['problems'].append('no year')
    if authors_text:
        rec['et_al'] = bool(re.search(r'et al\.?$', authors_text.strip()))
        rec['authors'] = split_authors(authors_text)

    if rest is None or rec['kind'] == 'note':
        rec['kind'] = 'note'
        return rec
    _title_container(rest, rec)
    if not rec['authors']:
        rec['problems'].append('no authors')
    if not rec['title']:
        rec['problems'].append('no title')
    return rec


def _title_container(rest, rec):
    """Fill title, container and the numbers that follow it from the text after the year."""
    rest = rest.strip()
    if '[Data set]' in rest or '[Dataset]' in rest:
        rec['container_type'] = 'dataset'
    it = _ITALIC.search(rest)
    if it and not rest[:it.start()].strip(' .,'):
        # *Book or page title*, then edition, locator, publisher.
        rec['title'] = it.group(1).strip()
        tail = rest[it.end():]
        rec['container_type'] = rec['container_type'] or ('website' if rec['urls'] and not re.search(
            r'\b(?:Press|Springer|Wiley|Publishers?|Cengage|Pearson|Elsevier|MIT|Reilly|Addison|Prentice|Chapman|CRC|Norton|Freeman|McGraw|Dover|Academic)\b', tail) else 'book')
        if re.search(r'\bthesis\b|\bdissertation\b', tail, re.I):
            rec['container_type'] = 'thesis'
    elif it:
        before = rest[:it.start()].strip()
        # "Title. In J. F. Miller (Ed.), *Book*": the title stops at "In".
        in_clause = re.search(r'(?:^|[.,?!]\s+)In\b[^*]*$', before)
        is_in = bool(in_clause)
        rec['title'] = (before[:in_clause.start()] if in_clause else before).strip(' .,')
        rec['container'] = it.group(1).strip()
        tail = rest[it.end():]
        v = _VOLUME.match(tail)
        if v and not is_in and v.group('volume') and not re.match(r'\s*,?\s*\d+(?:st|nd|rd|th)', tail):
            rec['volume'], rec['issue'], rec['pages'] = v.group('volume'), v.group('issue'), v.group('pages')
        if not rec['container_type']:
            if _PROCEEDINGS.search(rec['container']) or (is_in and _PROCEEDINGS.search(tail[:80])):
                rec['container_type'] = 'proceedings'
            elif is_in:
                rec['container_type'] = 'chapter'
            elif rec['volume']:
                rec['container_type'] = 'journal'
            elif rec['urls']:
                rec['container_type'] = 'website'
            else:
                rec['container_type'] = 'journal' if re.search(r'journal|transactions|review|letters', rec['container'], re.I) else 'other'
    else:
        parts = re.split(r'(?<=[a-z0-9)\]?!"])[.?!]\s+(?=[A-Z0-9"]|arXiv)', rest, maxsplit=1)
        rec['title'] = parts[0].strip(' .')
        tail = parts[1] if len(parts) > 1 else ''
        if rec['arxiv'] or re.search(r'arXiv', tail):
            rec['container'], rec['container_type'] = 'arXiv', 'preprint'
        elif tail.strip():
            rec['container'] = tail.strip(' .')[:200]
            rec['container_type'] = rec['container_type'] or ('website' if rec['urls'] else 'other')
        else:
            rec['container_type'] = rec['container_type'] or ('website' if rec['urls'] else 'other')
    if not rec['pages']:
        p = _PAGES.search(tail if (it or rec['container']) else '')
        if p and rec['container_type'] in ('proceedings', 'chapter', 'journal'):
            rec['pages'] = p.group(1)
    e = _EDITION.search(tail)
    if e:
        rec['edition'] = e.group(1)
    loc = _LOCATOR.findall(tail)
    if loc:
        rec['locator'] = '; '.join(x.strip(' ,.') for x in loc)
    if rec['pages']:
        rec['pages'] = re.sub(r'\s*[–—-]\s*', '–', rec['pages'])


# ---------------------------------------------------------------- works

class _UnionFind:
    def __init__(self):
        self.parent = {}

    def find(self, x):
        self.parent.setdefault(x, x)
        while self.parent[x] != x:
            self.parent[x] = self.parent[self.parent[x]]
            x = self.parent[x]
        return x

    def union(self, a, b):
        ra, rb = self.find(a), self.find(b)
        if ra != rb:
            self.parent[max(ra, rb)] = min(ra, rb)


def match_keys(rec):
    """Keys under which two entries are the same work."""
    keys = []
    if rec['doi']:
        keys.append('doi:' + rec['doi'])
    if rec['arxiv']:
        keys.append('arxiv:' + rec['arxiv'])
    if rec['authors'] and rec['title']:
        keys.append('aty:{}|{}|{}'.format(surname(rec['authors'][0]), rec['year_label'] and rec['year'] or 'nd',
                                           main_title(rec['title'])))
    return keys


def cluster(entries):
    """Group parsed entries (kind 'reference') into works. Returns a list of
    works sorted by id, each with its entries."""
    uf = _UnionFind()
    for i, e in enumerate(entries):
        node = f'e{i}'
        uf.find(node)
        for k in match_keys(e):
            uf.union(node, k)
    groups = defaultdict(list)
    for i, e in enumerate(entries):
        groups[uf.find(f'e{i}')].append(e)
    works, used = [], Counter()
    for members in groups.values():
        works.append(_work(members))
    works.sort(key=lambda w: (w['base_id'], w['citing_pages'][0]))
    for w in works:
        used[w['base_id']] += 1
        w['id'] = w['base_id'] if used[w['base_id']] == 1 else f"{w['base_id']}-{used[w['base_id']]}"
        del w['base_id']
    return works


def _most_common(values):
    vals = [v for v in values if v not in (None, '', [])]
    if not vals:
        return None
    counts = Counter(json.dumps(v, ensure_ascii=False) for v in vals)
    best = max(counts.items(), key=lambda kv: (kv[1], -[json.dumps(v, ensure_ascii=False) for v in vals].index(kv[0])))
    return json.loads(best[0])


def _work(members):
    """A work record from the entries that cite it."""
    members = sorted(members, key=lambda e: (e['page'], e['line']))
    pick = lambda key: _most_common([m[key] for m in members])  # noqa: E731
    authors = pick('authors') or []
    year = pick('year')
    title = pick('title') or ''
    first = surname(authors[0]) if authors else 'anon'
    base = '-'.join(x for x in (_slug(first) or 'anon', str(year) if year else 'nd', _slug(title, 6) or 'untitled') if x)
    variants = defaultdict(list)
    for m in members:
        variants[m['raw']].append(m['page'])
    statuses = sorted({m['read_status'] for m in members if m['read_status']})
    fields = {k: sorted({str(m[k]) for m in members if m[k]}) for k in
              ('year', 'volume', 'issue', 'pages', 'edition', 'doi')}
    containers = defaultdict(set)
    for m in members:
        if _container_key(m['container']):
            containers[_container_key(m['container'])].add(m['container'])
    fields['container'] = sorted(min(v, key=len) for v in containers.values())
    return {
        'base_id': base,
        'authors': authors, 'year': year, 'title': title,
        'container': pick('container'), 'container_type': pick('container_type'),
        'volume': pick('volume'), 'issue': pick('issue'), 'pages': pick('pages'),
        'edition': pick('edition'), 'doi': pick('doi'), 'arxiv': pick('arxiv'),
        'urls': sorted({u for m in members for u in m['urls']}),
        'citing_pages': sorted({m['page'] for m in members}),
        'locators': sorted({f"{m['page']}: {m['locator']}" for m in members if m['locator']}),
        'read_status': statuses,
        'variants': [{'raw': r, 'pages': sorted(set(p))} for r, p in sorted(variants.items(), key=lambda kv: (-len(kv[1]), kv[0]))],
        'field_values': {k: v for k, v in fields.items() if len(v) > 1},
    }


_NUMERALS = {'i', 'ii', 'iii', 'iv', 'v', 'vi', 'vii', 'viii', 'ix', 'x'}


def _tokens(title):
    return {t for t in norm_title(title).split() if t not in STOP_TITLE}


def near_matches(works):
    """Pairs of distinct works that may be the same: same first author with
    similar titles (token Jaccard >= 0.6, or one main title a prefix of the
    other), or identical titles under different first authors."""
    out = []
    by_author = defaultdict(list)
    by_title = defaultdict(list)
    for w in works:
        if w['authors'] and w['title']:
            by_author[surname(w['authors'][0])].append(w)
            by_title[norm_title(w['title'])].append(w)
    seen = set()
    for author, ws in sorted(by_author.items()):
        for i, a in enumerate(ws):
            for b in ws[i + 1:]:
                ta, tb = _tokens(a['title']), _tokens(b['title'])
                if not ta or not tb:
                    continue
                jac = len(ta & tb) / len(ta | tb)
                ma, mb = main_title(a['title']), main_title(b['title'])
                prefix = len(ma.split()) >= 2 and len(mb.split()) >= 2 and (ma.startswith(mb) or mb.startswith(ma))
                # Titles that differ in a number or a part/volume numeral name different works
                # (Claude Opus 4.5 and 4.6; Tabu Search Part I and Part II).
                numbered = {t for t in ta ^ tb if t.isdigit() or t in _NUMERALS}
                if numbered and (ta - tb) & numbered and (tb - ta) & numbered:
                    continue
                if jac >= (0.6 if a['year'] != b['year'] else 0.75) or prefix:
                    reason = 'different year' if a['year'] != b['year'] else 'same author and year, titles differ'
                    out.append(_pair(a, b, reason, round(jac, 2)))
                    seen.add((a['id'], b['id']))
    for title, ws in sorted(by_title.items()):
        if len(title.split()) < 2:
            continue
        for i, a in enumerate(ws):
            for b in ws[i + 1:]:
                if (a['id'], b['id']) not in seen and (b['id'], a['id']) not in seen:
                    out.append(_pair(a, b, 'same title, different first author or year', 1.0))
    return out


def _pair(a, b, reason, score):
    return {'reason': reason, 'similarity': score,
            'works': [{'id': w['id'], 'year': w['year'], 'title': w['title'],
                       'authors': w['authors'][:3], 'container': w['container'],
                       'pages': w['citing_pages']} for w in (a, b)]}


# ---------------------------------------------------------------- in-text citations

_PARTICLE = r"(?:(?:van|von|de|der|den|du|da|di|dos|del)\s+)*"
_SURNAME = _PARTICLE + r"[A-Z](?:\w|['’](?!s\b))*(?:-[A-Z](?:\w|['’](?!s\b))*)*"
_NAMES = (rf"(?P<names>{_SURNAME}(?:(?:,\s+{_SURNAME})*,?\s+(?:and|&)\s+{_SURNAME}"
          rf"|\s+(?:et al\.|and colleagues|and others))?)")
_YEAR = r"(?P<year>(?:1[6-9]|20)\d{2}[a-z]?)"
_LIFE_DATES = r"(?!\s*(?:[–-]|to)\s*\d)"  # (1802 to 1829) is a lifespan, not a citation
_PAREN_CITE = re.compile(rf"(?:[;(]\s*|\b(?:see|e\.g\.,?|cf\.|also)\s+|(?P<lead>\s)){_NAMES},\s+{_YEAR}(?=[;),\s]){_LIFE_DATES}")
_NARRATIVE_CITE = re.compile(rf"{_NAMES}(?:'s|’s)?\s+\({_YEAR}(?=[;),\s]){_LIFE_DATES}")
_TITLE_WORD = re.compile(r"^(?:[A-Z0-9][\w'’:-]*|of|a|an|the|and|for|in|on|to|with|from|by|via|is|are|at)$")
_NOT_NAMES = {'january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september',
              'october', 'november', 'december', 'in', 'the', 'since', 'by', 'from', 'until', 'of', 'and',
              'spring', 'summer', 'fall', 'autumn', 'winter', 'version', 'release', 'edition', 'ed', 'figure',
              'table', 'section', 'chapter', 'issue', 'volume', 'vol', 'no', 'trec', 'gecco', 'cikm',
              'sigir', 'icml', 'neurips', 'iclr', 'acl', 'emnlp', 'naacl', 'kdd', 'www', 'cvpr', 'nhanes',
              'survey', 'cycle', 'about', 'around', 'circa', 'before', 'after', 'during', 'year', 'fiscal',
              'claude', 'gpt', 'note', 'world', 'war', 'q', 'era'}


def _title_before(text, start, names):
    """The Title-Case phrase that ends with `names` at `start`, if the words
    before it look like a title ("Mapping the Mind of a Large Language Model")."""
    words = text[:start].split()
    phrase = []
    for w in reversed(words[-12:]):
        bare = w.strip('"“”*(')
        if not _TITLE_WORD.match(bare) or w.endswith((',', '.', ';')):
            break
        phrase.insert(0, bare)
        if w.startswith(('(', '"', '“')):
            break
    while phrase and not phrase[0][:1].isupper():
        phrase.pop(0)
    return ' '.join(phrase + [names]) if phrase else None


def citations_in(text):
    """Author-year citations in prose: [(names, year, kind, core)] with names as written.

    Kind is 'parenthetical' ((Ray, 1991); see Holm, 1979), 'narrative'
    (Eiben and Smith (2015)) or 'title' when the name is the last word of a
    capitalised title (Toy Models of Superposition (2022); (Building Effective
    Agents, 2024)); for titles, names holds the whole phrase and core the
    capitalised word(s) the pattern matched as a name. A 'title' may still be
    a name with forenames (Karen Spärck Jones (1972)). Heuristic:
    capitalised words before a year."""
    found = []
    for kind, pat in (('narrative', _NARRATIVE_CITE), ('parenthetical', _PAREN_CITE)):
        for m in pat.finditer(text):
            names = m.group('names')
            first = fold(re.split(r',|\s+(?:and|&|et)\s', names)[0].strip())
            last_word = first.split()[-1] if first.split() else ''
            if last_word in _NOT_NAMES or first in _NOT_NAMES:
                continue
            if kind == 'parenthetical' and m.group('lead') is not None:
                # Not at the start of a parenthesis: a cited title, or not a citation at all.
                opened = max(text.rfind('(', 0, m.start()), text.rfind(';', 0, m.start()))
                if opened < 0 or ')' in text[opened:m.start()]:
                    continue
                title = _title_before(text, m.start('names'), names)
                if title:
                    found.append((title, m.group('year'), 'title', names))
                continue
            title = _title_before(text, m.start('names'), names) if ' ' not in names else None
            found.append((title, m.group('year'), 'title', names) if title else (names, m.group('year'), kind, names))
    seen, out = set(), []
    for c in found:
        if (c[0], c[1]) not in seen:
            seen.add((c[0], c[1]))
            out.append(c)
    return out


def _cite_surnames(names):
    names = re.sub(r'\s+(?:et al\.|and colleagues|and others)$', '', names)
    return [fold(n.strip()) for n in re.split(r',\s*|\s+(?:and|&)\s+', names) if n.strip()]


def _word_in(word, text):
    return bool(re.search(r'(?<![a-z])' + re.escape(word) + r'(?![a-z])', text))


def _title_match(phrase, title):
    """Most of a cited title's significant words appear in a reference title."""
    want = _tokens(phrase)
    return bool(want) and len(want & _tokens(title or '')) / len(want) >= 0.6


def check_citations(page, entries, notes=(), site_titles=frozenset()):
    """Match a page's in-text citations against its own reference entries.

    Returns (unmatched, year_mismatch, uncited):
      - unmatched: citations with no entry by that author (or title). A
        citation named in one of the page's note entries ("Studies cited above
        only as the paper describes them (Turpin et al., 2023; ...)") counts as
        acknowledged and is not reported, as is a title that names a page of
        this site (normally a [[link]]). `same_year` lists entries of the
        cited year, a hint when the citation names a method (ID3, 1986).
      - year_mismatch: the author (or title) is listed only under another year.
      - uncited: entries whose first author and year never appear as a
        citation, with whether the surname is mentioned in the prose at all."""
    prose = ' '.join(p['text'] for p in page['paragraphs'] if p['kind'] != 'reference')
    prose_folded = fold(prose)
    cites = citations_in(prose)
    refs = [e for e in entries if e['kind'] == 'reference']
    note_text = fold(' '.join(n['raw'] for n in notes))

    def author_match(cite_surname, e):
        """The cited name is one of the entry's authors, the acronym of a
        corporate author (BLS), or a distinctive word of its title."""
        if _word_in(cite_surname, fold(' '.join(e['authors']))):
            return True
        acronyms = {''.join(w[0] for w in re.findall(r'[A-Z][\w.]*', a)).lower() for a in e['authors']}
        if len(cite_surname) >= 2 and cite_surname.replace('-', '') in acronyms:
            return True
        return len(cite_surname) >= 4 and _word_in(cite_surname, fold(e['title'] or ''))

    unmatched, mismatch, used = [], [], set()
    for names, year, kind, core in cites:
        yr = int(year[:4])
        sur = _cite_surnames(core)[0]
        by_author = [i for i, e in enumerate(refs) if author_match(sur, e)]
        if kind == 'title':
            by_author += [i for i, e in enumerate(refs) if i not in by_author and _title_match(names, e['title'])]
        hit = [i for i in by_author if refs[i]['year'] == yr]
        if hit:
            used.update(hit)
        elif by_author:
            mismatch.append({'citation': f'{names}, {year}', 'kind': kind,
                             'reference_years': sorted({refs[i]['year'] for i in by_author if refs[i]['year']})})
        elif (_word_in(sur, note_text) or kind == 'title' and fold(names) in note_text) and year in note_text:
            continue
        elif kind == 'title' and norm_title(names) in site_titles:
            continue
        else:
            same_year = [e['authors'][0] if e['authors'] else (e['title'] or '')[:40]
                         for e in refs if e['year'] == yr]
            unmatched.append({'citation': f'{names}, {year}', 'kind': kind, 'same_year': same_year})
    uncited = []
    for i, e in enumerate(refs):
        if i in used or not e['authors']:
            continue
        sur = surname(e['authors'][0])
        uncited.append({'entry': e['raw'][:160], 'first_author': e['authors'][0], 'year': e['year'],
                        'surname_mentioned': _word_in(sur, prose_folded)})
    return unmatched, mismatch, uncited


# ---------------------------------------------------------------- URL check (opt-in)

USER_AGENT = 'omnipedia-link-check'


def check_urls(urls, cache_path, delay=1.0, limit=None, timeout=15):
    """Resolve URLs politely: one request at a time, `delay` seconds apart per
    host, HEAD first and GET when HEAD is refused. Results are cached in
    cache_path (JSON) and reused on later runs."""
    cache_path = Path(cache_path)
    cache = json.loads(cache_path.read_text(encoding='utf-8')) if cache_path.is_file() else {}
    todo = [u for u in urls if u not in cache]
    if limit is not None:
        todo = todo[:limit]
    last = {}
    for url in todo:
        host = re.sub(r'^https?://([^/]+).*', r'\1', url)
        wait = delay - (time.monotonic() - last.get(host, -1e9))
        if wait > 0:
            time.sleep(wait)
        result = None
        for method in ('HEAD', 'GET'):
            req = urllib.request.Request(url, method=method, headers={'User-Agent': USER_AGENT})
            try:
                with urllib.request.urlopen(req, timeout=timeout) as resp:
                    result = {'status': resp.status, 'final_url': resp.geturl()}
                break
            except urllib.error.HTTPError as e:
                result = {'status': e.code, 'final_url': url}
                if method == 'HEAD' and e.code in (403, 405, 400, 501):
                    continue
                break
            except (urllib.error.URLError, OSError, ValueError) as e:
                result = {'status': None, 'error': str(getattr(e, 'reason', e))[:200]}
                break
        last[host] = time.monotonic()
        result['checked'] = time.strftime('%Y-%m-%d')
        cache[url] = result
        cache_path.parent.mkdir(parents=True, exist_ok=True)
        cache_path.write_text(json.dumps(cache, indent=1, sort_keys=True), encoding='utf-8')
    return cache


# ---------------------------------------------------------------- report

def analyze(corpus):
    """Parse, cluster and check every References section in the corpus."""
    entries, notes, unparsed = [], [], []
    for slug, page in corpus.pages.items():
        for e in page['references']:
            rec = parse_entry(e['raw'])
            rec.update(page=slug, line=e['line'], subsection=e['subsection'])
            if rec['kind'] == 'note':
                notes.append(rec)
                continue
            entries.append(rec)
            if rec['problems'] and rec['problems'] != ['no year'] or (
                    'no year' in rec['problems'] and not rec['title']):
                unparsed.append(rec)
    works = cluster(entries)
    id_of = {}
    for w in works:
        for v in w['variants']:
            id_of[v['raw']] = w['id']
    for e in entries:
        e['work'] = id_of.get(e['raw'])
    conflicts = [{'work': w['id'], 'title': w['title'], 'differs': w['field_values'], 'pages': w['citing_pages']}
                 for w in works if set(w['field_values']) & {'year', 'container', 'volume', 'issue', 'pages'}]
    by_page, notes_by_page = defaultdict(list), defaultdict(list)
    for e in entries:
        by_page[e['page']].append(e)
    for n in notes:
        notes_by_page[n['page']].append(n)
    # Titles of this site's pages, whole and before a subtitle colon ("Towards Monosemanticity").
    site_titles = frozenset(norm_title(t) for p in corpus.pages.values()
                            for t in (p['title'], p['title'].split(':')[0]))
    unmatched, mismatch, uncited = [], [], []
    for slug, page in corpus.pages.items():
        u, m, n = check_citations(page, by_page.get(slug, []), notes_by_page.get(slug, []), site_titles)
        unmatched += [dict(x, page=slug) for x in u]
        mismatch += [dict(x, page=slug) for x in m]
        uncited += [dict(x, page=slug) for x in n]
    near = near_matches(works)
    return {
        'summary': {
            'entries': len(entries), 'notes': len(notes), 'works': len(works),
            'unparsed': len(unparsed), 'undated': sum('no year' in e['problems'] for e in entries),
            'with_doi': sum(1 for w in works if w['doi']),
            'near_matches': len(near), 'venue_conflicts': len(conflicts),
            'citations_unmatched': len(unmatched), 'citations_year_mismatch': len(mismatch),
            'entries_never_cited': len(uncited),
            'entries_never_mentioned': sum(not x['surname_mentioned'] for x in uncited),
        },
        'works': works,
        'near_matches': near,
        'venue_conflicts': conflicts,
        'unparsed': [{k: e[k] for k in ('page', 'line', 'raw', 'problems')} for e in unparsed],
        'notes': [{k: e[k] for k in ('page', 'line', 'raw')} for e in notes],
        'citations': {'unmatched': unmatched, 'year_mismatch': mismatch, 'uncited': uncited},
        'entries': [{k: e[k] for k in ('page', 'line', 'work', 'authors', 'et_al', 'year', 'year_label', 'title',
                                       'container', 'container_type', 'volume', 'issue', 'pages', 'edition',
                                       'locator', 'doi', 'arxiv', 'urls', 'notes', 'read_status', 'problems', 'raw')}
                    for e in entries],
    }


def markdown_report(data, url_results=None):
    s = data['summary']
    L = ['# References report', '',
         f"{s['entries']} reference entries ({s['notes']} non-reference notes set aside) group into "
         f"{s['works']} works; {s['with_doi']} works carry a DOI. {s['undated']} entries have no year; "
         f"{s['unparsed']} could not be parsed fully.", '',
         '## Possible duplicates for review', '',
         'Distinct works that may be the same work (or editions of it). Different years are often '
         'legitimate (new editions, conference vs journal version); check each.', '']
    for nm in data['near_matches']:
        a, b = nm['works']
        L.append(f"- **{nm['reason']}** (title similarity {nm['similarity']}): "
                 f"`{a['id']}` ({a['year']}, {', '.join(a['pages'][:4])}{' ...' if len(a['pages']) > 4 else ''}) vs "
                 f"`{b['id']}` ({b['year']}, {', '.join(b['pages'][:4])}{' ...' if len(b['pages']) > 4 else ''})")
    L += ['', '## Works whose renderings disagree', '',
          'The same work (by DOI or author, year and title) written with a different year, venue, '
          'volume, issue or pages on different pages.', '']
    for c in data['venue_conflicts']:
        diffs = '; '.join(f"{k}: {' | '.join(v)}" for k, v in c['differs'].items())
        L.append(f"- `{c['work']}`: {diffs} ({', '.join(c['pages'][:6])})")
    L += ['', '## In-text citations', '',
          'Heuristic: capitalised names before a year, matched against the same page\'s references by '
          'surname and year. Report only; expect some false positives.', '',
          f"### Year differs from the reference list ({len(data['citations']['year_mismatch'])})", '']
    for m in data['citations']['year_mismatch']:
        L.append(f"- {m['page']}: \"{m['citation']}\", references list {m['reference_years']}")
    L += ['', f"### No matching reference entry ({len(data['citations']['unmatched'])})", '']
    for m in data['citations']['unmatched']:
        hint = f" (same-year entries: {', '.join(m['same_year'][:3])})" if m['same_year'] else ''
        L.append(f"- {m['page']}: \"{m['citation']}\" [{m['kind']}]{hint}")
    never = [u for u in data['citations']['uncited'] if not u['surname_mentioned']]
    L += ['', f"### Reference entries whose first author is never named in the text ({len(never)} of "
          f"{len(data['citations']['uncited'])} without an author-year citation)", '',
          'Often fine (a textbook cited for background); listed so a reviewer can decide.', '']
    for u in never:
        L.append(f"- {u['page']}: {u['first_author']} ({u['year']})")
    L += ['', f"## Entries the parser could not read fully ({len(data['unparsed'])})", '']
    for e in data['unparsed']:
        L.append(f"- {e['page']}:{e['line']} [{', '.join(e['problems'])}] {e['raw'][:140]}")
    top = sorted(data['works'], key=lambda w: (-len(w['citing_pages']), w['id']))[:25]
    L += ['', '## Most cited works', '']
    for w in top:
        L.append(f"- {len(w['citing_pages'])} pages: `{w['id']}`" + (f" ({len(w['variants'])} renderings)" if len(w['variants']) > 1 else ''))
    statuses = Counter(st for w in data['works'] for st in w['read_status'])
    L += ['', '## Read status stated in entries', '']
    L += [f"- {k}: {v} works" for k, v in sorted(statuses.items())] or ['- none stated']
    if url_results is not None:
        bad = {u: r for u, r in url_results.items() if not r.get('status') or r['status'] >= 400}
        L += ['', f"## URL check ({len(url_results)} checked, {len(bad)} failing)", '']
        L += [f"- {r.get('status') or r.get('error')}: {u}" for u, r in sorted(bad.items())]
    return '\n'.join(L) + '\n'


def all_urls(data):
    """Every DOI (as a doi.org URL) and URL in the reference entries, in a stable order."""
    urls = []
    for w in data['works']:
        if w['doi']:
            urls.append('https://doi.org/' + w['doi'])
        urls += [u if u.startswith('http') else 'https://' + u for u in w['urls'] if 'doi.org/' not in u]
    return sorted(set(urls))
