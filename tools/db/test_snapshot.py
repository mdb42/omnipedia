"""Tests for the warehouse snapshot and the load at startup (tools/db/load.py --snapshot, app/warehouse_load.py),
with no database (they run in CI). The same paths against a real local SQL Server are in test_load.py
(class AutoLoad, and RealRepository.test_snapshot_file_real).

    .venv\\Scripts\\python.exe tools\\db\\test_snapshot.py

1. Round trip: a parse written to a snapshot file and read back gives exactly the rows the loader stages
   (same values, same Python types), and the header alone can be read.
2. A snapshot of another format, with other columns, or with row counts that disagree is refused.
3. The snapshot the CI build wrote (app/content/.warehouse-snapshot.json.gz) is for HEAD, the latest
   migration and this parser, and holds every page of the site. Required in CI, skipped locally if absent.
4. The startup load's decisions, with the database calls stubbed: already loaded, schema behind, too many
   failures, lock busy, finished by another worker while waiting, loaded (then the refresh), and every
   failure kept to one log line and a status, never an exception.
5. It starts only with the setting, on App Service (or when forced), and with a snapshot; once per process,
   in a thread, without blocking.
"""
import contextlib
import gzip
import json
import logging
import os
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).parent
REPO = HERE.parents[1]
sys.path.insert(0, str(HERE))

import load  # noqa: E402
import test_load as T  # noqa: E402  (its repository helpers; its database tests do not run from here)

WL = load.WL
BUILT = REPO / 'app' / 'content' / '.warehouse-snapshot.json.gz'
REAL_STATE = WL._state


def _types(rows):
    return {t: [tuple(type(v) for v in r) for r in rs] for t, rs in rows.items()}


class RoundTrip(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.repo = T.base_repo()
        T.write_ledger(cls.repo, ['2026-01-02\talpha\tprose-1\tagent:test\tchecks\tpass\tnotes\t' + 'ab' * 32,
                                  '2026-01-03\tbeta\tprose-1\tagent:test\tchecks\trevise\tnotes'])
        T.write_search(cls.repo, topical=[('T01', 'tune', 'alpha things', 'Pages on alpha.')],
                       known=[('K001', 'held', 'beta', 'beta')], legacy=[('topic', 'topic-page')],
                       qrels=[('T01', 'alpha', 3, 'judge-a'), ('T01', 'beta', 0, 'judge-b')])
        cls.repo.commit('Ledger and search files')
        cls.head, cls.rows = load.build_snapshot(cls.repo.root, 'HEAD', say=lambda *a: None)
        cls.tmp = tempfile.TemporaryDirectory()
        cls.path = Path(cls.tmp.name) / 'snap.json.gz'
        cls.size = WL.write_snapshot(cls.path, cls.head, cls.rows)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()
        cls.repo.close()

    def test_rows_survive_the_file(self):
        head, rows = WL.read_snapshot(self.path)
        self.assertEqual(head, self.head)
        self.assertEqual(rows, self.rows)
        self.assertEqual(_types(rows), _types(self.rows))       # bytes stay bytes, dates stay dates
        self.assertEqual(WL.read_header(self.path), self.head)
        self.assertEqual(self.size, self.path.stat().st_size)

    def test_rows_are_what_the_loader_stages(self):
        """Every stage table, in the loader's column order, from the parse itself; every kind of value present."""
        src = load.parse(self.repo.root, self.head['git_sha'])
        expected = {t: [tuple(r[c] for c in cols) for r in src[WL._STAGE_SOURCE[t]]]
                    for t, cols in WL._STAGE_COLUMNS.items()}
        self.assertEqual(WL.read_snapshot(self.path)[1], expected)
        for table in ('stage.page', 'stage.page_revision', 'stage.passage', 'stage.ledger', 'stage.query',
                      'stage.judgment', 'stage.judgment_set', 'stage.link'):
            self.assertTrue(self.rows[table], table)
        kinds = {type(v) for rs in self.rows.values() for r in rs for v in r}
        self.assertLessEqual({str, int, bytes, type(None), load.dt.date}, kinds)   # bool too, with a bibliography
        self.assertLessEqual(kinds, {str, int, bool, bytes, type(None), load.dt.date})

    def test_header(self):
        sha = self.repo.git('rev-parse', 'HEAD').decode().strip()
        self.assertEqual(self.head['git_sha'], sha)
        self.assertEqual(self.head['parser_version'], load.parser_version())
        self.assertEqual(self.head['schema_version'], 0)        # the test repository has no migrations
        self.assertEqual(self.head['rows'], {t: len(r) for t, r in self.rows.items()})

    def test_bad_snapshots_are_refused(self):
        def rewrite(change_head=None, change_body=None):
            lines = gzip.decompress(self.path.read_bytes()).decode('utf-8').splitlines()
            head, body = json.loads(lines[0]), {json.loads(x)['table']: json.loads(x) for x in lines[1:]}
            if change_head:
                change_head(head)
            if change_body:
                change_body(body)
            return gzip.compress('\n'.join(map(json.dumps, [head, *body.values()])).encode('utf-8'))
        self.assertEqual(WL.read_snapshot_bytes(rewrite()), (self.head, self.rows))   # unchanged: accepted
        cases = {
            'format': rewrite(change_head=lambda h: h.update(format=99)),
            'columns': rewrite(change_body=lambda b: b['stage.page']['columns'].reverse()),
            'tables': rewrite(change_body=lambda b: b.pop('stage.ledger')),
            'unknown table': rewrite(change_body=lambda b: b['stage.ledger'].update(table='content.page')),
            'counts': rewrite(change_body=lambda b: b['stage.page']['rows'].pop()),
        }
        for name, data in cases.items():
            with self.subTest(name), self.assertRaises(WL.LoadError):
                WL.read_snapshot_bytes(data)
        with self.assertRaises(Exception):
            WL.read_snapshot_bytes(b'not gzip')

    def test_shallow_clone_is_refused(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(['git', 'clone', '-q', '--depth', '1', self.repo.root.as_uri(), tmp], check=True,
                           capture_output=True)
            with self.assertRaises(WL.LoadError) as e:
                load.build_snapshot(Path(tmp), 'HEAD', say=lambda *a: None)
            self.assertIn('shallow', str(e.exception))


class MergeHistory(unittest.TestCase):
    """A branch that merges main, where the merge combines both sides' edits to a page, so the page's current
    text exists only in the merge commit. The snapshot succeeds and the page's history ends at the merge,
    attributed to the merge as it stands; merges that took one side's text as it was add no revision."""

    @classmethod
    def setUpClass(cls):
        cls.repo = r = T.base_repo()
        day = load.dt.date.today() + load.dt.timedelta(1)      # after base_repo's commit, dated now
        stamp = lambda n: {'GIT_AUTHOR_DATE': f'{day + load.dt.timedelta(n)}T12:00:00',   # noqa: E731
                           'GIT_COMMITTER_DATE': f'{day + load.dt.timedelta(n)}T12:00:00'}
        lines = T.ALPHA.split('\n')
        r.git('checkout', '-q', '-b', 'topic')
        r.write('alpha', '\n'.join(['Alpha, edited on the branch, links to [[beta]].'] + lines[1:]),
                summary='First.', tags='x, Y, y', topic='topic-page')
        cls.branch_edit = r.commit('Edit alpha on the branch\n\nWritten-by: Branch Model (agent)', date=day)
        r.git('checkout', '-q', 'main')
        r.write('alpha', '\n'.join(lines[:-2] + ['Back to [[topic-page|the topic page]].', '']),
                summary='First.', tags='x, Y, y', topic='topic-page')
        cls.main_edit = r.commit('Edit alpha on main\n\nWritten-by: Main Model (agent)',
                                 date=day + load.dt.timedelta(1))
        r.git('checkout', '-q', 'topic')
        r.git('merge', '-q', '--no-ff', 'main', '-m', 'Merge main into topic', env=stamp(2))
        cls.merge = r.git('rev-parse', 'HEAD').decode().strip()
        r.git('checkout', '-q', 'main')
        r.git('merge', '-q', '--no-ff', 'topic', '-m', 'Merge pull request from topic\n\nReviewed-by: Test Owner',
              env=stamp(3))
        cls.pr_merge = r.git('rev-parse', 'HEAD').decode().strip()

    @classmethod
    def tearDownClass(cls):
        cls.repo.close()

    def history(self, commit, slug='alpha'):
        src = load.parse(self.repo.root, self.repo.git('rev-parse', commit).decode().strip())
        page = next(p for p in src['pages'] if p['slug'] == slug)
        return page, [r for r in src['revisions'] if r['page_uid'] == page['page_uid']]

    def test_the_text_exists_only_in_the_merge(self):
        text = self.repo.git('rev-parse', f'{self.merge}:app/content/wiki/alpha.md')
        for parent in (self.branch_edit, self.main_edit):
            self.assertNotEqual(self.repo.git('rev-parse', f'{parent}:app/content/wiki/alpha.md'), text)

    def test_branch_snapshot_ends_at_the_merge(self):
        head, rows = load.build_snapshot(self.repo.root, 'topic', say=lambda *a: None)
        self.assertEqual(head['git_sha'], self.merge)
        page, history = self.history('topic')
        self.assertEqual(page['head_commit_sha'], self.merge)
        self.assertEqual([r['git_commit_sha'] for r in history][:3], [self.merge, self.main_edit, self.branch_edit])
        newest = history[0]
        self.assertEqual(newest['git_blob_sha'], page['blob'])
        self.assertEqual(newest['source_path'], 'app/content/wiki/alpha.md')
        self.assertEqual(newest['author_name'], 'Test Owner')
        self.assertEqual(newest['commit_message'], 'Merge main into topic')
        self.assertIsNone(newest['written_by'])          # the merge has no trailers: none are invented
        self.assertIsNone(newest['reviewed_by'])
        self.assertEqual(history[1]['written_by'], 'Main Model (agent)')
        T.check_revisions(self, self.repo.root, [(r['git_commit_sha'], r['git_blob_sha'], r['source_path'],
                                                  r['content_sha256']) for r in history])

    def test_merges_that_take_one_side_add_nothing(self):
        """The PR merge into main took the branch's text as it was; main merging into the branch left beta as
        it was on both sides. Neither adds a revision."""
        load.build_snapshot(self.repo.root, 'main', say=lambda *a: None)
        page, history = self.history('main')
        self.assertEqual(page['head_commit_sha'], self.merge)
        self.assertNotIn(self.pr_merge, [r['git_commit_sha'] for r in history])
        _, beta = self.history('main', 'beta')
        self.assertEqual(len(beta), 1)


class BuiltSnapshot(unittest.TestCase):
    """The snapshot the CI build (and the deploy) wrote with `load.py --snapshot`."""

    def setUp(self):
        if not BUILT.is_file():
            if os.environ.get('CI'):
                self.fail(f'{BUILT} was not built')
            self.skipTest(f'no {BUILT.name} (built by `python tools/db/load.py --snapshot {BUILT.relative_to(REPO)}`)')

    def test_built_snapshot(self):
        t0 = time.perf_counter()
        head, rows = WL.read_snapshot(BUILT)
        seconds = time.perf_counter() - t0
        sha = load.git(REPO, 'rev-parse', 'HEAD').decode().strip()
        self.assertEqual(head['git_sha'], sha)
        latest = max(int(p.name[:4]) for p in (HERE / 'migrations').glob('[0-9][0-9][0-9][0-9]_*.sql'))
        self.assertEqual(head['schema_version'], latest)
        self.assertEqual(head['parser_version'], load.parser_version())
        self.assertLessEqual(len(head['parser_version']), 64)    # meta.[load].parser_version is varchar(64)
        pages = [p for s in ('wiki', 'library') for p in (REPO / 'app' / 'content' / s).glob('*.md')]
        self.assertEqual(len(rows['stage.page']), len(pages))
        uids = [r[0] for r in rows['stage.page']]
        self.assertEqual(len(set(uids)), len(uids))
        self.assertTrue(all(r[-1] for r in rows['stage.page']))  # every page has its head commit
        self.assertEqual({r[0] for r in rows['stage.passage']}, set(uids))
        print(f'\n  snapshot: {BUILT.stat().st_size // 1024} KB, {sum(map(len, rows.values()))} rows, '
              f'read in {seconds:.1f} s', file=sys.stderr)


class FakeLock:
    def __init__(self, got=True):
        self.got, self.entered = got, 0

    @contextlib.contextmanager
    def __call__(self, eng, wait_ms):
        self.entered += 1
        yield self.got


class AutoLoadDecisions(unittest.TestCase):
    """autoload() with the database calls stubbed: _state, applock and run."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'snap.json.gz'
        rows = {t: [] for t in WL._STAGE_COLUMNS}
        WL.write_snapshot(self.path, WL.header('a' * 40, 'test parser', 8, rows), rows)
        self.ran = []
        self.lock = FakeLock()
        self.states = [(8, 0, 0)]
        self.refreshed = []
        patches = [mock.patch.object(WL, 'applock', self.lock),
                   mock.patch.object(WL, '_state', side_effect=lambda eng, sha: self.states.pop(0)
                                     if len(self.states) > 1 else self.states[0]),
                   mock.patch.object(WL, 'run', side_effect=self.fake_run)]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self.tmp.cleanup)

    def fake_run(self, eng, sha, pv, source, **kw):
        self.ran.append((sha, pv, source()))
        return {'load_id': 9, 'pages_seen': 0, 'pages_changed': 0, 'pages_retired': 0}

    def auto(self, on_success=None):
        """autoload's result and its warning lines (none allowed unless expect_log)."""
        if not self.expect_log:
            with self.assertNoLogs(WL.log, logging.WARNING):
                return WL.autoload(object(), self.path, on_success=on_success), None
        with self.assertLogs(WL.log, logging.WARNING) as cm:
            result = WL.autoload(object(), self.path, on_success=on_success)
        return result, cm

    expect_log = True

    def test_loads_once_and_refreshes(self):
        (status, detail), cm = self.auto(on_success=lambda: self.refreshed.append(1))
        self.assertEqual(status, 'loaded')
        self.assertEqual([(s, pv) for s, pv, _ in self.ran], [('a' * 40, 'test parser')])
        self.assertEqual(set(self.ran[0][2]), set(WL._STAGE_COLUMNS))   # the rows came from the file
        self.assertEqual(self.refreshed, [1])
        self.assertEqual(len(cm.output), 1)
        self.assertIn('aaaaaaa loaded (load 9', cm.output[0])

    def test_already_loaded_does_nothing_quietly(self):
        self.states = [(8, 1, 0)]
        self.expect_log = False
        (status, _), _ = self.auto(on_success=lambda: self.refreshed.append(1))
        self.assertEqual(status, 'already loaded')
        self.assertEqual((self.ran, self.lock.entered, self.refreshed), ([], 0, []))

    def test_schema_behind_skips(self):
        self.states = [(7, 0, 0)]
        (status, detail), cm = self.auto()
        self.assertEqual(status, 'schema behind')
        self.assertIn('0007', detail)
        self.assertIn('0008', detail)
        self.assertEqual((self.ran, self.lock.entered), ([], 0))
        self.assertEqual(len(cm.output), 1)

    def test_schema_ahead_loads(self):
        self.states = [(9, 0, 0)]
        self.assertEqual(self.auto()[0][0], 'loaded')

    def test_gives_up_after_repeated_failures(self):
        self.states = [(8, 0, WL.MAX_ATTEMPTS)]
        (status, _), cm = self.auto()
        self.assertEqual(status, 'gave up')
        self.assertEqual((self.ran, self.lock.entered), ([], 0))
        self.states = [(8, 0, WL.MAX_ATTEMPTS - 1)]
        self.assertEqual(self.auto()[0][0], 'loaded')

    def test_busy_lock_leaves_it_to_the_holder(self):
        self.lock.got = False
        self.expect_log = False
        (status, _), _ = self.auto(on_success=lambda: self.refreshed.append(1))
        self.assertEqual(status, 'busy')
        self.assertEqual((self.ran, self.lock.entered, self.refreshed), ([], 1, []))

    def test_finished_by_another_worker_while_waiting(self):
        self.states = [(8, 0, 0), (8, 1, 0)]
        self.expect_log = False
        (status, _), _ = self.auto()
        self.assertEqual(status, 'already loaded')
        self.assertEqual((self.ran, self.lock.entered), ([], 1))

    def test_failures_are_one_line_and_never_raise(self):
        def boom(*a, **k):
            raise RuntimeError('injected failure\nsecond line of detail')
        for name, patch in (('run', mock.patch.object(WL, 'run', side_effect=boom)),
                            ('state', mock.patch.object(WL, '_state', side_effect=boom))):
            with self.subTest(name), patch:
                (status, detail), cm = self.auto(on_success=lambda: self.refreshed.append(1))
                # The first question to the database failing means nothing was attempted (retried later).
                self.assertEqual(status, 'failed' if name == 'run' else 'unreachable')
                self.assertEqual(detail, 'RuntimeError: injected failure')
                self.assertEqual(len(cm.output), 1)
                self.assertNotIn('Traceback', cm.output[0])
        self.assertEqual(self.refreshed, [])

    def test_corrupt_or_missing_snapshot(self):
        self.path.write_bytes(b'not gzip at all')
        self.assertEqual(self.auto()[0][0], 'failed')
        self.path.unlink()
        self.assertEqual(self.auto()[0][0], 'failed')

    def test_failed_refresh_does_not_undo_the_load(self):
        def boom():
            raise RuntimeError('refresh failed')
        with self.assertLogs(WL.log, logging.WARNING) as cm:
            status, _ = WL.autoload(object(), self.path, on_success=boom)
        self.assertEqual(status, 'loaded')
        self.assertEqual(len(cm.output), 2)

    def test_unreachable_database(self):
        """A real engine that cannot connect: fails within its login timeout, one line, no exception."""
        class Engine:
            def connect(self):
                raise ConnectionError('login timeout expired')
        with mock.patch.object(WL, '_state', REAL_STATE), self.assertLogs(WL.log, logging.WARNING) as cm:
            status, detail = WL.autoload(Engine(), self.path)
        self.assertEqual((status, detail), ('unreachable', 'ConnectionError: login timeout expired'))
        self.assertEqual(len(cm.output), 1)
        self.assertEqual(self.ran, [])


class Startup(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.path = Path(self.tmp.name) / 'snap.json.gz'
        self.path.write_bytes(b'x')
        WL._started['pid'] = None
        self.addCleanup(WL._started.update, pid=None)

    def start(self, environ, path=None):
        return WL.start_from_settings(path=path or self.path, environ=environ)

    def test_off_unless_setting_app_service_and_snapshot(self):
        url = {WL.SETTING: 'mssql+pyodbc://example'}
        with mock.patch.object(WL, '_background') as bg:
            self.assertIsNone(self.start({}))
            self.assertIsNone(self.start(dict(url)))                         # local run with .env: off
            self.assertIsNone(self.start(dict(url, WEBSITE_SITE_NAME='Omniverse', WAREHOUSE_AUTOLOAD='0')))
            self.assertIsNone(self.start(dict(url, WEBSITE_SITE_NAME='Omniverse'), path=self.path.with_name('none')))
            self.assertIsNone(self.start({'WEBSITE_SITE_NAME': 'Omniverse'}))
            bg.assert_not_called()

    def test_starts_once_per_process_without_blocking(self):
        release = threading.Event()
        calls = []

        def slow(url, path, on_success):
            calls.append((url, path))
            release.wait(10)
        env = {WL.SETTING: 'mssql+pyodbc://example', 'WEBSITE_SITE_NAME': 'Omniverse'}
        with mock.patch.object(WL, '_background', side_effect=slow):
            t0 = time.perf_counter()
            thread = self.start(env)
            self.assertLess(time.perf_counter() - t0, 1.0)
            self.assertTrue(thread.daemon)
            self.assertIsNone(self.start(env))                               # the same process: once
            release.set()
            thread.join(10)
        self.assertEqual(calls, [('mssql+pyodbc://example', self.path)])
        WL._started['pid'] = None
        with mock.patch.object(WL, '_background'):
            self.assertIsNotNone(self.start({WL.SETTING: 'x', 'WAREHOUSE_AUTOLOAD': '1'}))   # forced on locally

    def test_background_never_raises(self):
        with mock.patch.object(WL, 'make_engine', side_effect=RuntimeError('no driver')), \
                self.assertLogs(WL.log, logging.WARNING) as cm:
            WL._background('url', self.path, None)
        self.assertEqual(len(cm.output), 1)

    def test_unreachable_database_is_tried_again_then_left(self):
        results = [('unreachable', 'x'), ('unreachable', 'x'), ('loaded', 'ok'), ('loaded', 'never reached')]
        slept, seen = [], []

        def auto(eng, path, on_success):
            seen.append(1)
            return results[len(seen) - 1]
        with mock.patch.object(WL, 'make_engine', return_value=mock.Mock()), mock.patch.object(WL, 'autoload', auto):
            WL._background('url', self.path, None, delays=(1, 2, 3), sleep=slept.append)
            self.assertEqual((len(seen), slept), (3, [1, 2]))            # stopped at the first answer
            seen.clear(), slept.clear()
            results[:] = [('unreachable', 'x')] * 4
            with self.assertLogs(WL.log, logging.WARNING) as cm:
                WL._background('url', self.path, None, delays=(1, 2, 3), sleep=slept.append)
            self.assertEqual((len(seen), slept), (4, [1, 2, 3]))         # every wait used, then given up
            self.assertIn('stayed unreachable', cm.output[-1])
            for status in ('failed', 'busy', 'gave up', 'schema behind', 'already loaded'):
                seen.clear(), slept.clear()
                results[:] = [(status, None)]
                WL._background('url', self.path, None, delays=(1, 2, 3), sleep=slept.append)
                self.assertEqual((len(seen), slept), (1, []), status)    # only an unreachable database is retried
        self.assertGreaterEqual(sum(WL.RETRY_DELAYS), 600)

    def test_shipped_sha(self):
        env = {WL.SETTING: 'mssql+pyodbc://example', 'WEBSITE_SITE_NAME': 'Omniverse'}
        self.assertIsNone(WL.shipped_sha(self.path, env))                # not a snapshot: no commit, no error
        rows = {t: [] for t in WL._STAGE_COLUMNS}
        WL.write_snapshot(self.path, WL.header('c' * 40, 'test parser', 8, rows), rows)
        self.assertEqual(WL.shipped_sha(self.path, env), 'c' * 40)
        self.assertIsNone(WL.shipped_sha(self.path, {WL.SETTING: 'x'}))  # a local run does not load
        self.assertIsNone(WL.shipped_sha(self.path.with_name('none'), env))

    def test_the_site_starts_it(self):
        """app/routes.py hands the statistics refresh to the load, and the import starts nothing locally."""
        source = (REPO / 'app' / 'routes.py').read_text(encoding='utf-8')
        self.assertIn('warehouse_load.start_from_settings(on_success=warehouse.refresh', source)
        self.assertIn('home_stats.start_from_settings(expect_sha=warehouse_load.shipped_sha())', source)


if __name__ == '__main__':
    unittest.main(verbosity=2)
