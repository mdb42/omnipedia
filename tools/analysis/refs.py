"""References report: a thin report over the site's bibliography (app/bibliography.py).

Parsing every References entry, grouping entries into works, the id lock and
the overrides all live in app/bibliography.py, which the site builds at
startup; this module loads that file directly (without importing the `app`
package) so the report and the site never disagree. What is added here is
reporting only:

  - near matches between works (same first author and similar title but a
    different year, or the same title under different first authors), and
    works whose renderings disagree on year, venue, volume, issue or pages;
  - the in-text citation check (author-year citations in the prose matched
    against the same page's entries);
  - an opt-in URL check.
"""
import json
import re
import time
import urllib.error
import urllib.request
from collections import Counter, defaultdict
from pathlib import Path

from .corpus import load_app_module
from .textstats import fold

B = load_app_module('bibliography')

# The parser and work grouping, re-exported for the tests and other reports.
parse_entry, split_authors, surname = B.parse_entry, B.split_authors, B.surname
norm_title, main_title, match_keys, STOP_TITLE = B.norm_title, B.main_title, B.match_keys, B.STOP_TITLE


def cluster(entries):
    """Works from parsed entries (see app/bibliography.py, cluster)."""
    return B.cluster(entries)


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
    """Report on the site's bibliography, built from the corpus's pages exactly
    as the site builds it (overrides and id lock included), plus the checks."""
    bib = B.Bibliography(corpus.wiki.articles)

    def at_file_line(e):  # entry lines in the report are file lines, as in the corpus
        return dict(e, line=e['line'] + corpus.raw[e['page']]['line_offset'])

    entries = [at_file_line(e) for e in bib.entries]
    notes = [at_file_line(e) for e in bib.notes]
    unparsed = [e for e in entries if e['problems'] and e['problems'] != ['no year'] or (
        'no year' in e['problems'] and not e['title'])]
    works = list(bib.works.values())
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
            'parse_errors': len(bib.errors), 'aliases': len(bib.aliases),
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
        'parse_errors': bib.errors,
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
