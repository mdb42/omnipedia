"""Tests for the builder (app/builder.py; content store step 3b).

    python tools/test_builder.py

Runs the builder as the separate process it is in production, on the site's own content, into a temporary
directory; then loads the generation as the server does and compares it with a fresh build.
"""
import contextlib
import io
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import builder as B  # noqa: E402
from app import manifest as M  # noqa: E402
from app import routes  # noqa: E402
from app import site as S  # noqa: E402

LINUX = Path('/proc/self/status').exists()
ENV = {'SEARCH_HYBRID': '0'}


def run(out, *args):
    return subprocess.run([sys.executable, str(ROOT / 'app' / 'builder.py'), str(out), *args],
                          capture_output=True, text=True, cwd=str(ROOT), timeout=1800)


class Builder(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        cls.gen = Path(cls.tmp.name) / 'gen'
        t = time.perf_counter()
        cls.first = run(cls.gen)
        cls.first_s = time.perf_counter() - t

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_writes_a_complete_generation(self):
        self.assertEqual(self.first.returncode, 0, self.first.stderr[-2000:])
        for name in (B.RENDER, B.SEARCH, B.BIBPARSE, B.META):
            self.assertTrue((self.gen / name).is_file(), name)
        meta = B.read_meta(self.gen)
        self.assertEqual(meta['content_state'], M.content_state(M.build_manifest(aliases=routes.SLUG_ALIASES)))
        self.assertEqual(meta['build_identity'], M.build_identity())
        self.assertEqual(meta['pages'], len(meta['manifest']['pages']))
        print(f'\n  first build {self.first_s:.0f} s, peak {meta["peak_rss_mb"]} MB, {meta["timings"]}')

    def test_a_second_build_reuses_every_page(self):
        out = Path(self.tmp.name) / 'gen2'
        r = run(out, '--cache', str(self.gen))
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        meta = B.read_meta(out)
        self.assertEqual(meta['pages_reused'], meta['pages'])
        self.assertEqual(meta['content_state'], B.read_meta(self.gen)['content_state'])

    def test_the_server_loads_it_without_building(self):
        out = io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(out):
            loaded = routes.build_site(generation=self.gen, environ=ENV)
        self.assertNotIn('was built from other content or code', out.getvalue())
        self.assertEqual(loaded.identities['content_state'], B.read_meta(self.gen)['content_state'])
        self.assertEqual(loaded.wiki.cache_hits, len(loaded.wiki.articles))
        self.assertTrue(loaded.search_index.from_cache)
        fresh = routes.build_site(cache=None, search_cache=None, environ=ENV)
        self.assertEqual(loaded.generation, fresh.generation)
        self.assertEqual(loaded.index_version, fresh.index_version)
        for slug in ('okapi-bm25', 'pagerank'):
            self.assertEqual(str(loaded.wiki.get(slug)['html']), str(fresh.wiki.get(slug)['html']))
        self.assertEqual(len(loaded.bibliography.works), len(fresh.bibliography.works))
        S.activate(loaded)

    @unittest.skipUnless(LINUX, 'resident memory is read from /proc')
    def test_over_budget_is_a_resource_failure_and_keeps_the_old_generation(self):
        before = (self.gen / B.META).read_bytes()
        r = run(self.gen, '--budget-mb', '60')
        self.assertEqual(r.returncode, B.EXIT_MEMORY, r.stderr[-1000:])
        failed = json.loads(Path(str(self.gen) + '.failed.json').read_text())
        self.assertEqual(failed['reason'], 'memory')
        self.assertEqual((self.gen / B.META).read_bytes(), before)
        Path(str(self.gen) + '.failed.json').unlink()

    def test_over_time_is_a_resource_failure(self):
        out = Path(self.tmp.name) / 'gen-time'
        r = run(out, '--time-limit-s', '0.5')
        self.assertEqual(r.returncode, B.EXIT_TIME, r.stderr[-1000:])
        self.assertFalse(out.exists())
        self.assertEqual(json.loads(Path(str(out) + '.failed.json').read_text())['reason'], 'time')

    def test_content_above_the_codes_compatibility_is_refused(self):
        saved = M.SUPPORTED_COMPATIBILITY
        M.SUPPORTED_COMPATIBILITY = 0
        try:
            with self.assertRaises(SystemExit) as e:
                B.build(Path(self.tmp.name) / 'gen-compat')
            self.assertEqual(e.exception.code, B.EXIT_COMPATIBILITY)
        finally:
            M.SUPPORTED_COMPATIBILITY = saved


class Watchdog(unittest.TestCase):
    def test_trips_on_memory_and_on_time(self):
        for measure, limit, want in ((lambda: 900.0, 60, 'memory'), (lambda: 10.0, 0.05, 'time')):
            hit = threading.Event()
            got = []
            dog = B.Watchdog(850, limit, lambda r, c, d: (got.append((r, c)), hit.set()), interval=0.01,
                             measure=measure)
            dog.start()
            self.assertTrue(hit.wait(5), want)
            self.assertEqual(got[0][0], want)
            self.assertEqual(got[0][1], B.EXIT_MEMORY if want == 'memory' else B.EXIT_TIME)

    def test_quiet_under_budget(self):
        got = []
        dog = B.Watchdog(850, 60, lambda *a: got.append(a), interval=0.01, measure=lambda: 100.0)
        dog.start()
        time.sleep(0.1)
        dog.stop()
        self.assertEqual(got, [])


class Imports(unittest.TestCase):
    def test_aliases_match_the_sites(self):
        self.assertEqual(B.slug_aliases(), routes.SLUG_ALIASES)

    def test_the_builder_does_not_load_the_site(self):
        code = ('import runpy, sys; sys.argv = ["builder.py", "--help"]\n'
                'try:\n    runpy.run_path(r"%s", run_name="__main__")\nexcept SystemExit:\n    pass\n'
                'print("routes" in sys.modules or "app.routes" in sys.modules)') % (ROOT / 'app' / 'builder.py')
        r = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, cwd=str(ROOT))
        self.assertEqual(r.stdout.strip().splitlines()[-1], 'False', r.stderr[-1000:])


if __name__ == '__main__':
    unittest.main(verbosity=1)
