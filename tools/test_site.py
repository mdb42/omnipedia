"""Tests for the immutable serving state (app/site.py; content store step 1).

    python tools/test_site.py

A small generation is built from a temporary content directory and activated beside the site's own, to check
that: a published Site cannot be changed; each request keeps the generation it started with, even when another
is activated mid-request; later requests see the new one; the generation digest depends on exactly the content;
memoized artifacts belong to their generation; and the old module names (routes.wiki, ...) follow the current one.
"""
import gc
import sys
import tempfile
import threading
import unittest
import weakref
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import app, crawlers, routes  # noqa: E402
from app import site as S  # noqa: E402

client = app.test_client()
ENV = {'SEARCH_HYBRID': '0'}


def write_pages(directory, pages):
    for slug, (title, body) in pages.items():
        (Path(directory) / f'{slug}.md').write_text(
            f'---\ntitle: {title}\nsummary: {title} in brief.\ntags: test\n---\n\n{body}\n', encoding='utf-8')


def small_site(pages):
    with tempfile.TemporaryDirectory() as tmp:
        write_pages(tmp, pages)
        return routes.build_site(content_dir=tmp, cache=None, environ=ENV)


PAGES = {'alpha-page': ('Alpha page', 'Alpha links to [[beta-page]].'),
         'beta-page': ('Beta page', 'Beta is the second page.')}


class Immutable(unittest.TestCase):
    def test_parts_cannot_be_rebound_or_deleted(self):
        s = S.current()
        with self.assertRaises(AttributeError):
            s.wiki = None
        with self.assertRaises(AttributeError):
            del s.bibliography
        with self.assertRaises(AttributeError):
            s.generation = 'x'

    def test_activate_takes_only_a_site(self):
        with self.assertRaises(TypeError):
            S.activate(object())

    def test_unknown_parts_are_refused(self):
        s = S.current()
        with self.assertRaises(TypeError):
            s.replace(bibliograph=None)      # a typo must not pass silently
        parts = {name: getattr(s, name) for name in S.PARTS}
        with self.assertRaises(TypeError):
            S.Site(extra=1, **parts)

    def test_inputs_are_read_only(self):
        with self.assertRaises(TypeError):
            S.current().inputs['ledger'] = 'x'


class Generations(unittest.TestCase):
    def setUp(self):
        self.live = S.current()
        self.small = small_site(PAGES)

    def tearDown(self):
        S.activate(self.live)

    def test_later_requests_see_the_activated_generation(self):
        self.assertEqual(client.get('/library/alpha-page').status_code, 404)
        S.activate(self.small)
        r = client.get('/library/alpha-page')
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.headers['X-Content-Generation'], self.small.generation)
        self.assertEqual(client.get('/library/okapi-bm25').status_code, 404)
        self.assertEqual(client.get('/api/version').get_json()['generation'], self.small.generation)
        hits = client.get('/api/search?q=beta').get_json()['results']
        self.assertEqual([h['slug'] for h in hits][:1], ['beta-page'])
        S.activate(self.live)
        self.assertEqual(client.get('/library/okapi-bm25').status_code, 200)

    def test_a_request_keeps_its_generation_when_another_is_activated(self):
        """The whole chain (hooks, view, template, after_request) of a request whose generation is replaced
        after it started: the page, the template's search version and the header all come from the first."""
        with app.test_request_context('/library/okapi-bm25'):
            app.preprocess_request()                  # captures the live generation
            S.activate(self.small)                    # a new one, mid-request
            resp = app.full_dispatch_request()        # runs the hooks again, then the view
            self.assertEqual(resp.status_code, 200)   # okapi-bm25 exists only in the live generation
            self.assertEqual(resp.headers['X-Content-Generation'], self.live.generation)
            self.assertIn(self.live.index_version.encode(), resp.get_data())
            self.assertIs(S.site(), self.live)
            self.assertIs(S.current(), self.small)    # while new requests get the new one

    def test_concurrent_requests_each_see_one_generation(self):
        """Threads making requests while another thread alternates the generation: each response's content
        matches its header (okapi-bm25 exists only in the live generation)."""
        stop, errors = threading.Event(), []

        def flip():
            while not stop.is_set():
                S.activate(self.small)
                S.activate(self.live)

        def requests():
            c = app.test_client()
            for _ in range(15):
                r = c.get('/library/okapi-bm25')
                want = 200 if r.headers['X-Content-Generation'] == self.live.generation else 404
                if r.status_code != want:
                    errors.append((r.status_code, r.headers['X-Content-Generation'][:12]))

        flipper = threading.Thread(target=flip)
        workers = [threading.Thread(target=requests) for _ in range(4)]
        flipper.start()
        for w in workers:
            w.start()
        for w in workers:
            w.join()
        stop.set()
        flipper.join()
        self.assertEqual(errors, [])

    def test_an_old_generation_is_freed(self):
        small = small_site(PAGES)
        S.activate(small)
        client.get('/library/alpha-page')
        ref = weakref.ref(small)
        del small
        S.activate(self.live)
        gc.collect()
        self.assertIsNone(ref())

    def test_artifacts_memoized_before_activation_are_the_new_generations(self):
        """A builder may prepare a generation's artifacts before activating it."""
        fresh = small_site(PAGES)
        self.assertIn(b'/library/alpha-page', fresh.memo('sitemap', crawlers._sitemap_bytes))
        self.assertIn('2 pages in collections', fresh.memo('llms', crawlers._llms))
        S.activate(fresh)
        self.assertIn(b'/library/alpha-page', client.get('/sitemap.xml').data)

    def test_memo_computes_once_under_concurrency(self):
        calls, barrier = [], threading.Barrier(4)

        def compute(s):
            calls.append(1)
            return 'v'

        def worker():
            barrier.wait()
            self.small.memo('once', compute)

        threads = [threading.Thread(target=worker) for _ in range(4)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.assertEqual(calls, [1])
        self.assertEqual(self.small.memo('nested', lambda s: s.memo('inner', lambda s: 2)), 2)  # reentrant

    def test_memoized_artifacts_belong_to_their_generation(self):
        live_map = client.get('/sitemap.xml').data
        S.activate(self.small)
        small_map = client.get('/sitemap.xml').data
        self.assertIn(b'/library/alpha-page', small_map)
        self.assertNotIn(b'/library/alpha-page', live_map)
        self.assertNotIn(b'okapi-bm25', small_map)
        llms = client.get('/llms.txt').get_data(as_text=True)
        self.assertIn('2 pages in collections', llms)
        calls = []
        self.small.memo('k', lambda s: calls.append(1) or 'v')
        self.small.memo('k', lambda s: calls.append(1) or 'v')
        self.assertEqual(calls, [1])

    def test_legacy_names_follow_the_current_generation(self):
        S.activate(self.small)
        for old, part in routes._LEGACY.items():
            self.assertIs(getattr(routes, old), getattr(self.small, part), old)
        with self.assertRaises(AttributeError):
            routes.no_such_name

    def test_switches_reach_every_surface(self):
        S.activate(self.small)
        self.assertEqual(client.get('/api/page/alpha-page').status_code, 200)
        r = client.get('/search-index.json')
        self.assertEqual(r.headers.get('ETag', '').strip('"'), self.small.index_version)
        self.assertEqual(client.get('/no-such-page').headers['X-Content-Generation'], self.small.generation)
        mcp = client.post('/mcp', json={'jsonrpc': '2.0', 'id': 1, 'method': 'tools/call',
                                        'params': {'name': 'fetch', 'arguments': {'id': 'alpha-page'}}})
        self.assertIn('Alpha', mcp.get_data(as_text=True))


class Digest(unittest.TestCase):
    def test_same_content_same_digest(self):
        self.assertEqual(small_site(PAGES).generation, small_site(PAGES).generation)

    def test_any_source_change_changes_the_digest(self):
        base = small_site(PAGES).generation
        body = dict(PAGES, **{'beta-page': ('Beta page', 'Beta is the second page, edited.')})
        title = dict(PAGES, **{'beta-page': ('Beta, retitled', 'Beta is the second page.')})
        added = dict(PAGES, **{'gamma-page': ('Gamma page', 'A third.')})
        digests = {base, small_site(body).generation, small_site(title).generation, small_site(added).generation}
        self.assertEqual(len(digests), 4)

    def test_input_files_count(self):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / 'ledger.tsv'
            f.write_text('a\n', encoding='utf-8')
            s = small_site(PAGES)
            d1 = S.generation_digest(s.wiki.articles, S.input_digests({'ledger': f}), s.index_version)
            f.write_text('b\n', encoding='utf-8')
            d2 = S.generation_digest(s.wiki.articles, S.input_digests({'ledger': f}), s.index_version)
            self.assertNotEqual(d1, d2)
            self.assertIsNone(S.file_digest(None))

    def test_a_failed_part_changes_the_digest(self):
        """A site serving without its bibliography is not the same generation as one serving with it."""
        s = S.current()
        self.assertNotEqual(s.replace(bibliography=None).generation, s.generation)
        self.assertNotEqual(s.replace(reviews=None).generation, s.generation)

    def test_a_test_directory_reads_none_of_the_sites_files(self):
        s = small_site(PAGES)
        self.assertEqual(dict(s.inputs), {})
        self.assertIsNone(s.reviews)


if __name__ == '__main__':
    unittest.main(verbosity=1)
