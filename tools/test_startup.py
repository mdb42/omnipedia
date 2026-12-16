"""Tests for startup and background recovery (app/startup.py; content store step 3c).

    python tools/test_startup.py
"""
import json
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
    def __init__(self, refuse_strict=False, refuse_after=None):
        self.builds, self.activated, self.rebuilds = [], [], []
        self.refuse_strict = refuse_strict

    def build_site(self, **kw):
        self.builds.append(kw)
        if kw.get('strict') and self.refuse_strict:
            raise Refused('generation is not a readable generation')
        return FakeSite(f'site{len(self.builds)}')

    def activate(self, s):
        self.activated.append(s)

    def start_rebuild(self, *args):
        self.rebuilds.append(args)


def result(code, stderr=''):
    return subprocess.CompletedProcess([], code, '', stderr)


class Initial(unittest.TestCase):
    def test_loads_the_shipped_generation(self):
        c = Calls()
        self.assertEqual(startup.initial(c.build_site, Refused, c.activate, environ=APP_SERVICE,
                                         start_rebuild=c.start_rebuild), 'loaded')
        self.assertEqual(c.builds, [{'generation': startup.GENERATION, 'strict': True}])
        self.assertEqual(c.activated, ['site1'])
        self.assertEqual(c.rebuilds, [])

    def test_refused_locally_builds_in_this_process(self):
        c = Calls(refuse_strict=True)
        self.assertEqual(startup.initial(c.build_site, Refused, c.activate, environ={},
                                         start_rebuild=c.start_rebuild), 'built')
        self.assertEqual(c.builds[-1], {})
        self.assertEqual(c.activated, ['site2'])
        self.assertEqual(c.rebuilds, [])

    def test_refused_on_app_service_never_builds_in_the_worker(self):
        c = Calls(refuse_strict=True)
        self.assertEqual(startup.initial(c.build_site, Refused, c.activate, environ=APP_SERVICE,
                                         start_rebuild=c.start_rebuild), 'unavailable')
        self.assertEqual(len(c.builds), 1)
        self.assertEqual(c.activated, [])
        self.assertEqual(len(c.rebuilds), 1)
        self.assertEqual(startup.state['status'], 'unavailable')


class Rebuild(unittest.TestCase):
    IDS = ('c' * 64, 'b' * 64)

    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.gen = self.dir / '.generation'

    def run_with(self, codes):
        runs = []

        def run(cmd, **kw):
            runs.append(cmd)
            return result(codes[min(len(runs), len(codes)) - 1], 'boom')
        c = Calls()
        ok = startup.rebuild(c.build_site, c.activate, self.gen, run=run, identities=self.IDS)
        return ok, runs, c

    def test_success_loads_and_activates_what_the_builder_wrote(self):
        ok, runs, c = self.run_with([0])
        self.assertTrue(ok)
        self.assertEqual(len(runs), 1)
        self.assertIn(str(B.__file__).replace('\\', '/').rsplit('/', 1)[-1], ' '.join(runs[0]))
        self.assertEqual(runs[0][2:5], [str(self.gen), '--cache', str(self.gen)])
        self.assertEqual(c.builds, [{'generation': self.gen, 'strict': True}])
        self.assertEqual(c.activated, ['site1'])
        self.assertEqual(startup.state['status'], 'loaded')

    def test_a_resource_failure_is_not_retried(self):
        for code in (B.EXIT_MEMORY, B.EXIT_TIME, B.EXIT_COMPATIBILITY):
            ok, runs, c = self.run_with([code])
            self.assertFalse(ok)
            self.assertEqual(len(runs), 1)
            self.assertEqual(c.activated, [])

    def test_other_failures_are_retried_twice(self):
        ok, runs, c = self.run_with([1, 1, 1])
        self.assertFalse(ok)
        self.assertEqual(len(runs), 1 + startup.RETRIES)
        ok, runs, c = self.run_with([1, 0])
        self.assertTrue(ok)
        self.assertEqual(len(runs), 2)

    def test_a_recorded_resource_failure_for_this_content_and_code_is_not_run_again(self):
        B.failed_path(self.gen).write_text(json.dumps({'exit_code': B.EXIT_MEMORY, 'reason': 'memory',
                                                       'content_state': self.IDS[0], 'build_identity': self.IDS[1]}))
        ok, runs, c = self.run_with([0])
        self.assertFalse(ok)
        self.assertEqual(runs, [])
        # Other content (or code): it runs.
        B.failed_path(self.gen).write_text(json.dumps({'exit_code': B.EXIT_MEMORY, 'content_state': 'x' * 64,
                                                       'build_identity': self.IDS[1]}))
        ok, runs, c = self.run_with([0])
        self.assertTrue(ok)


class Unavailable(unittest.TestCase):
    def setUp(self):
        self.saved = S._current
        S._current = None
        self.addCleanup(setattr, S, '_current', self.saved)
        self.client = app.test_client()

    def test_pages_answer_503_and_the_version_still_answers(self):
        r = self.client.get('/wiki/')
        self.assertEqual(r.status_code, 503)
        self.assertEqual(r.headers.get('Retry-After'), '120')
        self.assertIn(b'Starting up', r.data)
        r = self.client.get('/api/search?q=bm25')
        self.assertEqual(r.status_code, 503)
        self.assertEqual(r.get_json()['error'], 'starting up')
        r = self.client.get('/api/version')
        self.assertEqual(r.status_code, 200)
        self.assertIsNone(r.get_json()['generation'])

    def test_serves_normally_once_a_generation_is_active(self):
        S._current = self.saved
        self.assertEqual(self.client.get('/wiki/').status_code, 200)


if __name__ == '__main__':
    unittest.main(verbosity=1)
