"""Tests for app/responses.py: compression, security headers, static cache headers, error pages, and the
integrity hashes on the CDN files in base.html.

    python tools/test_responses.py
"""
import gzip
import io
import json
import os
import re
import sys
import unittest
import unittest.mock
import warnings
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('HOME_STATS_WAREHOUSE', '0')

from app import app, responses  # noqa: E402



@app.route('/_test/boom')   # registered before the first request; exists only in this test process
def _boom():
    raise RuntimeError('boom')


client = app.test_client()
GZIP = {'Accept-Encoding': 'gzip, deflate, br'}


class Compression(unittest.TestCase):
    def test_pages_are_compressed_when_accepted(self):
        plain = client.get('/library/pagerank')
        packed = client.get('/library/pagerank', headers=GZIP)
        self.assertEqual(packed.status_code, 200)
        self.assertNotIn('Content-Encoding', plain.headers)
        self.assertEqual(packed.headers['Content-Encoding'], 'gzip')
        self.assertEqual(gzip.decompress(packed.data), plain.data)
        self.assertLess(len(packed.data), len(plain.data) / 2)
        self.assertEqual(int(packed.headers['Content-Length']), len(packed.data))
        for r in (plain, packed):
            self.assertIn('Accept-Encoding', r.headers['Vary'])

    def test_other_text_types(self):
        for path in ('/api/page/pagerank', '/bibliography.bib', '/sitemap.xml', '/static/css/style.css',
                     '/static/js/search-core.js'):
            plain, packed = client.get(path), client.get(path, headers=GZIP)
            self.assertEqual(packed.headers.get('Content-Encoding'), 'gzip', path)
            self.assertEqual(gzip.decompress(packed.data), plain.data, path)

    def test_refused_or_unsuitable(self):
        for accept in ('gzip;q=0', 'identity', 'br'):
            r = client.get('/library/pagerank', headers={'Accept-Encoding': accept})
            self.assertNotIn('Content-Encoding', r.headers, accept)
        self.assertNotIn('Content-Encoding', client.get('/static/favicon.ico', headers=GZIP).headers)   # not text
        self.assertNotIn('Content-Encoding', client.get('/api/search', headers=GZIP).headers)           # 400, tiny
        self.assertNotIn('Content-Encoding', client.get('/research', headers=GZIP).headers)             # redirect
        self.assertEqual(client.head('/library/pagerank', headers=GZIP).data, b'')

    def test_the_search_index_is_not_compressed_twice(self):
        plain = client.get('/search-index.json')
        packed = client.get('/search-index.json', headers=GZIP)
        self.assertEqual(packed.headers['Content-Encoding'], 'gzip')
        self.assertEqual(gzip.decompress(packed.data), plain.data)
        self.assertNotIn('Content-Encoding', client.get('/search-index.json', headers={'Accept-Encoding': 'gzip;q=0'}).headers)

    def test_conditional_static_requests_still_answer_304(self):
        first = client.get('/static/css/style.css', headers=GZIP)
        again = client.get('/static/css/style.css', headers={**GZIP, 'If-None-Match': first.headers['ETag']})
        self.assertEqual(again.status_code, 304)
        self.assertEqual(again.data, b'')


class Headers(unittest.TestCase):
    def test_security_headers_on_every_kind_of_response(self):
        for path in ('/', '/library/pagerank', '/api/search?q=bm25', '/static/css/style.css', '/no-such-page', '/research'):
            r = client.get(path)
            for name, value in responses.SECURITY_HEADERS.items():
                self.assertEqual(r.headers.get(name), value, (path, name))

    def test_policy_allows_what_pages_load(self):
        csp = dict(part.split(' ', 1) for part in responses.CSP.split('; '))
        html = ''.join(client.get(p).get_data(as_text=True) for p in
                       ('/', '/library/pagerank', '/library/k-means', '/search?q=bm25', '/bibliography', '/library/information-retrieval'))
        for attr, directive in (('script', 'script-src'), ('link', 'style-src'), ('img', 'img-src'), ('iframe', 'frame-src')):
            for url in re.findall(rf'<{attr}\b[^>]*?(?:src|href)="(https?://[^"]+)"', html):
                if attr == 'link' and 'stylesheet' not in html[html.find(url) - 40: html.find(url)]:
                    continue
                origin = '/'.join(url.split('/')[:3])
                self.assertIn(origin, csp[directive].split(), (directive, url))
        self.assertEqual(csp['object-src'], "'none'")
        self.assertEqual(csp['frame-ancestors'], "'self'")
        # With blob storage off, no blob origin is named.
        self.assertNotIn('blob.core', responses.content_security_policy(''))

    def test_hsts_only_over_https(self):
        self.assertNotIn('Strict-Transport-Security', client.get('/').headers)
        r = client.get('/', headers={'X-Forwarded-Proto': 'https'})
        self.assertEqual(r.headers['Strict-Transport-Security'], 'max-age=31536000')

    def test_www_redirects_to_the_canonical_host(self):
        r = client.get('/library?q=bm25&x=1', base_url='https://www.omnipedia.tech')
        self.assertEqual(r.status_code, 301)
        self.assertEqual(r.headers['Location'], 'https://omnipedia.tech/library?q=bm25&x=1')
        r = client.get('/', base_url='http://WWW.omnipedia.tech:80')
        self.assertEqual((r.status_code, r.headers['Location']), (301, 'https://omnipedia.tech/'))
        self.assertIn('X-Content-Type-Options', r.headers)   # the redirect still gets the security headers
        r = client.post('/mcp', base_url='https://www.omnipedia.tech', json={})
        self.assertEqual((r.status_code, r.headers['Location']), (308, 'https://omnipedia.tech/mcp'))

    def test_other_hosts_are_not_redirected(self):
        for base in ('https://omnipedia.tech', 'https://omniverse.azurewebsites.net', 'http://localhost'):
            self.assertEqual(client.get('/', base_url=base).status_code, 200, base)

    def test_cdn_files_carry_integrity_hashes(self):
        html = client.get('/').get_data(as_text=True)
        tags = re.findall(r'<(?:script|link)\b[^>]*?(?:src|href)="https?://[^"]+"[^>]*>', html)
        tags = [t for t in tags if 'rel="license"' not in t]
        self.assertEqual(len(tags), 5, tags)
        for tag in tags:
            self.assertRegex(tag, r'integrity="sha384-[A-Za-z0-9+/]{64}"', tag)
            self.assertIn('crossorigin="anonymous"', tag)
            self.assertRegex(tag, r'@\d+\.\d+\.\d+/|/\d+\.\d+\.\d+/', 'pinned to an exact version: ' + tag)


class StaticCache(unittest.TestCase):
    def test_versioned_urls_are_immutable(self):
        html = client.get('/').get_data(as_text=True)
        urls = re.findall(r'(?:href|src)="(/static/[^"]+)"', html)
        self.assertGreaterEqual(len(urls), 4, urls)
        for url in urls:
            self.assertRegex(url, r'\?v=[0-9a-f]{12}$', url)
            r = client.get(url.replace('&amp;', '&'))
            self.assertEqual(r.status_code, 200, url)
            self.assertEqual(r.headers['Cache-Control'], responses.IMMUTABLE, url)

    def test_unversioned_or_stale_urls_are_revalidated(self):
        for url in ('/static/css/style.css', '/static/css/style.css?v=000000000000'):
            r = client.get(url)
            self.assertEqual(r.status_code, 200)
            self.assertNotIn('immutable', r.headers.get('Cache-Control', ''), url)
            self.assertTrue(r.headers.get('ETag'))

    def test_version_follows_the_file(self):
        self.assertIsNone(responses.static_version('no/such/file.css'))
        self.assertIsNone(responses.static_version('../routes.py'))
        self.assertRegex(responses.static_version('css/style.css'), r'^[0-9a-f]{12}$')


class ErrorPages(unittest.TestCase):
    def test_missing_page_uses_the_site_layout(self):
        for path in ('/no-such-page', '/wiki/no-such-article', '/library/nope', '/academics/xyz-000', '/bibliography/nope'):
            r = client.get(path)
            html = r.get_data(as_text=True)
            self.assertEqual(r.status_code, 404, path)
            self.assertIn('<h1>Page not found</h1>', html)
            self.assertIn('class="nav-brand"', html)
            self.assertIn('noindex', html)
        html = client.get('/wiki/page-rank_"><script>').get_data(as_text=True)
        self.assertIn('value="page rank &#34;&gt;&lt;script&gt;"', html)   # offered as a search, escaped

    def test_api_errors_stay_json(self):
        r = client.get('/api/nothing-here')
        self.assertEqual(r.status_code, 404)
        self.assertEqual(r.get_json(), {'error': 'not found'})
        self.assertEqual(client.get('/api/page/no-such-page').get_json()['error'], 'no page no-such-page')

    def test_other_http_errors_pass_through(self):
        self.assertEqual(client.post('/').status_code, 405)

    def test_unexpected_error_is_a_500_page(self):
        app.config['PROPAGATE_EXCEPTIONS'] = False
        r = client.get('/_test/boom')
        self.assertEqual(r.status_code, 500)
        self.assertIn('<h1>Something went wrong</h1>', r.get_data(as_text=True))
        self.assertNotIn('boom', r.get_data(as_text=True))


class Version(unittest.TestCase):
    def test_reports_the_deployed_commit(self):
        r = client.get('/api/version')
        self.assertEqual(r.get_json()['commit'], responses.COMMIT)
        # and the generation serving the request (app/site.py), the same as its header
        self.assertEqual(r.get_json()['generation'], r.headers['X-Content-Generation'])
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / '.commit'
            self.assertIsNone(responses.deployed_commit(path))             # a local run: no file
            path.write_text('a' * 40 + '\n', encoding='ascii')
            self.assertEqual(responses.deployed_commit(path), 'a' * 40)
            path.write_text('not a commit', encoding='ascii')
            self.assertIsNone(responses.deployed_commit(path))


class DeployNeeded(unittest.TestCase):
    """tools/deploy_needed.py: documentation alone does not restart the site."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / 'tools'))
        global deploy_needed
        import deploy_needed

    def test_which_files_need_a_deploy(self):
        need = deploy_needed.needs_deploy
        self.assertEqual(need(['docs/plan.md', 'docs/reviews/2026-11-15-code-review.md', 'CLAUDE.md', 'README.md']), [])
        for path in ('app/routes.py', 'app/content/wiki/pagerank.md', 'requirements.txt', 'tools/db/load.py',
                     '.github/workflows/main_omniverse.yml', 'docs/review-ledger.tsv', 'docs/review-passes.tsv',
                     'app/README.md', 'notes.txt'):
            self.assertEqual(need(['docs/a.md', path]), [path])
        for path in ('tools/db/migrations/0012_x.sql', 'tools/db/chunker.py', 'tools/search/dense_build.py',
                     'tools/search/eval/known_items.tsv', 'tools/search/queries.tsv'):
            self.assertEqual(need([path]), [path])   # what the deploy job runs
        local = ['tools/experiments/data-science/a.py', 'tools/experiments/data-science/data/runs.tsv',
                 'tools/figures/a.py', 'tools/analysis/lint.py', 'tools/storage/publish.py', 'tools/vault/x.py',
                 'tools/deploy_needed.py', 'requirements-dev.txt']
        self.assertEqual(need(local), [])
        self.assertEqual(need(['tools', 'tools.py', 'app/tools/x.py']), ['tools', 'tools.py', 'app/tools/x.py'])

    def test_published_content_skips_the_deploy_only_while_the_store_is_live(self):
        content = ['app/content/wiki/a.md', 'app/content/library/b.md', 'app/content/pages.lock.json',
                   'app/content/bibliography/ids.lock.json', 'app/content/suppressed.json', 'docs/review-ledger.tsv',
                   'app/content/.mechanical-commits']
        self.assertEqual(deploy_needed.needs_deploy(content, store_live=True), [])
        self.assertEqual(deploy_needed.needs_deploy(content), content)
        for deployed in ('app/content/COMPATIBILITY', 'app/routes.py', 'app/content/wiki/sub/x.md'):
            self.assertEqual(deploy_needed.needs_deploy([deployed], store_live=True), [deployed])
        with unittest.mock.patch.object(deploy_needed, '_git') as git:
            git.return_value = unittest.mock.Mock(returncode=0, stdout='app/content/wiki/a.md\ndocs/x.md\n')
            self.assertFalse(deploy_needed.decide('a' * 40, 'b' * 40, store_live=True)[0])
            self.assertTrue(deploy_needed.decide('a' * 40, 'b' * 40, store_live=False)[0])

    def test_synced_figures_skip_the_deploy_only_while_the_store_is_live(self):
        import hashlib
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            wiki = root / 'app' / 'static' / 'wiki'
            (wiki / 'a').mkdir(parents=True)
            (wiki / 'a' / 'synced.svg').write_bytes(b'<svg>\r\n1</svg>')     # CRLF hashed as LF
            (wiki / 'a' / 'unsynced.svg').write_bytes(b'<svg>2</svg>')
            (wiki / 'a' / 'raster.png').write_bytes(b'\x89PNG\r\n')           # binary: hashed as is
            (wiki / 'blob-manifest.json').write_text(json.dumps({'format': 2, 'objects': {
                'wiki/a/synced.svg': hashlib.sha256(b'<svg>\n1</svg>').hexdigest(),
                'wiki/a/unsynced.svg': hashlib.sha256(b'<svg>old</svg>').hexdigest(),
                'wiki/a/raster.png': hashlib.sha256(b'\x89PNG\r\n').hexdigest()}}))
            from app.static_media import file_sha256
            self.assertEqual(deploy_needed.asset_sha256(wiki / 'a' / 'synced.svg'), file_sha256(wiki / 'a' / 'synced.svg'))
            changed = ['app/static/wiki/a/synced.svg', 'app/static/wiki/a/raster.png', 'app/static/wiki/a/removed.svg',
                       'app/static/wiki/blob-manifest.json', 'app/static/wiki/a/unsynced.svg']
            self.assertEqual(deploy_needed.needs_deploy(changed, store_live=True, root=root),
                             ['app/static/wiki/a/unsynced.svg'])
            self.assertEqual(deploy_needed.needs_deploy(changed, store_live=False, root=root), changed)
            self.assertEqual(deploy_needed.needs_deploy(['app/static/artifacts/p.html'], store_live=True, root=root),
                             ['app/static/artifacts/p.html'])   # only wiki/ is synced
            # A format 1 manifest named overwritten blobs, which the site no longer serves: its figures deploy.
            (wiki / 'blob-manifest.json').write_text(json.dumps({'files': {
                'wiki/a/synced.svg': hashlib.sha256(b'<svg>\n1</svg>').hexdigest()}}))
            deploy_needed.synced_asset.__defaults__[1].clear()
            self.assertEqual(deploy_needed.needs_deploy(['app/static/wiki/a/synced.svg'], store_live=True, root=root),
                             ['app/static/wiki/a/synced.svg'])

    def test_decisions(self):
        head = deploy_needed._git('rev-parse', 'HEAD').stdout.strip()
        self.assertEqual(deploy_needed.decide(head, None)[0], True)        # the site did not answer
        self.assertEqual(deploy_needed.decide(head, head)[0], False)       # nothing new
        self.assertEqual(deploy_needed.decide(head, 'f' * 40)[0], True)    # a commit this clone lacks
        with unittest.mock.patch.object(deploy_needed, '_git') as git:
            ok = unittest.mock.Mock(returncode=0, stdout='docs/a.md\nCLAUDE.md\n')
            git.return_value = ok
            self.assertEqual(deploy_needed.decide('a' * 40, 'b' * 40), (False, 'only documentation changed since bbbbbbb (2 files)'))
            ok.stdout = 'docs/a.md\ntools/experiments/x.py\n'
            self.assertEqual(deploy_needed.decide('a' * 40, 'b' * 40),
                             (False, 'only documentation and local tooling changed since bbbbbbb (2 files)'))
            ok.stdout = 'docs/a.md\napp/routes.py\n'
            deploy, reason = deploy_needed.decide('a' * 40, 'b' * 40)
            self.assertTrue(deploy)
            self.assertIn('app/routes.py', reason)
            git.return_value = unittest.mock.Mock(returncode=1, stdout='')
            self.assertTrue(deploy_needed.decide('a' * 40, 'b' * 40)[0])   # not an ancestor, or git failed

    def test_store_live_while_current_or_building(self):
        for status, live in (('current', True), ('building', True), ('polling', False), ('behind', False),
                             ('failed', False), ('error', False), ('off', False)):
            body = json.dumps({'commit': 'a' * 40, 'store': {'status': status}}).encode()
            resp = unittest.mock.MagicMock()
            resp.__enter__.return_value = io.BytesIO(body)
            with unittest.mock.patch('urllib.request.urlopen', return_value=resp):
                self.assertEqual(deploy_needed.live_version('https://example.invalid'), ('a' * 40, live), status)

    def test_site_not_answering_means_deploy(self):
        self.assertIsNone(deploy_needed.live_commit('http://127.0.0.1:9', timeout=2))


if __name__ == '__main__':
    warnings.simplefilter('ignore', ResourceWarning)   # the test client leaves unread static files open
    unittest.main(verbosity=1)
