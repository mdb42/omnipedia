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
6. The commit-depth watermark (migration 0010; class Watermark): the depth a snapshot carries or is handed, the
   decisions of check_watermark, autoload's final refusals, run()'s refusals before and inside its transaction (no
   row left), the depth of a commit on main and of one that is not, and nothing checked below 0010.
"""
import contextlib
import gzip
import hashlib
import io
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

    def test_the_text_of_a_redacted_page_is_refused(self):
        cols = WL._STAGE_COLUMNS['stage.page']
        page = self.rows['stage.page'][0]
        uid, digest = page[cols.index('page_uid')], page[cols.index('content_sha256')].hex()
        same, gone = WL.without_redacted(self.rows, frozenset())
        self.assertIs(same, self.rows)
        out, gone = WL.without_redacted(self.rows, frozenset([digest]))
        self.assertEqual(gone, [uid])
        row = next(r for r in out['stage.page'] if r[0] == uid)
        self.assertEqual((row[cols.index('title')], row[cols.index('summary')], row[cols.index('word_count')]),
                         (WL.REDACTED_TITLE, None, 0))
        self.assertEqual(len(out['stage.page']), len(self.rows['stage.page']))   # kept: its old rows are deleted
        for t in WL._PAGE_CHILDREN:
            self.assertFalse([r for r in out[t] if r[0] == uid], t)
        self.assertTrue([r for r in self.rows['stage.passage'] if r[0] == uid])   # it had passages
        self.assertEqual(len(out['stage.page_revision']), len(self.rows['stage.page_revision']))
        # Works only the redacted page cited leave with its citations; works others cite stay.
        key = WL._STAGE_COLUMNS['stage.citation'].index('work_key')
        cited = {r[key] for r in out['stage.citation'] if r[key]}
        only = {r[key] for r in self.rows['stage.citation'] if r[key] and r[0] == uid} - cited
        for t in ('stage.work', 'stage.work_author', 'stage.work_url'):
            self.assertEqual({r[0] for r in out[t]}, {r[0] for r in self.rows[t]} & cited, t)
            self.assertFalse({r[0] for r in out[t]} & only, t)
        self.assertEqual({r[0] for r in out['stage.work']}, cited)
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(WL.suppressed_hashes(Path(d) / 'none.json'), (0, frozenset()))
            (Path(d) / 'r.json').write_text('{"format": 1, "version": 1, "hashes": ["' + digest + '"]}')
            self.assertEqual(WL.suppressed_hashes(Path(d) / 'r.json'), (1, {digest}))
            for bad in ('[]', '{"format": 1, "version": 1, "hashes": ["' + digest.upper() + '"]}'):
                (Path(d) / 'bad.json').write_text(bad)
                with self.assertRaises(WL.LoadError):
                    WL.suppressed_hashes(Path(d) / 'bad.json')

    def test_a_snapshot_leaves_redacted_text_out(self):
        cols = WL._STAGE_COLUMNS['stage.page']
        page = self.rows['stage.page'][0]
        uid, digest = page[cols.index('page_uid')], page[cols.index('content_sha256')].hex()
        with tempfile.TemporaryDirectory() as d:
            rec, out = Path(d) / 'suppressed.json', Path(d) / 'snap.json.gz'
            rec.write_text('{"format": 1, "version": 2, "hashes": ["' + digest + '"]}')
            env = {k: v for k, v in os.environ.items() if k not in ('STORE_SAS_URL', 'STORE_DIR')}
            with mock.patch.dict(os.environ, env, clear=True), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(load.main(['--repo', str(self.repo.root), '--snapshot', str(out),
                                            '--suppressed', str(rec)]), 0)
            _, rows = WL.read_snapshot(out)
        self.assertEqual(next(r for r in rows['stage.page'] if r[0] == uid)[cols.index('title')], WL.REDACTED_TITLE)
        self.assertFalse([r for r in rows['stage.passage'] if r[0] == uid])

    def test_a_manual_load_keys_its_suppression_version(self):
        cols = WL._STAGE_COLUMNS['stage.page']
        digest = self.rows['stage.page'][0][cols.index('content_sha256')].hex()
        with tempfile.TemporaryDirectory() as d:
            content = Path(d) / 'app' / 'content'
            content.mkdir(parents=True)
            (content / 'suppressed.json').write_text('{"format": 1, "version": 4, "hashes": ["' + digest + '"]}')
            calls = []

            @contextlib.contextmanager
            def lock(*a):
                yield True
            with mock.patch.object(WL, 'applock', lock), mock.patch.object(WL, 'require_schema', lambda *a: None), \
                    mock.patch.object(WL, 'run', lambda *a, **k: calls.append((a, k))), \
                    mock.patch.dict(os.environ, {}, clear=True):
                load._locked_run(object(), 'c' * 40, 'parser 1', None, False, None, print, repo=Path(d))
            (args, kw), = calls
            self.assertEqual(args[2], WL.keyed('parser 1', 4))
            self.assertEqual(kw['suppressed'], {digest})
            store = Path(d) / 'store'
            (store / 'visibility').mkdir(parents=True)
            (store / 'visibility' / 'suppressed.json').write_text(
                '{"format": 1, "version": 6, "hashes": ["' + 'a' * 64 + '"]}')
            self.assertEqual(load.suppression_record(Path(d), environ={'STORE_DIR': str(store)}),
                             (6, {digest, 'a' * 64}))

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
        self.assertEqual(self.head['schema_version'], WL.MIN_SCHEMA)   # no migrations here: the loader's own
        self.assertEqual(self.head['compatibility_version'], 2)  # the fixture's app/content/COMPATIBILITY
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

    def test_the_snapshot_records_the_commits_compatibility(self):
        r = T.base_repo()
        self.addCleanup(r.close)
        (r.root / 'app' / 'content' / 'COMPATIBILITY').write_text('7\n', encoding='utf-8')
        r.commit('Content for newer code')
        with tempfile.TemporaryDirectory() as d:
            out, rec = Path(d) / 'snap.json.gz', Path(d) / 'none.json'
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(load.main(['--repo', str(r.root), '--snapshot', str(out),
                                            '--suppressed', str(rec)]), 0)
            head = WL.read_header(out)
            self.assertEqual(head['compatibility_version'], 7)
            self.assertIn('compatibility 7', WL.incompatible(head))
            with self.assertRaises(load.LoadError) as e:   # a manual load refuses it too, before any database
                load.load_snapshot(None, out)
            self.assertIn('refused', str(e.exception))
        # The ordinary manual load of the commit too, before it parses or touches a database (eng is None).
        with mock.patch.object(load, '_locked_run', lambda *a, **k: self.fail('loaded')), \
                self.assertRaises(load.LoadError) as e:
            load.load(None, r.root, 'HEAD', quiet=True)
        self.assertIn('needs compatibility 7', str(e.exception))
        # A malformed COMPATIBILITY is a LoadError (the CLI reports it), not a crash.
        (r.root / 'app' / 'content' / 'COMPATIBILITY').write_text('two\n', encoding='utf-8')
        r.commit('Malformed')
        with self.assertRaises(load.LoadError) as e:
            load.load(None, r.root, 'HEAD', quiet=True)
        self.assertIn('cannot be read', str(e.exception))
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(load.main(['--repo', str(r.root), '--snapshot', str(r.root / 'x.json.gz')]), 1)
        self.assertIn('COMPATIBILITY', out.getvalue())
        self.assertIsNone(WL.incompatible({'git_sha': 'a' * 40}))   # written before the field: 1
        self.assertIsNone(WL.incompatible({'compatibility_version': WL.supported_compatibility()}))

    def test_a_compatibility_1_commit_is_not_parsed_from_source(self):
        """Codex review of #376 (#6): content placed by topic:/course: would lose its place silently under the
        tree's parser, so a commit without COMPATIBILITY (1) is refused; its deploy's snapshot still loads."""
        r = T.base_repo()
        self.addCleanup(r.close)
        r.git('rm', '-q', 'app/content/COMPATIBILITY')
        r.commit('Content of compatibility 1')
        with self.assertRaises(load.LoadError) as e:
            load.build_snapshot(r.root, 'HEAD', say=lambda *a: None)
        self.assertIn('no longer reads', str(e.exception))
        with mock.patch.object(load, '_locked_run', lambda *a, **k: self.fail('loaded')), \
                self.assertRaises(load.LoadError):
            load.load(None, r.root, 'HEAD', quiet=True)
        with contextlib.redirect_stdout(io.StringIO()) as out:
            self.assertEqual(load.main(['--repo', str(r.root), '--snapshot', str(r.root / 'x.json.gz')]), 1)
        self.assertIn('compatibility 1', out.getvalue())
        # A snapshot already made of such a commit (header without the field, or 1) still loads.
        rows = {t: [] for t in WL._STAGE_COLUMNS}
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'old.json.gz'
            WL.write_snapshot(path, WL.header('a' * 40, 'old parser', 9, rows), rows)
            calls = []
            with mock.patch.object(load, '_locked_run', lambda *a, **k: calls.append(a)):
                load.load_snapshot(None, path, quiet=True)
            self.assertEqual(len(calls), 1)

    def test_a_redaction_of_a_rewritten_pages_previous_text_refuses_the_new_text(self):
        """Codex review of #376 (#2): the structure commit changed 889 source hashes; a redaction of a page's text as
        it stood before (recorded after the rewrite) still refuses it, through app/content/hash-predecessors.json."""
        r = T.base_repo()
        self.addCleanup(r.close)
        path = r.root / 'app' / 'content' / 'wiki' / 'alpha.md'
        old = hashlib.sha256(path.read_bytes()).hexdigest()
        r.write('alpha', T.ALPHA, summary='First.', tags='x, Y, y', parent='topic-page', order='3')   # a rewrite
        new = hashlib.sha256(path.read_bytes()).hexdigest()
        (r.root / 'app' / 'content' / 'hash-predecessors.json').write_text(
            json.dumps({'format': 1, 'predecessors': {new: old}}), encoding='utf-8')
        r.commit('Structure only')
        head, rows = load.build_snapshot(r.root, 'HEAD', say=lambda *a: None)
        self.assertEqual(head['hash_predecessors'], {new: old})
        self.assertEqual(WL.with_successors({old}, head['hash_predecessors']), {old, new})
        self.assertEqual(WL.with_successors({new}, head['hash_predecessors']), {new})   # never backwards
        self.assertEqual(WL.with_successors({old}, None), {old})
        chain = {'c' * 64: 'b' * 64, 'b' * 64: 'a' * 64, 'a' * 64: 'c' * 64}   # a chain, even a cycle, ends
        self.assertEqual(WL.with_successors({'a' * 64}, chain), set(chain))
        cols = WL._STAGE_COLUMNS['stage.page']
        uid = next(r_[0] for r_ in rows['stage.page'] if r_[cols.index('slug')] == 'alpha')
        with tempfile.TemporaryDirectory() as d:
            rec, out = Path(d) / 'suppressed.json', Path(d) / 'snap.json.gz'
            rec.write_text('{"format": 1, "version": 1, "hashes": ["' + old + '"]}')
            env = {k: v for k, v in os.environ.items() if k not in ('STORE_SAS_URL', 'STORE_DIR')}
            with mock.patch.dict(os.environ, env, clear=True), contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(load.main(['--repo', str(r.root), '--snapshot', str(out),
                                            '--suppressed', str(rec)]), 0)
            snap_head, snap = WL.read_snapshot(out)
            self.assertEqual(snap_head['hash_predecessors'], {new: old})
            self.assertEqual(next(x for x in snap['stage.page'] if x[0] == uid)[cols.index('title')],
                             WL.REDACTED_TITLE)
            self.assertFalse([x for x in snap['stage.passage'] if x[0] == uid])
            # A manual load and a load of the snapshot hand the predecessors to run, which refuses and scrubs both.
            calls = []
            with mock.patch.object(load, '_locked_run', lambda *a, **k: calls.append(k)):
                load.load_snapshot(None, out, quiet=True)
                load.load(None, r.root, 'HEAD', quiet=True)
            self.assertEqual([k['predecessors'] for k in calls], [{new: old}, {new: old}])

    def test_a_commit_without_the_map_is_refused_through_the_deployed_map(self):
        """Codex recheck of #376 (#3): a historical compatibility-2 commit (the structure commit itself) or an older
        snapshot carries no map; the load unites the deployed tree's, so the old hash's redaction still holds."""
        r = T.base_repo()
        self.addCleanup(r.close)
        path = r.root / 'app' / 'content' / 'wiki' / 'alpha.md'
        old = hashlib.sha256(path.read_bytes()).hexdigest()
        r.write('alpha', T.ALPHA, summary='First.', tags='x, Y, y', parent='topic-page', order='3')
        new = hashlib.sha256(path.read_bytes()).hexdigest()
        r.commit('Structure only, before the map existed')
        head, rows = load.build_snapshot(r.root, 'HEAD', say=lambda *a: None)
        self.assertNotIn('hash_predecessors', head)
        with mock.patch.object(WL, 'deployed_predecessors', lambda: {new: old}):
            self.assertEqual(WL.refusal_set({old}, None), {old, new})
            self.assertEqual(WL.refusal_set({old}, {'d' * 64: new}), {old, new, 'd' * 64})   # through both maps
            cols = WL._STAGE_COLUMNS['stage.page']
            uid = next(x[0] for x in rows['stage.page'] if x[cols.index('slug')] == 'alpha')
            with tempfile.TemporaryDirectory() as d:
                rec, out = Path(d) / 'suppressed.json', Path(d) / 'snap.json.gz'
                rec.write_text('{"format": 1, "version": 1, "hashes": ["' + old + '"]}')
                env = {k: v for k, v in os.environ.items() if k not in ('STORE_SAS_URL', 'STORE_DIR')}
                with mock.patch.dict(os.environ, env, clear=True), contextlib.redirect_stdout(io.StringIO()):
                    self.assertEqual(load.main(['--repo', str(r.root), '--snapshot', str(out),
                                                '--suppressed', str(rec)]), 0)
                snap = WL.read_snapshot(out)[1]
            self.assertEqual(next(x for x in snap['stage.page'] if x[0] == uid)[cols.index('title')],
                             WL.REDACTED_TITLE)
        with mock.patch.object(WL, 'deployed_predecessors', lambda: {}):
            self.assertEqual(WL.refusal_set({old}, None), {old})
        # The deployed map is this checkout's file, read strictly.
        deployed = WL.deployed_predecessors()
        self.assertEqual(len(deployed), len(json.loads((REPO / 'app' / 'content' / 'hash-predecessors.json')
                                                       .read_text(encoding='utf-8'))['predecessors']))

    def test_an_explicit_store_is_read_even_with_store_off(self):
        """Codex review of #376 (#1): STORE=off with STORE_DIR set reads the blob record, never the mirror alone."""
        BP = load._app_module('blob_provider')[0]
        with tempfile.TemporaryDirectory() as d:
            blob = Path(d) / 'store' / BP.RECORD
            blob.parent.mkdir(parents=True)
            blob.write_text('{"format": 1, "version": 1, "hashes": ["' + 'ab' * 32 + '"]}')
            repo = Path(d) / 'repo'
            (repo / 'app' / 'content').mkdir(parents=True)
            record = load.suppression_record(repo, environ={'STORE': 'off', 'STORE_DIR': str(Path(d) / 'store')})
            self.assertEqual(record[1], {'ab' * 32})
            self.assertEqual(load.suppression_record(repo, environ={'STORE': 'off'}), (0, frozenset()))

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
                summary='First.', tags='x, Y, y', parent='topic-page')
        cls.branch_edit = r.commit('Edit alpha on the branch\n\nWritten-by: Branch Model (agent)', date=day)
        r.git('checkout', '-q', 'main')
        r.write('alpha', '\n'.join(lines[:-2] + ['Back to [[topic-page|the topic page]].', '']),
                summary='First.', tags='x, Y, y', parent='topic-page')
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


class HistoryCache(unittest.TestCase):
    """The publishing job's cache (load.py --cache, pipeline redesign change 5): a parse that reuses histories cached at
    an earlier commit gives exactly the rows of a parse without a cache, across a merge that combines both sides, a
    merge that takes one side, a move to another directory (a rename the history follows) and an untouched page; a
    cache from a commit that is not an ancestor, or of another parser version, is not used."""

    @classmethod
    def setUpClass(cls):
        cls.repo = r = T.base_repo()
        cls.base = r.git('rev-parse', 'HEAD').decode().strip()
        day = load.dt.date.today() + load.dt.timedelta(1)
        stamp = lambda n: {'GIT_AUTHOR_DATE': f'{day + load.dt.timedelta(n)}T12:00:00',   # noqa: E731
                           'GIT_COMMITTER_DATE': f'{day + load.dt.timedelta(n)}T12:00:00'}
        lines = T.ALPHA.split('\n')
        r.git('checkout', '-q', '-b', 'topic')
        r.write('alpha', '\n'.join(['Alpha, edited on the branch, links to [[beta]].'] + lines[1:]),
                summary='First.', tags='x, Y, y', parent='topic-page')
        r.commit('Edit alpha on the branch', date=day)
        r.git('checkout', '-q', 'main')
        r.write('alpha', '\n'.join(lines[:-2] + ['Back to [[topic-page|the topic page]].', '']),
                summary='First.', tags='x, Y, y', parent='topic-page')
        r.commit('Edit alpha on main', date=day + load.dt.timedelta(1))
        r.git('checkout', '-q', 'topic')
        r.git('merge', '-q', '--no-ff', 'main', '-m', 'Merge main into topic', env=stamp(2))
        r.git('checkout', '-q', 'main')
        r.git('merge', '-q', '--no-ff', 'topic', '-m', 'Merge pull request from topic', env=stamp(3))
        r.move('beta', 'beta', section='library', new_section='wiki')
        r.commit('Move beta to the wiki directory', date=day + load.dt.timedelta(4))
        cls.head = r.git('rev-parse', 'HEAD').decode().strip()
        cls.plain = load.parse(r.root, cls.head)

    @classmethod
    def tearDownClass(cls):
        cls.repo.close()

    def cached(self, base, head=None):
        with tempfile.TemporaryDirectory() as d:
            with contextlib.redirect_stdout(io.StringIO()):
                load.parse(self.repo.root, base, cache=d)            # the cache, made at the base
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    src = load.parse(self.repo.root, head or self.head, cache=d)
            return src, out.getvalue()

    def test_a_parse_from_the_cache_equals_one_without(self):
        src, said = self.cached(self.base)
        self.assertEqual(src, self.plain)
        self.assertRegex(said, r'history: [1-9]\d* pages from the cache, [1-9]\d* read from git')   # some of each
        moved = next(p for p in src['pages'] if p['slug'] == 'beta')
        self.assertEqual(moved['path'], 'app/content/wiki/beta.md')

    def test_a_cache_at_the_same_commit_reads_nothing_from_git(self):
        src, said = self.cached(self.head)
        self.assertEqual(src, self.plain)
        self.assertIn(' 0 read from git', said)

    def test_a_cache_that_is_not_an_ancestor_is_not_used(self):
        topic = self.repo.git('rev-parse', 'topic').decode().strip()
        r = self.repo
        r.git('checkout', '-q', '-b', 'elsewhere', self.base)
        r.write('gamma-side', 'A page only on this branch.', summary='Side.', tags='x', parent='topic-page')
        side = r.commit('A side page')
        r.git('checkout', '-q', 'main')
        self.assertNotEqual(side, topic)
        src, said = self.cached(side)
        self.assertEqual(src, self.plain)
        self.assertIn('history cache: not used', said)
        self.assertIn(' 0 pages from the cache', said)

    def test_a_cache_of_another_parser_version_is_not_used(self):
        with tempfile.TemporaryDirectory() as d:
            with contextlib.redirect_stdout(io.StringIO()):
                load.parse(self.repo.root, self.head, cache=d)
            with mock.patch.object(load, 'parser_version', return_value='another'):
                out = io.StringIO()
                with contextlib.redirect_stdout(out):
                    load.page_histories(self.repo.root, self.head, self.plain['pages'], d)
        self.assertIn(' 0 pages from the cache', out.getvalue())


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
        needed = max(int(p.name[:4]) for p in (HERE / 'migrations').glob('[0-9][0-9][0-9][0-9]_*.sql')
                     if int(p.name[:4]) not in WL.OPTIONAL_SCHEMA)
        self.assertEqual(head['schema_version'], needed)   # 0010 (the watermark) is not waited for
        # The commit depth on main when this checkout has main's line (CI's pull-request merge commit is not on it).
        self.assertEqual(head.get('commit_depth'), load.main_depth(REPO, sha))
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


class ReviewHash(unittest.TestCase):
    """Release 2 of docs/design/tree-migration.md: the review hash is staged for every page and every revision,
    beside the unchanged source hash, and the ledger's review_sha256 column is parsed."""

    @classmethod
    def setUpClass(cls):
        cls.repo = T.base_repo()
        cls.RS = load._app_module('review_status')[0]
        alpha = cls.repo.root / 'app' / 'content' / 'wiki' / 'alpha.md'
        cls.v1 = alpha.read_bytes()
        cls.repo.write('alpha', T.ALPHA, summary='First.', tags='x, Y, y', parent='topic-page', order='2')
        cls.repo.commit('Move alpha in the tree only')
        cls.v2 = alpha.read_bytes()
        rh = cls.RS.review_sha256
        T.write_ledger(cls.repo, [
            '2026-01-02\talpha\tprose-1\tagent:test\tchecks\tpass\tnotes',
            '2026-01-02\talpha\tprose-1\tagent:test\tchecks\tpass\tnotes\t' + load.hashlib.sha256(cls.v1).hexdigest(),
            '2026-01-02\talpha\tprose-1\tagent:test\tchecks\tpass\tnotes\t' + load.hashlib.sha256(cls.v1).hexdigest()
            + '\t' + rh(cls.v1)], header=T.LEDGER_HEADER + '\tcontent_sha256\treview_sha256')
        cls.repo.commit('Ledger')
        cls.head, cls.rows = load.build_snapshot(cls.repo.root, 'HEAD', say=lambda *a: None)

    @classmethod
    def tearDownClass(cls):
        cls.repo.close()

    def col(self, table, name):
        return WL._STAGE_COLUMNS[table].index(name)

    def test_pages_and_revisions_carry_both_hashes(self):
        self.assertNotEqual(self.v1, self.v2)
        self.assertEqual(self.RS.review_sha256(self.v1), self.RS.review_sha256(self.v2))
        page = next(r for r in self.rows['stage.page'] if r[self.col('stage.page', 'slug')] == 'alpha')
        self.assertEqual(page[self.col('stage.page', 'content_sha256')], load.hashlib.sha256(self.v2).digest())
        self.assertEqual(page[self.col('stage.page', 'review_sha256')].hex(), self.RS.review_sha256(self.v2))
        uid = page[self.col('stage.page', 'page_uid')]
        revs = [r for r in self.rows['stage.page_revision'] if r[0] == uid]
        self.assertEqual(len(revs), 2)
        c, h = self.col('stage.page_revision', 'content_sha256'), self.col('stage.page_revision', 'review_sha256')
        self.assertEqual(len({r[c] for r in revs}), 2)          # two source hashes ...
        self.assertEqual({r[h].hex() for r in revs}, {self.RS.review_sha256(self.v1)})   # ... one review hash
        for table in ('stage.page', 'stage.page_revision'):     # every page here has a review hash
            self.assertTrue(all(isinstance(r[self.col(table, 'review_sha256')], bytes) for r in self.rows[table]))

    def test_ledger_rows_of_every_width(self):
        i = self.col('stage.ledger', 'recorded_review_sha256')
        c = self.col('stage.ledger', 'recorded_content_sha256')
        got = [(r[c] is not None, r[i]) for r in self.rows['stage.ledger']]
        self.assertEqual(got, [(False, None), (True, None), (True, bytes.fromhex(self.RS.review_sha256(self.v1)))])

    def test_a_snapshot_round_trips_the_new_columns(self):
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 's.json.gz'
            WL.write_snapshot(path, self.head, self.rows)
            self.assertEqual(WL.read_snapshot(path)[1], self.rows)

    def test_an_older_snapshot_reads_with_null_review_hashes(self):
        """A snapshot written by a loader from before 0009 (without the review hash columns) is read with None in
        their place; the view then compares source hashes."""
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'old.json.gz'
            lines = gzip.decompress(WL.snapshot_bytes(self.head, self.rows)).decode('utf-8').splitlines()
            out = [lines[0]]
            for line in lines[1:]:
                data = json.loads(line)
                drop = [data['columns'].index(c) for c in WL._ADDED_COLUMNS.get(data['table'], ())]
                data['columns'] = [c for i, c in enumerate(data['columns']) if i not in drop]
                data['types'] = {k: v for k, v in data['types'].items() if k in data['columns']}
                data['rows'] = [[v for i, v in enumerate(r) if i not in drop] for r in data['rows']]
                out.append(json.dumps(data))
            path.write_bytes(gzip.compress(('\n'.join(out) + '\n').encode('utf-8')))
            _, rows = WL.read_snapshot(path)
        for table, added in WL._ADDED_COLUMNS.items():
            cols = WL._STAGE_COLUMNS[table]
            for r, new in zip(rows[table], self.rows[table]):
                self.assertEqual([v for c, v in zip(cols, r) if c in added], [None] * len(added))
                self.assertEqual([v for c, v in zip(cols, r) if c not in added],
                                 [v for c, v in zip(cols, new) if c not in added])

    def test_bad_review_hashes_are_refused(self):
        digest = load.hashlib.sha256(self.v1).hexdigest()
        for bad, why in ((digest + '\t' + 'XY' * 32, 'review_sha256'), ('\t' + 'ab' * 32, 'without a content_sha256')):
            T.write_ledger(self.repo, ['2026-01-02\talpha\tprose-1\tagent:test\tchecks\tpass\tnotes\t' + bad],
                           header=T.LEDGER_HEADER + '\tcontent_sha256\treview_sha256')
            self.repo.commit('Bad ledger')
            problems = load.parse_ledger(self.repo.root, 'HEAD')[1]
            self.assertTrue(any(why in p for p in problems), problems)
        T.write_ledger(self.repo, ['2026-01-02\talpha\tprose-1\tagent:test\tchecks\tpass\tnotes\ta\tb\tc'],
                       header=T.LEDGER_HEADER + '\tcontent_sha256\treview_sha256')
        self.repo.commit('Too many fields')
        self.assertIn('10 fields', load.parse_ledger(self.repo.root, 'HEAD')[1][0])


class AutoLoadDecisions(unittest.TestCase):
    """autoload() with the database calls stubbed: _state, applock and run."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.path = Path(self.tmp.name) / 'snap.json.gz'
        rows = {t: [] for t in WL._STAGE_COLUMNS}
        WL.write_snapshot(self.path, WL.header('a' * 40, 'test parser', 9, rows), rows)
        self.ran = []
        self.lock = FakeLock()
        self.states = [(9, 0, 0)]
        self.refreshed = []
        patches = [mock.patch.object(WL, 'applock', self.lock),
                   mock.patch.object(WL, '_state', side_effect=lambda eng, sha, pv=None: self.states.pop(0)
                                     if len(self.states) > 1 else self.states[0]),
                   mock.patch.object(WL, 'run', side_effect=self.fake_run),
                   mock.patch.object(WL, 'suppression_floor', side_effect=lambda eng: self.floor),
                   mock.patch.object(WL, 'watermark_allows', side_effect=self.fake_watermark)]
        self.floor = 0
        self.mark = None          # the database's watermark: None, or (git_sha, depth)
        self.checked = []         # the (sha, depth) the early watermark check saw
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.addCleanup(self.tmp.cleanup)

    def fake_watermark(self, eng, sha, depth, allow_rollback=False):
        self.checked.append((sha, depth))
        conn = mock.Mock()
        conn.execute.return_value.scalar.return_value = WL.WATERMARK_SCHEMA
        conn.execute.return_value.first.return_value = self.mark
        WL.check_watermark(conn, sha, depth, allow_rollback)

    def fake_run(self, eng, sha, pv, source, **kw):
        self.ran.append((sha, pv, source()))
        self.suppressed = kw.get('suppressed')
        self.run_depth = kw.get('commit_depth')
        return {'load_id': 9, 'pages_seen': 0, 'pages_changed': 0, 'pages_retired': 0}

    def auto(self, on_success=None, **kw):
        """autoload's result and its warning lines (none allowed unless expect_log)."""
        if not self.expect_log:
            with self.assertNoLogs(WL.log, logging.WARNING):
                return WL.autoload(object(), self.path, on_success=on_success, **kw), None
        with self.assertLogs(WL.log, logging.WARNING) as cm:
            result = WL.autoload(object(), self.path, on_success=on_success, **kw)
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

    def test_a_redaction_loads_the_commit_again_refusing_the_text(self):
        with self.assertLogs(WL.log, logging.WARNING):
            status, _ = WL.autoload(object(), self.path, suppression=lambda: (3, frozenset(['ab' * 32])))
        self.assertEqual(status, 'loaded')
        self.assertEqual(self.ran[0][1], 'test parser s3')   # keyed by the suppression version too
        self.assertEqual(self.suppressed, {'ab' * 32})
        self.assertEqual(WL.keyed('p' * 70, 12), 'p' * 60 + ' s12')   # still fits varchar(64)
        self.assertEqual(WL.keyed('p', 0), 'p')

    def test_already_loaded_does_nothing_quietly(self):
        self.states = [(9, 1, 0)]
        self.expect_log = False
        (status, _), _ = self.auto(on_success=lambda: self.refreshed.append(1))
        self.assertEqual(status, 'already loaded')
        self.assertEqual((self.ran, self.lock.entered, self.refreshed), ([], 0, []))

    def test_schema_behind_skips(self):
        self.states = [(8, 0, 0)]
        (status, detail), cm = self.auto()
        self.assertEqual(status, 'schema behind')
        self.assertIn('0008', detail)
        self.assertIn('0009', detail)
        self.assertEqual((self.ran, self.lock.entered), ([], 0))
        self.assertEqual(len(cm.output), 1)

    def test_this_loader_needs_its_own_schema_whatever_the_snapshot_says(self):
        """A snapshot of an older commit (header 0008) still needs 0009 from this loader, whose APPLY writes the
        review hash columns (Codex review of #374)."""
        rows = {t: [] for t in WL._STAGE_COLUMNS}
        WL.write_snapshot(self.path, WL.header('a' * 40, 'test parser', 8, rows), rows)
        self.states = [(8, 0, 0)]
        (status, detail), _ = self.auto()
        self.assertEqual(status, 'schema behind')
        self.assertIn('needs 0009', detail)

    def test_an_unreadable_layout_is_refused_before_a_load_is_recorded(self):
        """A table whose columns this loader cannot read is 'unreadable' (final) before run() records a load, so it
        never uses up the failure budget."""
        rows = {t: [] for t in WL._STAGE_COLUMNS}
        good = WL.snapshot_bytes(WL.header('a' * 40, 'test parser', 9, rows), rows)
        lines = gzip.decompress(good).decode('utf-8').splitlines()
        lines = [line.replace('"head_commit_sha"', '"something_else"') for line in lines]
        self.path.write_bytes(gzip.compress(('\n'.join(lines) + '\n').encode('utf-8')))
        (status, detail), _ = self.auto()
        self.assertEqual(status, 'unreadable')
        self.assertIn('stage.page', detail)
        self.assertEqual(self.ran, [])                  # read under the lock, before any load is recorded
        self.assertIn('unreadable', WL.FINAL)

    def test_running_short_of_memory_while_reading_is_retried_not_final(self):
        """2026-12-19: a snapshot read that fails for want of memory (a busy moment, as at startup) is 'failed', which
        the published loads retry, never the final 'unreadable' that would leave the commit unloaded in this process."""
        for target in ('read_header', 'read_snapshot'):
            with mock.patch.object(WL, target, side_effect=MemoryError()):
                (status, _), _ = self.auto()
            self.assertEqual(status, 'failed', target)
            self.assertNotIn(status, WL.FINAL)
        self.assertEqual(self.ran, [])

    def test_a_redaction_arriving_while_waiting_is_applied_not_undone(self):
        """Codex recheck of #374: worker A reads suppression s1 and waits; s2 arrives and worker B loads under it
        (scrubbing the newly redacted page). A, once it holds the lock, reads the record again, finds s2 already
        loaded, and applies nothing: its stale s1 set would bring the redacted text back."""
        records = iter([(1, frozenset(['aa' * 32])), (2, frozenset(['aa' * 32, 'bb' * 32]))])
        loaded = {'test parser s2'}                         # B's load, committed while A waited
        self.expect_log = False
        with mock.patch.object(WL, '_state', side_effect=lambda eng, sha, pv=None: (9, int(pv in loaded), 0)):
            (status, _), _ = self.auto(suppression=lambda: next(records))
        self.assertEqual(status, 'already loaded')
        self.assertEqual(self.ran, [])

    def test_a_load_behind_the_newest_applied_suppression_never_runs(self):
        """A worker whose record is still s1 while a load under s2 succeeded waits; it never applies s1."""
        self.floor = 2
        (status, detail), _ = self.auto(suppression=lambda: (1, frozenset(['aa' * 32])))
        self.assertEqual(status, 'waiting')
        self.assertIn('below 2', detail)
        self.assertEqual(self.ran, [])
        self.assertNotIn('waiting', WL.FINAL)                # tried again once the record catches up

    def test_the_record_is_read_again_under_the_lock(self):
        records = iter([(1, frozenset(['aa' * 32])), (2, frozenset(['aa' * 32, 'bb' * 32]))])
        (status, _), _ = self.auto(suppression=lambda: next(records))
        self.assertEqual(status, 'loaded')
        self.assertEqual(self.ran[0][1], 'test parser s2')
        self.assertEqual(self.suppressed, {'aa' * 32, 'bb' * 32})

    def test_failures_counted_again_for_the_key_read_under_the_lock(self):
        """The key read under the lock (s2) has used up its attempts though the early one (s1) had not: gave up."""
        records = iter([(1, frozenset()), (2, frozenset(['bb' * 32]))])
        with mock.patch.object(WL, '_state', side_effect=lambda eng, sha, pv=None:
                               (9, 0, WL.MAX_ATTEMPTS if pv.endswith(' s2') else 0)):
            (status, _), _ = self.auto(suppression=lambda: next(records))
        self.assertEqual(status, 'gave up')
        self.assertEqual(self.ran, [])

    def test_suppression_version_of(self):
        self.assertEqual(WL.suppression_version_of(WL.keyed('p' * 70, 12)), 12)
        self.assertEqual(WL.suppression_version_of('load abc wiki def bib 123'), 0)
        self.assertEqual(WL.suppression_version_of(None), 0)

    def test_schema_ahead_loads(self):
        self.states = [(10, 0, 0)]
        self.assertEqual(self.auto()[0][0], 'loaded')

    def test_gives_up_after_repeated_failures(self):
        self.states = [(9, 0, WL.MAX_ATTEMPTS)]
        (status, _), cm = self.auto()
        self.assertEqual(status, 'gave up')
        self.assertEqual((self.ran, self.lock.entered), ([], 0))
        self.states = [(9, 0, WL.MAX_ATTEMPTS - 1)]
        self.assertEqual(self.auto()[0][0], 'loaded')

    def test_busy_lock_leaves_it_to_the_holder(self):
        self.lock.got = False
        self.expect_log = False
        (status, _), _ = self.auto(on_success=lambda: self.refreshed.append(1))
        self.assertEqual(status, 'busy')
        self.assertEqual((self.ran, self.lock.entered, self.refreshed), ([], 1, []))

    def test_finished_by_another_worker_while_waiting(self):
        self.states = [(9, 0, 0), (9, 1, 0)]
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
        self.assertEqual(self.auto()[0][0], 'unreadable')   # final: the same file is not tried again
        self.path.unlink()
        self.assertEqual(self.auto()[0][0], 'unreadable')
        self.assertIn('unreadable', WL.FINAL)

    def test_content_needing_newer_code_is_refused(self):
        rows = {t: [] for t in WL._STAGE_COLUMNS}
        head = WL.header('a' * 40, 'test parser', 9, rows, WL.supported_compatibility() + 1)
        WL.write_snapshot(self.path, head, rows)
        (status, detail), cm = self.auto()
        self.assertEqual(status, 'incompatible')
        self.assertIn('needs compatibility', detail)
        self.assertEqual((self.ran, self.lock.entered), ([], 0))
        self.assertEqual(len(cm.output), 1)
        self.assertIn('incompatible', WL.FINAL)   # not retried for the same snapshot; a later deploy loads it

    def test_an_unknown_suppression_record_waits(self):
        def unknown():
            raise WL.SuppressionUnknown('not read yet')
        status, detail = WL.autoload(object(), self.path, suppression=unknown)
        self.assertEqual((status, detail), ('waiting', 'not read yet'))
        self.assertEqual(self.ran, [])
        self.assertIn('waiting', WL.RETRIED)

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


class _Result:
    def __init__(self, value=None, rows=()):
        self.value, self.rows, self.rowcount = value, list(rows), 0

    def scalar(self):
        return self.value

    def first(self):
        return self.rows[0] if self.rows else None

    def __iter__(self):
        return iter(self.rows)


class _Conn:
    """A connection that records its statements and answers the few the load's checks ask."""

    def __init__(self, engine, transaction):
        self.engine, self.transaction = engine, transaction

    def execute(self, clause, params=None):
        sql = str(clause)
        self.engine.log.append((self.transaction, sql))
        if 'SELECT DISTINCT parser_version' in sql:
            return _Result(rows=[(v,) for v in self.engine.succeeded()])
        if 'INSERT INTO meta.[load]' in sql:
            return _Result(41)
        if 'FROM meta.schema_migrations' in sql:
            return _Result(self.engine.schema)
        if 'commit_depth IS NOT NULL' in sql:
            mark = self.engine.mark()
            return _Result(rows=[mark] if mark else [])
        return _Result(0)


class _Engine:
    def __init__(self, succeeded, schema=0, mark=lambda: None):
        self.succeeded, self.log, self.transactions = succeeded, [], 0
        self.schema, self.mark = schema, mark

    @contextlib.contextmanager
    def begin(self):
        self.transactions += 1
        yield _Conn(self, self.transactions)

    @contextlib.contextmanager
    def connect(self):
        yield _Conn(self, 0)


class LockLoss(unittest.TestCase):
    def test_a_load_overtaken_after_its_early_check_changes_nothing(self):
        """Codex's third pass on #374: load A (suppression s1) passes the early floor check; its session lock's
        connection is lost and load B commits under s2; A then takes the write lock. The floor is read again in
        A's reconciling transaction, after write_lock, and A stops there: no SCRUB or APPLY statement runs, and the
        failure is recorded."""
        succeeded = [['load x s1']]                       # what meta.[load] holds as each read happens
        eng = _Engine(lambda: succeeded[0])
        order = []

        def write_lock(conn):
            order.append('write lock')
            succeeded[0] = ['load x s1', 'load x s2']    # B committed while A had no lock

        def boom(*a):
            raise AssertionError('no change may be applied')
        rows = {t: [] for t in WL._STAGE_COLUMNS}
        with mock.patch.object(WL, 'close_abandoned', lambda e: None), \
                mock.patch.object(WL, 'check_authority', lambda c: None), \
                mock.patch.object(WL, 'stage', lambda *a: order.append('stage')), \
                mock.patch.object(WL, 'write_lock', write_lock), \
                mock.patch.object(WL, 'check_still_ours', lambda *a: order.append('still ours')), \
                mock.patch.object(WL, 'check_imports', boom):
            with self.assertRaises(WL.StaleSuppression):
                WL.run(eng, 'a' * 40, 'load x s1', lambda: rows, say=lambda *a: None)
        self.assertEqual(order, ['stage', 'write lock', 'still ours'])
        sqls = [sql for _, sql in eng.log]
        for name, sql in WL.APPLY + WL.SCRUB:
            self.assertNotIn(sql, sqls, name)
        self.assertTrue(any("status = 'failed'" in sql for sql in sqls))
        floor_reads = [t for t, sql in eng.log if 'SELECT DISTINCT parser_version' in sql]
        self.assertEqual(len(floor_reads), 2)            # early (outside a transaction) and in the reconciliation
        self.assertEqual(floor_reads[0], 0)
        reconcile = max(t for t, sql in eng.log if t)   # the transaction the write lock was taken in
        self.assertIn(floor_reads[1], (reconcile - 1, reconcile))   # before the failure is recorded

    def test_the_same_order_without_an_overtaking_load_applies(self):
        eng = _Engine(lambda: ['load x s1'])
        rows = {t: [] for t in WL._STAGE_COLUMNS}
        with mock.patch.object(WL, 'close_abandoned', lambda e: None), \
                mock.patch.object(WL, 'check_authority', lambda c: None), \
                mock.patch.object(WL, 'stage', lambda *a: None), \
                mock.patch.object(WL, 'write_lock', lambda c: None), \
                mock.patch.object(WL, 'check_still_ours', lambda *a: None), \
                mock.patch.object(WL, 'check_imports', lambda *a: None):
            try:
                WL.run(eng, 'a' * 40, 'load x s1', lambda: rows, say=lambda *a: None)
            except Exception:   # noqa: BLE001 - the fake cannot answer the final SELECT; the APPLY ran before it
                pass
        sqls = [sql for _, sql in eng.log]
        self.assertIn(WL.APPLY[0][1], sqls)

    def test_a_failure_never_overwrites_a_committed_success(self):
        """Codex's fourth pass on #374: a commit that reached the server but whose reply was lost raises in the
        client; marking that load failed would lower the suppression floor. The failure update only touches a
        load still 'running'."""
        eng = _Engine(lambda: ['load x s1'])
        rows = {t: [] for t in WL._STAGE_COLUMNS}

        def lost(*a):
            raise ConnectionError('reply lost')
        with mock.patch.object(WL, 'close_abandoned', lambda e: None), \
                mock.patch.object(WL, 'check_authority', lambda c: None), \
                mock.patch.object(WL, 'stage', lambda *a: None), \
                mock.patch.object(WL, 'write_lock', lambda c: None), \
                mock.patch.object(WL, 'check_still_ours', lambda *a: None), \
                mock.patch.object(WL, 'check_imports', lost):
            with self.assertRaises(ConnectionError):
                WL.run(eng, 'a' * 40, 'load x s1', lambda: rows, say=lambda *a: None)
        fails = [sql for _, sql in eng.log if "SET status = 'failed'" in sql]
        self.assertEqual(len(fails), 1)
        self.assertIn("AND status = 'running'", fails[0])


class Watermark(unittest.TestCase):
    """The commit-depth watermark (migration 0010; Codex, #376, finding 3), without a database."""
    A, B = 'a' * 40, 'b' * 40

    def conn(self, mark, schema=WL.WATERMARK_SCHEMA):
        eng = _Engine(lambda: [], schema=schema, mark=lambda: mark)
        return _Conn(eng, 0)

    def test_decisions(self):
        check = WL.check_watermark
        check(self.conn(None), self.A, 3)                               # no load has a depth: anything loads
        check(self.conn(None), self.A, None)
        check(self.conn((self.B, 10)), self.A, 11)                      # newer
        check(self.conn((self.A, 10)), self.A, 10)                      # the same commit: a new suppression version
        check(self.conn((self.A, 10)), self.A, None)                    # the same commit, its depth unknown
        cases = [(self.A, 9, 'older than loaded', 'commit depth 9 is below 10, the loaded commit bbbbbbb'),
                 (self.A, 10, 'not comparable', 'commit depth 10 is that of the loaded commit bbbbbbb, a different '
                                                'commit'),
                 (self.A, None, 'not comparable', 'commit depth unknown; the warehouse holds bbbbbbb at depth 10')]
        for sha, depth, status, detail in cases:
            with self.assertRaises(WL.NotNewer) as e:
                check(self.conn((self.B, 10)), sha, depth)
            self.assertEqual(e.exception.status, status)
            self.assertIn('--allow-rollback', str(e.exception))
            self.assertEqual(WL.safe_detail(status, str(e.exception)), detail)   # what /api/version shows
            check(self.conn((self.B, 10)), sha, depth, allow_rollback=True)   # the explicit rollback loads
        # Below 0010 nothing is checked: the column does not exist, and the load behaves as before.
        check(self.conn((self.B, 10), schema=9), self.A, 1)

    def test_refusals_are_final_and_reported(self):
        for status in ('older than loaded', 'not comparable'):
            self.assertIn(status, WL.FINAL)
            self.assertNotIn(status, WL.RETRIED)
            self.assertTrue(WL.safe_detail(status, 'something else entirely'))   # a fixed phrase, never the text

    def test_the_depth_a_snapshot_carries(self):
        rows = {t: [] for t in WL._STAGE_COLUMNS}
        head = WL.header(self.A, 'p', 9, rows, commit_depth=42)
        self.assertEqual(head['commit_depth'], 42)
        self.assertEqual(WL.snapshot_depth(head, 7), 42)                       # the header's first
        self.assertNotIn('commit_depth', WL.header(self.A, 'p', 9, rows))      # unknown: left out
        old = WL.header(self.A, 'p', 9, rows)
        self.assertEqual(WL.snapshot_depth(old, 7), 7)                         # an older snapshot: the hint
        self.assertIsNone(WL.snapshot_depth(old))
        for bad in (-1, True, '5', 1.5):
            self.assertNotIn('commit_depth', WL.header(self.A, 'p', 9, rows, commit_depth=bad))
            self.assertIsNone(WL.snapshot_depth(old, bad))
        with tempfile.TemporaryDirectory() as d:
            path = Path(d) / 'snap.json.gz'
            WL.write_snapshot(path, head, rows)
            self.assertEqual(WL.read_header(path)['commit_depth'], 42)        # through the file
            depth = Path(d) / '.commit-depth'
            self.assertIsNone(WL.deployed_depth(depth))
            depth.write_text('501\n', encoding='utf-8')
            self.assertEqual(WL.deployed_depth(depth), 501)
            depth.write_text('x', encoding='utf-8')
            self.assertIsNone(WL.deployed_depth(depth))

    def run_with(self, eng, depth, **kw):
        rows = {t: [] for t in WL._STAGE_COLUMNS}
        with mock.patch.object(WL, 'close_abandoned', lambda e: None), \
                mock.patch.object(WL, 'check_authority', lambda c: None), \
                mock.patch.object(WL, 'stage', lambda *a: None), \
                mock.patch.object(WL, 'write_lock', kw.pop('write_lock', lambda c: None)), \
                mock.patch.object(WL, 'check_still_ours', lambda *a: None), \
                mock.patch.object(WL, 'check_imports', lambda *a: None):
            return WL.run(eng, self.A, 'load x', lambda: rows, say=lambda *a: None, commit_depth=depth, **kw)

    def test_run_refuses_an_older_commit_before_recording_anything(self):
        eng = _Engine(lambda: [], schema=WL.WATERMARK_SCHEMA, mark=lambda: (self.B, 10))
        with self.assertRaises(WL.NotNewer):
            self.run_with(eng, 9)
        sqls = [sql for _, sql in eng.log]
        self.assertFalse([q for q in sqls if 'INSERT INTO meta.[load]' in q or "status = 'failed'" in q])

    def test_run_overtaken_inside_its_transaction_leaves_no_row(self):
        """Two loaders, the older finishing second: it passed the early check (nothing loaded yet), then a newer load
        committed while it staged (its session lock lost). Inside its reconciling transaction, after the write lock,
        it reads the watermark again, stops before any change, and deletes its own row: no failed row, no attempt."""
        mark = [None]
        eng = _Engine(lambda: [], schema=WL.WATERMARK_SCHEMA, mark=lambda: mark[0])

        def write_lock(conn):
            mark[0] = (self.B, 10)                    # the newer load committed meanwhile
        with self.assertRaises(WL.NotNewer) as e:
            self.run_with(eng, 9, write_lock=write_lock)
        self.assertEqual(e.exception.status, 'older than loaded')
        sqls = [sql for _, sql in eng.log]
        for name, sql in WL.APPLY + WL.SCRUB:
            self.assertNotIn(sql, sqls, name)
        self.assertFalse([q for q in sqls if "status = 'failed'" in q])
        self.assertTrue([q for q in sqls if q.startswith('DELETE FROM meta.[load]') and "status = 'running'" in q])
        inserts = [q for q in sqls if 'INSERT INTO meta.[load]' in q]
        self.assertEqual(len(inserts), 1)
        self.assertIn('commit_depth', inserts[0])     # 0010: the depth is recorded with the load

    def test_run_below_0010_records_no_depth_and_checks_nothing(self):
        eng = _Engine(lambda: [], schema=9, mark=lambda: (self.B, 10))
        try:
            self.run_with(eng, 1)
        except Exception:   # noqa: BLE001 - the fake cannot answer the final SELECT; the APPLY ran before it
            pass
        sqls = [sql for _, sql in eng.log]
        self.assertIn(WL.APPLY[0][1], sqls)
        self.assertFalse([q for q in sqls if 'commit_depth' in q])

    def test_a_newer_suppression_version_of_the_loaded_commit_loads(self):
        eng = _Engine(lambda: ['load x'], schema=WL.WATERMARK_SCHEMA, mark=lambda: (self.A, 10))
        try:
            rows = {t: [] for t in WL._STAGE_COLUMNS}
            with mock.patch.object(WL, 'close_abandoned', lambda e: None), \
                    mock.patch.object(WL, 'check_authority', lambda c: None), \
                    mock.patch.object(WL, 'stage', lambda *a: None), \
                    mock.patch.object(WL, 'write_lock', lambda c: None), \
                    mock.patch.object(WL, 'check_still_ours', lambda *a: None), \
                    mock.patch.object(WL, 'check_imports', lambda *a: None):
                WL.run(eng, self.A, 'load x s1', lambda: rows, say=lambda *a: None, commit_depth=10)
        except WL.NotNewer:
            self.fail('refused')
        except Exception:   # noqa: BLE001 - the fake cannot answer the final SELECT
            pass
        self.assertIn(WL.APPLY[0][1], [sql for _, sql in eng.log])


class WatermarkAutoLoad(AutoLoadDecisions):
    """autoload() and the watermark: refusals are final, recorded nowhere, and counted as no attempt."""

    def snap(self, **header_kw):
        rows = {t: [] for t in WL._STAGE_COLUMNS}
        WL.write_snapshot(self.path, WL.header('a' * 40, 'test parser', 9, rows, **header_kw), rows)

    def test_an_older_snapshot_is_refused_finally(self):
        self.snap(commit_depth=5)
        self.mark = ('b' * 40, 6)
        (status, detail), cm = self.auto()
        self.assertEqual(status, 'older than loaded')
        self.assertIn('commit depth 5 is below 6', detail)
        self.assertEqual(self.ran, [])
        self.assertIn(status, WL.FINAL)
        self.assertEqual(len(cm.output), 1)

    def test_the_hint_stands_in_for_an_older_header(self):
        self.snap()                                  # written before headers carried a depth
        self.mark = ('b' * 40, 6)
        self.assertEqual(self.auto(depth=5)[0][0], 'older than loaded')
        self.assertEqual(self.checked[-1], ('a' * 40, 5))
        self.assertEqual(self.auto(depth=7)[0][0], 'loaded')
        self.assertEqual(self.run_depth, 7)          # the load records the depth it was compared by
        self.snap(commit_depth=8)
        self.assertEqual(self.auto(depth=7)[0][0], 'loaded')
        self.assertEqual(self.run_depth, 8)          # the header wins over the hint

    def test_same_depth_another_commit_and_unknown_depth_are_not_comparable(self):
        self.snap(commit_depth=6)
        self.mark = ('b' * 40, 6)
        self.assertEqual(self.auto()[0][0], 'not comparable')
        self.snap()
        self.assertEqual(self.auto()[0][0], 'not comparable')
        self.assertEqual(self.ran, [])

    def test_a_refused_load_in_run_is_final_too(self):
        """Refused inside run() (overtaken while it staged): the same final status, not 'failed'."""
        self.snap(commit_depth=5)

        def overtaken(*a, **k):
            raise WL.NotNewer('older than loaded', 'commit depth 5 is below 6, the loaded commit bbbbbbb (x)')
        with mock.patch.object(WL, 'run', side_effect=overtaken):
            (status, detail), _ = self.auto()
        self.assertEqual(status, 'older than loaded')

    def test_published_loads_pass_the_depth_and_stop_on_a_refusal(self):
        saved = dict(WL._settings), dict(WL._published)
        self.addCleanup(WL._settings.update, saved[0])
        self.addCleanup(WL._published.update, saved[1])
        WL._settings.update(url='mssql+pyodbc://example', on_success=None, suppression=None)
        WL._published.update(done=None, thread=None, retry=None, path=None)
        seen = []

        def auto(*a, **k):
            seen.append(k.get('depth'))
            return 'older than loaded', 'commit depth 5 is below 6, the loaded commit bbbbbbb (x)'
        with mock.patch.object(WL, 'make_engine', return_value=mock.Mock()), \
                mock.patch.object(WL, 'autoload', side_effect=auto):
            WL.apply_published(self.path, ('ab' * 32, 0), depth=5).join()
            self.assertIsNone(WL.apply_published(self.path, ('ab' * 32, 0), depth=5))   # final for this key
        self.assertEqual(seen, [5])
        self.assertEqual(WL._published['retry'], None)


class MainDepth(unittest.TestCase):
    """tools/db/load.py, main_depth: the first-parent depth of a commit on main, as the deploy and the publisher count
    it; None for a branch commit, merged or not."""

    @classmethod
    def setUpClass(cls):
        cls.repo = r = T.base_repo()
        cls.first = r.git('rev-parse', 'HEAD').decode().strip()
        day = load.dt.date.today() + load.dt.timedelta(1)      # after base_repo's commit, dated now
        r.git('checkout', '-q', '-b', 'topic')
        r.write('gamma', 'A new page.\n')
        cls.branch1 = r.commit('Branch edit 1', date=day)
        r.write('gamma', 'A new page, edited.\n')
        cls.branch2 = r.commit('Branch edit 2', date=day + load.dt.timedelta(1))
        r.git('checkout', '-q', 'main')
        stamp = f'{day + load.dt.timedelta(2)}T12:00:00'
        r.git('merge', '-q', '--no-ff', 'topic', '-m', 'Merge topic',
              env={'GIT_AUTHOR_DATE': stamp, 'GIT_COMMITTER_DATE': stamp})
        cls.merge = r.git('rev-parse', 'HEAD').decode().strip()

    @classmethod
    def tearDownClass(cls):
        cls.repo.close()

    def test_depths(self):
        root = self.repo.root
        self.assertEqual(load.main_depth(root, self.first), 1)
        self.assertEqual(load.main_depth(root, self.merge), 2)
        count = int(load.git(root, 'rev-list', '--count', '--first-parent', self.merge).decode())
        self.assertEqual(load.main_depth(root, self.merge), count)   # the deploy's .commit-depth
        # The branch's commits would count 2 and 3 (more than the merge that brings them): never compared.
        self.assertIsNone(load.main_depth(root, self.branch1))
        self.assertIsNone(load.main_depth(root, self.branch2))
        self.assertIsNone(load.main_depth(root, 'f' * 40))

    def test_the_snapshot_header_carries_it(self):
        head, _ = load.build_snapshot(self.repo.root, self.merge, say=lambda *a: None)
        self.assertEqual(head['commit_depth'], 2)
        head, _ = load.build_snapshot(self.repo.root, self.branch2, say=lambda *a: None)
        self.assertNotIn('commit_depth', head)

    def test_0010_is_not_a_schema_the_snapshot_waits_for(self):
        """A deploy before 0010 is applied still loads (as before): the snapshot needs 0009; a later migration counts."""
        r = T.Repo()
        self.addCleanup(r.close)
        mig = r.root / 'tools' / 'db' / 'migrations'
        mig.mkdir(parents=True)
        for name in ('0009_review_hash.sql', '0010_load_commit_depth.sql'):
            (mig / name).write_text('-- x\n', encoding='utf-8')
        r.commit('Migrations', lock=False)
        self.assertEqual(load.schema_version(r.root, 'HEAD'), 9)
        (mig / '0011_later.sql').write_text('-- x\n', encoding='utf-8')
        r.commit('A later migration', lock=False)
        self.assertEqual(load.schema_version(r.root, 'HEAD'), 11)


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

        def slow(url, path, on_success, **kw):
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

        def auto(eng, path, on_success, **kw):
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
            seen.clear(), slept.clear()
            results[:] = [('waiting', 'suppression version 1 is below 2')] * 4
            with self.assertLogs(WL.log, logging.WARNING) as cm:
                WL._background('url', self.path, None, delays=(1, 2, 3), sleep=slept.append)
            self.assertEqual((len(seen), slept), (4, [1, 2, 3]))
            self.assertNotIn('unreachable', cm.output[-1])                 # the real outcome, not a guess
            self.assertIn('still waiting (suppression version 1 is below 2)', cm.output[-1])
            for status in ('failed', 'busy', 'gave up', 'schema behind', 'already loaded', 'incompatible'):
                seen.clear(), slept.clear()
                results[:] = [(status, None)]
                WL._background('url', self.path, None, delays=(1, 2, 3), sleep=slept.append)
                self.assertEqual((len(seen), slept), (1, []), status)    # only an unreachable database is retried
        self.assertGreaterEqual(sum(WL.RETRY_DELAYS), 600)

    def test_configured_without_a_snapshot_and_deferred(self):
        env = {WL.SETTING: 'mssql+pyodbc://example', 'WEBSITE_SITE_NAME': 'Omniverse'}
        saved = dict(WL._settings)
        self.addCleanup(WL._settings.update, saved)
        with mock.patch.object(WL, '_background') as bg:
            self.assertIsNone(self.start(env, path=self.path.with_name('none')))
            self.assertEqual(WL._settings['url'], env[WL.SETTING])   # published snapshots still load
            WL._settings['url'] = None
            self.assertIsNone(WL.start_from_settings(path=self.path, environ=env, defer=True))
            self.assertEqual(WL._settings['url'], env[WL.SETTING])
            bg.assert_not_called()

    def test_published_loads_back_off_and_stop_when_final(self):
        saved = dict(WL._settings), dict(WL._published)
        self.addCleanup(WL._settings.update, saved[0])
        self.addCleanup(WL._published.update, saved[1])
        WL._settings.update(url='mssql+pyodbc://example', on_success=None, suppression=None)
        WL._published.update(done=None, thread=None, retry=None, path=None)
        outcomes, clock = ['unreachable', 'unreachable', 'loaded'], [1000.0]
        now = lambda: clock[0]
        with mock.patch.object(WL, 'make_engine', return_value=mock.Mock()), \
                mock.patch.object(WL, 'autoload', side_effect=lambda *a, **k: (outcomes.pop(0), None)):
            WL.apply_published(self.path, 'k', now=now).join()
            self.assertEqual(WL._published['retry'][1:], (1030.0, 30))
            self.assertIsNone(WL.apply_published(self.path, 'k', now=now))      # backing off
            clock[0] = 1031.0
            WL.apply_published(self.path, 'k', now=now).join()
            self.assertEqual(WL._published['retry'][1:], (1091.0, 60))        # doubled
            clock[0] = 1100.0
            WL.apply_published(self.path, 'k', now=now).join()
            self.assertEqual((WL._published['done'], WL._published['retry']), ('k', None))
            self.assertIsNone(WL.apply_published(self.path, 'k', now=now))      # final for this key
            self.assertIsNone(WL.busy_with())

    def reset_view(self):
        saved = dict(WL._settings), dict(WL._published), WL._view
        self.addCleanup(WL._settings.update, saved[0])
        self.addCleanup(WL._published.update, saved[1])
        self.addCleanup(setattr, WL, '_view', saved[2])
        WL._settings.update(url=None, on_success=None, suppression=None)
        WL._published.update(done=None, thread=None, retry=None, path=None)
        WL._note(path=None, handoff=None, last=None, running=None, retry=None)

    def test_status_of_published_loads(self):
        """/api/version's `warehouse`: nothing but `configured` when this process does not load; then the last outcome
        with its snapshot's commit, the retry, and why a hand-off started nothing."""
        self.reset_view()
        self.assertEqual(WL.status(), {'configured': False})
        rows = {t: [] for t in WL._STAGE_COLUMNS}
        WL.write_snapshot(self.path, WL.header('c' * 40, 'test parser', 9, rows), rows)
        env = {WL.SETTING: 'mssql+pyodbc://example', 'WEBSITE_SITE_NAME': 'Omniverse'}
        self.assertIsNone(WL.start_from_settings(path=self.path, environ=env, defer=True))
        self.assertEqual(WL.status(), {'configured': True, 'path': 'store', 'handoff': None, 'last': None,
                                       'running': None, 'retry': None})
        outcomes, clock = [('unreachable', 'OperationalError: whatever'), ('loaded', 'load 7: 3 pages, 1 changed, '
                                                                          '0 retired in 12 s')], [1000.0]
        key = ('ab' * 32, 2)
        with mock.patch.object(WL, 'make_engine', return_value=mock.Mock()), \
                mock.patch.object(WL, 'autoload', side_effect=lambda *a, **k: outcomes.pop(0)):
            WL.apply_published(self.path, key, now=lambda: clock[0]).join()
            st = WL.status()
            self.assertEqual(st['last']['status'], 'unreachable')
            self.assertEqual(st['last']['detail'], 'OperationalError: the database did not answer')
            self.assertEqual((st['last']['commit'], st['last']['key']), ('c' * 40, 'abababababab s2'))
            self.assertRegex(st['last']['at'], r'^\d{4}-\d\d-\d\dT\d\d:\d\d:\d\dZ$')
            self.assertEqual(st['retry'], {'key': 'abababababab s2', 'next_at': '1970-01-01T00:17:10Z', 'delay_s': 30})
            self.assertIsNone(st['running'])
            self.assertIsNone(WL.apply_published(self.path, key, now=lambda: clock[0]))
            self.assertEqual((WL.status()['handoff']['reason'], WL.status()['handoff']['snapshot']),
                             ('backing off', 'published'))
            clock[0] = 1031.0
            WL.apply_published(self.path, key, now=lambda: clock[0]).join()
        st = WL.status()
        self.assertEqual((st['last']['status'], st['last']['detail'], st['retry'], st['handoff']),
                         ('loaded', 'load 7: 3 pages, 1 changed, 0 retired in 12 s', None, None))
        self.assertIsNone(WL.apply_published(self.path, key))
        since = WL.status()['handoff']['since']
        self.assertEqual(WL.status()['handoff']['reason'], 'already done')
        WL.apply_published(self.path, key)
        self.assertEqual(WL.status()['handoff']['since'], since)   # the same reason in a row keeps its time
        json.dumps(WL.status())

    def test_status_of_the_startup_thread(self):
        self.reset_view()
        WL._settings['url'] = 'x'
        WL._note(path='startup')
        seen = []

        def auto(eng, path, on_success, **kw):
            seen.append(dict(WL.status()['running'] or {}))
            return ('waiting', 'the blob suppression record has not been read') if len(seen) == 1 else \
                ('already loaded', None)
        retries = []
        with mock.patch.object(WL, 'make_engine', return_value=mock.Mock()), mock.patch.object(WL, 'autoload', auto):
            WL._background('url', self.path, None, delays=(5,),
                           sleep=lambda d: retries.append(WL.status()['retry']['delay_s']))
        self.assertEqual([r.get('key') for r in seen], ['startup', 'startup'])
        self.assertEqual(retries, [5])
        st = WL.status()
        self.assertEqual((st['last']['status'], st['last']['detail'], st['running'], st['retry']),
                         ('already loaded', None, None, None))
        with mock.patch.object(WL, 'make_engine', side_effect=RuntimeError('no driver')), \
                self.assertLogs(WL.log, logging.WARNING):
            WL._background('url', self.path, None, delays=())
        self.assertEqual((WL.status()['last']['status'], WL.status()['last']['detail']),
                         ('failed', 'RuntimeError: no database engine'))

    def test_status_never_carries_connection_details(self):
        """Exception text (a driver's message may name the server, database and user, or a SAS URL) never reaches
        /api/version: only the exception's class and a fixed phrase."""
        self.reset_view()
        secret = ('Driver={ODBC Driver 18};Server=tcp:secret-server.database.windows.net,1433;Database=secretdb;'
                  'Uid=secretuser;Pwd=hunter2; https://acct.blob.core.windows.net/store?sv=2024&sig=SECRETSIG')
        rows = {t: [] for t in WL._STAGE_COLUMNS}
        WL.write_snapshot(self.path, WL.header('c' * 40, 'test parser', 9, rows), rows)
        WL._settings['url'] = 'mssql+pyodbc://secretuser:hunter2@secret-server/secretdb'

        class Boom(Exception):
            pass

        class Engine:
            def connect(self):
                raise Boom(secret)

            def dispose(self):
                pass
        checks = []
        with mock.patch.object(WL, 'make_engine', return_value=Engine()), self.assertLogs(WL.log, logging.WARNING):
            WL.apply_published(self.path, ('cd' * 32, 0)).join()   # the real autoload: the database "unreachable"
        checks.append(WL.status())
        self.assertEqual(checks[-1]['last']['detail'], 'Boom: the database did not answer')
        WL._published.update(retry=None)
        with mock.patch.object(WL, 'make_engine', side_effect=RuntimeError(secret)), \
                self.assertLogs(WL.log, logging.WARNING):
            WL.apply_published(self.path, ('cd' * 32, 0)).join()
        checks.append(WL.status())
        self.assertEqual(checks[-1]['last']['detail'], 'RuntimeError: no database engine')
        WL.note_handoff('error', 'published', error=secret)   # not a class name: dropped
        WL.note_handoff(secret)                               # not a reason: 'error'
        checks.append(WL.status())
        for status in ('failed', 'unreadable', 'unreachable', 'loaded', 'schema behind', 'gave up', 'waiting',
                       'incompatible'):
            for detail in (secret, f'OperationalError: {secret}', f'{secret}: x', 'load 1: ' + secret):
                d = WL.safe_detail(status, detail)
                checks.append(d)
                self.assertLessEqual(len(d or ''), WL.DETAIL_MAX)
        text = json.dumps(checks)
        for word in ('secret', 'hunter2', 'SECRETSIG', 'blob.core', 'Uid', 'Server=', 'mssql'):
            self.assertNotIn(word, text)
        self.assertEqual(WL.safe_detail('schema behind', 'the database has migrations up to 0008, the snapshot '
                                        'needs 0009; apply them with tools/db/migrate.py, then load'),
                         'database schema 0008, snapshot needs 0009')
        self.assertEqual(WL.safe_detail('gave up', '3 failed or unfinished loads of this commit; load it with '
                                        'tools/db/load.py'), '3 failed or unfinished loads of this commit')
        self.assertEqual(WL.safe_detail('incompatible', 'its content needs compatibility 3, this code supports 2'),
                         'needs compatibility 3, this code supports 2')
        self.assertIsNone(WL.safe_detail('already loaded', None))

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
        self.assertIn('defer=_store is not None', source)   # with a store, reconciliation chooses the snapshot
        self.assertIn('home_stats.start_from_settings(expect_sha=warehouse_load.shipped_sha())', source)


if __name__ == '__main__':
    unittest.main(verbosity=2)
