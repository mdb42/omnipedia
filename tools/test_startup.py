"""Tests for startup and background recovery (app/startup.py; content store step 3c).

    python tools/test_startup.py

The last test starts the site as on App Service with no shipped generation, in a subprocess, and waits for the
background builder (about a minute).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import app  # noqa: E402
from app import builder as B  # noqa: E402
from app import site as S  # noqa: E402
from app import startup  # noqa: E402

APP_SERVICE = {'WEBSITE_SITE_NAME': 'test'}


class Refused(RuntimeError):
    pass


class FakeSite(str):
    generation = 'f' * 64


class Calls:
    """A fake build_site: a strict load succeeds only where a 'ready' file exists (or if raise_ is set, raises it)."""

    def __init__(self, raise_=None):
        self.builds, self.activated, self.rebuilds = [], [], []
        self.raise_ = raise_

    def build_site(self, **kw):
        self.builds.append(kw)
        if kw.get('strict'):
            if self.raise_:
                raise self.raise_
            if not (Path(kw['generation']) / 'ready').exists():
                raise Refused(f'{kw["generation"]} is not a readable generation')
        return FakeSite(f'site{len(self.builds)}')

    def activate(self, s):
        self.activated.append(s)

    def start_rebuild(self, *args):
        self.rebuilds.append(args)


class Base(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.shipped = self.dir / 'shipped'
        self.rebuilt = self.dir / 'rebuilt'
        saved = dict(startup.state)
        self.addCleanup(startup.state.update, saved)

    def initial(self, c, environ):
        return startup.initial(c.build_site, Refused, c.activate, environ=environ, generation=self.shipped,
                               rebuilt=self.rebuilt, start_rebuild=c.start_rebuild)


class Initial(Base):
    def test_loads_the_shipped_generation(self):
        self.shipped.mkdir()
        (self.shipped / 'ready').touch()
        c = Calls()
        self.assertEqual(self.initial(c, APP_SERVICE), 'loaded')
        self.assertEqual(c.builds, [{'generation': self.shipped, 'strict': True}])
        self.assertEqual(c.activated, ['site1'])
        self.assertEqual(c.rebuilds, [])

    def test_refused_locally_builds_in_this_process(self):
        c = Calls()
        self.assertEqual(self.initial(c, {}), 'built')
        self.assertEqual(c.builds[-1], {})
        self.assertEqual(c.activated, ['site2'])
        self.assertEqual(c.rebuilds, [])

    def test_refused_on_app_service_never_builds_in_the_worker(self):
        c = Calls()
        self.assertEqual(self.initial(c, APP_SERVICE), 'rebuilding')
        self.assertEqual(len(c.builds), 1)
        self.assertEqual(c.activated, [])
        self.assertEqual(len(c.rebuilds), 1)
        self.assertEqual(startup.state['status'], 'rebuilding')

    def test_an_unreadable_cache_is_a_refusal_not_a_crash(self):
        c = Calls(raise_=EOFError('truncated gzip'))
        self.assertEqual(self.initial(c, APP_SERVICE), 'rebuilding')
        self.assertIn('could not be read', startup.state['detail'])


class Rebuild(Base):
    IDS = ('c' * 64, 'b' * 64)

    def rebuild(self, codes, c=None, ready=True):
        runs = []

        def run(cmd, timeout=None, pass_fds=()):
            runs.append(cmd)
            code = codes[min(len(runs), len(codes)) - 1]
            if code == 'timeout':
                raise subprocess.TimeoutExpired(cmd, timeout)
            if code == 0 and ready:
                self.rebuilt.mkdir(exist_ok=True)
                (self.rebuilt / 'ready').touch()
            return subprocess.CompletedProcess(cmd, code)
        c = c or Calls()
        ok = startup.rebuild(c.build_site, Refused, c.activate, self.shipped, self.rebuilt, run=run,
                             identities=self.IDS)
        return ok, runs, c

    def test_success_loads_and_activates_what_the_builder_wrote(self):
        ok, runs, c = self.rebuild([0])
        self.assertTrue(ok)
        self.assertEqual(len(runs), 1)
        self.assertTrue(runs[0][1].endswith('builder.py'))
        self.assertEqual(runs[0][2], str(self.rebuilt))
        self.assertEqual(runs[0][-2:], ['--cache', str(self.shipped)])
        self.assertEqual(c.activated, ['site2'])
        self.assertEqual(startup.state['status'], 'loaded')

    def test_a_generation_another_process_finished_is_loaded_without_building(self):
        self.rebuilt.mkdir()
        (self.rebuilt / 'ready').touch()
        ok, runs, c = self.rebuild([0])
        self.assertTrue(ok)
        self.assertEqual(runs, [])
        self.assertIn('another process', startup.state['detail'])

    def test_a_resource_failure_is_not_retried(self):
        for code in (B.EXIT_MEMORY, B.EXIT_TIME, B.EXIT_COMPATIBILITY, B.EXIT_TREE, -9, 'timeout'):
            ok, runs, c = self.rebuild([code])
            self.assertFalse(ok, code)
            self.assertEqual(len(runs), 1, code)
            self.assertEqual(c.activated, [])
            self.assertEqual(startup.state['status'], 'failed')
            B.failed_path(self.rebuilt).unlink(missing_ok=True)

    def test_a_kill_by_the_kernel_is_recorded_and_not_run_again(self):
        ok, runs, c = self.rebuild([-9])
        rec = json.loads(B.failed_path(self.rebuilt).read_text())
        self.assertEqual((rec['content_state'], rec['build_identity']), self.IDS)
        ok, runs, c = self.rebuild([0])
        self.assertFalse(ok)
        self.assertEqual(runs, [])

    def test_other_failures_are_retried_twice_without_the_cache(self):
        ok, runs, c = self.rebuild([1, 1, 1])
        self.assertFalse(ok)
        self.assertEqual(len(runs), 1 + startup.RETRIES)
        self.assertIn('--cache', runs[0])
        self.assertNotIn('--cache', runs[1])
        ok, runs, c = self.rebuild([1, 0])
        self.assertTrue(ok)
        self.assertEqual(len(runs), 2)

    def test_a_rebuilt_generation_that_is_refused_leaves_the_site_failed(self):
        ok, runs, c = self.rebuild([0], ready=False)
        self.assertFalse(ok)
        self.assertEqual(startup.state['status'], 'failed')

    def test_a_recorded_resource_failure_for_other_content_does_not_block(self):
        self.rebuilt.parent.mkdir(exist_ok=True)
        B.failed_path(self.rebuilt).write_text(json.dumps({'exit_code': B.EXIT_TIME, 'content_state': 'x' * 64,
                                                           'build_identity': self.IDS[1]}))
        ok, runs, c = self.rebuild([0])
        self.assertTrue(ok)
        B.failed_path(self.rebuilt).write_text('{not json')
        self.assertIsNone(startup.failed_before(self.rebuilt, *self.IDS))


class Unavailable(unittest.TestCase):
    def setUp(self):
        self.saved = S._current
        S._current = None
        self.addCleanup(setattr, S, '_current', self.saved)
        saved = dict(startup.state)
        self.addCleanup(startup.state.update, saved)
        startup.state['status'] = 'rebuilding'
        self.client = app.test_client()

    def test_pages_answer_503_and_the_version_the_probe_and_static_files_still_answer(self):
        r = self.client.get('/library')
        self.assertEqual(r.status_code, 503)
        self.assertEqual(r.headers.get('Retry-After'), '120')
        self.assertIn(b'Starting up', r.data)
        for path in ('/api/search?q=bm25', '/mcp', '/mcp/'):
            r = self.client.get(path)
            self.assertEqual(r.status_code, 503, path)
            self.assertEqual(r.get_json()['error'], 'unavailable', path)
        self.assertEqual(self.client.post('/mcp', json={}).status_code, 503)
        r = self.client.get('/api/version')
        self.assertEqual(r.status_code, 200)
        self.assertIsNone(r.get_json()['generation'])
        self.assertEqual(r.get_json()['startup'], 'rebuilding')
        self.assertEqual(self.client.get('/robots933456.txt').status_code, 200)
        self.assertEqual(self.client.get('/static/css/style.css').status_code, 200)

    def test_the_version_reports_the_warehouse_load_without_connection_details(self):
        from app import warehouse_load as WL
        self.assertEqual(self.client.get('/api/version').get_json()['warehouse'], {'configured': False})   # local
        saved = dict(WL._settings), WL._view
        self.addCleanup(WL._settings.update, saved[0])
        self.addCleanup(setattr, WL, '_view', saved[1])
        secret = ('Server=tcp:secret-server.database.windows.net;Database=secretdb;Uid=secretuser;Pwd=hunter2 '
                  'https://acct.blob.core.windows.net/store?sv=2024&sig=SECRETSIG')
        WL._settings['url'] = f'mssql+pyodbc://secretuser:hunter2@secret-server/secretdb?{secret}'
        WL._note(path='store')
        WL._record_outcome('failed', f'OperationalError: {secret}', Path(self.id()), 'deployed s1')
        WL.note_handoff('error', 'published', error=secret)
        r = self.client.get('/api/version')
        self.assertEqual(r.status_code, 200)
        wh = r.get_json()['warehouse']
        self.assertEqual((wh['configured'], wh['path'], wh['last']['status'], wh['last']['detail'], wh['last']['key']),
                         (True, 'store', 'failed', 'OperationalError: the load failed', 'deployed s1'))
        for word in ('secret', 'hunter2', 'SECRETSIG', 'blob.core', 'Uid', 'mssql'):
            self.assertNotIn(word, r.get_data(as_text=True))

    def test_a_failed_rebuild_says_so_without_retry_after(self):
        startup.state['status'] = 'failed'
        r = self.client.get('/library')
        self.assertEqual(r.status_code, 503)
        self.assertNotIn('Retry-After', r.headers)
        self.assertIn(b'Temporarily unavailable', r.data)

    def test_serves_normally_once_a_generation_is_active(self):
        S._current = self.saved
        self.assertEqual(self.client.get('/library').status_code, 200)


class EndToEnd(unittest.TestCase):
    def test_app_service_without_a_generation_serves_503_then_rebuilds_and_serves(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        env = {**os.environ, 'WEBSITE_SITE_NAME': 'test', 'WAREHOUSE_AUTOLOAD': '0',
               'APPSETTING_SQL_CONNECTION_STRING': '', 'SEARCH_HYBRID': '0',
               'OMNIPEDIA_GENERATION': str(d / 'missing'), 'OMNIPEDIA_REBUILT': str(d / 'rebuilt')}
        code = '''
import json, time
t = time.time()
from app import app, startup
from app.site import current
c = app.test_client()
out = {'first': c.get('/library').status_code, 'status': startup.state['status'],
       'sitemap_before': c.get('/sitemap.xml').status_code}
while current() is None and startup.state['status'] == 'rebuilding' and time.time() - t < 900:
    time.sleep(1)
out.update(after=c.get('/library').status_code, sitemap=c.get('/sitemap.xml').status_code,
           llms=c.get('/llms.txt').status_code, final=startup.state['status'])
print('RESULT ' + json.dumps(out))
'''
        r = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, cwd=str(ROOT), env=env,
                           timeout=1200)
        line = [x for x in r.stdout.splitlines() if x.startswith('RESULT ')]
        self.assertTrue(line, r.stderr[-3000:])
        out = json.loads(line[-1][7:])
        self.assertEqual(out, {'first': 503, 'status': 'rebuilding', 'sitemap_before': 503,
                               'after': 200, 'sitemap': 200, 'llms': 200, 'final': 'loaded'}, r.stderr[-3000:])
        self.assertIsNotNone(B.read_meta(d / 'rebuilt'))


if __name__ == '__main__':
    unittest.main(verbosity=1)
