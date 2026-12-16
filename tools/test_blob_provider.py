"""Tests for the blob provider (app/blob_provider.py, app/tree.py, tools/storage/publish.py; content store step 4).

    python tools/test_blob_provider.py

Publishes this working tree to a local store, materializes it, builds a generation from the materialized tree with
the builder (about a minute) and loads it as the server would. The HTTP store is tested against a small local server
that answers like Azure Blob Storage (GET, HEAD, PUT with If-Match and If-None-Match).
"""
import hashlib
import http.server
import json
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import blob_provider as BP  # noqa: E402
from app import builder as B  # noqa: E402
from app import manifest as M  # noqa: E402
from app import routes  # noqa: E402
from app.tree import REPO, Tree  # noqa: E402

COMMIT_A, COMMIT_B = 'a' * 40, 'b' * 40


def repo_manifest():
    return M.build_manifest(aliases=routes.SLUG_ALIASES)


class Publishing(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.store = BP.DirStore(self.dir / 'store')

    def test_publish_writes_objects_then_manifest_then_pointer(self):
        files = {'app/content/wiki/x.md': b'---\ntitle: X\n---\nbody\n', 'docs/review-ledger.tsv': b'h\n'}
        man = {'format': 1, 'pages': [], 'compatibility_version': 1}
        self.assertEqual(BP.publish(self.store, files, man, COMMIT_A, log=lambda m: None), 'published')
        ptr, _ = BP.read_pointer(self.store)
        self.assertEqual((ptr['state_version'], ptr['git_commit']), (1, COMMIT_A))
        pub = BP.read_published(self.store, ptr)
        self.assertEqual(pub['manifest']['state_version'], 1)
        for path, digest in pub['files'].items():
            self.assertEqual(hashlib.sha256(self.store.get(f'objects/{digest}')[0]).hexdigest(), digest)
        self.assertEqual(BP.publish(self.store, files, man, COMMIT_A, log=lambda m: None), 'unchanged')

    def test_ordering_by_ancestry(self):
        man = {'format': 1, 'pages': []}
        BP.publish(self.store, {}, man, COMMIT_B, log=lambda m: None)
        # A is an ancestor of B: an older run finishing late publishes nothing.
        self.assertEqual(BP.publish(self.store, {}, man, COMMIT_A, is_ancestor=lambda a, b: a == COMMIT_A,
                                    log=lambda m: None), 'newer')
        # Neither is an ancestor of the other: history was rewritten.
        with self.assertRaises(BP.HistoryRewritten):
            BP.publish(self.store, {}, man, 'c' * 40, is_ancestor=lambda a, b: False, log=lambda m: None)
        # B is an ancestor of C: published as state 2.
        self.assertEqual(BP.publish(self.store, {}, {**man, 'x': 1}, 'c' * 40, is_ancestor=lambda a, b: a == COMMIT_B,
                                    log=lambda m: None), 'published')
        self.assertEqual(BP.read_pointer(self.store)[0]['state_version'], 2)

    def test_the_pointer_is_a_compare_and_swap(self):
        BP.publish(self.store, {}, {'format': 1, 'pages': []}, COMMIT_A, log=lambda m: None)
        _, etag = BP.read_pointer(self.store)
        self.store.put(BP.POINTER, b'{"format": 1}', if_match=etag)   # someone else moves it
        with self.assertRaises(BP.Conflict):
            self.store.put(BP.POINTER, b'{}', if_match=etag)
        with self.assertRaises(BP.Conflict):
            self.store.put(BP.POINTER, b'{}', if_none_match=True)

    def test_materialize_verifies_objects_and_paths(self):
        files = {'app/content/wiki/x.md': b'x'}
        BP.publish(self.store, files, {'format': 1, 'pages': []}, COMMIT_A, log=lambda m: None)
        pub = BP.read_published(self.store, BP.read_pointer(self.store)[0])
        tree = BP.materialize(self.store, pub, self.dir / 'tree')
        self.assertEqual((tree / 'app/content/wiki/x.md').read_bytes(), b'x')
        self.assertTrue((tree / M.PUBLISHED).exists())
        digest = pub['files']['app/content/wiki/x.md']
        (self.dir / 'store' / 'objects' / digest).write_bytes(b'tampered')
        with self.assertRaises(ValueError):
            BP.materialize(self.store, pub, self.dir / 'tree2')
        good = hashlib.sha256(b'x').hexdigest()
        (self.dir / 'store' / 'objects' / digest).write_bytes(b'x')
        for path, d in (('../escape', good), ('/abs', good), ('a\\..\\b', good), ('C:x', good), ('a//b', good),
                        ('./a', good), ('', good), ('manifest.json', good), ('a', '../current.json'), ('a', 'ABC')):
            with self.assertRaises(ValueError, msg=(path, d)):
                BP.materialize(self.store, {'files': {path: d}, 'manifest': {}}, self.dir / 'tree3')
        self.assertEqual(sorted(p.name for p in self.dir.iterdir()), ['store', 'tree'])   # no leftovers

    def test_a_revert_gets_its_own_record_and_a_tampered_record_is_refused(self):
        man = {'format': 1, 'pages': []}
        log = lambda m: None   # noqa: E731
        BP.publish(self.store, {'f': b'1'}, man, COMMIT_A, log=log)
        first = BP.read_pointer(self.store)[0]
        BP.publish(self.store, {'f': b'2'}, {**man, 'x': 1}, COMMIT_B, log=log)
        BP.publish(self.store, {'f': b'1', 'g': b'new date'}, man, 'c' * 40, log=log)   # a revert of B, new dates
        third = BP.read_pointer(self.store)[0]
        self.assertEqual(third['content_state'], first['content_state'])
        self.assertNotEqual(third['manifest'], first['manifest'])
        self.assertEqual(BP.read_published(self.store, third)['manifest']['git_commit'], 'c' * 40)
        self.assertIn('g', BP.read_published(self.store, third)['files'])
        path = self.dir / 'store' / third['manifest']
        path.write_bytes(path.read_bytes().replace(b'"files": {', b'"files": {"extra": "' + b'0' * 64 + b'", ', 1))
        with self.assertRaises(ValueError):
            BP.read_published(self.store, third)
        with self.assertRaises(ValueError):
            BP.read_published(self.store, {**third, 'manifest': 'current.json'})

    def test_the_commit_depth_is_recorded(self):
        BP.publish(self.store, {}, {'format': 1, 'pages': []}, COMMIT_A, log=lambda m: None, commit_depth=41)
        self.assertEqual(BP.read_pointer(self.store)[0]['commit_depth'], 41)


class FromTheRepository(unittest.TestCase):
    """This working tree, published, materialized, built from and loaded: the same content state and pages."""

    @classmethod
    def setUpClass(cls):
        cls.dir = Path(tempfile.mkdtemp())
        cls.store = BP.DirStore(cls.dir / 'store')
        r = subprocess.run([sys.executable, str(ROOT / 'tools/storage/publish.py'), '--store-dir',
                            str(cls.dir / 'store'), '--skip-dates'], capture_output=True, text=True, cwd=str(ROOT))
        cls.publish = r
        cls.ptr = BP.read_pointer(cls.store)[0]
        cls.pub = BP.read_published(cls.store, cls.ptr)
        cls.tree = BP.materialize(cls.store, cls.pub, cls.dir / 'tree')

    @classmethod
    def tearDownClass(cls):
        shutil.rmtree(cls.dir, True)

    def test_the_published_content_state_is_the_working_trees(self):
        self.assertEqual(self.publish.returncode, 0, self.publish.stderr[-1000:])
        self.assertEqual(self.ptr['content_state'], M.content_state(repo_manifest()))
        self.assertEqual(len(self.pub['files']), len(BP.tree_files(REPO)))

    def test_a_materialized_tree_uses_its_published_manifest_and_checks_it(self):
        man = M.for_tree(self.tree)
        self.assertEqual(M.content_state(man), self.ptr['content_state'])
        page = self.tree / 'app/content' / man['pages'][0]['section'] / f"{man['pages'][0]['slug']}.md"
        saved = page.read_bytes()
        page.write_bytes(saved + b'\nedited\n')
        try:
            with self.assertRaises(ValueError):
                M.for_tree(self.tree)
        finally:
            page.write_bytes(saved)
        for rel in ('docs/review-ledger.tsv', 'app/content/bibliography/overrides.json', 'app/content/pages.lock.json'):
            f = self.tree / rel
            saved = f.read_bytes()
            f.write_bytes(saved.replace(b'a', b'b', 1) if rel.endswith('.tsv') else
                          json.dumps({**json.loads(saved), 'tampered': True}).encode()
                          if not rel.endswith('pages.lock.json') else saved.replace(b'"uid": "', b'"uid": "x', 1))
            try:
                with self.assertRaises(ValueError, msg=rel):
                    M.for_tree(self.tree, aliases=routes.SLUG_ALIASES)
            finally:
                f.write_bytes(saved)
        self.assertEqual(M.content_state(M.for_tree(self.tree, aliases=routes.SLUG_ALIASES)), self.ptr['content_state'])
        self.assertIsInstance(self.ptr['commit_depth'], int)

    def test_built_from_the_tree_and_loaded_as_the_server_would(self):
        gen = self.dir / 'gen'
        r = subprocess.run([sys.executable, str(ROOT / 'app/builder.py'), str(gen), '--root', str(self.tree)],
                           capture_output=True, text=True, cwd=str(ROOT), timeout=1800)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        meta = B.read_meta(gen)
        self.assertEqual(meta['content_state'], self.ptr['content_state'])
        loaded = routes.build_site(generation=gen, root=self.tree, strict=True, environ={'SEARCH_HYBRID': '0'})
        self.assertEqual(loaded.wiki.cache_hits, len(loaded.wiki.articles))
        self.assertTrue(loaded.search_index.from_cache)
        self.assertEqual(loaded.identities['content_state'], self.ptr['content_state'])
        here = routes.build_site(environ={'SEARCH_HYBRID': '0'})
        self.assertEqual(set(loaded.wiki.articles), set(here.wiki.articles))
        slug = sorted(here.wiki.articles)[0]
        self.assertEqual(str(loaded.wiki.articles[slug]['html']), str(here.wiki.articles[slug]['html']))
        self.assertEqual(loaded.index_version, here.index_version)


class FakeAzure(http.server.BaseHTTPRequestHandler):
    blobs = {}

    def log_message(self, *a):
        pass

    def _name(self):
        return self.path.split('?', 1)[0]

    valid_tokens = None   # with a set: requests need `Authorization: Bearer <one of them>`

    def _refused(self):
        if self.valid_tokens is None:
            return False
        if self.headers.get('Authorization', '').removeprefix('Bearer ') in self.valid_tokens:
            return False
        self.send_response(401)
        self.end_headers()
        return True

    def do_GET(self, head=False):
        if self._refused():
            return
        b = self.blobs.get(self._name())
        if b is None:
            self.send_response(404)
            self.end_headers()
            return
        self.send_response(200)
        self.send_header('ETag', f'"{hashlib.md5(b).hexdigest()}"')
        self.send_header('Content-Length', str(len(b)))
        self.end_headers()
        if not head:
            self.wfile.write(b)

    def do_HEAD(self):
        self.do_GET(head=True)

    def do_PUT(self):
        name = self._name()
        data = self.rfile.read(int(self.headers.get('Content-Length', 0)))
        cur = self.blobs.get(name)
        etag = cur is not None and f'"{hashlib.md5(cur).hexdigest()}"'
        if (self.headers.get('If-None-Match') == '*' and cur is not None) or \
                (self.headers.get('If-Match') and self.headers['If-Match'] != etag) or \
                self.headers.get('x-ms-blob-type') != 'BlockBlob' or 'sig=test' not in self.path:
            self.send_response(412 if cur is not None or self.headers.get('If-Match') else 403)
            self.end_headers()
            return
        self.blobs[name] = data
        self.send_response(201)
        self.send_header('ETag', f'"{hashlib.md5(data).hexdigest()}"')
        self.end_headers()


class Http(unittest.TestCase):
    def setUp(self):
        FakeAzure.blobs = {}
        self.server = http.server.ThreadingHTTPServer(('127.0.0.1', 0), FakeAzure)
        threading.Thread(target=self.server.serve_forever, daemon=True).start()
        self.addCleanup(self.server.shutdown)
        self.store = BP.HttpStore(sas_url=f'http://127.0.0.1:{self.server.server_port}/store?sig=test')

    def test_publish_and_read_over_http(self):
        files = {'app/content/wiki/x.md': b'x'}
        self.assertEqual(BP.publish(self.store, files, {'format': 1, 'pages': []}, COMMIT_A, log=lambda m: None),
                         'published')
        ptr, etag = BP.read_pointer(self.store)
        self.assertEqual(ptr['git_commit'], COMMIT_A)
        self.assertTrue(self.store.exists(ptr['manifest']))
        self.assertFalse(self.store.exists('objects/none'))
        with self.assertRaises(BP.Conflict):
            self.store.put(BP.POINTER, b'{}', if_match='"stale"')
        with self.assertRaises(BP.Conflict):
            self.store.put(BP.POINTER, b'{}', if_none_match=True)
        pub = BP.read_published(self.store, ptr)
        self.assertEqual(pub['files']['app/content/wiki/x.md'], hashlib.sha256(b'x').hexdigest())

    def test_errors_never_carry_the_sas(self):
        bad = BP.HttpStore(sas_url=f'http://127.0.0.1:{self.server.server_port}/store?sig=wrong')
        with self.assertRaises(OSError) as e:
            bad.put('objects/x', b'x')
        self.assertNotIn('sig=', str(e.exception))
        # A transport error (nothing listening) is re-raised without the URL or a chained cause.
        closed = http.server.HTTPServer(('127.0.0.1', 0), FakeAzure)
        port = closed.server_port
        closed.server_close()
        gone = BP.HttpStore(sas_url=f'http://127.0.0.1:{port}/store?sig=secret', timeout=5)
        with self.assertRaises(OSError) as e:
            gone.get('current.json')
        self.assertNotIn('secret', str(e.exception) + repr(e.exception.__cause__) + repr(e.exception.__context__))
        self.assertTrue(e.exception.__suppress_context__)
        # Malformed settings are refused without echoing them; a trailing newline is forgiven.
        for url in ('omnipediastorage0.blob.core.windows.net/store?sig=secret', 'https://h/store',
                    'https://h/store?sig=sec ret', 'http://example.com/store?sig=secret'):
            with self.assertRaises(ValueError) as e:
                BP.HttpStore(sas_url=url)
            self.assertNotIn('secret', str(e.exception))
        self.assertEqual(BP.HttpStore(sas_url='https://h/store?sig=s\n').query, 'sig=s')

    def test_managed_identity_token_is_cached_and_refreshed_after_a_401(self):
        tokens = []

        class Identity(http.server.BaseHTTPRequestHandler):
            def log_message(self, *a):
                pass

            def do_GET(self):
                ok = self.headers.get('X-IDENTITY-HEADER') == 'h' and 'resource=https' in self.path
                tokens.append(f'tok{len(tokens)}')
                body = json.dumps({'access_token': tokens[-1], 'expires_on': str(int(time.time()) + 3600)}).encode()
                self.send_response(200 if ok else 400)
                self.end_headers()
                self.wfile.write(body)
        ident = http.server.ThreadingHTTPServer(('127.0.0.1', 0), Identity)
        threading.Thread(target=ident.serve_forever, daemon=True).start()
        self.addCleanup(ident.shutdown)
        FakeAzure.blobs['/store/current.json'] = b'{}'
        FakeAzure.valid_tokens = {'tok1'}   # the first token is refused (revoked)
        self.addCleanup(setattr, FakeAzure, 'valid_tokens', None)
        s = BP.HttpStore(account_url=f'http://127.0.0.1:{self.server.server_port}', container='store',
                         environ={'IDENTITY_ENDPOINT': f'http://127.0.0.1:{ident.server_port}/token',
                                  'IDENTITY_HEADER': 'h'})
        self.assertEqual(s.get('current.json')[0], b'{}')
        self.assertEqual(s.get('current.json')[0], b'{}')
        self.assertEqual(tokens, ['tok0', 'tok1'])   # one refresh after the 401, then cached

    def test_store_from_environ(self):
        self.assertIsNone(BP.store_from_environ({}))
        self.assertIsNone(BP.store_from_environ({'WEBSITE_SITE_NAME': 's'}))   # App Service without an identity
        app_service = {'WEBSITE_SITE_NAME': 's', 'IDENTITY_ENDPOINT': 'http://x', 'IDENTITY_HEADER': 'h'}
        self.assertEqual(BP.store_from_environ(app_service).base, f'{BP.ACCOUNT_URL}/{BP.CONTAINER}')
        self.assertIsNone(BP.store_from_environ({**app_service, 'STORE': 'off'}))
        self.assertIsInstance(BP.store_from_environ({'STORE_DIR': '/x'}), BP.DirStore)
        s = BP.store_from_environ({'STORE_ACCOUNT_URL': 'https://acct.blob.core.windows.net'})
        self.assertEqual(s.base, 'https://acct.blob.core.windows.net/store')
        with self.assertRaises(RuntimeError):   # no managed identity outside App Service
            s._auth()


class Trees(unittest.TestCase):
    def test_tree_paths(self):
        t = Tree('/x')
        self.assertEqual(t.ledger, Path('/x/docs/review-ledger.tsv'))
        self.assertEqual(t.sections['library'], Path('/x/app/content/library'))
        self.assertEqual(REPO.root, ROOT)
        with self.assertRaises(AttributeError):
            t.root = '/y'


if __name__ == '__main__':
    unittest.main(verbosity=1)
