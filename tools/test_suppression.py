"""Tests for suppression with provenance (app/suppression.py; content store step 3d).

    python tools/test_suppression.py
"""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import app  # noqa: E402
from app import manifest as M  # noqa: E402
from app import routes  # noqa: E402
from app import site as S  # noqa: E402
from app import suppression as X  # noqa: E402

H = {k: k * 64 for k in 'abcde'}   # fake source hashes


def articles(links):
    return {s: {'slug': s, 'links': set(t)} for s, t in links.items()}


class Record(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.path = self.dir / 'suppressed.json'

    def write(self, rec):
        self.path.write_text(rec if isinstance(rec, str) else json.dumps(rec))
        return self.path

    def test_no_file_is_version_0_and_nothing_suppressed(self):
        self.assertEqual(X.load(self.dir / 'none.json'), (0, frozenset()))

    def test_a_valid_record(self):
        self.assertEqual(X.load(self.write({'format': 1, 'version': 2, 'hashes': [H['a']]})), (2, {H['a']}))

    def test_an_unreadable_record_fails_closed(self):
        for bad in ('{', '[]', {'format': 2, 'version': 1, 'hashes': []}, {'format': 1, 'version': -1, 'hashes': []},
                    {'format': 1, 'version': 1, 'hashes': ['short']}, {'format': 1, 'version': 1, 'hashes': ['A' * 64]},
                    {'format': 1, 'version': '1', 'hashes': []}, {'format': 1, 'version': 0, 'hashes': [H['a']]}):
            with self.assertRaises(ValueError, msg=bad):
                X.load(self.write(bad))

    def test_the_manifest_records_the_version_and_marks_the_page(self):
        saved = X.RECORD
        X.RECORD = self.write({'format': 1, 'version': 4, 'hashes': []})
        self.addCleanup(setattr, X, 'RECORD', saved)
        man = M.build_manifest()
        self.assertEqual(man['suppression'], 4)
        target = man['pages'][0]
        X.RECORD = self.write({'format': 1, 'version': 5, 'hashes': [target['source_sha256']]})
        man2 = M.build_manifest()
        self.assertEqual(man2['pages'][0]['publication_status'], 'redacted')
        self.assertNotEqual(M.content_state(man), M.content_state(man2))


class Provenance(unittest.TestCase):
    # a links to b; c links to a; d links to c; e stands alone.
    ARTS = articles({'a': ['b', 'missing'], 'b': [], 'c': ['a'], 'd': ['c'], 'e': []})
    HASHES = {s: H[s] for s in 'abcde'}

    def test_provenance_is_own_source_and_each_linked_pages(self):
        prov = X.provenance(self.ARTS, self.HASHES)
        self.assertEqual(prov['a'], {H['a'], H['b']})
        self.assertEqual(prov['c'], {H['c'], H['a']})
        self.assertEqual(prov['e'], {H['e']})

    def test_redacting_a_withholds_what_draws_on_it_and_what_it_names_in_backlinks(self):
        sup = X.apply((1, frozenset([H['a']])), self.ARTS, self.HASHES)
        self.assertEqual(sup.redacted, {'a'})
        self.assertEqual(sup.withheld, {'c', 'b'})   # c shows a's title; b lists a among its backlinks
        self.assertTrue(sup.active)
        with self.assertRaises(AttributeError):
            sup.version = 2

    def test_a_record_naming_no_current_text_suppresses_nothing_served(self):
        sup = X.apply((3, frozenset(['f' * 64])), self.ARTS, self.HASHES)
        self.assertFalse(sup.active)
        self.assertEqual(sup.version, 3)

    def test_decide(self):
        sup = X.apply((1, frozenset([H['a']])), self.ARTS, self.HASHES)
        d = lambda path, endpoint=None, aliases={}: X.decide(sup, path, endpoint, aliases, self.ARTS)  # noqa: E731
        self.assertEqual(d('/wiki/a'), (410, 'gone'))
        self.assertEqual(d('/api/page/a'), (410, 'gone'))
        self.assertEqual(d('/library/old-a', aliases={'old-a': 'a'}), (410, 'gone'))
        self.assertEqual(d('/wiki/c'), (503, 'withheld'))
        self.assertIsNone(d('/wiki/e'))
        self.assertIsNone(d('/api/page/e'))
        for path in ('/', '/search', '/api/search', '/search-index.json', '/bibliography', '/sitemap.xml', '/llms.txt',
                     '/mcp', '/academics/csc-790', '/wiki/', '/wiki/nonexistent', '/api/browse'):
            self.assertEqual(d(path), (503, 'limited'), path)
        for path in ('/api/version', '/privacy', '/robots.txt'):
            self.assertIsNone(d(path), path)
        self.assertIsNone(d('/static/css/style.css', endpoint='static'))
        self.assertIsNone(X.decide(X.Suppression(2), '/search', None, {}, self.ARTS))


class Served(unittest.TestCase):
    """A real generation with one real page redacted."""

    @classmethod
    def setUpClass(cls):
        cls.saved_site, cls.saved_record = S.current(), X.RECORD
        man = M.build_manifest(aliases=routes.SLUG_ALIASES)
        wiki = cls.saved_site.wiki.articles
        # a page that links to others and is linked from others
        cls.slug = next(s for s, a in sorted(wiki.items())
                        if a['type'] == 'article' and any(t in wiki for t in a['links']) and a['backlinks'])
        cls.linker = wiki[cls.slug]['backlinks'][0]['slug']
        cls.linked = next(t for t in sorted(wiki[cls.slug]['links']) if t in wiki)
        cls.clean = next(s for s, a in sorted(wiki.items()) if s not in (cls.slug, cls.linker, cls.linked)
                         and cls.slug not in a['links'] and not any(b['slug'] == cls.slug for b in a['backlinks']))
        cls.dir = Path(tempfile.mkdtemp())
        sha = next(p['source_sha256'] for p in man['pages'] if p['slug'] == cls.slug)
        X.RECORD = cls.dir / 'suppressed.json'
        X.RECORD.write_text(json.dumps({'format': 1, 'version': 1, 'hashes': [sha]}))
        cls.site = routes.build_site(environ={'SEARCH_HYBRID': '0'})
        S.activate(cls.site)
        cls.client = app.test_client()

    @classmethod
    def tearDownClass(cls):
        X.RECORD = cls.saved_record
        S.activate(cls.saved_site)
        shutil.rmtree(cls.dir, True)

    def test_the_redacted_page_is_gone_and_its_neighbours_withheld(self):
        self.assertEqual(self.site.suppression.redacted, {self.slug})
        r = self.client.get(f'/wiki/{self.slug}')
        self.assertIn(r.status_code, (410,))
        self.assertEqual(self.client.get(f'/api/page/{self.slug}').status_code, 410)
        for s in (self.linker, self.linked):
            self.assertEqual(self.client.get(f'/api/page/{s}').status_code, 503, s)

    def test_an_unaffected_page_is_served_and_many_page_views_are_not(self):
        section = self.site.wiki.articles[self.clean]['section']
        self.assertEqual(self.client.get(f'/{section}/{self.clean}').status_code, 200)
        for path in ('/', '/search?q=retrieval', '/api/search?q=retrieval', '/sitemap.xml', '/bibliography',
                     '/llms.txt'):
            self.assertEqual(self.client.get(path).status_code, 503, path)
        v = self.client.get('/api/version').get_json()
        self.assertEqual(v['suppression'], 1)
        self.assertEqual(v['generation'], self.site.generation)

    def test_suppression_changes_the_generation(self):
        self.assertNotEqual(self.site.generation, self.saved_site.generation)


class Revalidation(unittest.TestCase):
    def test_content_is_revalidated_against_an_etag(self):
        c = app.test_client()
        r = c.get('/privacy')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers['Cache-Control'], 'no-cache')
        etag = r.headers['ETag']
        self.assertEqual(c.get('/privacy', headers={'If-None-Match': etag}).status_code, 304)


if __name__ == '__main__':
    unittest.main(verbosity=1)
