"""Tests for the bibliography (app/bibliography.py) and its pages.
Run from the repository root: python tools/bibliography/test_bibliography.py
Runs in CI (.github/workflows/main_omniverse.yml); needs only the production packages.

BIB_BUDGET_MS sets the startup budget checked here (default 1000 ms for the
build plus linking; set it higher on a slow machine)."""
import json
import os
import re
import sys
import tempfile
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
from app import app, bibliography as B, wiki as W  # noqa: E402
from app import routes  # noqa: E402

bib = routes.bibliography
client = app.test_client()
GOLDEN = Path(__file__).with_name('golden_entries.json')


def fresh(**kw):
    """A new bibliography over freshly loaded pages (the site's pages already carry links)."""
    return B.Bibliography(W.Wiki().articles, **kw)


_FRESH = []


def shared_fresh():
    if not _FRESH:
        _FRESH.append(W.Wiki().articles)
    return _FRESH[0]


class Build(unittest.TestCase):
    def test_built_without_errors(self):
        self.assertIsNotNone(bib, 'the bibliography failed to build; see the log')
        self.assertEqual(bib.errors, [])
        print(f'\nbibliography: {len(bib.works)} works from {len(bib.entries)} entries ({len(bib.notes)} notes); '
              f'build {bib.build_ms} ms, linking {bib.link_ms} ms; References entries linked {bib.linked}, '
              f'not linked {bib.unlinked}')

    def test_startup_budget(self):
        """Build plus linking, best of three runs (one slow run on a busy CI machine is noise)."""
        budget = int(os.environ.get('BIB_BUDGET_MS', 1000))
        articles = shared_fresh()
        runs = []
        for _ in range(3):
            copy = {k: dict(v) for k, v in articles.items()}  # linking replaces each copy's html only
            t0 = time.perf_counter()
            B.Bibliography(copy).link_pages()
            runs.append(round((time.perf_counter() - t0) * 1000))
        cached = B.Bibliography(copy).parse_cached
        print(f'\nbibliography build and linking, three runs: {runs} ms (budget {budget} ms for the best; '
              + (f'{cached} entries from the parse cache)' if cached else 'no parse cache: every entry parsed here)'))
        self.assertLess(min(runs), budget)

    def test_ids_unique_and_well_formed(self):
        ids = [w['id'] for w in bib.works.values()]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(sorted(ids), list(bib.works))
        bad = [i for i in ids if not re.fullmatch(r'[a-z0-9]+(?:-[a-z0-9]+)*', i)]
        self.assertEqual(bad, [])

    def test_reconciliation(self):
        """Every entry belongs to exactly one existing work, and the counts add up."""
        self.assertTrue(all(e['work'] in bib.works for e in bib.entries))
        per_work = sum(len(c['entries']) for w in bib.works.values() for c in w['citations'])
        self.assertEqual(per_work, len(bib.entries))
        self.assertEqual(sum(len(r) for r in bib.page_refs.values()),
                         len(bib.entries) + len(bib.notes) + len(bib.errors))
        for w in bib.works.values():
            self.assertEqual([c['page'] for c in w['citations']].__len__(), len(w['citing_pages']))
            self.assertEqual(sum(len(v['pages']) >= 1 for v in w['variants']), len(w['variants']))
            self.assertTrue(w['citing_pages'], w['id'])
        self.assertEqual(bib.linked + bib.unlinked, len(bib.entries))

    def test_titles_and_authors_are_whole(self):
        """A title that is empty or starts with a separator (",", ":", ")") means the parser cut the
        entry in the wrong place; an author string holding a year, a semicolon or "et al. Title"
        means a list of other works was read as the byline. Titles may start with quotes, brackets,
        backticks or symbols that are part of the name ("[Replication] ...", "/ (Division)")."""
        bad_titles = [w['id'] for w in bib.works.values()
                      if not (w['title'] or '').strip() or re.match(r'[\s,;:.)\]}!?–—-]', w['title'])]
        self.assertEqual(bad_titles, [])
        bad_authors = [(w['id'], a) for w in bib.works.values() for a in w['authors']
                       if re.search(r'\((?:19|20)\d{2}|;|\bet al\.\s+\w', a)]
        self.assertEqual(bad_authors, [])

    def test_masking_matches_the_wiki(self):
        self.assertEqual(B._FENCE.pattern, W._FENCE.pattern)
        self.assertEqual(B._FENCE.flags, W._FENCE.flags)
        self.assertEqual(B._INLINE_CODE.pattern, W._INLINE_CODE.pattern)


class Lock(unittest.TestCase):
    def test_no_locked_id_lost(self):
        """A published id may move into another work or be retired, never vanish."""
        lock = B.load_json(B.LOCK)
        self.assertTrue(lock.get('works'), 'ids.lock.json is missing')
        lost = sorted(set(lock['works']) - set(bib.works) - set(bib.aliases) - set(bib.removed))
        self.assertEqual(lost, [], 'locked ids that no longer exist: add an alias or a removed record to overrides.json')
        unlocked = sorted(set(bib.works) - set(lock['works']))
        if unlocked:
            print(f'\n{len(unlocked)} works not yet in the lock (run tools/bibliography/update_lock.py): '
                  f'{unlocked[:5]}')

    def test_lock_keeps_id_when_derived_id_changes(self):
        """Rename a work in the lock; the build must keep the locked name and the old one must not appear."""
        wid = 'manning-2008-introduction-information-retrieval'
        lock = B.load_json(B.LOCK)
        lock['works']['iir-textbook'] = lock['works'].pop(wid)
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'lock.json'
            p.write_text(json.dumps(lock), encoding='utf-8')
            b = B.Bibliography(shared_fresh(), lock_path=p)
        self.assertIn('iir-textbook', b.works)
        self.assertNotIn(wid, b.works)
        self.assertGreater(len(b.works['iir-textbook']['citing_pages']), 50)

    def test_lock_absorbed_id_becomes_alias(self):
        """Two locked works now clustered together: the smaller id redirects to the larger."""
        entries = [{'raw': 'A', 'page': 'p', 'work': 'x-2000-a'}, {'raw': 'A2', 'page': 'q', 'work': 'x-2000-a'},
                   {'raw': 'B', 'page': 'r', 'work': 'x-2000-a-2'}]
        fp = [B.fingerprint(e) for e in entries]
        lock = {'works': {'old-a': [fp[0], fp[1]], 'old-b': [fp[2]]}}
        # Entry r now clusters with the other two (say a DOI was added): one work holds both locked ids.
        for e in entries:
            e['work'] = 'x-2000-a'
        out, aliases = B.apply_lock(entries, [{'id': 'x-2000-a'}], lock)
        self.assertEqual([w['id'] for w in out], ['old-a'])
        self.assertEqual(aliases, {'old-b': 'old-a'})
        self.assertTrue(all(e['work'] == 'old-a' for e in entries))


class Overrides(unittest.TestCase):
    def build_with(self, overrides):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'overrides.json'
            p.write_text(json.dumps(overrides), encoding='utf-8')
            return B.Bibliography(shared_fresh(), overrides_path=p)

    def test_shipped_overrides_apply(self):
        """Every override in the shipped file names existing works and entries (the build raises otherwise)."""
        ov = B.load_json(B.OVERRIDES)
        for m in ov.get('merge', []):
            self.assertIn(m.get('into', m['ids'][0]), bib.works)
            for wid in m['ids']:
                self.assertTrue(wid in bib.works or bib.aliases.get(wid) == m.get('into', m['ids'][0]))
        for s in ov.get('split', []):
            self.assertIn(s['new_id'], bib.works)
        for wid in ov.get('fields', {}):
            self.assertIn(bib.aliases.get(wid, wid), bib.works)
        for old, new in ov.get('aliases', {}).items():
            self.assertIn(bib.aliases[old], bib.works)

    def test_removed_is_checked(self):
        """A removed record needs a reason and a date, and may not name a current work or an alias."""
        m = 'manning-2008-introduction-information-retrieval'
        rec = {'reason': 'r', 'date': '2026-12-21'}
        self.assertEqual(B.check_removed({'gone-1': rec}, bib.works, bib.aliases), {'gone-1': rec})
        for bad in ({m: rec}, {'gone-1': {'reason': 'r'}}, {'gone-1': {'reason': '', 'date': '2026-12-21'}},
                    {'gone-1': {'reason': 'r', 'date': 'December'}}):
            with self.assertRaises(ValueError):
                B.check_removed(bad, bib.works, bib.aliases)
        if bib.aliases:
            with self.assertRaises(ValueError):
                B.check_removed({next(iter(bib.aliases)): rec}, bib.works, bib.aliases)

    def test_merge_split_fields_aliases(self):
        b2 = 'eiben-2015-introduction-evolutionary-computing'
        a = next(w for w in bib.works if w.startswith('e') and w != b2)
        m = 'manning-2008-introduction-information-retrieval'
        split_fp = bib.works[m]['citations'][0]['entries'][0]
        out = self.build_with({
            'merge': [{'ids': [a, b2], 'into': b2, 'source': 'test', 'reason': 'test'}],
            'split': [{'id': m, 'entries': [split_fp], 'new_id': 'manning-split-test', 'source': 't', 'reason': 't'}],
            'fields': {b2: {'container': 'Springer', 'source': 'test', 'reason': 'test'}},
            'aliases': {'old-manning-id': m},
        })
        self.assertNotIn(a, out.works)
        self.assertEqual(out.aliases[a], b2)
        self.assertEqual(out.works[b2]['container'], 'Springer')
        self.assertEqual(len(out.works['manning-split-test']['citations']), 1)
        self.assertEqual(out.resolve('old-manning-id'), (None, m))
        self.assertEqual(sum(len(c['entries']) for w in out.works.values() for c in w['citations']),
                         len(out.entries))

    def test_stale_override_fails(self):
        with self.assertRaises(ValueError):
            self.build_with({'fields': {'no-such-work': {'year': 2000}}})
        with self.assertRaises(ValueError):
            self.build_with({'aliases': {'x': 'no-such-work'}})
        with self.assertRaises(ValueError):
            self.build_with({'entries': {'no-such-page:0000000000': {'year': 2000}}})
        with self.assertRaises(ValueError):
            self.build_with({'verified': {'no-such-work': {'source': 'https://example.org'}}})
        with self.assertRaises(ValueError):  # a check by hand must name its source
            self.build_with({'verified': {'manning-2008-introduction-information-retrieval': {'reason': 'x'}}})

    def test_verified_by_hand(self):
        """A reviewed check wins over the lookup: the work shows verified, is indexable, and names its source."""
        for wid, v in B.load_json(B.OVERRIDES).get('verified', {}).items():
            w = bib.works[bib.aliases.get(wid, wid)]
            self.assertEqual(w['verification'], 'verified', wid)
            self.assertTrue(B.work_is_indexable(w), wid)
            self.assertEqual(w['lookup']['method'], 'review', wid)
            self.assertTrue(v.get('source', '').startswith('http'), wid)
        wid = 'levenshtein-1966-binary-codes-capable-correcting-deletions-insertions'
        page = client.get(f'/bibliography/{wid}').get_data(as_text=True)
        self.assertIn('checked by hand', page)
        self.assertIn('nist.gov/dads', page)


class FailSoft(unittest.TestCase):
    def test_one_bad_entry(self):
        target = 'Pagano, M., Gauvreau, K., and Mattie, H. (2022)'

        def parse(raw):
            if raw.startswith(target):
                raise RuntimeError('deliberately broken entry')
            return B.parse_entry(raw)
        articles = W.Wiki().articles
        b = B.build(articles, parse=parse)
        self.assertIsNotNone(b)
        self.assertTrue(b.errors)
        self.assertTrue(all(e['raw'].startswith(target) for e in b.errors))
        page = b.errors[0]['page']
        html = str(articles[page]['html'])
        self.assertIn('ref-work', html)  # the page's other entries are still linked
        self.assertEqual(b.linked + b.unlinked, len(b.entries))

    def test_whole_build_fails(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / 'overrides.json'
            p.write_text('{ not json', encoding='utf-8')
            articles = W.Wiki().articles
            before = str(articles['okapi-bm25']['html'])
            self.assertIsNone(B.build(articles, overrides_path=p))
            self.assertEqual(str(articles['okapi-bm25']['html']), before)
        from app import site as S
        saved = S.current()
        S.activate(saved.replace(bibliography=None))
        try:
            r = client.get('/bibliography')
            self.assertEqual(r.status_code, 503)
            self.assertIn(b'unavailable', r.data)
            self.assertEqual(client.get('/api/bibliography').status_code, 503)
            self.assertEqual(client.get('/library/okapi-bm25').status_code, 200)
        finally:
            S.activate(saved)


class Golden(unittest.TestCase):
    def test_golden_entries(self):
        cases = json.loads(GOLDEN.read_text(encoding='utf-8'))['cases']
        self.assertGreaterEqual(len(cases), 50)
        for c in cases:
            got = B.parse_entry(c['raw'])
            for k, v in c['expected'].items():
                self.assertEqual(got[k], v, f"{k} of: {c['raw'][:80]}")


def biblatex_problems(text):
    """Problems in BibLaTeX text: unbalanced braces, unescaped specials outside the verbatim fields (url, doi, eprint), bad heads."""
    problems = []
    for entry in re.split(r'\n(?=@)', text.strip()):
        if entry.startswith('%'):
            entry = entry[entry.find('@'):]
        head = re.match(r'@(\w+)\{([a-z0-9-]+),\n', entry)
        if not head or head.group(1) not in ('article', 'inproceedings', 'book', 'incollection', 'thesis',
                                             'online', 'dataset', 'misc'):
            problems.append(('head', entry[:60]))
            continue
        depth = 0
        for ch in re.sub(r'\\[{}]', '', entry):
            depth += ch == '{'
            depth -= ch == '}'
            if depth < 0:
                break
        if depth != 0:
            problems.append(('braces', head.group(2)))
        for line in entry.strip().split('\n')[1:-1]:
            field = re.match(r'  (\w+) = \{(.*)\},?$', line)
            if not field:
                problems.append(('field', head.group(2), line[:60]))
                continue
            if field.group(1) not in ('url', 'doi', 'eprint') and re.search(r'(?<!\\)[&%$#_]', field.group(2)):
                problems.append(('unescaped', head.group(2), line[:80]))
    return problems


class ParseCache(unittest.TestCase):
    """The cache of parsed entries (written at deploy) makes the build faster and changes nothing."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.tmp.name) / 'parse.json.gz'
        cls.n = B.write_parse_cache(shared_fresh(), cls.path)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_cached_build_equals_fresh_build(self):
        plain = B.Bibliography(shared_fresh(), parse_cache=None)
        cached = B.Bibliography(shared_fresh(), parse_cache=self.path)
        self.assertEqual((plain.parse_cached, cached.parse_cached), (0, self.n))
        self.assertGreater(self.n, 2000)
        self.assertEqual(cached.works, plain.works)
        self.assertEqual(cached.entries, plain.entries)
        self.assertEqual(cached.notes, plain.notes)
        self.assertEqual(cached.page_refs, plain.page_refs)
        self.assertEqual(cached.lock(), plain.lock())

    def test_a_cache_from_another_parser_is_ignored(self):
        import gzip
        with gzip.open(self.path, 'rt', encoding='utf-8') as f:
            data = json.load(f)
        self.assertEqual(data['version'], B.parser_version())
        first = next(iter(data['entries']))
        data['entries'][first]['title'] = 'A TITLE THE PARSER NEVER PRODUCED'
        stale = self.path.with_name('stale.json.gz')
        with gzip.open(stale, 'wt', encoding='utf-8') as f:
            json.dump(dict(data, version='0' * 64), f)
        self.assertEqual(B.load_parse_cache(stale), {})
        self.assertEqual(B.Bibliography(shared_fresh(), parse_cache=stale).parse_cached, 0)

    def test_missing_or_corrupt_cache_means_parsing(self):
        self.assertEqual(B.load_parse_cache(self.path.with_name('none.json.gz')), {})
        self.assertEqual(B.load_parse_cache(None), {})
        bad = self.path.with_name('bad.json.gz')
        bad.write_bytes(b'not gzip at all')
        with self.assertLogs('app.bibliography', level='WARNING'):
            self.assertEqual(B.load_parse_cache(bad), {})

    def test_another_parser_never_reads_the_cache(self):
        calls = []

        def parse(text):
            calls.append(text)
            return B.parse_entry(text)
        b = B.Bibliography(shared_fresh(), parse=parse, parse_cache=self.path)
        self.assertEqual(b.parse_cached, 0)
        self.assertGreater(len(calls), 2000)


class BibLaTeX(unittest.TestCase):
    def test_all_well_formed(self):
        self.assertEqual(biblatex_problems(bib.biblatex_all()), [])

    def test_escaping(self):
        w = {'id': 'x-2000-y', 'authors': ['Smith, J.', 'R&D Lab'], 'et_al': True, 'year': 2000,
             'title': 'Costs of 100% {tf_idf} & $x^2$ #1 ~ *italic*', 'container': 'J. of A&B', 'container_type': 'journal',
             'volume': '3', 'issue': None, 'pages': '1–9', 'edition': None, 'doi': '10.1/a_b', 'arxiv': None,
             'urls': ['https://e.org/a%20b#frag']}
        text = B.biblatex(w)
        self.assertEqual(biblatex_problems(text), [])
        self.assertIn(r'100\% \{tf\_idf\} \& \$x\textasciicircum{}2\$ \#1 \textasciitilde{} italic', text)
        self.assertIn('{R\\&D Lab} and others', text)
        self.assertIn('pages = {1--9}', text)
        self.assertTrue(text.startswith('@article{x-2000-y,'))
        # doi, eprint and url are verbatim fields: written as they are, not TeX-escaped.
        self.assertIn('doi = {10.1/a_b}', text)
        self.assertIn('url = {https://e.org/a%20b#frag}', text)
        odd = B.biblatex(dict(w, doi='10.1/a{b}c', urls=['https://e.org/x{y}\\z']))
        self.assertEqual(biblatex_problems(odd), [])
        self.assertIn('doi = {10.1/a%7Bb%7Dc}', odd)
        self.assertIn('url = {https://e.org/x%7By%7D%5Cz}', odd)

    def test_no_verbatim_field_is_escaped_on_the_site(self):
        text = bib.biblatex_all()
        for line in text.splitlines():
            if line.startswith(('  doi = ', '  url = ', '  eprint = ')):
                self.assertNotRegex(line, r'\\[%#_&]', line)

    def test_a_number_where_text_belongs(self):
        w = {'id': 'x-2000-y', 'authors': ['Smith, J.'], 'et_al': False, 'year': 2000, 'title': 'T', 'container': 'B',
             'container_type': 'book', 'volume': 3, 'issue': None, 'pages': None, 'edition': 2, 'doi': None,
             'arxiv': None, 'urls': []}
        text = B.biblatex(w)
        self.assertIn('edition = {2}', text)
        self.assertIn('volume = {3}', text)

    def test_one_bad_record_does_not_take_the_file_down(self):
        fresh = B.build(shared_fresh(), link=False)
        first, second = list(fresh.works)[:2]
        fresh.works[first]['authors'] = [None]   # cannot be written
        with self.assertLogs('app.bibliography', level='ERROR'):
            text = fresh.biblatex_all()
        self.assertIn(f'% {first}: this record could not be written', text)
        self.assertIn('{' + second + ',', text)
        self.assertEqual(len(re.findall(r'^@', text, re.M)), len(fresh.works) - 1)

    def test_search_text_is_built_inside_the_guard(self):
        fresh = B.build(shared_fresh(), link=False)
        self.assertEqual(set(fresh.search_text), set(fresh.works))
        self.assertTrue(all(isinstance(w[k], str) for w in fresh.works.values() for k in B._TEXT_FIELDS if w.get(k) is not None))
        self.assertLessEqual(B.fold.cache_info().maxsize, 100_000)

    def test_types(self):
        types = {w['container_type']: B.biblatex(w).split('{')[0] for w in bib.works.values()}
        self.assertEqual(types.get('website'), '@online')
        self.assertEqual(types.get('journal'), '@article')
        self.assertEqual(types.get('proceedings'), '@inproceedings')

    def test_csl(self):
        w = bib.works['manning-2008-introduction-information-retrieval']
        csl = B.csl_json(w)
        self.assertEqual(csl['type'], 'book')
        self.assertEqual(csl['author'][0], {'family': 'Manning', 'given': 'C. D.'})
        self.assertEqual(csl['issued'], {'date-parts': [[2008]]})


class Linkify(unittest.TestCase):
    """Bare URLs in References entries become links at render time."""

    def link(self, text):
        return B.linkify_urls(text)

    def test_trailing_period(self):
        self.assertEqual(self.link('See https://a.org/x.'),
                         'See <a class="ref-url" href="https://a.org/x">https://a.org/x</a>.')

    def test_parenthesized(self):
        self.assertEqual(self.link('(see https://y.org/z)'),
                         '(see <a class="ref-url" href="https://y.org/z">https://y.org/z</a>)')
        self.assertIn('href="https://en.wikipedia.org/wiki/Foo_(bar)"',
                      self.link('(https://en.wikipedia.org/wiki/Foo_(bar))'))

    def test_query_string(self):
        self.assertIn('href="https://x.com/p?a=1&amp;b=2">https://x.com/p?a=1&amp;b=2</a>, next',
                      self.link('q https://x.com/p?a=1&amp;b=2, next'))

    def test_doi(self):
        self.assertEqual(self.link('doi.org/10.1162/106365600568202.'),
                         '<a class="ref-url" href="https://doi.org/10.1162/106365600568202">'
                         'doi.org/10.1162/106365600568202</a>.')
        self.assertIn('href="https://doi.org/10.1/a"', self.link('https://doi.org/10.1/a'))

    def test_already_linked_and_code(self):
        html = '<a href="https://x.org">https://x.org</a> <code>https://c.org</code> <a class="ref-work" href="/b">record</a>'
        self.assertEqual(self.link(html), html)
        self.assertNotIn('target=', self.link('https://a.org'))

    def test_arxiv_id(self):
        self.assertEqual(self.link('<li>Bai, Y. (2022). Constitutional AI. arXiv:2212.08073.</li>'),
                         '<li>Bai, Y. (2022). Constitutional AI. <a class="ref-url" '
                         'href="https://arxiv.org/abs/2212.08073">arXiv:2212.08073</a>.</li>')

    def test_arxiv_versioned_id(self):
        self.assertEqual(self.link('Preprint, arXiv:1706.03762v7 (cs.CL)'),
                         'Preprint, <a class="ref-url" href="https://arxiv.org/abs/1706.03762v7">'
                         'arXiv:1706.03762v7</a> (cs.CL)')

    def test_arxiv_id_next_to_url(self):
        # Same paper already linked by its arxiv.org URL, bare or as a link: the id stays text.
        for html in ('<li>X. arXiv:2212.08073. https://arxiv.org/abs/2212.08073v2</li>',
                     '<li>X. arXiv:2212.08073. <a href="https://arxiv.org/pdf/2212.08073">PDF</a></li>'):
            out = self.link(html)
            self.assertNotIn('href="https://arxiv.org/abs/2212.08073"', out)
            self.assertIn('X. arXiv:2212.08073. ', out)
        out = self.link('<li>X. arXiv:2212.08073. https://arxiv.org/abs/2212.08073v2</li>')
        self.assertIn('<a class="ref-url" href="https://arxiv.org/abs/2212.08073v2">', out)
        # A URL for something else does not stop the id from being linked, and each entry is its own.
        out = self.link('<li>X. arXiv:2212.08073. https://example.org/code</li>'
                        '<li>Y. https://arxiv.org/abs/1706.03762</li><li>Z. arXiv:1706.03762</li>')
        self.assertIn('<a class="ref-url" href="https://arxiv.org/abs/2212.08073">arXiv:2212.08073</a>', out)
        self.assertIn('<a class="ref-url" href="https://example.org/code">', out)
        self.assertIn('Z. <a class="ref-url" href="https://arxiv.org/abs/1706.03762">arXiv:1706.03762</a>', out)

    def test_arxiv_id_in_code_or_link(self):
        for html in ('<code>arXiv:2212.08073</code>', '<pre><code>see arXiv:2212.08073v1</code></pre>',
                     '<a href="https://example.org">arXiv:2212.08073</a>', 'arXiv:2212.080731', 'myarXiv:2212.08073'):
            self.assertEqual(self.link(html), html)

    def test_pages(self):
        html = client.get('/library/toy-models-of-superposition').get_data(as_text=True)
        refs = html[html.index('id="references"'):]
        self.assertIn('<a class="ref-url" href="https://transformer-circuits.pub/2022/toy_model/index.html">', refs)
        self.assertNotIn('ref-url', html[:html.index('id="references"')])  # only the References section


class Pages(unittest.TestCase):
    def test_routes(self):
        wid = 'manning-2008-introduction-information-retrieval'
        for p in ('/bibliography', '/bibliography?type=book&sort=cited', '/bibliography?q=manning&year=2008',
                  '/bibliography?sort=year&page=3', '/bibliography.bib', f'/bibliography/{wid}',
                  f'/bibliography/{wid}.bib', '/api/bibliography?q=superposition&limit=3', f'/api/work/{wid}'):
            self.assertEqual(client.get(p).status_code, 200, p)
        self.assertEqual(client.get('/bibliography/no-such-work').status_code, 404)
        self.assertEqual(client.get('/api/work/no-such-work').status_code, 404)
        api = client.get(f'/api/work/{wid}').get_json()
        self.assertGreater(api['cited_by'], 50)
        self.assertTrue(all(c['read_status'] for c in api['citations']))
        self.assertEqual(api['csl']['id'], wid)
        lst = client.get('/api/bibliography?q=superposition&limit=3').get_json()
        self.assertEqual(len(lst['works']), 3)

    def test_aliases_redirect(self):
        saved = dict(bib.aliases)
        bib.aliases['some-old-id'] = 'manning-2008-introduction-information-retrieval'
        try:
            r = client.get('/bibliography/some-old-id')
            self.assertEqual(r.status_code, 301)
            self.assertTrue(r.location.endswith('/bibliography/manning-2008-introduction-information-retrieval'))
            self.assertEqual(client.get('/api/work/some-old-id').status_code, 301)
            for old, new in bib.aliases.items():
                self.assertIn(new, bib.works, old)
        finally:
            bib.aliases.clear()
            bib.aliases.update(saved)

    def test_removed_answers_gone(self):
        """A published id the site no longer cites answers 410 with its reason on all three routes."""
        wid = 'jain-2010-data-clustering-50-years-beyond-k'
        self.assertIn(wid, bib.removed)
        r = client.get(f'/bibliography/{wid}')
        self.assertEqual(r.status_code, 410)
        self.assertIn(bib.removed[wid]['reason'], r.get_data(as_text=True))
        self.assertEqual(client.get(f'/bibliography/{wid}.bib').status_code, 410)
        r = client.get(f'/api/work/{wid}')
        self.assertEqual(r.status_code, 410)
        self.assertEqual(r.get_json()['removed'], bib.removed[wid]['date'])

    def test_robots(self):
        """Only works the lookup verified (or matched by title) may be indexed; a responding URL is not enough."""
        w = next(w for w in bib.works.values() if w['verification'] not in B.VERIFIED)
        self.assertFalse(B.work_is_indexable(w))
        self.assertIn(b'<meta name="robots" content="noindex">', client.get('/bibliography/' + w['id']).data)
        self.assertNotIn(b'noindex', client.get('/bibliography').data)
        for status in B.VERIFIED:
            self.assertTrue(B.work_is_indexable(dict(w, verification=status)))
        for status in ('url-ok', 'needs-review', 'mismatch', 'unverified'):
            self.assertFalse(B.work_is_indexable(dict(w, verification=status)))
        v = next((w for w in bib.works.values() if w['verification'] in B.VERIFIED), None)
        if v:  # enrichment.json is shipped: a verified work page is indexable and shows its status
            html = client.get('/bibliography/' + v['id']).data
            self.assertNotIn(b'noindex', html)
            self.assertIn(v['verification'].encode(), html)

    def test_unicode_in_titles(self):
        """Non-ASCII characters (an en dash, accented names) arrive intact on the work page."""
        wid = next(w for w in bib.works if w.startswith('american-diabetes-association-'))
        html = client.get('/bibliography/' + wid).get_data(as_text=True)
        self.assertIn('Standards of Care in Diabetes–2025', html)
        self.assertNotIn('�', html)
        self.assertTrue(bib.works[wid]['title'].startswith('2. Diagnosis'))

    def test_references_link_to_works(self):
        html = client.get('/library/okapi-bm25').get_data(as_text=True)
        refs = html[html.index('id="references"'):]
        self.assertIn('class="ref-work" href="/bibliography/', refs)

    def test_work_pages_not_in_search(self):
        self.assertFalse(any(d['url'].startswith('/bibliography') for d in routes.search_index.docs))
        self.assertEqual(len(routes.search_index.docs), len(routes.wiki.articles))
        api = client.get('/api/search?q=introduction+information+retrieval+manning&limit=20').get_json()
        self.assertFalse(any('/bibliography' in r['url'] for r in api['results']))

    def test_openapi(self):
        paths = client.get('/openapi.json').get_json()['paths']
        self.assertIn('/api/bibliography', paths)
        self.assertIn('/api/work/{id}', paths)


if __name__ == '__main__':
    unittest.main(verbosity=1)
