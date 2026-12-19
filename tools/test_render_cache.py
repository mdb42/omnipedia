"""Tests for the render and search caches built at deploy (app/render_cache.py).

    python tools/test_render_cache.py

1. Every page of the site taken from a freshly built cache is identical to a fresh render (HTML, assets,
   passages), and the search index loaded from its cache equals a freshly built one, export included.
2. A page whose source changed, or that links to a page whose title changed, is rendered, not served
   from the cache; so is a page whose figure URL would change.
3. A cache of another renderer version, or a corrupt or malformed one, is ignored: every page renders.
4. The search cache is ignored when any page it indexed changed, or when it is corrupt.
"""
import gzip
import json
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from app import render_cache as RC  # noqa: E402  (importing app builds the site once)
from app.search import SearchIndex  # noqa: E402
from app.wiki import Wiki  # noqa: E402


def _page(title, body, extra=''):
    return f'---\ntitle: {title}\nsummary: A test page.\ntags: test\n{extra}---\n{body}\n'


class SiteCache(unittest.TestCase):
    """The whole site through the cache, against fresh rendering."""

    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.pages = Path(cls.tmp.name) / 'pages.json.gz'
        cls.search = Path(cls.tmp.name) / 'search.pickle.gz'
        cls.fresh = Wiki(cache=None)
        RC.write_pages(cls.fresh, cls.pages)
        cls.fresh_index = SearchIndex(cls.fresh.all())
        RC.write_search(cls.fresh.all(), cls.fresh_index, cls.search)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_every_page_identical(self):
        cached = Wiki(cache=self.pages)
        self.assertEqual(cached.cache_hits, len(self.fresh.articles))
        for slug, a in self.fresh.articles.items():
            b = cached.articles[slug]
            self.assertEqual(str(b['html']), str(a['html']), slug)
            self.assertEqual(type(b['html']), type(a['html']), slug)
            self.assertEqual(b['assets'], a['assets'], slug)
            self.assertEqual(b['passages'], a['passages'], slug)
        print(f'\n{len(self.fresh.articles)} pages identical from the render cache')

    def test_search_index_identical(self):
        articles = Wiki(cache=self.pages).all()
        index = SearchIndex(articles, cache=self.search)
        self.assertTrue(index.from_cache)
        fresh = SearchIndex(articles)
        self.assertEqual(index.state(), fresh.state() | {'_export_json': index._export_json,
                                                         '_export_gz': index._export_gz})
        self.assertEqual(index.members, fresh.members)
        self.assertEqual(index.export_json(), fresh.export_json())
        self.assertIs(index.docs[0]['passages'], articles[0]['passages'])
        for q in ('pagerank', 'bm25 ranking', '"inverted index"', 'porter stemer', 'mu lambda'):
            a, b = index.search(q), fresh.search(q)
            a.pop('ms', None), b.pop('ms', None)  # timing
            self.assertEqual(a, b, q)

    def test_search_cache_ignored_when_a_page_changes(self):
        articles = [dict(a) for a in self.fresh.all()]
        articles[3]['body'] += '\nOne more sentence.'
        self.assertFalse(SearchIndex(articles, cache=self.search).from_cache)

    def test_search_cache_corrupt(self):
        bad = Path(self.tmp.name) / 'bad-search.gz'
        for content in (b'not gzip at all', gzip.compress(b'not a pickle')):
            bad.write_bytes(content)
            self.assertFalse(SearchIndex(self.fresh.all(), cache=bad).from_cache)


class SmallCache(unittest.TestCase):
    """A small content directory, to change pages between building the cache and loading it."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.dir = Path(self.tmp.name) / 'wiki'
        self.dir.mkdir()
        self.cache = Path(self.tmp.name) / 'cache.json.gz'
        self.write('alpha', _page('Alpha', 'Alpha links to [[beta]] and [[gamma]].\n\n## Part\n\n$x^2$ text.'))
        self.write('beta', _page('Beta', 'Beta text with a [[alpha|link back]].'))
        self.write('gamma', _page('Gamma', 'Gamma, unrelated.'))
        RC.write_pages(Wiki(self.dir, cache=None), self.cache)

    def tearDown(self):
        self.tmp.cleanup()

    def write(self, slug, text):
        (self.dir / f'{slug}.md').write_text(text, encoding='utf-8')

    def load(self, cache=None):
        return Wiki(self.dir, cache=self.cache if cache is None else cache)

    def assert_fresh(self, wiki):
        fresh = Wiki(self.dir, cache=None)
        for slug, a in fresh.articles.items():
            self.assertEqual(str(wiki.articles[slug]['html']), str(a['html']), slug)
            self.assertEqual(wiki.articles[slug]['passages'], a['passages'], slug)

    def test_unchanged_all_cached(self):
        w = self.load()
        self.assertEqual(w.cache_hits, 3)
        self.assert_fresh(w)

    def test_changed_source_not_served(self):
        self.write('gamma', _page('Gamma', 'Gamma, now changed.'))
        w = self.load()
        self.assertEqual(w.cache_hits, 2)
        self.assertIn('now changed', str(w.articles['gamma']['html']))
        self.assert_fresh(w)

    def test_changed_link_target_title_rerenders_linking_page(self):
        self.write('beta', _page('Beta Renamed', 'Beta text with a [[alpha|link back]].'))
        w = self.load()
        # beta changed; alpha shows beta's title as link text, so it changed too; gamma did not.
        self.assertEqual(w.cache_hits, 1)
        self.assertIn('>Beta Renamed</a>', str(w.articles['alpha']['html']))
        self.assert_fresh(w)

    def test_new_link_target_rerenders_linking_page(self):
        self.write('alpha', _page('Alpha', 'Alpha links to [[delta]].'))
        RC.write_pages(Wiki(self.dir, cache=None), self.cache)
        self.write('delta', _page('Delta', 'Now written.'))
        w = self.load()
        self.assertIn('href="/library/delta"', str(w.articles['alpha']['html']))
        self.assert_fresh(w)

    def test_other_renderer_version_ignored(self):
        with mock.patch.object(RC, 'renderer_version', return_value='another version'):
            w = self.load()
        self.assertEqual(w.cache_hits, 0)
        self.assert_fresh(w)

    def test_media_url_change_not_served(self):
        with gzip.open(self.cache, 'rt', encoding='utf-8') as f:
            data = json.load(f)
        data['pages']['gamma']['assets'] = ['wiki/gamma/fig.svg']
        data['pages']['gamma']['media'] = {'wiki/gamma/fig.svg': 'https://elsewhere.example/fig.svg'}
        with gzip.open(self.cache, 'wt', encoding='utf-8') as f:
            json.dump(data, f)
        w = self.load()
        self.assertEqual(w.cache_hits, 2)
        self.assertEqual(w.articles['gamma']['assets'], [])
        self.assert_fresh(w)

    def test_corrupt_cache_falls_back(self):
        with gzip.open(self.cache, 'rt', encoding='utf-8') as f:
            good = json.load(f)
        malformed_entry = json.loads(json.dumps(good))
        malformed_entry['pages']['beta'] = {'key': good['pages']['beta']['key'], 'html': 5}
        cases = [b'', b'garbage, not gzip', gzip.compress(b'{"truncated": '), gzip.compress(b'[1, 2]'),
                 gzip.compress(json.dumps(malformed_entry).encode())]
        for i, content in enumerate(cases):
            self.cache.write_bytes(content)
            w = self.load()
            self.assertEqual(w.cache_hits, 2 if i == len(cases) - 1 else 0, i)
            self.assert_fresh(w)

    def test_missing_cache(self):
        w = self.load(Path(self.tmp.name) / 'no-such-file.gz')
        self.assertEqual(w.cache_hits, 0)
        self.assert_fresh(w)


if __name__ == '__main__':
    unittest.main(verbosity=2)
