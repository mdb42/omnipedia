"""Tests for suppression with provenance (app/suppression.py; content store step 3d).

    python tools/test_suppression.py
"""
import json
import os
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

H = {k: k * 64 for k in 'abcdefg'}   # fake source hashes


def articles(links, topics=None):
    return {s: {'slug': s, 'links': set(t), 'parent': (topics or {}).get(s)} for s, t in links.items()}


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
                    {'format': 1, 'version': '1', 'hashes': []}, {'format': 1, 'version': 0, 'hashes': [H['a']]},
                    {'format': True, 'version': 1, 'hashes': []}, {'format': 1, 'version': True, 'hashes': []}):
            with self.assertRaises(ValueError, msg=bad):
                X.load(self.write(bad))

    def test_a_link_to_a_missing_record_fails_closed(self):
        link = self.dir / 'link.json'
        try:
            os.symlink(self.dir / 'gone.json', link)
        except (OSError, NotImplementedError):
            self.skipTest('no symlinks here')
        with self.assertRaises(ValueError):
            X.load(link)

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

    def test_provenance_is_own_source_and_each_linked_and_linking_pages(self):
        prov = X.provenance(self.ARTS, self.HASHES)
        self.assertEqual(prov['a'], {H['a'], H['b'], H['c']})
        self.assertEqual(prov['c'], {H['c'], H['a'], H['d']})
        self.assertEqual(prov['e'], {H['e']})

    def test_redacting_a_withholds_what_draws_on_it_and_what_it_names_in_backlinks(self):
        sup = X.apply((1, frozenset([H['a']])), self.ARTS, self.HASHES)
        self.assertEqual(sup.redacted, {'a'})
        self.assertEqual(sup.withheld, {'c', 'b'})   # c shows a's title; b lists a among its backlinks
        self.assertEqual(X.provenance(self.ARTS, self.HASHES)['b'], {H['b'], H['a']})
        self.assertTrue(sup.active)
        with self.assertRaises(AttributeError):
            sup.version = 2

    def test_a_newer_record_applies_to_the_same_generation(self):
        sup = X.apply((0, frozenset()), self.ARTS, self.HASHES)
        self.assertEqual(sup.sources, self.HASHES)
        again = X.reapply(sup, (2, frozenset([H['e']])), self.ARTS)
        self.assertEqual((again.version, again.redacted, again.withheld), (2, {'e'}, set()))
        self.assertIsNone(X.reapply(X.NONE, (2, frozenset([H['e']])), self.ARTS))   # a test build

    def test_the_union_of_two_records_only_grows(self):
        a, b = H['a'], H['b']
        self.assertEqual(X.union((2, frozenset([a])), (1, frozenset([b]))), (3, {a, b}))
        self.assertEqual(X.union((2, frozenset([a, b])), (1, frozenset([b]))), (2, {a, b}))
        self.assertEqual(X.union((1, frozenset([a, b])), (3, frozenset([b]))), (4, {a, b}))
        self.assertEqual(X.union((0, frozenset()), (0, frozenset())), (0, set()))
        rec = (4, frozenset([a, b]))
        self.assertEqual(X.parse(X.to_bytes(rec)), rec)
        for bad in (b'{', b'{"format": 1, "version": -1, "hashes": []}', b'\xff'):
            with self.assertRaises(ValueError):
                X.parse(bad)

    def test_the_topic_hierarchy_is_provenance_both_ways(self):
        # collection f; unit g in f; article e in g (breadcrumb f / g); no [[links]] at all.
        arts = articles({'e': [], 'f': [], 'g': []}, topics={'e': 'g', 'g': 'f'})
        hashes = {s: H[s] for s in 'efg'}
        sup = X.apply((1, frozenset([H['f']])), arts, hashes)   # the collection: in e's and g's breadcrumbs
        self.assertEqual((sup.redacted, sup.withheld), ({'f'}, {'e', 'g'}))
        sup = X.apply((1, frozenset([H['e']])), arts, hashes)   # an article: listed on its unit (not the collection)
        self.assertEqual((sup.redacted, sup.withheld), ({'e'}, {'g'}))

    def test_a_redaction_of_a_predecessor_holds(self):
        """A mechanical rewrite (the tree migration) records each page's previous hash: a redaction of the previous
        text, recorded after the rewrite, still redacts the page and withholds its neighbours (Codex review of #376)."""
        pred = {H['a']: 'f' * 64, 'f' * 64: '9' * 64}   # a chain: a <- f <- 9
        self.assertEqual(X.identities(H['a'], pred), {H['a'], 'f' * 64, '9' * 64})
        self.assertEqual(X.identities(H['b'], pred), {H['b']})
        hashes = {s: X.identities(h, pred) for s, h in self.HASHES.items()}
        for old in ('f' * 64, '9' * 64):
            sup = X.apply((1, frozenset([old])), self.ARTS, hashes)
            self.assertEqual((sup.redacted, sup.withheld), ({'a'}, {'b', 'c'}))
        again = X.reapply(X.apply((0, frozenset()), self.ARTS, hashes), (2, frozenset(['9' * 64])), self.ARTS)
        self.assertEqual(again.redacted, {'a'})
        # The successor is not a predecessor: redacting the new text leaves nothing else redacted.
        self.assertEqual(X.apply((1, frozenset([H['a']])), self.ARTS, hashes).redacted, {'a'})
        self.assertEqual(X.identities(H['a'], {H['a']: H['b'], H['b']: H['a']}), {H['a'], H['b']})   # a cycle ends
        for bad in (b'{', b'{"format": 1, "predecessors": {"x": "y"}}', b'{"format": 2, "predecessors": {}}',
                    ('{"format": 1, "predecessors": {"%s": "%s"}}' % (H['a'], H['a'])).encode()):
            with self.assertRaises(ValueError):
                X.parse_predecessors(bad)
        self.assertEqual(X.parse_predecessors(None), {})

    def test_an_unreadable_map_fails_closed(self):
        """Codex recheck of #376 (#4): only a missing file is no map; the manifest never reads an unreadable one as
        absent."""
        root = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, root, True)
        (root / 'app' / 'content' / 'library').mkdir(parents=True)
        (root / 'app' / 'content' / 'library' / 'x.md').write_text('---\ntitle: X\n---\nText.\n')
        self.assertEqual(X.load_predecessors(root), {})
        self.assertEqual(M.build_manifest(root=root, suppression_record=(0, frozenset()))['pages'][0]['slug'], 'x')
        (root / X.PREDECESSORS).mkdir()   # present but unreadable as a file
        with self.assertRaises(ValueError):
            X.load_predecessors(root)
        with self.assertRaises(ValueError):
            M.build_manifest(root=root, suppression_record=(0, frozenset()))

    def test_a_page_without_a_hash_raises(self):
        with self.assertRaises(ValueError):
            X.apply((0, frozenset()), self.ARTS, {s: H[s] for s in 'abcd'})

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
        self.assertEqual(d('/wiki/e/'), (503, 'limited'))
        self.assertIsNone(X.decide(X.Suppression(2), '/search', None, {}, self.ARTS))
        # A generation without a Suppression serves only static files and fixed pages.
        self.assertEqual(X.decide(None, '/wiki/e', None, {}, self.ARTS), (503, 'limited'))
        self.assertIsNone(X.decide(None, '/api/version', None, {}, self.ARTS))


class ServedByPredecessor(unittest.TestCase):
    """The structure commit's rewritten pages: a redaction of a page's text before the rewrite answers 410 (Codex
    review of #376: a redaction made after the structure commit but before publication)."""

    def test_the_previous_hash_redacts_the_rewritten_page(self):
        man = M.build_manifest(aliases=routes.SLUG_ALIASES)
        page = next((p for p in man['pages'] if p.get('predecessor_sha256')), None)
        if page is None:
            self.skipTest('no rewritten page in this tree')
        saved_site, saved_record = S.current(), X.RECORD
        d = Path(tempfile.mkdtemp())
        try:
            X.RECORD = d / 'suppressed.json'
            X.RECORD.write_text(json.dumps({'format': 1, 'version': 1, 'hashes': [page['predecessor_sha256'][0]]}))
            self.assertEqual(next(p for p in M.build_manifest(aliases=routes.SLUG_ALIASES)['pages']
                                  if p['slug'] == page['slug'])['publication_status'], 'redacted')
            site = routes.build_site(environ={'SEARCH_HYBRID': '0'})
            self.assertEqual(site.suppression.redacted, {page['slug']})
            S.activate(site)
            client = app.test_client()
            self.assertEqual(client.get(site.wiki.articles[page['slug']]['url']).status_code, 410)
            self.assertEqual(client.get(f'/api/page/{page["slug"]}').status_code, 410)
        finally:
            X.RECORD = saved_record
            S._floor['record'] = (0, frozenset())
            S.activate(saved_site)
            shutil.rmtree(d, True)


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
        cls.dir = Path(tempfile.mkdtemp())
        sha = next(p['source_sha256'] for p in man['pages'] if p['slug'] == cls.slug)
        X.RECORD = cls.dir / 'suppressed.json'
        X.RECORD.write_text(json.dumps({'format': 1, 'version': 1, 'hashes': [sha]}))
        cls.site = routes.build_site(environ={'SEARCH_HYBRID': '0'})
        sup = cls.site.suppression
        cls.clean = next(s for s, a in sorted(wiki.items()) if a['type'] == 'article'
                         and s not in sup.withheld | sup.redacted)
        cls.url = wiki[cls.slug]['url']
        S.activate(cls.site)
        cls.client = app.test_client()

    @classmethod
    def tearDownClass(cls):
        X.RECORD = cls.saved_record
        S._floor['record'] = (0, frozenset())   # the test's record is no floor for later tests
        S.activate(cls.saved_site)
        shutil.rmtree(cls.dir, True)

    def test_the_redacted_page_is_gone_and_its_neighbours_withheld(self):
        self.assertEqual(self.site.suppression.redacted, {self.slug})
        r = self.client.get(self.url)
        self.assertEqual(r.status_code, 410)
        self.assertEqual(r.headers['Cache-Control'], 'no-cache')
        self.assertEqual(self.client.get(f'/api/page/{self.slug}').status_code, 410)
        for s in (self.linker, self.linked):
            r = self.client.get(f'/api/page/{s}')
            self.assertEqual(r.status_code, 503, s)
            self.assertEqual(r.headers['Cache-Control'], 'no-store')
            self.assertNotIn(self.slug, r.get_data(as_text=True))

    def test_an_unaffected_page_is_served_and_many_page_views_are_not(self):
        section = self.site.wiki.articles[self.clean]['section']
        r = self.client.get(f'/{section}/{self.clean}')
        self.assertEqual(r.status_code, 200)
        body = r.get_data(as_text=True)
        self.assertNotIn(f'href="{self.url}"', body)
        self.assertNotIn(self.site.index_version, body)   # no instant search while suppression is active
        self.assertEqual(self.client.get(f'/api/page/{self.clean}?outline=1').status_code, 200)
        for path in ('/', '/search?q=retrieval', '/api/search?q=retrieval', '/sitemap.xml', '/bibliography',
                     '/llms.txt', '/search-index.json', f'/search-index.json?v={self.site.index_version}',
                     '/api/browse', '/bibliography.bib', '/stats', '/academics', '/library'):
            self.assertEqual(self.client.get(path).status_code, 503, path)
        r = self.client.post('/mcp', json={'jsonrpc': '2.0', 'id': 1, 'method': 'tools/list'})
        self.assertEqual(r.status_code, 503)
        self.assertEqual(r.get_json()['error'], 'temporarily limited')
        self.assertEqual(self.client.head(self.url).status_code, 410)
        v = self.client.get('/api/version').get_json()
        self.assertEqual(v['suppression'], 1)
        self.assertEqual(v['generation'], self.site.generation)

    def test_suppression_changes_the_generation_and_the_etags(self):
        self.assertNotEqual(self.site.generation, self.saved_site.generation)
        etag = self.client.get('/privacy').headers['ETag']
        S._floor['record'] = (0, frozenset())   # as before any record was read: the unsuppressed generation
        S.activate(self.saved_site)
        try:
            self.assertNotEqual(self.client.get('/privacy').headers['ETag'], etag)
            self.assertEqual(self.client.get('/privacy', headers={'If-None-Match': etag}).status_code, 200)
        finally:
            S.activate(self.site)


class Floor(unittest.TestCase):
    """No generation is activated under less suppression than a record already read (app/site.py)."""

    def setUp(self):
        self.saved, self.floor = S.current(), S.floor()
        self.addCleanup(S.activate, self.saved)
        self.addCleanup(S._floor.update, record=self.floor)

    def test_an_older_generation_is_served_under_the_floor(self):
        site = S.current()
        slug = sorted(site.wiki.articles)[0]
        digest = X._own(site.suppression.sources[slug])
        S.raise_floor((3, frozenset([digest])))   # read from the blob before this generation was activated
        S.activate(site)
        now = S.current()
        self.assertEqual((now.suppression.version, now.suppression.redacted), (3, {slug}))
        self.assertIs(now.wiki, site.wiki)
        self.assertEqual(app.test_client().get(site.wiki.articles[slug]['url']).status_code, 410)

    def test_a_generation_that_cannot_reapply_serves_nothing(self):
        site = S.current()
        test_build = site.replace(suppression=X.NONE)   # no page hashes
        S.raise_floor((1, frozenset(['0' * 64])))
        S.activate(test_build)
        self.assertIsNone(S.current().suppression)
        self.assertEqual(app.test_client().get('/wiki/' + sorted(site.wiki.articles)[0]).status_code, 503)


class Revalidation(unittest.TestCase):
    def test_content_is_revalidated_against_an_etag(self):
        c = app.test_client()
        r = c.get('/privacy')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers['Cache-Control'], 'no-cache')
        etag = r.headers['ETag']
        self.assertTrue(etag.startswith('W/'))
        self.assertEqual(c.get('/privacy', headers={'If-None-Match': etag}).status_code, 304)
        gz = c.get('/privacy', headers={'Accept-Encoding': 'gzip'})
        self.assertEqual(gz.headers['ETag'], etag)   # weak: the same content in either encoding

    def test_the_search_index_is_cached_only_privately(self):
        c = app.test_client()
        v = S.current().index_version
        self.assertTrue(c.get(f'/search-index.json?v={v}').headers['Cache-Control'].startswith('private'))


if __name__ == '__main__':
    unittest.main(verbosity=1)
