"""The site's bibliography, derived from every page's References section.

Built at startup from the loaded pages, as search is (see docs/design/bibliography.md):

  1. Each page's References section is read from its Markdown (`references_block`)
     and every entry is parsed (`parse_entry`). Entries that describe the list
     rather than cite a work ("Code for this article: ...") are notes.
  2. Entries are grouped into works (`cluster`) by DOI, arXiv id, or first author
     + year + main title. Each work gets a stable id,
     `<first-author>-<year>-<first title words>`.
  3. Reviewed decisions the parser cannot make are applied from
     `content/bibliography/overrides.json` (merges, splits, canonical fields,
     id aliases; see that file).
  3b. Lookup results from `content/bibliography/enrichment.json` (written by
     tools/bibliography/lookup.py) give each work its verification status and
     the identifiers and canonical metadata found. Precedence: overrides >
     enrichment > parsed text.
  4. `link_pages` adds a link to the work page after each References entry of
     each rendered page. No Markdown is changed.

The site's reference style is roughly APA:

    Surname, I. I., Surname, I., and Surname, I. (2004). Title of paper. *Journal*, 12(3), 45–67. https://doi.org/...
    Surname, I. (2015). *Book Title* (2nd ed.), chapter 4. Publisher.
    Organisation. *Page Title*, §1.2. Publisher. https://...

with variations. `parse_entry` is tolerant: it takes what it can recognise and
reports what is missing.

This module imports nothing from the `app` package, so local tools
(tools/analysis/refs.py) load it straight from its file and report on exactly
what the site serves.
"""
import gzip
import hashlib
import html as htmllib
import json
import logging
import os
import re
import time
import unicodedata
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path

OVERRIDES = Path(__file__).parent / 'content' / 'bibliography' / 'overrides.json'
LOCK = Path(__file__).parent / 'content' / 'bibliography' / 'ids.lock.json'
ENRICHMENT = Path(__file__).parent / 'content' / 'bibliography' / 'enrichment.json'
PARSE_CACHE = Path(__file__).parent / 'content' / '.bib-parse-cache.json.gz'
PARSE_CACHE_FORMAT = 1
log = logging.getLogger(__name__)


# Bounded: the bibliography's search box feeds it request text, so without a limit it would grow forever.
@lru_cache(maxsize=100_000)
def fold(text):
    """Lowercase with accents removed (Schütze -> schutze)."""
    if text.isascii():
        return text.lower()
    text = unicodedata.normalize('NFKD', text)
    return ''.join(c for c in text if not unicodedata.combining(c)).lower()


# ---------------------------------------------------------------- References section of a page

# The same patterns as app/wiki.py (a test checks they agree).
_FENCE = re.compile(r'^```.*?^```[^\n]*$', re.S | re.M)
_INLINE_CODE = re.compile(r'(?<!`)(`+)(?!`)[^\n]+?(?<!`)\1(?!`)')
_HEADING_MD = re.compile(r'^(#{1,6})\s+(.*?)\s*#*\s*$')
_LIST_ITEM = re.compile(r'^\s*(?:[-*+]|\d+[.)])\s+(.*)$')
REFERENCES_TITLES = {'references'}
FILL = '\x02'  # stands for masked characters, so masking keeps every offset


_NOT_NEWLINE = re.compile(r'[^\n]')


def _blank(m):
    return _NOT_NEWLINE.sub(FILL, m.group(0))


def _line_starts(text, prefix):
    """The offsets of the lines of `text` that start with `prefix` (str.find: much
    faster than a ^ pattern with re.M, which is tried at every character)."""
    starts = [0] if text.startswith(prefix) else []
    needle = '\n' + prefix
    i = text.find(needle)
    while i >= 0:
        starts.append(i + 1)
        i = text.find(needle, i + 1)
    return starts


def _line_end(text, start):
    stop = text.find('\n', start)
    return len(text) if stop < 0 else stop


def mask_code(body):
    """The body with fenced code blanked out, and inline code on heading lines
    (the only lines whose masked text `references_block` reads; inline code
    never spans lines). Same length and lines as the body."""
    if '`' not in body:
        return body
    if '```' in body:
        # A line-by-line equivalent of _FENCE: a fence opens on a line starting
        # with ``` and closes on the next such line; an unclosed fence masks nothing.
        # Every character of the fence's lines but the newlines becomes FILL.
        fences = _line_starts(body, '```')
        out, pos = [], 0
        for start, last in zip(fences[0::2], fences[1::2]):
            stop = _line_end(body, last)
            out += [body[pos:start], '\n'.join(FILL * len(line) for line in body[start:stop].split('\n'))]
            pos = stop
        if out:
            out.append(body[pos:])
            body = ''.join(out)
            if '`' not in body:
                return body
    # Inline code on heading lines (lines blanked above start with FILL, so are not headings).
    out, pos = [], 0
    for start in _line_starts(body, '#'):
        stop = _line_end(body, start)
        line = body[start:stop]
        if '`' in line:
            out += [body[pos:start], _INLINE_CODE.sub(_blank, line)]
            pos = stop
    if not out:
        return body
    out.append(body[pos:])
    return ''.join(out)


def _references_heading(body_masked_code):
    """Offset of the line holding the References heading (the first h1 or h2 whose
    text is in REFERENCES_TITLES), or None; the lines before it are not read.
    Only the h1 and h2 lines that contain such a title (in any case) are matched."""
    text = body_masked_code
    for start in _line_starts(text, '#'):
        if text.startswith('###', start):
            continue  # h3 or deeper (or not a heading at all)
        line = text[start:_line_end(text, start)]
        low = line.lower()
        if not any(t in low for t in REFERENCES_TITLES):
            continue
        h = _HEADING_MD.match(line)
        if h and len(h.group(1)) <= 2 and h.group(2).strip().lower() in REFERENCES_TITLES:
            return start
    return None


def references_block(body_masked_code, body):
    """The raw entries of the References section, read from the Markdown.

    Returns (heading, entries) where heading is the h2 text found (None when
    absent) and each entry is {'raw', 'line', 'kind', 'subsection'}: kind is
    'item' for a list item, 'text' for a loose paragraph; line is 1-based in the
    body. Continuation lines of an item are joined to it with a space."""
    at = _references_heading(body_masked_code)
    if at is None:
        return None, []
    first = body_masked_code.count('\n', 0, at)  # lines before the heading
    lines_m = body_masked_code[at:].split('\n')
    if len(body_masked_code) == len(body):  # masking keeps every offset (mask_code, and tools/analysis/corpus.py)
        lines = body[at:].split('\n')
    else:
        lines = body.split('\n')[first:]
    heading, entries, inside, sub, current = None, [], False, None, None
    for i, (lm, line) in enumerate(zip(lines_m, lines), start=first):
        h = _HEADING_MD.match(lm) if lm.startswith('#') else None
        if not inside and not h:
            continue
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


# ---------------------------------------------------------------- one entry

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
_PAGES = re.compile(r'(?:pp?\.\s*)?(?<![\w-])(\d+\s*[–-]\s*\d+)\b')
_EDITION = re.compile(r'\(?(\d+(?:st|nd|rd|th)|annual|revised) ed(?:ition|\.)\)?', re.I)
_LOCATOR = re.compile(r'(?:\b(?:chapters?|ch\.|sections?|sec\.|appendix|appendices|pp?\.)\s*§?(?:[\d]|[IVXA-H]\b)[\w.§]*(?:\s*(?:,|and|to|[–-])\s*§?\d[\w.§]*)*|§\s?[\d.]+(?:\s*(?:,|and|to|[–-])\s*§?\s?[\d.]+)*)', re.I)
_NOTE_LABEL = re.compile(r'^(?:[A-Z][\w\' ]{0,40}):\s')
_PROCEEDINGS = re.compile(r'proceedings|conference|workshop|symposium|companion|\bICML\b|NeurIPS|\bGECCO\b|\bACL\b|\bSIGIR\b|\bCIKM\b|\bTREC\b|Advances in Neural Information Processing|\bICLR\b|Learning Representations|\bAAAI\b|\bIJCAI\b|\bEMNLP\b|\bNAACL\b|\bCOLM\b|\bCVPR\b|\bKDD\b|Findings of the', re.I)
_PUBLISHER = re.compile(r'\b(?:Press|Springer|Wiley|Publishers?|Cengage|Pearson|Elsevier|MIT|Reilly|Addison|Prentice|Chapman|CRC|Norton|Freeman|McGraw|Dover|Academic)\b')
_READ_NOTES = [
    ('not read', re.compile(r'\bnot (?:been )?read\b|\bnot consulted\b|\bunread\b', re.I)),
    ('abstract only', re.compile(r'\babstract only\b|\bonly the abstract\b', re.I)),
    ('secondary', re.compile(r'\bas (?:quoted|cited|described|reported) (?:by|in)\b|\bquoted (?:by|in)\b|\bcited (?:by|in|via|from)\b|\bsecondary source\b', re.I)),
]
_NOTE_PHRASES = re.compile(r'\((?:[^()]*\b(?:not read|abstract only|quoted|cited|visited|accessed|retrieved|via)\b[^()]*)\)|\b(?:visited|accessed|retrieved) [A-Z][a-z]+ \d{4}|\(read (?:on )?\d{1,2} [A-Z][a-z]+ \d{4}\)|\bread (?:on )?\d{1,2} [A-Z][a-z]+ \d{4}', re.I)
# Entries that describe the reference list rather than cite a work.
_NOTE_ENTRY = re.compile(r"^[A-Z][^:()*\[`.]{0,70}:\s|"  # "Code for this article: ...", "Dataset: ..."
                         r"\bcited (?:above|in the (?:post|paper|report|card))\b|"
                         r"\bnot (?:read|reviewed) for this note\b|"
                         r"\bare listed in (?:full in )?the\b|\bas the (?:paper|report|post|card|update) describes (?:them|it)\b", re.I)
# Entries that are notes whatever else they contain: other copies of the cited work
# (crossposts, archive captures) and labelled links ("Code: ...", "Research plan linked from the post: ...").
_CROSSPOST = re.compile(r'\bcross-?post\b', re.I)
_NOTE_ALWAYS = re.compile(r'^the same (?:post|page|paper|article|note)\b|\bcaptures? of the same\b|'
                          r'^(?:companion|summary) post and discussion\b|'
                          # several works in one line: "Zhang, Y., et al. (2024), Title; Carlini, N., et al. (2023), ..."
                          r'\((?:19|20)\d{2}[a-z]?\)[,;].*\((?:19|20)\d{2}[a-z]?\)|\bet al\.\s+[A-Z][a-z]+ [a-z]|'
                          r'^(?:internet archive|wayback machine)\W{0,3}captures? of\b|'
                          r'^[a-z][\w ]{0,40}\blinked from the (?:post|paper|page|article)\b|'
                          r'^(?:lesswrong|alignment forum)[\w ]{0,20} discussion of the (?:post|paper|article)\b|'
                          r'^(?:code|data|dataset|repository|source|scan|slides|video|transcript)s?(?: for [^:]{0,40})?:\s|'
                          # a sentence about several works the source cites: "The METR study (July 2025) and the
                          # newsletter article ... are cited in the post and were not read for this note."
                          r'\b(?:are|were) cited (?:in|by) the (?:post|paper|report|card|brief|page)\b', re.I)
# A title before the year or with no author: "*Title*. (2024, November)." or "\"Title.\" Blog, 23 September 2026."
_LEAD_TITLE = re.compile(r'^(?:\*(?P<t>[^*]{3,300})\*[.,]\s*(?=\((?:\d{1,2} )?(?:[A-Z][a-z]+\.? )?(?:1[5-9]|20)\d{2})'
                         r'|"(?P<q>[^"]{3,300})"[.,]?\s+(?=[A-Z]))')
_DATE = re.compile(r'\b(?:\d{1,2} )?(?:January|February|March|April|May|June|July|August|September|October|'
                   r'November|December) (?:1[5-9]|20)\d{2}\b')
_AUTOLINK = re.compile(r'<(https?://[^>\s]+)>')
URL_MARK = '\x03'
# Sentences after the venue that describe our use of the source, not the source.
_NOTE_SENTENCE = re.compile(r'(?:^|(?<=[.;]))\s*(?:Cited|Not read|Read|Checked|Consulted|See|Quoted|Used|Sections?|PDF|'
                            r'Abstract|Originally|First published|Accessed|Retrieved)\b.*$', re.S)
# EU legislation: the issuing body is the author.
_LEGISLATION = re.compile(r'^(?:Regulation|Directive|Decision) \((?:EU|EC|EEC)\) (?:No )?(?P<year>(?:19|20)\d{2})/\d+ '
                          r'of the (?P<body>European Parliament and of the Council|Council|Commission)\b')
_LEGISLATORS = {'European Parliament and of the Council': 'European Parliament and Council of the European Union',
                'Council': 'Council of the European Union', 'Commission': 'European Commission'}
STOP_TITLE = {'a', 'an', 'the', 'of', 'and', 'on', 'in', 'for', 'to', 'with'}
# Compiled once: these run thousands of times at startup (clustering, linking).
_ALNUM = re.compile(r'[a-z0-9]+')
_SUBTITLE = re.compile(r':\s|\?\s(?=[A-Z])')
_FIRST_CLAUSE = re.compile(r'[(.;]|,\s')
_SCHEME_WWW = re.compile(r'^(?:https?://)?(?:www\.)?')
_SCHEME = re.compile(r'^https?://')
_WWW = re.compile(r'^www\.')
_FRAGMENT_QUERY = re.compile(r'[#?]')
_INDEX_HTML = re.compile(r'/index\.html?$')
_WIKILINK = re.compile(r'\[\[([^\]|]+)(?:\|([^\]]+))?\]\]')
_HTTP = re.compile(r'https?://', re.I)
_TAG_SPLIT = re.compile(r'(<[^>]+>)')
_TAG_NAME = re.compile(r'</?([a-zA-Z0-9]+)')


def _strip_url_punct(url):
    return url.rstrip('.,;:)')


def _slug(text, words=None):
    toks = _ALNUM.findall(fold(text))
    if words:
        toks = [t for t in toks if t not in STOP_TITLE][:words] or toks[:words]
    return '-'.join(toks)


def norm_title(title):
    """Title for matching: folded, punctuation and leading articles dropped."""
    toks = _ALNUM.findall(fold(title or ''))
    while toks and toks[0] in ('a', 'an', 'the'):
        toks = toks[1:]
    return ' '.join(toks)


def main_title(title):
    """The title before a subtitle colon (or question mark followed by more
    text), when that leaves at least four words; otherwise the whole title, so
    that "Model Card Addendum: Claude 3.5 Sonnet" and "...: Claude 3.5 Haiku"
    stay apart."""
    t = norm_title(_SUBTITLE.split(title or '', maxsplit=1)[0])
    return t if len(t.split()) >= 4 else norm_title(title)


def container_key(container):
    """A container name for comparison: its first clause, normalised."""
    if not container:
        return None
    return norm_title(_FIRST_CLAUSE.split(container, maxsplit=1)[0]) or None


def split_authors(text):
    """'Manning, C. D., Raghavan, P., and Schütze, H.' -> ['Manning, C. D.', 'Raghavan, P.', 'Schütze, H.'].
    Corporate names stay whole; 'et al.' is dropped (see the `et_al` flag)."""
    t = _EDITORS.sub('', text).strip().rstrip(',')
    t = re.sub(r';\s*edited by\b.*$', '', t)
    t = re.sub(r'\s*;\s*', ', ', t)
    t = re.sub(r',?\s*et al\.?$', '', t)
    if not re.search(r',\s*[A-Z][a-z]?\.', t):
        # No "Surname, I." pair: a corporate author such as "National Institute of Standards and Technology".
        return [t.rstrip('.')] if t else []
    t = re.sub(r',?\s+(?:and|&)\s+', ', ', t)
    parts = [p.strip() for p in t.split(',') if p.strip()]
    out, i = [], 0
    initials = re.compile(r'^(?:[A-Z][a-z]?\.(?:[ -]?[A-Z][a-z]?\.)*(?: (?:von|van|de|der|den|da|di|du|le|la|dos|del))*'
                          r'|[A-Z]{1,3})$')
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
    if '<http' in text:
        text = _AUTOLINK.sub(r'\1', text)  # <https://...> autolinks
    # The substring tests below only skip regexes that cannot match (they are much cheaper).
    lower = raw.lower()
    if _NOTE_ALWAYS.search(text) or not _YEAR_PAREN.search(text[:300]) and _NOTE_ENTRY.search(text):
        rec['kind'] = 'note'
    elif 'ross' in lower:
        # A crosspost of the cited work is another copy of it, not a work (a comment on one is).
        u = _URL.search(text)
        head = text[:u.start()] if u else text
        if _CROSSPOST.search(head) and not re.search(r'\bcomments? on\b', head, re.I):
            rec['kind'] = 'note'
    urls = []
    if '](' in text:
        urls = [u for _, u in _MDLINK.findall(text)]
        text = _MDLINK.sub(r'\1', text)
    if '/' in text:
        urls += [_strip_url_punct(u) for u in _URL.findall(text)]
    rec['urls'] = sorted(set(urls), key=urls.index)
    m = _DOI.search(raw) if 'doi' in lower else None
    if m:
        rec['doi'] = _strip_url_punct(m.group(1)).lower()
    m = _ARXIV.search(raw) if 'arxiv' in lower else None
    if m:
        rec['arxiv'] = m.group(1)
    phrases = '(' in text or 'visited' in lower or 'accessed' in lower or 'retrieved' in lower or 'read ' in lower
    rec['notes'] = [n.strip('() ') for n in _NOTE_PHRASES.findall(text)] if phrases else []
    for status, pat in _READ_NOTES:
        if pat.search(text):
            rec['read_status'] = status
            break
    body = re.sub(r'\bdoi:\s*\S+', ' ', text, flags=re.I) if 'doi' in lower else text
    if '/' in body:
        body = _URL.sub(f' {URL_MARK} ', body)  # marks where a URL stood: what follows it is not title or venue
    if phrases:
        body = _NOTE_PHRASES.sub(' ', body)  # "(not read ...)", "(cited by ...)" are notes, not title text
    body = re.sub(r'\s+', ' ', body).strip()

    # Authors and year.
    rest = None
    m = _YEAR_PAREN.search(body)
    lead_title = _LEAD_TITLE.match(body)  # "*Title*. (2024)." or "\"Title.\" Blog, 23 September 2026."
    if lead_title:
        authors_text = None
        rec['title'] = (lead_title.group('t') or lead_title.group('q')).strip(' .')
        rest = body[lead_title.end():].strip(' .,')
        ym = _YEAR_PAREN.match(rest) or _DATE.search(rest)
        if ym:
            rec['year_label'] = (ym.group('yp') if 'yp' in ym.groupdict() else ym.group(0)).strip()
            rec['year'] = int(re.search(r'(?:1[5-9]|20)\d{2}', rec['year_label']).group(0))
            if ym.re is _YEAR_PAREN:
                rest = rest[ym.end():]
            else:
                rest = rest[:ym.start()] + rest[ym.end():]
        else:
            rec['problems'].append('no year')
    elif (m and '*' not in body[:m.start()].strip().strip('*') and 0 < m.start() < 3000
          and not re.match(r'\s*[,;:]', body[m.end():])):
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
        authors_text = ' '.join(authors_text.replace(URL_MARK, ' ').split())
        rec['et_al'] = bool(re.search(r'et al\.?$', authors_text.strip()))
        core = re.sub(r'^\s*\[[^\]]*\]', '', rest.split(URL_MARK)[0]).strip(' .,;:') if rest is not None else None
        if rest is not None and not core and not _PERSONAL_AUTHORS.match(authors_text):
            # Nothing after the name: the "author" is the title of an unsigned page or
            # repository ("MAMUBench code release, commit b6c2f75 (9 October 2026).",
            # "SCONE-bench repository. https://... commit ... (25 November 2025): `benchmark.csv`").
            title, _, after = authors_text.partition('. ')
            rec['title'] = title.strip(' .,')
            rec['container'] = after.strip(' .,;') or None
            rec['container_type'] = 'website' if rec['urls'] else 'other'
            d = _DATE.search(title) if rec['year'] is None else None
            if d:  # "pqc-forum thread "...", NIST mailing list, from 28 July 2026"
                rec['year'], rec['year_label'] = int(d.group(0)[-4:]), d.group(0)
                rec['problems'] = [p for p in rec['problems'] if p != 'no year']
            detail = ' '.join(rest.replace(URL_MARK, ' ').split()).strip(' .,;:')
            if detail:
                rec['notes'].append(detail)
            rest = ''
        else:
            rec['authors'] = split_authors(authors_text)

    if rest is None or rec['kind'] == 'note':
        rec['kind'] = 'note'
        return rec
    if rec['title'] is None:
        _title_container(rest, rec)
    elif rest.replace(URL_MARK, ' ').strip(' .,;'):
        head = rest.split(URL_MARK)[0].strip(' .,;')
        if head and not rec['container']:
            it = _ITALIC.search(head)
            rec['container'] = (it.group(1) if it else head).strip(' .,')
        rec['container_type'] = rec['container_type'] or ('website' if rec['urls'] else 'other')
    else:
        rec['container_type'] = rec['container_type'] or ('website' if rec['urls'] else 'other')
    leg = _LEGISLATION.match(rec['title'] or '') if not rec['authors'] else None
    if leg:
        rec['authors'] = [_LEGISLATORS[leg.group('body')]]
        d = re.search(r'\bof \d{1,2} [A-Z][a-z]+ ((?:19|20)\d{2})', rec['title'])
        rec['year'] = int(d.group(1) if d else leg.group('year'))
        rec['year_label'] = str(rec['year'])
        rec['container_type'] = 'other'
        rec['problems'] = [p for p in rec['problems'] if p != 'no year']
    if rec['title']:
        rec['title'] = rec['title'].replace(URL_MARK, ' ').strip()
    if rec['container']:
        rec['container'] = re.sub(r'\s+', ' ', rec['container'].replace(URL_MARK, ' ')).strip(' .,;') or None
    if not rec['authors']:
        rec['problems'].append('no authors')
    if not rec['title']:
        rec['problems'].append('no title')
    return rec


# ---------------------------------------------------------------- the parse cache
#
# Parsing the References entries is about half of the bibliography's build, and what parse_entry returns
# depends only on the entry's text and on this file. The deploy job writes every entry's parse to
# PARSE_CACHE (gitignored; app/render_cache.py's build() calls write_parse_cache); at startup an entry
# whose text is in the cache is not parsed again. The cache is used only when its version equals
# parser_version(), a hash of this file, so any change to the parser discards it. A missing, stale or
# corrupt cache means parsing as before: the cache makes startup faster and never changes a record.

def parser_version():
    source = Path(__file__).read_bytes().replace(b'\r\n', b'\n')
    return hashlib.sha256(f'format={PARSE_CACHE_FORMAT};'.encode() + source).hexdigest()


def load_parse_cache(path=PARSE_CACHE):
    """{entry text: parsed record} from the cache at `path`, or {} when it cannot be used."""
    try:
        if path is None or not Path(path).is_file():
            return {}
        with gzip.open(path, 'rt', encoding='utf-8') as f:
            data = json.load(f)
        if data.get('version') != parser_version() or not isinstance(data.get('entries'), dict):
            return {}
        return data['entries']
    except Exception as e:  # noqa: BLE001 - a bad cache is the same as none
        log.warning('bibliography: cannot read the parse cache (%s: %s); parsing', type(e).__name__, e)
        return {}


def write_parse_cache(articles, path=PARSE_CACHE):
    """Parse every References entry of the pages fresh and write the cache; returns the number of entries."""
    entries = {}
    for slug in sorted(articles):
        body = articles[slug]['body']
        if 'eferences' not in body and 'EFERENCES' not in body:
            continue
        for r in references_block(mask_code(body), body)[1]:
            if r['raw'] not in entries:
                try:
                    entries[r['raw']] = parse_entry(r['raw'])
                except Exception:  # noqa: BLE001 - left out: startup parses it and reports the error itself
                    pass
    path = Path(path)
    tmp = path.with_name(path.name + '.tmp')
    with gzip.open(tmp, 'wt', encoding='utf-8', compresslevel=6) as f:
        json.dump({'version': parser_version(), 'entries': entries}, f, ensure_ascii=False, separators=(',', ':'))
    os.replace(tmp, path)
    return len(entries)


def _title_container(rest, rec):
    """Fill title, container and the numbers that follow it from the text after the year.
    Title and venue come from the text before the first URL; edition, pages and
    locators may come from anywhere after the year."""
    full = rest.replace(URL_MARK, ' ').strip()
    head = rest.split(URL_MARK)[0].strip()
    if not head.strip(' .,;:'):
        head = full
    after = full[len(head.replace(URL_MARK, ' ')):] if full.startswith(head) else ''
    rest = head
    q = re.match(r'^"([^"]{3,300}[.?!])"\s+(?=[A-Z])', rest)
    if q:
        rec['title'] = q.group(1).strip(' .')
        tail = rest[q.end():]
        if rec['year'] is None:
            d = _DATE.search(tail)
            if d:
                rec['year'], rec['year_label'] = int(d.group(0)[-4:]), d.group(0)
                rec['problems'] = [p for p in rec['problems'] if p != 'no year']
                tail = tail[:d.start()] + tail[d.end():]
        rec['container'] = tail.strip(' .,;') or None
        rec['container_type'] = rec['container_type'] or ('website' if rec['urls'] else 'other')
        return
    if '[Data set]' in rest or '[Dataset]' in rest:
        rec['container_type'] = 'dataset'
    it = _ITALIC.search(rest)
    if it and not rest[:it.start()].strip(' .,'):
        # *Book or page title*, then edition, locator, publisher.
        rec['title'] = it.group(1).strip()
        tail = rest[it.end():]
        if rec['arxiv'] and not _PUBLISHER.search(tail) and not rec['container_type']:
            rec['container'], rec['container_type'] = 'arXiv', 'preprint'
        rec['container_type'] = rec['container_type'] or (
            'website' if rec['urls'] and not _PUBLISHER.search(tail) else 'book')
        if re.search(r'\bthesis\b|\bdissertation\b', tail, re.I):
            rec['container_type'] = 'thesis'
    elif it:
        before = rest[:it.start()].strip()
        # "Title. In J. F. Miller (Ed.), *Book*": the title stops at "In". A hyphen after "In" makes it
        # part of a word, so a title beginning "In-context ..." is not read as an "In" clause.
        # An "In" that opens the text is the title's own first word when a later clause follows
        # ("In a few words: Comparing ... In *Proceedings*"); it is the clause only when no other is found.
        in_clause = (re.search(r'[.,?!]\s+(?:Published in|In)\b(?!-)[^*]*$', before)
                     or re.search(r'^(?:Published in|In)\b(?!-)[^*]*$', before))
        is_in = bool(in_clause)
        rec['title'] = re.split(r'\.\s+arXiv\b', before[:in_clause.start()] if in_clause else before)[0].strip(' .,')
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
            elif rec['volume'] or re.search(r'journal|transactions', rec['container'], re.I):
                rec['container_type'] = 'journal'
            elif rec['urls']:
                rec['container_type'] = 'website'
            else:
                rec['container_type'] = 'journal' if re.search(r'journal|transactions|review|letters', rec['container'], re.I) else 'other'
    else:
        if 'arXiv' in rest:  # "Title. arXiv:2511.18397", also after a capitalised last word ("... in RL.")
            parts = re.split(r'[.?!]?\s+(?=arXiv\b)', rest, maxsplit=1)
            if len(parts) == 1 or re.search(r'(?<=[a-z0-9)\]?!"])[.?!]\s+(?=[A-Z0-9"])', parts[0]):
                parts = re.split(r'(?<=[a-z0-9)\]?!"])[.?!]\s+(?=[A-Z0-9"]|arXiv)', rest, maxsplit=1)
        else:
            parts = re.split(r'(?<=[a-z0-9)\]?!"])[.?!]\s+(?=[A-Z0-9"])', rest, maxsplit=1)
        rec['title'] = parts[0].strip(' .')
        tail = parts[1] if len(parts) > 1 else ''
        if rec['arxiv'] or re.search(r'arXiv', tail):
            rec['container'], rec['container_type'] = 'arXiv', 'preprint'
        elif _NOTE_SENTENCE.sub('', tail).strip(' .,;'):
            rec['container'] = re.sub(r'^In\s+', '', _NOTE_SENTENCE.sub('', tail).strip(' .,;'))[:200]
            rec['container_type'] = rec['container_type'] or (
                'proceedings' if _PROCEEDINGS.search(rec['container']) else 'website' if rec['urls'] else 'other')
        else:
            rec['container_type'] = rec['container_type'] or ('website' if rec['urls'] else 'other')
    full_tail = tail + ' ' + after
    if not rec['pages']:
        p = _PAGES.search(full_tail if (it or rec['container']) else '')
        if p and rec['container_type'] in ('proceedings', 'chapter', 'journal'):
            rec['pages'] = p.group(1)
    e = _EDITION.search(full_tail)
    if e:
        rec['edition'] = e.group(1)
    loc = _LOCATOR.findall(full_tail)
    if loc:
        rec['locator'] = '; '.join(x.strip(' ,.') for x in loc)
    if rec['pages']:
        rec['pages'] = re.sub(r'\s*[–—-]\s*', '–', rec['pages'])


# ---------------------------------------------------------------- works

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
    """Group parsed entries (kind 'reference', each with 'page' and 'line') into
    works. Returns a list of works sorted by id, and sets each entry's 'work'
    to its work's id."""
    parent = list(range(len(entries)))

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x

    first = {}  # match key -> the first entry with it
    for i, e in enumerate(entries):
        for k in match_keys(e):
            if k in first:
                a, b = find(i), find(first[k])
                if a != b:
                    parent[max(a, b)] = min(a, b)
            else:
                first[k] = i
    groups = defaultdict(list)  # in order of each group's first entry
    for i, e in enumerate(entries):
        groups[find(i)].append(e)
    works, used = [], Counter()
    for members in groups.values():
        w = make_work(members)
        w['_members'] = members
        works.append(w)
    works.sort(key=lambda w: (w['base_id'], w['citing_pages'][0]))
    for w in works:
        used[w['base_id']] += 1
        w['id'] = w['base_id'] if used[w['base_id']] == 1 else f"{w['base_id']}-{used[w['base_id']]}"
        del w['base_id']
        for e in w.pop('_members'):
            e['work'] = w['id']
    return works


def _most_common(values):
    if len(values) == 1:  # most works are cited once: the same result as below, without the work
        v = values[0]
        if v in (None, '', []):
            return None
        return list(v) if isinstance(v, list) else v
    vals = [v for v in values if v not in (None, '', [])]
    if not vals:
        return None
    if len(vals) == 1 or all(v == vals[0] for v in vals):
        return list(vals[0]) if isinstance(vals[0], list) else vals[0]
    keys = [json.dumps(v, ensure_ascii=False) for v in vals]
    counts = Counter(keys)
    best = max(counts.items(), key=lambda kv: (kv[1], -keys.index(kv[0])))
    return json.loads(best[0])


def site_name(urls):
    """'github' for https://github.com/..., 'anthropic' for alignment.anthropic.com: names an unsigned work."""
    for u in urls or []:
        host = _SCHEME_WWW.sub('', u.lower()).split('/')[0]
        labels = host.split('.')
        if len(labels) >= 2:
            return labels[-2]
    return None


def base_id(authors, year, title, urls=None):
    first = surname(authors[0]) if authors else (site_name(urls) or 'anon')
    return '-'.join((_slug(first) or 'anon', str(year) if year else 'nd', _slug(title, 6) or 'untitled'))


def make_work(members):
    """A work record from the entries that cite it ('base_id' is the id before
    any -2 suffix)."""
    members = sorted(members, key=lambda e: (e['page'], e['line']))
    pick = lambda key: _most_common([m[key] for m in members])  # noqa: E731
    authors = pick('authors') or []
    year = pick('year')
    title = pick('title') or ''
    variants = defaultdict(list)
    for m in members:
        variants[m['raw']].append(m['page'])
    statuses = sorted({m['read_status'] for m in members if m['read_status']})
    # The values the citing entries give for each field; only fields with two or more are kept, so
    # a work cited once (most of them) has none and skips the work.
    fields = {k: sorted({str(m[k]) for m in members if m[k]}) for k in
              ('year', 'volume', 'issue', 'pages', 'edition', 'doi')} if len(members) > 1 else {}
    containers = defaultdict(set)
    for m in members:
        key = container_key(m['container'])
        if key:
            containers[key].add(m['container'])
    fields['container'] = sorted(min(v, key=len) for v in containers.values())
    return {
        'base_id': base_id(authors, year, title, [u for m in members for u in m['urls']]),
        'authors': authors, 'et_al': any(m['et_al'] and m['authors'] == authors for m in members),
        'year': year, 'title': title,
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


# ---------------------------------------------------------------- entry fingerprints and the id lock

def fingerprint(e):
    """'<page>:<hash>' for one entry: its page and a short hash of its folded,
    whitespace-normalised text. Keys the id lock and entry-level overrides."""
    fp = e.get('fingerprint')
    if fp is None:
        text = ' '.join(fold(e['raw']).split())
        fp = e['fingerprint'] = f"{e['page']}:{hashlib.sha1(text.encode('utf-8')).hexdigest()[:10]}"
    return fp


def load_json(path):
    if path is None or not Path(path).is_file():
        return {}
    data = json.loads(Path(path).read_text(encoding='utf-8'))
    return {k: v for k, v in data.items() if not k.startswith('_')}


def apply_lock(entries, works, lock):
    """Give each work its published id from the lock.

    lock: {"works": {id: [fingerprint, ...]}, "retired": {old id: current id}}.
    A work takes the locked id carried by most of its member entries; other
    locked ids it holds become aliases of it. Works with no locked member keep
    their derived id, suffixed if a locked id already holds it.
    Returns (works, aliases): the retired ids plus locked ids absorbed into
    another work."""
    locked = lock.get('works', {})
    owner = {fp: wid for wid, fps in locked.items() for fp in fps}
    members = defaultdict(list)
    for e in entries:
        members[e['work']].append(e)
    claims = {}  # locked id -> (members carrying it, derived id) of its best claimant
    for w in works:
        c = Counter(owner[fp] for fp in (fingerprint(e) for e in members[w['id']]) if fp in owner)
        for lid, n in c.items():
            if lid not in claims or (n, claims[lid][1]) > (claims[lid][0], w['id']):
                claims[lid] = (n, w['id'])
    won = defaultdict(list)
    for lid, (n, wid) in claims.items():
        won[wid].append((n, lid))
    aliases = dict(lock.get('retired', {}))
    taken, rename = set(), {}
    for wid, got in won.items():
        got.sort(key=lambda t: (-t[0], t[1]))
        rename[wid] = got[0][1]
        taken.add(got[0][1])
        for _, lid in got[1:]:
            aliases[lid] = got[0][1]
    reserved = taken | set(aliases)
    for w in sorted(works, key=lambda w: w['id']):
        if w['id'] in rename:
            continue
        new, n = w['id'], 1
        while new in reserved:
            n += 1
            new = f"{w['id']}-{n}"
        rename[w['id']] = new
        reserved.add(new)
    for w in works:
        new = rename[w['id']]
        for e in members[w['id']]:
            e['work'] = new
        w['id'] = new
    return sorted(works, key=lambda w: w['id']), aliases


# ---------------------------------------------------------------- overrides

CANONICAL_FIELDS = ('authors', 'et_al', 'year', 'title', 'container', 'container_type', 'volume', 'issue',
                    'pages', 'edition', 'doi', 'arxiv', 'urls')
ENTRY_FIELDS = CANONICAL_FIELDS + ('locator', 'read_status', 'kind')


def apply_entry_overrides(entries, overrides):
    """Fix the parse of single entries before clustering. overrides['entries']:
    {"<page>:<hash>": {"title": ..., "year": ..., "source": ..., "reason": ...}}.
    Returns the fingerprints applied."""
    fixes = overrides.get('entries', {})
    applied = set()
    if not fixes:
        return applied
    for e in entries:
        fp = fingerprint(e)
        if fp in fixes:
            fix = fixes[fp]
            unknown = set(fix) - set(ENTRY_FIELDS) - {'source', 'reason'}
            if unknown:
                raise ValueError(f'bibliography overrides: unknown entry fields {sorted(unknown)} for {fp}')
            e.update({k: v for k, v in fix.items() if k in ENTRY_FIELDS})
            e['problems'] = [p for p in e['problems'] if not (p == 'no title' and e['title'] or p == 'no year' and e['year']
                                                              or p == 'no authors' and e['authors'])]
            e['override'] = {'source': fix.get('source'), 'reason': fix.get('reason')}
            applied.add(fp)
    missing = set(fixes) - applied
    if missing:
        raise ValueError(f'bibliography overrides: entry fixes match no entry: {sorted(missing)}')
    return applied


def apply_overrides(entries, works, overrides, aliases=None):
    """Apply reviewed decisions to clustered works. Returns (works, aliases).

    overrides keys (all optional; work ids are the published, locked ids):
      entries: {"<page>:<hash>": {...}} fixes to single entries (apply_entry_overrides)
      merge:   [{"ids": [a, b, ...], "into": a, "source": ..., "reason": ...}]
               the works become one, under `into` (default the first id);
               the other ids become aliases.
      split:   [{"id": w, "entries": ["<page>:<hash>", ...], "new_id": v, "source": ..., "reason": ...}]
               those entries of w become work v.
      fields:  {"<id>": {"year": 2008, ..., "source": ..., "reason": ...}}
               canonical metadata (any of CANONICAL_FIELDS); pages keep what they say.
      aliases: {"<old id>": "<current id>"} for ids that changed after publication.
      removed: {"<old id>": {"reason": ..., "date": "YYYY-MM-DD"}} for published ids of works
               the site no longer cites, with no successor: their pages answer 410 Gone
               (check_removed), rather than redirect to a different work.
      verified: {"<id>": {"source": ..., "reason": ..., "checked": "YYYY-MM-DD"}}
               the work was checked by hand against the source (the publisher's or
               author's page) because the open indexes miss or misdate it; it then
               shows as verified whatever the lookup found (apply_enrichment).
    Unknown ids or entries raise ValueError, so a stale override fails CI
    rather than silently doing nothing."""
    by_id = {w['id']: w for w in works}
    aliases = dict(aliases or {})
    aliases.update(overrides.get('aliases', {}))
    members = defaultdict(list)
    for e in entries:
        members[e['work']].append(e)
    touched, provenance = set(), defaultdict(list)

    def need(wid, what):
        if wid not in by_id:
            raise ValueError(f'bibliography overrides: {what} names unknown work {wid!r}')

    for m in overrides.get('merge', []):
        ids = m['ids']
        into = m.get('into', ids[0])
        for wid in ids:
            need(wid, 'merge')
        for wid in ids:
            if wid == into:
                continue
            for e in members.pop(wid, []):
                e['work'] = into
                members[into].append(e)
            del by_id[wid]
            aliases[wid] = into
        touched.add(into)
        provenance[into].append({'action': 'merge', 'ids': ids, 'source': m.get('source'), 'reason': m.get('reason')})
    for s in overrides.get('split', []):
        need(s['id'], 'split')
        new = s['new_id']
        if new in by_id or new in aliases:
            raise ValueError(f'bibliography overrides: split new_id {new!r} already exists')
        want = set(s['entries'])
        moved = [e for e in members[s['id']] if fingerprint(e) in want]
        if len(moved) != len(want) or len(moved) == len(members[s['id']]):
            raise ValueError(f'bibliography overrides: split of {s["id"]!r} must name some, not all, of its entries')
        members[s['id']] = [e for e in members[s['id']] if e not in moved]
        for e in moved:
            e['work'] = new
        members[new] = moved
        by_id[new] = {'id': new}
        touched.update((s['id'], new))
        for wid in (s['id'], new):
            provenance[wid].append({'action': 'split', 'from': s['id'], 'into': new, 'entries': sorted(want),
                                    'source': s.get('source'), 'reason': s.get('reason')})
    for wid in touched:
        w = make_work(members[wid])
        del w['base_id']
        w['id'] = wid
        by_id[wid] = w
    for wid, fields in overrides.get('fields', {}).items():
        wid = aliases.get(wid, wid)
        need(wid, 'fields')
        canon = {k: v for k, v in fields.items() if k in CANONICAL_FIELDS}
        unknown = set(fields) - set(CANONICAL_FIELDS) - {'source', 'reason'}
        if unknown:
            raise ValueError(f'bibliography overrides: unknown fields {sorted(unknown)} for {wid!r}')
        by_id[wid].update(canon)
        provenance[wid].append({'action': 'fields', 'fields': canon, 'source': fields.get('source'),
                                'reason': fields.get('reason')})
    for wid, v in overrides.get('verified', {}).items():
        wid = aliases.get(wid, wid)
        need(wid, 'verified')
        unknown = set(v) - {'source', 'reason', 'checked'}
        if unknown or not v.get('source'):
            raise ValueError(f'bibliography overrides: verified entry for {wid!r} needs a source '
                             f'and takes only source, reason, checked (got {sorted(v)})')
        provenance[wid].append({'action': 'verified', 'source': v['source'], 'reason': v.get('reason'),
                                'checked': v.get('checked')})
    for wid, prov in provenance.items():
        by_id[wid]['overrides'] = prov
    for old, new in list(aliases.items()):
        seen = {old}
        while new in aliases:  # follow chains, so every alias points at a current id
            if new in seen:
                raise ValueError(f'bibliography: alias loop at {old!r}')
            seen.add(new)
            new = aliases[new]
        if new not in by_id:
            raise ValueError(f'bibliography: alias {old!r} -> unknown work {new!r}')
        if old in by_id:
            raise ValueError(f'bibliography: alias {old!r} is also a current work id')
        aliases[old] = new
    return sorted(by_id.values(), key=lambda w: w['id']), aliases


def check_removed(removed, works, aliases):
    """Validate overrides' removed ids: each names a reason and a date, and is neither a current work
    (cited again: delete the record) nor an alias (it has a successor). Returns {id: {"reason", "date"}}."""
    out = {}
    for wid, rec in removed.items():
        if not isinstance(rec, dict) or set(rec) != {'reason', 'date'} or not rec['reason'] \
                or not re.fullmatch(r'\d{4}-\d{2}-\d{2}', str(rec['date'])):
            raise ValueError(f'bibliography overrides: removed {wid!r} needs exactly a reason and a date (YYYY-MM-DD)')
        if wid in works:
            raise ValueError(f'bibliography overrides: removed {wid!r} is a current work; delete the record')
        if wid in aliases:
            raise ValueError(f'bibliography overrides: removed {wid!r} is also an alias')
        out[wid] = {'reason': rec['reason'], 'date': rec['date']}
    return out


# ---------------------------------------------------------------- BibLaTeX and CSL-JSON

_BIBTYPE = {'journal': 'article', 'proceedings': 'inproceedings', 'chapter': 'incollection', 'book': 'book',
            'thesis': 'thesis', 'preprint': 'misc', 'website': 'online', 'dataset': 'dataset', 'other': 'misc'}
_CONTAINER_FIELD = {'journal': 'journaltitle', 'proceedings': 'booktitle', 'chapter': 'booktitle',
                    'book': 'publisher', 'thesis': 'institution', 'website': 'organization'}
_TEX_SPECIAL = {'\\': r'\textbackslash{}', '{': r'\{', '}': r'\}', '&': r'\&', '%': r'\%', '$': r'\$',
                '#': r'\#', '_': r'\_', '~': r'\textasciitilde{}', '^': r'\textasciicircum{}'}
_TEX_RE = re.compile(r'[\\{}&%$#_~^]')


def tex_escape(text):
    """Text for a BibLaTeX field value: Markdown emphasis dropped, LaTeX specials escaped."""
    text = _ITALIC.sub(r'\1', str(text)).replace('*', '')
    return _TEX_RE.sub(lambda m: _TEX_SPECIAL[m.group(0)], re.sub(r'\s+', ' ', text).strip())


def _personal(a):
    return bool(re.match(r"^[^,]+, (?:[A-Z]|\w\.)", a))


def _bib_author(a):
    return tex_escape(a) if _personal(a) else '{' + tex_escape(a) + '}'  # a corporate author, kept whole


def _verbatim(value):
    """A value for a BibLaTeX verbatim field (doi, eprint, url): no TeX escaping, since % # _ & are read
    literally there; only what would unbalance the braces around the value is percent-encoded."""
    return str(value).strip().replace(chr(92), '%5C').replace('{', '%7B').replace('}', '%7D')


def primary_url(w):
    url = next((u for u in w.get('urls', []) if 'doi.org/' not in u and 'arxiv.org/' not in u), None)
    return url if not url or url.startswith('http') else 'https://' + url


def biblatex(w):
    """One work as a BibLaTeX entry; the citation key is the work id."""
    t = w.get('container_type') or 'other'
    fields = []
    if w['authors']:
        names = [_bib_author(a) for a in w['authors']] + (['others'] if w.get('et_al') else [])
        fields.append(('author', ' and '.join(names)))
    if w['title']:
        fields.append(('title', '{' + tex_escape(w['title']) + '}'))
    if w.get('container') and t != 'preprint':
        fields.append((_CONTAINER_FIELD.get(t, 'howpublished'), tex_escape(w['container'])))
    if w['year']:
        fields.append(('date', str(w['year'])))
    for key, field in (('volume', 'volume'), ('issue', 'number')):
        if w.get(key):
            fields.append((field, tex_escape(w[key])))
    if w.get('edition'):
        ed = re.match(r'\d+', str(w['edition']))
        fields.append(('edition', ed.group(0) if ed else tex_escape(w['edition'])))
    if w.get('pages'):
        fields.append(('pages', tex_escape(w['pages']).replace('–', '--')))
    if w.get('doi'):
        fields.append(('doi', _verbatim(w['doi'])))
    if w.get('arxiv'):
        fields += [('eprint', _verbatim(w['arxiv'])), ('eprinttype', 'arxiv')]
    url = primary_url(w)
    if url:
        fields.append(('url', _verbatim(url)))
    body = ',\n'.join(f'  {k} = {{{v}}}' for k, v in fields)
    return f"@{_BIBTYPE.get(t, 'misc')}{{{w['id']},\n{body}\n}}\n"


_CSL_TYPE = {'journal': 'article-journal', 'proceedings': 'paper-conference', 'chapter': 'chapter', 'book': 'book',
             'thesis': 'thesis', 'preprint': 'article', 'website': 'webpage', 'dataset': 'dataset', 'other': 'document'}


def csl_json(w):
    """One work as a CSL-JSON item (the format of Zotero, Pandoc and citeproc)."""
    t = w.get('container_type') or 'other'
    item = {'id': w['id'], 'type': _CSL_TYPE.get(t, 'document')}
    if w['authors']:
        item['author'] = [({'family': a.split(',', 1)[0].strip(), 'given': a.split(',', 1)[1].strip()}
                           if _personal(a) else {'literal': a}) for a in w['authors']]
    if w['title']:
        item['title'] = _ITALIC.sub(r'\1', w['title'])
    if w['year']:
        item['issued'] = {'date-parts': [[w['year']]]}
    if w.get('container'):
        key = 'publisher' if t in ('book', 'thesis') else 'container-title'
        if t != 'preprint':
            item[key] = _ITALIC.sub(r'\1', w['container'])
    for key, csl in (('volume', 'volume'), ('issue', 'issue'), ('pages', 'page'), ('edition', 'edition'),
                     ('doi', 'DOI')):
        if w.get(key):
            item[csl] = w[key]
    if w.get('arxiv'):
        item['number'] = 'arXiv:' + w['arxiv']
    url = primary_url(w) or (f"https://arxiv.org/abs/{w['arxiv']}" if w.get('arxiv') else None)
    if url:
        item['URL'] = url
    return item


# ---------------------------------------------------------------- enrichment (lookup results)

VERIFIED = ('verified', 'matched-by-title')
LOOKUP_STATUSES = ('verified', 'matched-by-title', 'mismatch', 'needs-review', 'not-found',
                   'url-ok', 'url-dead', 'url-unknown')
LOOKUP_LABELS = {
    'unverified': 'not yet checked against the source',
    'verified': 'its identifier resolves to a record with the same title and author',
    'reviewed': 'checked by hand against the source named below (the open indexes miss or misdate it)',
    'matched-by-title': 'found by title in an open index (same title, year and first author)',
    'mismatch': 'its identifier resolves to a different title or author; the citation may be wrong',
    'needs-review': 'a close but not exact match was found; awaiting review',
    'not-found': 'no matching record was found in OpenAlex, Crossref or arXiv',
    'url-ok': 'the web address responds (the page itself is not checked)',
    'url-dead': 'the web address no longer responds',
    'url-unknown': 'the web address could not be checked (blocked, login or no answer)',
}
_HTML_TAG = re.compile(r'</?[a-zA-Z][^>]*>')


def load_enrichment(path=ENRICHMENT):
    """{work id: lookup record} from enrichment.json; {} when the file is missing
    or malformed (logged): the site then shows every work as unverified."""
    if path is None:
        return {}
    try:
        p = Path(path)
        if not p.is_file():
            return {}
        works = json.loads(p.read_text(encoding='utf-8')).get('works', {})
        if not isinstance(works, dict):
            raise ValueError('"works" is not an object')
        return {k: v for k, v in works.items() if isinstance(v, dict) and v.get('status') in LOOKUP_STATUSES}
    except Exception:
        log.exception('bibliography: could not read %s; works stay unverified', path)
        return {}


def _overridden(w):
    """Fields set on this work by reviewed overrides (they win over enrichment)."""
    return {k for o in w.get('overrides', []) if o.get('action') == 'fields' for k in o.get('fields', {})}


def apply_enrichment(works, enrichment):
    """Give each work its lookup status, and for works verified through their own
    identifier the identifiers and canonical metadata found (overrides > enrichment
    > parsed). Sets
    w['verification'] (a lookup status or 'unverified'), w['lookup'] (the record)
    and w['enriched'] ({field: source} for each field taken from it). A record for
    an unknown work or a malformed record is skipped, never fatal."""
    for wid, w in works.items():
        w['verification'], w['lookup'], w['enriched'] = 'unverified', None, {}
        rec = enrichment.get(wid)
        if not rec:
            continue
        try:
            w['verification'] = rec['status']
            w['lookup'] = rec
            if rec['status'] != 'verified':
                # A title-search match confirms the work exists, but its record (often a reprint or a
                # misattributed copy) is not trusted to rewrite ours: its identifiers are shown, not applied.
                continue
            locked = _overridden(w)
            source = rec.get('source') or 'lookup'
            ids = rec.get('identifiers') or {}
            for key in ('doi', 'arxiv'):
                if ids.get(key) and not w.get(key) and key not in locked:
                    w[key] = ids[key]
                    w['enriched'][key] = source
            canon = rec.get('canonical') or {}
            # A preprint found for a work cited as published (or the reverse) confirms
            # the work but not its published title, year and venue.
            if (canon.get('venue') == 'arXiv') != (w.get('container_type') == 'preprint'):
                continue
            title = _HTML_TAG.sub('', canon.get('title') or '').strip()
            if title and 'title' not in locked and not title.isupper() and title != w['title']:
                w['title'] = title
                w['enriched']['title'] = source
            year = canon.get('year')
            if isinstance(year, int) and 'year' not in locked and year != w['year']:
                w['year'] = year
                w['enriched']['year'] = source
            venue = canon.get('venue')
            if (venue and 'container' not in locked and w.get('container_type') in ('journal', 'proceedings')
                    and venue != w.get('container')):
                w['container'] = venue
                w['enriched']['container'] = source
        except Exception:
            log.exception('bibliography: bad enrichment record for %s; ignored', wid)
            w['verification'], w['lookup'], w['enriched'] = 'unverified', None, {}
    for w in works.values():
        reviewed = reviewed_by_hand(w)
        if reviewed:
            # A reviewed check against the source wins over the index (overrides > enrichment).
            # The index's own record is kept only as a note: its identifiers may be another work's.
            rec = w.get('lookup') or {}
            notes = [f"checked by hand against {reviewed['source']} (see the correction below)"]
            if rec.get('status') and rec['status'] not in VERIFIED:
                problems = '; '.join((rec.get('discrepancy') or {}).get('problems', []))
                notes.append(f"the open indexes gave {rec['status']}" + (f" ({problems})" if problems else ''))
            w['verification'] = 'verified'
            w['lookup'] = {'status': 'verified', 'method': 'review', 'source': 'review',
                           'fetched': reviewed.get('checked'), 'notes': notes}


def reviewed_by_hand(w):
    """The 'verified' override of a work (a check by hand against the source), or None."""
    return next((o for o in w.get('overrides', []) if o.get('action') == 'verified'), None)


# ---------------------------------------------------------------- the bibliography

def norm_url(url):
    """A URL for matching: no scheme, www, fragment, query, index.html or trailing slash."""
    u = _SCHEME.sub('', (url or '').strip().lower())
    u = _WWW.sub('', u)
    u = _FRAGMENT_QUERY.split(u, maxsplit=1)[0]
    u = _INDEX_HTML.sub('', u)
    return u.rstrip('/')


TYPE_LABELS = {'journal': 'Journal article', 'proceedings': 'Conference paper', 'chapter': 'Book chapter',
               'book': 'Book', 'thesis': 'Thesis', 'preprint': 'Preprint', 'website': 'Web page',
               'dataset': 'Dataset', 'other': 'Other'}


class Bibliography:
    """Every work cited by the site's pages.

    articles: {slug: article} as loaded by app.wiki.Wiki (needs 'body',
    'title', 'url', 'source'). Attributes:
      works      {id: work}, ids sorted; aliases {old id: current id}
      entries    every reference entry (dicts from parse_entry plus page,
                 line (in the body), subsection, position, block, work)
      notes      entries that are not citations
      errors     entries the parser failed on: [{page, line, raw, error}];
                 they render as plain text, unlinked
      page_refs  {slug: [entry, note or failed entry, in page order]}
      build_ms   time to build
    """

    def __init__(self, articles, overrides_path=OVERRIDES, lock_path=LOCK, parse=None, enrichment_path=ENRICHMENT,
                 parse_cache=PARSE_CACHE):
        """parse: another parser for the entries (tests); the parse cache is then not used.
        parse_cache: the cache file to take parsed entries from (None for none)."""
        t0 = time.perf_counter()
        parsed = dict(load_parse_cache(parse_cache)) if parse is None else {}
        self.parse_cached = len(parsed)   # entries the cache offered (0: every entry was parsed here)
        parse = parse or parse_entry
        self.articles = articles
        self.entries, self.notes, self.errors, self.page_refs = [], [], [], {}
        for slug in sorted(articles):
            body = articles[slug]['body']
            if 'eferences' not in body and 'EFERENCES' not in body:
                continue
            heading, raw_entries = references_block(mask_code(body), body)
            refs = []
            for i, r in enumerate(raw_entries):
                try:
                    if r['raw'] not in parsed:  # many entries repeat across pages
                        parsed[r['raw']] = parse(r['raw'])
                    rec = {k: list(v) if isinstance(v, list) else v for k, v in parsed[r['raw']].items()}
                except Exception as exc:  # one bad entry must not take the bibliography down
                    log.exception('bibliography: could not parse %s line %s', slug, r['line'])
                    rec = {'raw': r['raw'], 'kind': 'error', 'error': repr(exc)}
                    self.errors.append({'page': slug, 'line': r['line'], 'raw': r['raw'], 'error': repr(exc)})
                rec.update(page=slug, line=r['line'], subsection=r['subsection'], position=i,
                           block=r['kind'], work=None)
                if rec['kind'] == 'reference':
                    self.entries.append(rec)
                elif rec['kind'] == 'note':
                    self.notes.append(rec)
                refs.append(rec)
            if refs:
                self.page_refs[slug] = refs
        overrides = load_json(overrides_path)
        apply_entry_overrides(self.entries, overrides)
        works = cluster(self.entries)
        works, self.lock_aliases = apply_lock(self.entries, works, load_json(lock_path))
        works, self.aliases = apply_overrides(self.entries, works, overrides, self.lock_aliases)
        self.works = {w['id']: w for w in works}
        self.removed = check_removed(overrides.get('removed', {}), self.works, self.aliases)
        self._match_notes()
        by_work = defaultdict(list)
        for e in self.entries:
            by_work[e['work']].append(e)
        for w in self.works.values():
            w['citations'] = self._citations(by_work[w['id']])
        self.enrichment = load_enrichment(enrichment_path)
        apply_enrichment(self.works, self.enrichment)
        self.linked = self.unlinked = 0
        self.build_ms = round((time.perf_counter() - t0) * 1000)

    def _match_notes(self):
        """Our library notes on each work, matched by the note's `source:` URL
        (or the arXiv id or DOI in it) against the work's URLs and identifiers."""
        by_url, by_arxiv, by_doi = defaultdict(set), defaultdict(set), defaultdict(set)
        for slug, a in self.articles.items():
            src = a.get('source') or ''
            if not src:
                continue
            by_url[norm_url(src)].add(slug)
            m = _ARXIV.search(src)
            if m:
                by_arxiv[m.group(1)].add(slug)
            m = _DOI.search(src)
            if m:
                by_doi[_strip_url_punct(m.group(1)).lower()].add(slug)
        for w in self.works.values():
            found = set()
            for u in w['urls']:
                found |= by_url.get(norm_url(u), set())
            if w['arxiv']:
                found |= by_arxiv.get(w['arxiv'], set())
            if w['doi']:
                found |= by_doi.get(w['doi'], set())
            w['notes'] = sorted(found)

    def _citations(self, entries):
        """Citing pages in title order, each with its locators, subsections and
        the read status its entries state (empty when none is stated)."""
        out = defaultdict(lambda: {'locators': [], 'read_status': [], 'subsections': [], 'entries': []})
        for e in entries:
            c = out[e['page']]
            c['entries'].append(fingerprint(e))
            for key, val in (('locators', e['locator']), ('read_status', e['read_status']),
                             ('subsections', e['subsection'])):
                if val and val not in c[key]:
                    c[key].append(val)
        return sorted(({'page': p, **c} for p, c in out.items()),
                      key=lambda c: self.articles[c['page']]['title'].lower())

    def removed_reason(self, wid):
        """The removal record ({"reason", "date"}) of a published id the site no longer cites, else None."""
        return self.removed.get(wid)

    def resolve(self, wid):
        """(work, redirect id): the work for a current id, or (None, current id) for an alias."""
        if wid in self.works:
            return self.works[wid], None
        if wid in self.aliases:
            return None, self.aliases[wid]
        return None, None

    def prepare_search(self):
        """What /bibliography's search box matches against. Called by build(), inside its guard, so a
        malformed record (a number where text belongs, from a correction or lookup file) is repaired or,
        failing that, costs the bibliography and not the site."""
        for w in self.works.values():
            for key in _TEXT_FIELDS:
                if w.get(key) is not None and not isinstance(w[key], str):
                    w[key] = str(w[key])
        self.search_text = {w['id']: fold(' '.join(w['authors']) + ' ' + w['title'] + ' ' + (w['container'] or ''))
                            for w in self.works.values()}

    def biblatex_all(self):
        """Every work as BibLaTeX. A record that cannot be written (a malformed correction, say) is left
        out with a comment naming it, so one bad record never takes the whole file down."""
        out = []
        for w in self.works.values():
            try:
                out.append(biblatex(w))
            except Exception:
                log.exception('bibliography: no BibLaTeX for %s', w.get('id'))
                out.append(f"% {w.get('id')}: this record could not be written\n")
        return '\n'.join(out)

    def lock(self):
        """The id lock for the current works: {"works": {id: [fingerprints]}, "retired": {old: current}}."""
        fps = defaultdict(set)
        for e in self.entries:
            fps[e['work']].add(fingerprint(e))
        return {'works': {wid: sorted(fps[wid]) for wid in self.works},
                'retired': {old: self.aliases[old] for old in sorted(self.lock_aliases)}}

    def lock_json(self):
        """The lock as written to ids.lock.json: one line per work, for readable diffs."""
        lock = self.lock()
        nl = '\n'
        head = ('  "_about": "Published bibliography ids (app/bibliography.py, apply_lock): each work id with '
                'the page:hash fingerprints of its entries. Update with python tools/bibliography/update_lock.py.",')
        works = (',' + nl).join(f'    {json.dumps(k)}: {json.dumps(v, ensure_ascii=False)}'
                                for k, v in lock['works'].items())
        retired = (',' + nl).join(f'    {json.dumps(k)}: {json.dumps(v)}' for k, v in lock['retired'].items())
        retired = nl + retired + nl + '  ' if retired else ''
        return ('{' + nl + head + nl + '  "works": {' + nl + works + nl + '  },' + nl +
                '  "retired": {' + retired + '}' + nl + '}' + nl)


    def link_pages(self, render_link=None):
        """Add a link to its work page after each References entry of every page's
        rendered HTML. Entries are matched to the HTML's top-level list items and
        paragraphs in order, checked by their opening words. A page that fails is
        left as rendered. Returns (linked, not linked)."""
        render_link = render_link or _default_link
        linked = unlinked = 0
        for slug, refs in self.page_refs.items():
            a = self.articles[slug]
            page = str(a['html'])
            try:
                html, n_ok, n_bad = _link_html(page, refs, self.works, render_link)
            except Exception:
                log.exception('bibliography: could not link the references of %s', slug)
                unlinked += sum(1 for r in refs if r['work'])
                continue
            linked += n_ok
            unlinked += n_bad
            if html != page:
                a['html'] = type(a['html'])(html)
        self.linked, self.unlinked = linked, unlinked
        return linked, unlinked


_TEXT_FIELDS = ('title', 'container', 'volume', 'issue', 'pages', 'edition', 'doi', 'arxiv')


def build(articles, link=True, **kwargs):
    """The bibliography, or None if it cannot be built (logged): the site then
    serves its pages without bibliography links."""
    try:
        bib = Bibliography(articles, **kwargs)
        bib.prepare_search()
        if link:
            t0 = time.perf_counter()
            bib.link_pages()
            bib.link_ms = round((time.perf_counter() - t0) * 1000)
        return bib
    except Exception:
        log.exception('bibliography: build failed; serving pages without it')
        return None


def _default_link(w):
    n = len(w['citing_pages'])
    label = 'record' + (f' · {n} pages' if n > 1 else '')
    return (f' <a class="ref-work" href="/bibliography/{w["id"]}" '
            f'title="Bibliography record for this work">{label}</a>')


_REF_H2 = re.compile(r'<h2[^>]*>\s*References\s*</h2>', re.I)
_BLOCK_TAG = re.compile(r'<(/?)(li|p|ul|ol|h[1-2])\b[^>]*>', re.I)
_TAGS = re.compile(r'<[^>]+>')
_SECTION_END = re.compile(r'<h[12][\s>]', re.I)


def _words(text, n=3):
    return _ALNUM.findall(fold(text[:120]))[:n]


def _raw_words(raw):
    t = _MDLINK.sub(r'\1', raw) if '](' in raw else raw
    if '[[' in t:
        t = _WIKILINK.sub(lambda m: m.group(2) or m.group(1), t)
    return _words(t)


def _link_html(html, refs, works, render_link):
    """Insert work links into the References section of one page's HTML."""
    h = _REF_H2.search(html)
    if not h:
        return html, 0, sum(1 for r in refs if r['work'])
    end = _SECTION_END.search(html, h.end())
    end = end.start() if end else len(html)
    # Top-level blocks: (kind, content start, insertion point).
    blocks, li_depth, list_depth, li_start, nested_at, p_start = [], 0, 0, None, None, None
    for m in _BLOCK_TAG.finditer(html, h.end(), end):
        closing, tag = m.group(1) == '/', m.group(2).lower()
        if tag in ('ul', 'ol'):
            if not closing and li_depth == 1 and nested_at is None:
                nested_at = m.start()
            list_depth += -1 if closing else 1
        elif tag == 'li':
            if not closing:
                li_depth += 1
                if li_depth == 1:
                    li_start, nested_at = m.end(), None
            else:
                if li_depth == 1:
                    stop = nested_at if nested_at is not None else m.start()
                    blocks.append(('item', li_start, stop))
                li_depth -= 1
        elif tag == 'p' and li_depth == 0:
            if not closing:
                p_start = m.end()
            elif p_start is not None:
                blocks.append(('text', p_start, m.start()))
                p_start = None
    inserts, linked, i = [], 0, 0
    remaining = list(refs)
    for kind, start, stop in blocks:
        words = _words(htmllib.unescape(_TAGS.sub(' ', html[start:min(stop, start + 600)])))
        for j, r in enumerate(remaining[:4]):  # resynchronise over a small window
            if r['block'] == kind and _raw_words(r['raw']) == words:
                del remaining[:j + 1]
                w = works.get(r['work']) if r['work'] else None
                if w:
                    at = stop
                    tail = html[start:stop].rstrip()
                    if tail.endswith('</p>'):
                        at = start + len(tail) - 4
                    inserts.append((at, render_link(w)))
                    linked += 1
                break
    unlinked = sum(1 for r in refs if r['work']) - linked
    out, pos = [], 0
    for at, text in sorted(inserts):
        out += [html[pos:at], text]
        pos = at
    out.append(html[pos:])
    html = ''.join(out)
    # The heading is where it was: every insertion comes after it, and the text up to its end is unchanged.
    end = _SECTION_END.search(html, h.end())
    end = end.start() if end else len(html)
    return html[:h.end()] + linkify_urls(html[h.end():end]) + html[end:], linked, unlinked


_BARE_URL = re.compile(r'(?:https?://|(?<![\w/.@-])doi\.org/)(?:(?!&(?:[lg]t|quot);)[^\s<>"])+', re.I)
_SKIP_TAGS = ('a', 'code', 'pre')
_SKIP_INITIALS = frozenset(c for t in _SKIP_TAGS for c in (t[0], t[0].upper()))


def _url_target(url):
    """A bare URL as written, minus the punctuation that ends the sentence around it:
    a trailing period, comma, semicolon or colon, or a closing parenthesis it did not open."""
    while True:
        if url.endswith(('.', ',', ';', ':', '!', '?', "'")):
            url = url[:-1]
        elif url.endswith(')') and url.count(')') > url.count('('):
            url = url[:-1]
        elif url.endswith('&gt;'):
            url = url[:-4]
        else:
            return url


_ARXIV_MENTION = re.compile(r'(?<![\w/.:-])arXiv:\s?(\d{4}\.\d{4,5})(v\d+)?(?![\w-])', re.I)
_ARXIV_URL_ID = re.compile(r'arxiv\.org/(?:abs|pdf)/(\d{4}\.\d{4,5})', re.I)
_LINKABLE = re.compile(f'(?P<url>{_BARE_URL.pattern})|(?P<arxiv>{_ARXIV_MENTION.pattern})', re.I)
_ENTRY_START = re.compile(r'(?=<(?:li|p)\b)', re.I)
_ENTRY_TAG = re.compile(r'<(?:li|p)\b', re.I)  # where _ENTRY_START splits; begins with a literal, so is found fast


def _entries(html):
    """_ENTRY_START.split(html), found faster: the pieces of html split before each <li or <p tag."""
    out, pos = [], 0
    for m in _ENTRY_TAG.finditer(html):
        out.append(html[pos:m.start()])
        pos = m.start()
    out.append(html[pos:])
    return out


def linkify_urls(html):
    """Make bare http(s) and doi.org URLs in rendered HTML clickable, and arXiv ids
    written as `arXiv:2212.08073` (or with a version, `v2`) links to their arXiv
    abstract page. Text inside <a>, <code> and <pre> is left alone, so nothing is
    linked twice and code stays code. An arXiv id is not linked in an entry (a list
    item or paragraph) that already has an arxiv.org URL for the same paper."""
    out, depth = [], 0
    for entry in _entries(html):
        has_url = None  # the arXiv ids of the entry's arxiv.org URLs, found once an id is mentioned

        def link(m):
            nonlocal has_url
            if m.group('url'):
                url = _url_target(m.group('url'))
                rest = m.group('url')[len(url):]
                href = url if _HTTP.match(url) else 'https://' + url
                return f'<a class="ref-url" href="{href}">{url}</a>{rest}'
            mention = _ARXIV_MENTION.fullmatch(m.group('arxiv'))
            if has_url is None:
                has_url = {u.group(1) for u in _ARXIV_URL_ID.finditer(entry)}
            if mention.group(1) in has_url:
                return m.group(0)
            return (f'<a class="ref-url" href="https://arxiv.org/abs/{mention.group(1)}{mention.group(2) or ""}">'
                    f'{m.group(0)}</a>')

        for part in _TAG_SPLIT.split(entry):
            if part.startswith('<'):
                # Only a tag whose name starts with a, c or p can be one of _SKIP_TAGS: no match for the others.
                tag = _TAG_NAME.match(part) if part[2 if part.startswith('</') else 1:][:1] in _SKIP_INITIALS else None
                if tag and tag.group(1).lower() in _SKIP_TAGS and not part.endswith('/>'):
                    depth += -1 if part.startswith('</') else 1
                    depth = max(depth, 0)
                out.append(part)
            elif depth or ('://' not in part and 'doi.org/' not in part
                           and (':' not in part or 'arxiv:' not in part.lower())):
                out.append(part)
            else:
                out.append(_LINKABLE.sub(link, part))
    return ''.join(out)


def work_is_indexable(work):
    """Whether search engines may index a work page. The single rule for the
    robots meta tag: only works whose existence and title have been checked
    against a published record (lookup status verified or matched-by-title).
    A website whose URL merely responds (url-ok) is not enough."""
    return work.get('verification') in VERIFIED
