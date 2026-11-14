"""Tests for the bibliography lookup (tools/bibliography/lookup.py) and how the site
applies its results (app/bibliography.py). No network: every record is a fixture.
Run from the repository root: python tools/bibliography/test_lookup.py
Runs in CI; needs only the production packages."""
import json
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT))
import lookup as L  # noqa: E402

B = L.B  # app/bibliography.py, loaded from its file (without building the site)


def work(**kw):
    w = {'id': 'manning-2008-introduction-information-retrieval', 'title': 'Introduction to Information Retrieval',
         'year': 2008, 'authors': ['Manning, C. D.', 'Raghavan, P.', 'Schütze, H.'], 'container_type': 'book',
         'container': 'Cambridge University Press', 'doi': None, 'arxiv': None, 'urls': [], 'citing_pages': ['a'],
         'variants': [{'raw': 'Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information '
                              'Retrieval*. Cambridge University Press.', 'pages': ['a']}]}
    w.update(kw)
    return w


def cand(**kw):
    c = {'source': 'openalex', 'openalex': 'W1', 'title': 'Introduction to information retrieval', 'year': 2008,
         'authors': ['Christopher D. Manning', 'Prabhakar Raghavan'], 'venue': None, 'doi': '10.1017/cbo9780511809071',
         'arxiv': None, 'type': 'book'}
    c.update(kw)
    return c


class Matching(unittest.TestCase):
    def test_title_similarity(self):
        self.assertEqual(L.title_similarity('*Visualizing Data using t-SNE*', 'Visualizing data using t-SNE.'), 1.0)
        self.assertEqual(L.title_similarity('Wine [Data set]', 'Wine'), 1.0)
        self.assertLess(L.title_similarity('Attention is all you need', 'Attention is not explanation'), 0.9)
        # A subtitle on one side only: the main titles (four words or more) are compared.
        self.assertGreaterEqual(L.title_similarity('Thinking about the shape of data',
                                                   'Thinking about the shape of data: a primer'), 0.9)
        self.assertLess(L.title_similarity('Deep Learning', 'Deep Learning: Foundations and Concepts'), 0.9)

    def test_surnames(self):
        self.assertTrue(L.surname_matches('Manning, C. D.', ['Christopher D. Manning']))
        self.assertTrue(L.surname_matches('van der Maaten, L.', ['Laurens van der Maaten']))
        self.assertTrue(L.surname_matches('Schmidt-Thieme, L.', ['Lars Schmidt-Thieme']))
        self.assertTrue(L.surname_matches('Schütze, H.', ['Hinrich Schutze']))
        self.assertTrue(L.surname_matches('Draper, D.', ['Draper, David']))
        self.assertTrue(L.surname_matches('Aeberhard, S.', ['Stefan Aeberhard, M. Forina']))
        self.assertTrue(L.surname_matches('Chen, Y.-H.', ['Chen Yueh-Han']))
        self.assertFalse(L.surname_matches('Chen, J.', ['Chen Yueh-Han']))
        self.assertFalse(L.surname_matches('Manning, C. D.', ['Prabhakar Raghavan']))
        self.assertFalse(L.surname_matches('Manning, C. D.', []))

    def test_judge(self):
        self.assertTrue(L.judge(work(), cand())['accepted'])
        self.assertTrue(L.judge(work(), cand(year=2009))['accepted'])  # within one year
        j = L.judge(work(), cand(year=2011))
        self.assertFalse(j['accepted'])
        self.assertIn('year 2008 vs 2011', j['problems'])
        self.assertFalse(L.judge(work(), cand(authors=['Someone Else']))['accepted'])
        self.assertFalse(L.judge(work(year=None), cand())['accepted'])  # no cited year: never accepted
        # A corporate author is not checked against personal names.
        j = L.judge(work(authors=['Anthropic']), cand(authors=['Jared Kaplan']))
        self.assertIsNone(j['author_ok'])
        self.assertTrue(j['accepted'])

    def test_title_written_in_entry(self):
        """A title the parser cut short still matches when the entry contains the record's whole title."""
        raw = 'Jacopin, É. (2026). Planning or Improvisation? Stress-Testing the Poetry Planning Site. arXiv:2609.18440v1.'
        w = work(title='Planning or Improvisation', year=2026, authors=['Jacopin, É.'],
                 variants=[{'raw': raw, 'pages': ['a']}])
        c = cand(title='Planning or Improvisation? Stress-Testing the Poetry Planning Site', year=2026,
                 authors=['Éric Jacopin'])
        self.assertEqual(L.classify_identifier(w, c)[0], 'verified')

    def test_identifier_statuses(self):
        self.assertEqual(L.classify_identifier(work(), cand())[0], 'verified')
        status, j = L.classify_identifier(work(), cand(title='Incalmo: an autonomous red teaming system'))
        self.assertEqual(status, 'mismatch')
        self.assertTrue(any('similarity' in p for p in j['problems']))
        # Same title, another first author: a mismatch, unless the cited author is elsewhere in the list.
        self.assertEqual(L.classify_identifier(work(), cand(authors=['Matthew Schwartz']))[0], 'mismatch')
        self.assertEqual(L.classify_identifier(work(), cand(authors=['Prabhakar Raghavan', 'Christopher Manning']))[0],
                         'needs-review')
        # Only similar (a reworded title) or the year is off: review, never a guess either way.
        self.assertEqual(L.classify_identifier(work(), cand(title='Introductory Readings on Information Systems'))[0],
                         'needs-review')
        self.assertEqual(L.classify_identifier(work(), cand(year=2015))[0], 'needs-review')

    def test_title_search_statuses(self):
        status, c, _ = L.pick_title_match(work(), [cand(title='Something else entirely', openalex='W0'),
                                                   cand(year=2009, openalex='W9'), cand(openalex='W8')])
        self.assertEqual((status, c['openalex']), ('matched-by-title', 'W8'))  # closest year wins
        status, c, j = L.pick_title_match(work(), [cand(year=2015)])
        self.assertEqual(status, 'needs-review')
        status, c, _ = L.pick_title_match(work(), [cand(title='Introduction to Information Science')])
        self.assertEqual(status, 'not-found')
        self.assertIsNotNone(c)  # the nearest title is reported
        self.assertEqual(L.pick_title_match(work(), [])[0], 'not-found')
        okapi = work(title='Okapi at TREC-3', year=1995, authors=['Robertson, S. E.'])
        self.assertEqual(L.pick_title_match(okapi, [cand(title='Okapi at TREC-4', year=1996,
                                                         authors=['Stephen E. Robertson'])])[0], 'not-found')
        self.assertEqual(L.title_numbers('Managing Gigabytes (2nd ed.): Compressing 3 ways'), ['3'])


class Sources(unittest.TestCase):
    def test_openalex(self):
        rec = {'id': 'https://openalex.org/W2626778328', 'doi': 'https://doi.org/10.48550/arxiv.1706.03762',
               'title': 'Attention Is All You Need', 'publication_year': 2017,
               'authorships': [{'author': {'display_name': 'Ashish Vaswani'}}],
               'primary_location': {'source': {'display_name': 'arXiv (Cornell University)'}}}
        c = L.from_openalex(rec)
        self.assertEqual((c['openalex'], c['arxiv'], c['venue'], c['authors']),
                         ('W2626778328', '1706.03762', 'arXiv', ['Ashish Vaswani']))

    def test_crossref(self):
        item = {'DOI': '10.1145/365719.366510', 'title': ['The science of datalogy'], 'author': [{'family': 'Naur'}],
                'issued': {'date-parts': [[1966, 7]]}, 'container-title': ['Communications of the ACM']}
        c = L.from_crossref(item)
        self.assertEqual((c['year'], c['authors'], c['venue']), (1966, ['Naur'], 'Communications of the ACM'))

    def test_arxiv_feed(self):
        xml = ('<feed xmlns="http://www.w3.org/2005/Atom" xmlns:arxiv="http://arxiv.org/schemas/atom"><entry>'
               '<id>http://arxiv.org/abs/2501.16466v1</id><published>2025-01-27T00:00:00Z</published>'
               '<title>On the Feasibility of Using LLMs\n  to Execute Multistage Network Attacks</title>'
               '<author><name>Brian Singer</name></author></entry></feed>')
        (c,) = L.from_arxiv_feed(xml)
        self.assertEqual((c['arxiv'], c['year'], c['title'][:15]), ('2501.16466', 2025, 'On the Feasibil'))


class Urls(unittest.TestCase):
    def test_status(self):
        self.assertEqual(L.url_status({'http_status': 404})[0], 'url-dead')
        self.assertEqual(L.url_status({'http_status': 410})[0], 'url-dead')
        self.assertEqual(L.url_status({'http_status': None, 'error': 'no such host'})[0], 'url-dead')
        self.assertEqual(L.url_status({'http_status': 403})[0], 'url-unknown')  # a bot block is not death
        self.assertEqual(L.url_status({'http_status': 429})[0], 'url-unknown')
        self.assertEqual(L.url_status({'http_status': None, 'error': 'timed out'})[0], 'url-unknown')
        self.assertEqual(L.url_status({'http_status': 200, 'final_url': 'https://x.org/login?next=/a'})[0],
                         'url-unknown')
        self.assertEqual(L.url_status({'http_status': 200, 'final_url': 'https://x.org/papers/a'})[0], 'url-ok')

    def test_combine(self):
        ok, dead, unk = ({'status': s} for s in ('url-ok', 'url-dead', 'url-unknown'))
        self.assertEqual(L.combine_urls([ok, ok]), 'url-ok')
        self.assertEqual(L.combine_urls([ok, dead]), 'url-dead')
        self.assertEqual(L.combine_urls([ok, unk]), 'url-unknown')


class Budget(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.saved, L.CACHE = L.CACHE, Path(self.tmp.name)

    def tearDown(self):
        L.CACHE = self.saved
        self.tmp.cleanup()

    def test_stops_before_budget(self):
        c = L.Client(key=None)
        c.remaining_usd = L.RESERVE_USD + L.SEARCH_COST / 2
        with self.assertRaises(L.BudgetExhausted):
            c.get('openalex', 'https://api.openalex.org/works', {'filter': 'title.search:x'}, openalex=True, search=True)

    def test_cache_and_offline(self):
        c = L.Client(key='secret-key-123', offline=True)
        with self.assertRaises(L.Offline):
            c.get('openalex', 'https://api.openalex.org/works/doi:10.1/x')
        url = 'https://api.openalex.org/works/doi:10.1/y'
        c._store('openalex', url, {'status': 200, 'body': {'echo': 'secret-key-123'}, 'fetched': '2026-11-14'})
        status, body, fetched = c.get('openalex', url)  # served from the cache, offline
        self.assertEqual((status, fetched), (200, '2026-11-14'))
        self.assertNotIn('secret-key-123', json.dumps(body))  # the key never reaches the disk


class Enrichment(unittest.TestCase):
    """How app/bibliography.py applies lookup results."""

    def test_precedence_and_status(self):
        verified = {'status': 'verified', 'source': 'openalex', 'identifiers': {'doi': '10.1/abc', 'openalex': 'W1'},
                    'canonical': {'title': 'Introduction to Information Retrieval (canonical)', 'year': 2008,
                                  'venue': None}}
        w = work()
        overridden = work(id='b', overrides=[{'action': 'fields', 'fields': {'title': 'Reviewed title'}}],
                          title='Reviewed title')
        B.apply_enrichment({'a': w, 'b': overridden}, {'a': verified, 'b': verified})
        self.assertEqual(w['title'], 'Introduction to Information Retrieval (canonical)')  # enrichment > parsed
        self.assertEqual(w['doi'], '10.1/abc')
        self.assertEqual(w['enriched'], {'title': 'openalex', 'doi': 'openalex'})
        self.assertEqual(overridden['title'], 'Reviewed title')  # overrides > enrichment
        self.assertTrue(B.work_is_indexable(w))

    def test_unverified_statuses_change_nothing(self):
        for status in ('mismatch', 'needs-review', 'not-found', 'url-ok', 'url-dead', 'url-unknown'):
            w = work()
            rec = {'status': status, 'canonical': {'title': 'Other', 'year': 1990}, 'identifiers': {'doi': '10.1/z'}}
            B.apply_enrichment({'a': w}, {'a': rec})
            self.assertEqual((w['title'], w['doi'], w['verification']),
                             ('Introduction to Information Retrieval', None, status))
            self.assertFalse(B.work_is_indexable(w), status)
        w = work()
        B.apply_enrichment({'a': w}, {'a': {'status': 'matched-by-title', 'identifiers': {'doi': '10.1/t'},
                                            'canonical': {'title': 'A reprint', 'year': 2010}}})
        self.assertTrue(B.work_is_indexable(w))
        self.assertEqual((w['title'], w['year'], w['doi']), ('Introduction to Information Retrieval', 2008, None))
        w = work()
        B.apply_enrichment({'a': w}, {})
        self.assertEqual(w['verification'], 'unverified')
        self.assertFalse(B.work_is_indexable(w))

    def test_preprint_record_keeps_published_metadata(self):
        w = work(container_type='proceedings', container='NeurIPS', year=2020)
        rec = {'status': 'verified', 'source': 'openalex', 'identifiers': {'arxiv': '1905.00001'},
               'canonical': {'title': 'Preprint title', 'year': 2019, 'venue': 'arXiv'}}
        B.apply_enrichment({'a': w}, {'a': rec})
        self.assertEqual((w['title'], w['year'], w['container'], w['arxiv']),
                         ('Introduction to Information Retrieval', 2020, 'NeurIPS', '1905.00001'))

    def test_fail_soft(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'enrichment.json'
            self.assertEqual(B.load_enrichment(p), {})  # missing
            p.write_text('{"works": {"a": ', encoding='utf-8')
            self.assertEqual(B.load_enrichment(p), {})  # malformed
            p.write_text(json.dumps({'works': {'a': {'status': 'verified'}, 'b': {'status': 'bogus'}, 'c': 'x'}}),
                         encoding='utf-8')
            self.assertEqual(set(B.load_enrichment(p)), {'a'})  # bad records dropped
            w = work()
            B.apply_enrichment({'a': w}, {'a': {'status': 'verified', 'canonical': 'not a dict'}})
            self.assertEqual(w['verification'], 'unverified')  # a broken record is ignored

    def test_write_and_load(self):
        class Bib:
            works = {'a': {}, 'b': {}}
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / 'enrichment.json'
            merged = L.write_enrichment({'a': {'status': 'verified'}}, Bib, path=p,
                                        keep={'b': {'status': 'not-found'}, 'gone': {'status': 'verified'}})
            self.assertEqual(set(merged), {'a', 'b'})  # earlier results kept, vanished works dropped
            self.assertEqual(B.load_enrichment(p), merged)

    def test_shipped_file_loads(self):
        if B.ENRICHMENT.is_file():
            data = json.loads(B.ENRICHMENT.read_text(encoding='utf-8'))
            self.assertTrue(data['works'])
            self.assertTrue(all(r['status'] in B.LOOKUP_STATUSES for r in data['works'].values()))
            text = B.ENRICHMENT.read_text(encoding='utf-8')
            self.assertNotIn('api_key', text)


if __name__ == '__main__':
    unittest.main(verbosity=1)
