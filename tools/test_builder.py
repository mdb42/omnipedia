"""Tests for the builder (app/builder.py; content store step 3b).

    python tools/test_builder.py

Runs the builder as the separate process it is in production, on the site's own content, into a temporary
directory; then loads the generation as the server does and compares it with a fresh build.
"""
import contextlib
import io
import json
import shutil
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
        self.assertEqual(meta['suppression'], {'version': 0, 'redacted': [], 'withheld': []})
        prov = json.loads((self.gen / B.PROVENANCE).read_text())
        self.assertEqual(len(prov), meta['pages'])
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
        gen = Path(self.tmp.name) / 'gen-budget'
        shutil.copytree(self.gen, gen)
        before = (gen / B.META).read_bytes()
        r = run(gen, '--budget-mb', '60')
        self.assertEqual(r.returncode, B.EXIT_MEMORY, r.stderr[-1000:])
        failed = json.loads(B.failed_path(gen).read_text())
        self.assertEqual(failed['reason'], 'memory')
        self.assertEqual(failed['build_identity'], M.build_identity())
        self.assertEqual((gen / B.META).read_bytes(), before)
        # The run ends at once, leaving its .tmp-<pid> directory; the next run removes it (the in-place test).

    def test_rebuilding_in_place_replaces_the_generation_and_clears_leftovers(self):
        """Also: the builder, running a real build, never imports the site or Flask."""
        gen = Path(self.tmp.name) / 'gen-inplace'
        shutil.copytree(self.gen, gen)
        B.failed_path(gen).write_text('{}')
        (gen.parent / 'gen-inplace.tmp-1').mkdir()
        (gen.parent / 'gen-inplace.old-1').mkdir()
        code = ('import json, runpy, sys\n'
                'sys.argv = ["builder.py", sys.argv[1], "--cache", sys.argv[1]]\n'
                'runpy.run_path(%r, run_name="__main__")\n'
                'print(json.dumps(sorted(m for m in sys.modules if m in ("app.routes", "flask", "app.site"))))'
                ) % str(ROOT / 'app' / 'builder.py')
        r = subprocess.run([sys.executable, '-c', code, str(gen)], capture_output=True, text=True, cwd=str(ROOT),
                           timeout=1800)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        self.assertEqual(json.loads(r.stdout.strip().splitlines()[-1]), [])
        meta = B.read_meta(gen)
        self.assertEqual(meta['pages_reused'], meta['pages'])
        self.assertGreater(meta['built_at'], B.read_meta(self.gen)['built_at'])
        self.assertFalse(B.failed_path(gen).exists())
        self.assertEqual([p.name for p in gen.parent.glob('gen-inplace.*-*')], [])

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

    def test_a_tree_that_breaks_the_rules_is_refused_and_not_retried(self):
        from unittest import mock
        from app import startup
        from app import tree_rules
        out = Path(self.tmp.name) / 'gen-tree'
        with mock.patch.object(tree_rules, 'check', lambda *a, **k: ['x: its parent \'y\' does not exist']), \
                contextlib.redirect_stderr(io.StringIO()) as err, self.assertRaises(SystemExit) as e:
            B.build(out)
        self.assertEqual(e.exception.code, B.EXIT_TREE)
        self.assertIn('does not exist', err.getvalue())
        self.assertFalse(out.exists())
        rec = json.loads(B.failed_path(out).read_text())
        self.assertEqual((rec['reason'], rec['exit_code'], rec['detail']['count']), ('tree', B.EXIT_TREE, 1))
        self.assertEqual(startup.failed_before(out, rec['content_state'], rec['build_identity'])['reason'], 'tree')

    def test_a_page_changed_before_the_tree_check_is_retryable_not_a_tree_failure(self):
        """The rules check the bytes the manifest hashed; a page that changed in between is exit 73, and nothing is
        recorded against the content state (which a recorded 74 would block for good)."""
        from unittest import mock
        from app import tree_rules
        out = Path(self.tmp.name) / 'gen-moved'
        real = tree_rules.sources

        def edited(root):
            files = real(root)
            section, slug, path, data = files[0]
            return [(section, slug, path, data + b'\nedited meanwhile\n')] + files[1:]
        with mock.patch.object(tree_rules, 'sources', edited), mock.patch.object(
                tree_rules, 'check', lambda *a, **k: self.fail('checked other bytes')), \
                contextlib.redirect_stderr(io.StringIO()), self.assertRaises(SystemExit) as e:
            B.build(out)
        self.assertEqual(e.exception.code, B.EXIT_CHANGED)
        self.assertFalse(B.failed_path(out).exists())


class Loading(unittest.TestCase):
    """build_site(generation=...) refuses what it would have to build itself (strict) and ignores what it cannot use."""

    def gen_with(self, meta):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        (d / B.META).write_text(meta if isinstance(meta, str) else json.dumps(meta))
        return d

    def good(self, **change):
        return {'format': B.FORMAT, 'content_state': M.content_state(M.build_manifest(aliases=routes.SLUG_ALIASES)),
                'build_identity': M.build_identity(), **change}

    def refused(self, gen, words):
        with self.assertRaises(routes.GenerationRefused) as e:
            routes.build_site(generation=gen, environ=ENV, strict=True)
        self.assertIn(words, str(e.exception))

    def test_unreadable_generations_are_refused(self):
        self.refused(Path(tempfile.gettempdir()) / 'no-such-generation-dir', 'not a readable generation')
        for bad in ('null', '[]', '{', json.dumps(self.good(format=999)), json.dumps(self.good(content_state=None)),
                    json.dumps({'format': B.FORMAT})):
            self.refused(self.gen_with(bad), 'not a readable generation')

    def test_other_code_and_other_content_are_refused(self):
        self.refused(self.gen_with(self.good(build_identity='0' * 64)), 'other code')
        self.refused(self.gen_with(self.good(content_state='0' * 64)), 'other content')

    def test_a_previous_generation_lends_pages_only_to_the_same_code(self):
        self.assertIsNone(B.reusable(None, 'x'))
        self.assertIsNone(B.reusable(self.gen_with(self.good(build_identity='0' * 64)), M.build_identity()))
        d = self.gen_with(self.good())
        self.assertEqual(B.reusable(d, M.build_identity()), d / B.RENDER)


class Guard(unittest.TestCase):
    def test_a_failure_during_the_commit_is_ignored(self):
        g = B.Guard(Path(tempfile.gettempdir()) / 'unused-generation')
        g.commit()
        self.assertIsNone(g.fail('memory', B.EXIT_MEMORY, {}))   # returns instead of ending the process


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


class DenseStep(unittest.TestCase):
    """The optional dense step (builder._dense): its sources are the deploy's vectors and a previous generation's
    only when this code built it; past its own budget it gives BM25F alone, never a resource failure."""

    def setUp(self):
        from app import dense
        self.dense = dense
        self.tmp = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.tmp, ignore_errors=True)
        self.deployed = self.tmp / 'deployed.npz'
        self.deployed.write_bytes(b'x')
        self.prev = self.tmp / 'prev'
        self.prev.mkdir()
        (self.prev / B.VECTORS).write_bytes(b'x')
        self.calls = []

    def run_dense(self, identity, effect=None):
        from unittest import mock

        def build(articles, out, sources, **kw):
            self.calls.append((list(sources), kw))
            if effect:
                effect(kw)
            return {'passages': 0, 'pages': 0, 'encoded': 0}
        with mock.patch.object(self.dense, 'FILES', {}), mock.patch.object(self.dense, 'VECTORS_PATH', self.deployed), \
                mock.patch.object(self.dense, 'build_vectors', build), contextlib.redirect_stderr(io.StringIO()):
            return B._dense([], self.tmp / 'out.npz', self.prev, identity)

    def test_a_previous_generation_lends_vectors_only_from_the_same_code(self):
        (self.prev / B.META).write_text(json.dumps({'format': B.FORMAT, 'content_state': 'c', 'build_identity': 'old'}))
        self.run_dense('new')
        self.assertEqual(self.calls[-1][0], [self.deployed])
        self.run_dense('old')
        self.assertEqual(self.calls[-1][0], [self.deployed, self.prev / B.VECTORS])   # the deploy's first

    def test_over_its_budget_it_gives_bm25f_alone(self):
        def over(kw):
            raise self.dense.OverBudget('deadline')
        self.assertIsNone(self.run_dense('x', over))
        saved = dict(B._limits)
        self.addCleanup(B._limits.update, saved)
        B._limits.update(budget_mb=100, time_limit_s=1000, start=time.monotonic())
        self.run_dense('x')
        kw = self.calls[-1][1]
        self.assertLess(kw['deadline'] - time.monotonic(), 501)   # half the time left
        from unittest import mock
        with mock.patch.object(B, 'rss_mb', return_value=50.0):   # 50 + the encoder's 250 > 90 MB
            with self.assertRaises(self.dense.OverBudget):
                kw['before_encoding'](10)


class Imports(unittest.TestCase):
    def test_aliases_match_the_sites(self):
        self.assertEqual(B.slug_aliases(), routes.SLUG_ALIASES)


if __name__ == '__main__':
    unittest.main(verbosity=1)
