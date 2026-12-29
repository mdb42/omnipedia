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
from app import suppression as S  # noqa: E402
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


class SuppressionRecord(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.store = BP.DirStore(self.dir / 'store')

    def test_added_hashes_make_a_new_version_and_never_overwrite(self):
        h1, h2, h3 = (hashlib.sha256(x).hexdigest() for x in (b'1', b'2', b'3'))
        self.assertEqual(BP.read_record(self.store), (None, None))
        self.assertEqual(BP.add_to_record(self.store, [h1]), (1, {h1}))
        self.assertEqual(BP.add_to_record(self.store, [h1]), (1, {h1}))   # already held: no new version
        # Another writer moves it between this one's read and write: the conditional write retries as a union.
        real_put, moved = self.store.put, []

        def racing_put(name, data, **k):
            if name == BP.RECORD and not moved:
                moved.append(1)
                real_put(name, S.to_bytes((2, frozenset([h1, h2]))))
            return real_put(name, data, **k)
        self.store.put = racing_put
        self.assertEqual(BP.add_to_record(self.store, [h3]), (3, {h1, h2, h3}))
        self.assertEqual(BP.read_record(self.store)[0], (3, {h1, h2, h3}))
        with self.assertRaises(ValueError):
            BP.add_to_record(self.store, ['nothex'])
        (self.dir / 'store' / BP.RECORD).write_text('{"format": 1, "version": "x"}')
        with self.assertRaises(ValueError):   # malformed: fail closed
            BP.read_record(self.store)

    def test_merge_restores_either_copy(self):
        h1, h2 = (hashlib.sha256(x).hexdigest() for x in (b'1', b'2'))
        self.assertEqual(BP.merge_record(self.store, (0, frozenset())), (0, set()))
        self.assertFalse((self.dir / 'store' / BP.RECORD).exists())   # nothing to record
        self.assertEqual(BP.merge_record(self.store, (2, frozenset([h1]))), (2, {h1}))   # the blob was lost
        self.assertEqual(BP.merge_record(self.store, (1, frozenset([h2]))), (3, {h1, h2}))

    def publisher(self):
        return subprocess.run([sys.executable, str(ROOT / 'tools/storage/publish.py'), '--store-dir',
                               str(self.dir / 'store'), '--skip-dates', '--skip-warehouse'], capture_output=True,
                              text=True, cwd=str(ROOT))

    def test_the_publisher_publishes_the_union_with_the_blob_record(self):
        """A redaction recorded in the blob, not yet mirrored in git, reaches the published manifest when the published
        commit is published again; any other commit is refused until the fix commit removes the text."""
        page = next(iter(sorted(M.page_sources(ROOT))))
        digest = M.sha256(M._bytes(page[2]))
        BP.add_to_record(self.store, [digest])
        r = self.publisher()   # no pointer yet: a new commit, refused
        self.assertEqual(r.returncode, 4, r.stderr[-1000:])
        self.assertIn('redacted text', r.stderr)
        self.assertIn(page[1], r.stderr)
        self.assertIsNone(BP.read_pointer(self.store)[0])
        head = subprocess.run(['git', 'rev-parse', 'HEAD'], capture_output=True, text=True,
                              cwd=str(ROOT)).stdout.strip()
        BP.publish(self.store, {}, {'format': 1, 'pages': [], 'suppression': 0}, head, log=lambda m: None)
        r = self.publisher()   # the published commit again
        self.assertEqual(r.returncode, 0, r.stderr[-1000:])
        pub = BP.read_published(self.store, BP.read_pointer(self.store)[0])
        self.assertEqual(pub['manifest']['suppression'], 1)
        status = {p['slug']: p['publication_status'] for p in pub['manifest']['pages']}
        self.assertEqual(status[page[1]], 'redacted')
        rec = self.store.get('objects/' + pub['files']['app/content/suppressed.json'])[0]
        self.assertEqual(S.parse(rec), (1, {digest}))

    def test_a_redaction_of_a_rewritten_pages_previous_text_is_refused(self):
        """Codex review of #376: a redaction of a page's text before the structure commit, recorded after it, holds
        through app/content/hash-predecessors.json in the publisher's gate, its recheck and unfixed_redactions."""
        page = next((p for p in M.build_manifest()['pages'] if p.get('predecessor_sha256')), None)
        if page is None:
            self.skipTest('no rewritten page in this tree')
        old = page['predecessor_sha256'][0]
        BP.add_to_record(self.store, [old])
        r = self.publisher()
        self.assertEqual(r.returncode, 4, r.stderr[-1000:])
        self.assertIn('redacted text', r.stderr)
        self.assertIn(page['slug'], r.stderr)
        self.assertIsNone(BP.read_pointer(self.store)[0])
        publish = self.load_publish()
        self.assertEqual(publish.unfixed_redactions(self.store), [(page['slug'], page['source_sha256'])])
        pages = [(page['slug'], page['source_sha256'])]
        self.assertEqual(publish.redacted((1, frozenset([old])), pages), [])   # without the predecessors: missed
        pred = S.load_predecessors(ROOT)
        self.assertEqual(publish.redacted((1, frozenset([old])), pages, pred), pages)
        check = publish.recheck_record(self.store, (0, frozenset()), pages, COMMIT_A, pred)
        with self.assertRaises(publish.RedactedMeanwhile):
            check(None)

    def load_publish(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location('publish', ROOT / 'tools' / 'storage' / 'publish.py')
        publish = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(publish)
        return publish

    def store_contents(self):
        return {p.relative_to(self.dir).as_posix(): p.read_bytes()
                for p in sorted((self.dir / 'store').rglob('*')) if p.is_file()}

    def test_a_tree_that_breaks_the_rules_is_refused_before_anything_is_written(self):
        import contextlib
        import io
        from unittest import mock
        from app import lastmod
        from app import tree_rules
        publish = self.load_publish()
        BP.add_to_record(self.store, [hashlib.sha256(b'x').hexdigest()])
        before = self.store_contents()
        err, puts = io.StringIO(), []
        real_put = BP.DirStore.put

        def put(store, *a, **k):
            puts.append(a[0])
            return real_put(store, *a, **k)
        with mock.patch.object(tree_rules, 'check_tree', lambda *a, **k: ['x: its parent \'y\' does not exist']), \
                mock.patch.object(BP.DirStore, 'put', put), \
                mock.patch.object(lastmod, 'build', lambda *a, **k: self.fail('dates written')), \
                contextlib.redirect_stderr(err):
            code = publish.main(['--store-dir', str(self.dir / 'store'), '--skip-warehouse'])   # dates not skipped
        self.assertEqual(code, 4)
        self.assertIn('refused: tree: x:', err.getvalue())
        self.assertEqual(puts, [])
        self.assertEqual(self.store_contents(), before)

    def test_a_redaction_recorded_during_the_run_stops_the_pointer(self):
        """The record is read again just before the pointer moves (and on every retry after a conflict)."""
        import contextlib
        import io
        from unittest import mock
        publish = self.load_publish()
        page = next(iter(sorted(M.page_sources(ROOT))))
        digest = M.sha256(M._bytes(page[2]))
        real = BP.publish

        def redacted_meanwhile(store, *a, **k):   # the redact workflow runs while the objects upload
            BP.add_to_record(store, [digest])
            return real(store, *a, **k)
        err = io.StringIO()
        with mock.patch.object(BP, 'publish', redacted_meanwhile), contextlib.redirect_stderr(err):
            code = publish.main(['--store-dir', str(self.dir / 'store'), '--skip-dates', '--skip-warehouse'])
        self.assertEqual(code, 4, err.getvalue()[-500:])
        self.assertIn('redacted during the run', err.getvalue())
        self.assertIn(page[1], err.getvalue())
        self.assertIsNone(BP.read_pointer(self.store)[0])   # the pointer never moved
        # The hook itself: the pointer's own commit may be published again (the record reaches its manifest).
        check = publish.recheck_record(self.store, (0, frozenset()), [(page[1], digest)], COMMIT_A)
        check({'git_commit': COMMIT_A})
        with self.assertRaises(publish.RedactedMeanwhile):
            check({'git_commit': COMMIT_B})
        with self.assertRaises(publish.RedactedMeanwhile):
            check(None)

    def test_the_manifest_hashes_are_the_uploaded_bytes(self):
        """A page that changed between the manifest and the upload is not published under the other text's hash."""
        import contextlib
        import io
        from unittest import mock
        publish = self.load_publish()
        real = BP.tree_files

        def changed(tree, extra=()):
            files = real(tree, extra)
            path = next(p for p in sorted(files) if p.startswith('app/content/library/'))
            files[path] += b'\nchanged after the manifest\n'
            return files
        err = io.StringIO()
        with mock.patch.object(BP, 'tree_files', changed), contextlib.redirect_stderr(err):
            code = publish.main(['--store-dir', str(self.dir / 'store'), '--skip-dates', '--skip-warehouse'])
        self.assertEqual(code, 5, err.getvalue()[-500:])
        self.assertIn('changed during the run', err.getvalue())
        self.assertIsNone(BP.read_pointer(self.store)[0])

    def test_unfixed_redactions_unite_the_mirror_and_the_blob_record(self):
        """The suppression gate a mechanical edit of every page calls first (docs/design/tree-migration.md)."""
        publish = self.load_publish()
        saved = S.RECORD
        S.RECORD = self.dir / 'suppressed.json'   # the git mirror, here empty
        self.addCleanup(setattr, S, 'RECORD', saved)
        self.assertEqual(publish.unfixed_redactions(self.store), [])
        pages = sorted(M.page_sources(ROOT))
        first, second = (M.sha256(M._bytes(p[2])) for p in pages[:2])
        S.RECORD.write_bytes(S.to_bytes((1, frozenset([first]))))
        self.assertEqual(publish.unfixed_redactions(), [(pages[0][1], first)])
        BP.add_to_record(self.store, [second, hashlib.sha256(b'fixed already').hexdigest()])
        self.assertEqual(publish.unfixed_redactions(self.store), [(pages[0][1], first), (pages[1][1], second)])
        self.assertEqual(BP.read_record(self.store)[0][1], {second, hashlib.sha256(b'fixed already').hexdigest()})
        (self.dir / 'store' / BP.RECORD).write_text('{"format": 1, "version": "x"}')
        with self.assertRaises(ValueError):   # unreadable: refused, never taken as nothing redacted
            publish.unfixed_redactions(self.store)

    def test_an_unreadable_page_is_never_taken_as_unredacted(self):
        publish = self.load_publish()
        with self.assertRaises(ValueError):   # a manifest page without a hash
            publish.redacted((0, frozenset()), [('lost', None)])
        tree = self.dir / 'tree'
        (tree / 'app' / 'content' / 'wiki' / 'unreadable.md').mkdir(parents=True)   # matches *.md, cannot be read
        with self.assertRaises(OSError):
            publish.unfixed_redactions(root=tree)

    def test_the_same_commit_is_published_again_when_only_the_record_changed(self):
        man = {'format': 1, 'pages': [], 'suppression': 0}
        BP.publish(self.store, {}, man, COMMIT_A, log=lambda m: None)
        self.assertEqual(BP.publish(self.store, {}, man, COMMIT_A, log=lambda m: None), 'unchanged')
        self.assertEqual(BP.publish(self.store, {}, {**man, 'suppression': 1}, COMMIT_A,
                                    is_ancestor=lambda a, b: self.fail('ancestry'), log=lambda m: None), 'published')
        ptr = BP.read_pointer(self.store)[0]
        self.assertEqual((ptr['git_commit'], ptr['state_version']), (COMMIT_A, 2))

    def test_a_missing_warehouse_snapshot_is_added_and_never_dropped(self):
        man = {'format': 1, 'pages': [], 'suppression': 0}
        quiet = {'log': lambda m: None}
        BP.publish(self.store, {}, man, COMMIT_A, **quiet)                     # the parse failed: no snapshot
        self.assertIsNone(BP.read_pointer(self.store)[0]['warehouse_sha256'])
        self.assertEqual(BP.publish(self.store, {}, man, COMMIT_A, **quiet), 'unchanged')
        self.assertEqual(BP.publish(self.store, {}, man, COMMIT_A, warehouse=b'snap', **quiet), 'published')
        ptr = BP.read_pointer(self.store)[0]
        self.assertEqual(ptr['warehouse_sha256'], BP.sha256(b'snap'))
        self.assertEqual(BP.publish(self.store, {}, man, COMMIT_A, warehouse=b'snap', **quiet), 'unchanged')
        # A redaction republishes the commit while the parse fails: the snapshot is kept (APPLY refuses the text).
        self.assertEqual(BP.publish(self.store, {}, {**man, 'suppression': 1}, COMMIT_A, **quiet), 'published')
        self.assertEqual(BP.read_pointer(self.store)[0]['warehouse_sha256'], BP.sha256(b'snap'))
        # Another commit without one has none: its parse is not the earlier commit's.
        BP.publish(self.store, {}, {**man, 'x': 1}, COMMIT_B, is_ancestor=lambda a, b: a == COMMIT_A, **quiet)
        self.assertIsNone(BP.read_pointer(self.store)[0]['warehouse_sha256'])

    def test_suppress_cli_takes_hashes_from_the_environment_only_as_hashes(self):
        h1 = hashlib.sha256(b'1').hexdigest()
        script = str(ROOT / 'tools/storage/suppress.py')
        store = ['--store-dir', str(self.dir / 'store')]

        def run(env_hashes, *extra):
            env = {**__import__('os').environ, 'HASHES': env_hashes}
            return subprocess.run([sys.executable, script, '--from-env', 'HASHES', *extra, *store],
                                  capture_output=True, text=True, env=env, cwd=str(ROOT))
        self.assertEqual(run('   \n ').returncode, 2)   # nothing given: refused, nothing printed as success
        self.assertEqual(run('--show').returncode, 2)     # an option in the input is a bad hash, not an option
        self.assertIsNone(BP.read_record(self.store)[0])
        r = run(f'{h1}\n')                                # newlines split like spaces
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn(f'record hashes: {h1}', r.stdout)

    def test_redact_mirrors_every_hash_the_blob_holds(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location('redact', ROOT / 'tools' / 'redact.py')
        redact = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(redact)
        saved = S.RECORD
        S.RECORD = self.dir / 'suppressed.json'   # the mirror is behind: it lacks h1
        self.addCleanup(setattr, S, 'RECORD', saved)
        redact.REASONS = self.dir / 'reasons.tsv'
        h1 = hashlib.sha256(b'earlier').hexdigest()
        BP.add_to_record(self.store, [h1])
        slug = sorted(M.page_sources(ROOT))[0][1]
        self.assertEqual(redact.main([slug, '--reason', 'r', '--store-dir', str(self.dir / 'store')]), 0)
        blob = BP.read_record(self.store)[0]
        self.assertEqual(S.load(S.RECORD), blob)
        self.assertIn(h1, blob[1])

    def test_redact_records_mirrors_and_keeps_the_reason_local(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location('redact', ROOT / 'tools' / 'redact.py')
        redact = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(redact)
        mirror, reasons = self.dir / 'suppressed.json', self.dir / 'reasons.tsv'
        saved = S.RECORD
        S.RECORD = mirror
        self.addCleanup(setattr, S, 'RECORD', saved)
        redact.REASONS = reasons
        slug = sorted(M.page_sources(ROOT))[0][1]
        self.assertEqual(redact.main([slug, '--reason', 'a test', '--store-dir', str(self.dir / 'store')]), 0)
        version, hashes = BP.read_record(self.store)[0]
        self.assertEqual(version, 1)
        self.assertEqual(S.load(mirror), (1, hashes))
        self.assertIn('a test', reasons.read_text())
        self.assertNotIn('a test', (self.dir / 'store' / BP.RECORD).read_text())


class Staleness(unittest.TestCase):
    def setUp(self):
        import importlib.util
        spec = importlib.util.spec_from_file_location('staleness', ROOT / 'tools' / 'storage' / 'staleness.py')
        self.st = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.st)

    def test_publication_and_site_rules(self):
        st, now = self.st, 1_000_000
        ptr = {'git_commit': 'a' * 40, 'content_state': 'c' * 64, 'state_version': 3, 'published_at': now - 7200}

        def fake_git(*args):
            out = {'merge-base': ('', 0), 'rev-list': ('b' * 40 + '\n', 0),
                   'show': (str(now - 2 * 3600), 0)}[args[0]]
            return subprocess.CompletedProcess(args, out[1], out[0], '')
        self.assertEqual(st.publication_problems(ptr, 'a' * 40, now, fake_git), [])
        self.assertIn('2.0 h', st.publication_problems(ptr, 'b' * 40, now, fake_git)[0])
        self.assertIn('nothing is published', st.publication_problems(None, 'b' * 40, now, fake_git)[0])
        fine = {'content_state': 'c' * 64, 'store': {'status': 'current', 'last_pass': now, 'record_read_at': now}}
        self.assertEqual(st.site_problems(ptr, fine, now), [])
        stale = {'content_state': 'd' * 64, 'store': {**fine['store'], 'status': 'failed'}}
        self.assertEqual(len(st.site_problems(ptr, stale, now)), 2)
        self.assertEqual(len(st.site_problems(ptr, {'content_state': 'c' * 64}, now)), 1)   # no store reported
        self.assertAlmostEqual(st.sas_expiry('https://h/store?se=1970-01-12T13:46:40Z&sig=x', now), 0, places=3)
        self.assertIsNone(st.sas_expiry('https://h/store?sig=x', now))
        with self.assertRaises(ValueError) as e:   # a mis-pasted SAS: never echoed
            st.sas_expiry('https://h/store?se=2027-01-01T00:00:00Zsig=SECRET', now)
        self.assertNotIn('SECRET', str(e.exception))

    def test_a_deploy_due_and_not_done(self):
        """Finding A of the review of fix 2: a deploy lost in the queue (or failed) is reported after 90 minutes."""
        st, now = self.st, 1_000_000
        live, docs, code, tip = 'a' * 40, 'b' * 40, 'c' * 40, 'd' * 40
        times = {docs: now - 5 * 3600, code: now - 2 * 3600, tip: now - 600}
        version = {'commit': live, 'store': {'status': 'current'}}

        def fake_git(*args, ancestor=0):
            if args[0] == 'merge-base':
                return subprocess.CompletedProcess(args, ancestor, '', '')
            if args[0] == 'rev-list':
                return subprocess.CompletedProcess(args, 0, f'{docs}\n{code}\n{tip}\n', '')
            return subprocess.CompletedProcess(args, 0, str(times[args[-1]]), '')

        def decide(head, base, store_live):
            self.assertTrue(store_live)
            return head != docs, 'why'
        found = st.deploy_problems(tip, version, now, fake_git, decide)
        self.assertEqual(len(found), 1)
        # Due since the code commit (2 h), not the older documentation commit (5 h).
        self.assertTrue(found[0].startswith(f'deploy: main has needed a deploy for 2.0 h, since {code[:12]}'), found[0])
        self.assertEqual(st.deploy_problems(tip, version, now - 3600, fake_git, decide), [])   # due 1 h: a run may be on
        self.assertEqual(st.deploy_problems(tip, version, now, fake_git, lambda h, b, s: (False, 'x')), [])
        self.assertEqual(st.deploy_problems(tip, {'error': 'URLError'}, now, fake_git, decide), [])   # the site's case
        off = st.deploy_problems(tip, version, now, lambda *a: fake_git(*a, ancestor=1), decide)
        self.assertIn('not an ancestor', off[0])
        seen = []
        st.deploy_problems(tip, {'commit': live, 'store': {'status': 'failed'}}, now, fake_git,
                           lambda h, b, s: seen.append(s) or (False, 'x'))
        self.assertEqual(seen, [False])   # the store not live: published content needs a deploy too

    def test_the_warehouse_behind_the_site(self):
        st, now = self.st, 1_000_000
        ptr = {'git_commit': 'a' * 40, 'content_state': 'c' * 64, 'state_version': 3, 'published_at': now - 7200,
               'warehouse_sha256': 'd' * 64}
        store = {'status': 'current', 'last_pass': now, 'record_read_at': now}
        loaded = {'configured': True, 'path': 'store', 'handoff': None, 'running': None, 'retry': None,
                  'last': {'status': 'already loaded', 'detail': None, 'commit': 'a' * 40, 'key': 'dddddddddddd s0',
                           'at': '1970-01-12T13:00:00Z'}}
        fine = {'content_state': 'c' * 64, 'store': store, 'warehouse': loaded}
        self.assertEqual(st.site_problems(ptr, fine, now), [])
        self.assertEqual(st.site_problems(ptr, {**fine, 'warehouse': {'configured': False}}, now), [])
        self.assertEqual(st.site_problems(ptr, {**fine, 'warehouse': None}, now), [])   # older code
        behind = {**loaded, 'last': {**loaded['last'], 'commit': 'b' * 40, 'status': 'gave up'},
                  'handoff': {'reason': 'backing off', 'snapshot': 'published', 'since': 'x'}}
        found = st.site_problems(ptr, {**fine, 'warehouse': behind}, now)
        self.assertEqual(len(found), 1)
        self.assertTrue(found[0].startswith('site: the warehouse has not loaded the published commit aaaaaaaaaaaa'))
        self.assertIn('gave up of bbbbbbbbbbbb', found[0])
        self.assertIn('hand-off backing off', found[0])
        never = {**loaded, 'last': None}
        self.assertIn('no load attempted', st.site_problems(ptr, {**fine, 'warehouse': never}, now)[0])
        self.assertEqual(st.site_problems({**ptr, 'published_at': now - 600}, {**fine, 'warehouse': never}, now), [])
        self.assertEqual(st.site_problems({**ptr, 'warehouse_sha256': None}, {**fine, 'warehouse': never}, now), [])

    def test_main_rechecks_transient_states_and_flags_an_unapplied_redaction(self):
        st = self.st
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        store = BP.DirStore(d)
        BP.publish(store, {}, {'format': 1, 'pages': []}, COMMIT_A, log=lambda m: None)
        BP.add_to_record(store, [hashlib.sha256(b'x').hexdigest()])
        ptr = BP.read_pointer(store)[0]
        now = time.time()
        good = {'content_state': ptr['content_state'], 'suppression': 1,
                'store': {'status': 'current', 'last_pass': now, 'record_read_at': now, 'since': now}}
        reads, sleeps = [], []

        def live(site):
            reads.append(1)
            return answers[min(len(reads), len(answers)) - 1]
        args = ['--store-dir', str(d), '--tip', COMMIT_A]
        answers = [good]
        self.assertEqual(st.main(args, live=live, sleep=sleeps.append), 0)
        answers = [{**good, 'store': {**good['store'], 'status': 'behind'}}, good]   # a deploy passing by
        reads.clear()
        self.assertEqual(st.main(args, live=live, sleep=sleeps.append), 0)
        answers = [{'error': 'TimeoutError'}, good]   # a restart passing by
        reads.clear()
        self.assertEqual(st.main(args, live=live, sleep=sleeps.append), 0)
        answers = [{'error': 'TimeoutError'}]           # a site that stays down
        reads.clear()
        self.assertEqual(st.main(args, live=live, sleep=sleeps.append), 1)
        answers = [{**good, 'suppression': None}]   # not reported: a problem, not a pass
        reads.clear()
        self.assertEqual(st.main(args, live=live, sleep=sleeps.append), 1)
        answers = [{**good, 'store': {**good['store'], 'last_pass': now - 3600}}]   # a stopped thread
        reads.clear()
        self.assertEqual(st.main(args, live=live, sleep=sleeps.append), 1)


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
        # The warehouse snapshot of the commit, named in the pointer by its hash (tools/db/load.py --snapshot).
        from app import warehouse_load as WL
        data = self.store.get(f"objects/{self.ptr['warehouse_sha256']}")[0]
        head, rows = WL.read_snapshot_bytes(data)
        self.assertEqual(head['git_sha'], self.ptr['git_commit'])
        self.assertEqual(len(rows['stage.page']), len(self.pub['manifest']['pages']))
        # Redaction matches the warehouse's page hash against the manifest's source_sha256 (CRLF as LF): the two
        # must be one definition. Checked on a sample of pages, against their text at the snapshot's commit.
        cols = WL._STAGE_COLUMNS['stage.page']
        stage = {r[cols.index('slug')]: (r[cols.index('section')], r[cols.index('content_sha256')].hex())
                 for r in rows['stage.page']}
        for slug, (section, digest) in sorted(stage.items())[::60]:
            blob = subprocess.run(['git', 'show', f"{head['git_sha']}:app/content/{section}/{slug}.md"],
                                  capture_output=True, cwd=str(ROOT), check=True).stdout
            self.assertEqual(digest, hashlib.sha256(blob.replace(b'\r\n', b'\n')).hexdigest(), slug)
        self.assertEqual(self.ptr['content_state'], M.content_state(repo_manifest()))
        # The tree's files, and the committed hashes of the figures and demos the publisher adds (pipeline redesign,
        # change 2): a build of the published tree chooses blob or /static by them (app/static_media.py, use_tree).
        self.assertIn('app/static/wiki/blob-manifest.json', self.pub['files'])
        hashes = self.store.get(f"objects/{self.pub['files']['app/content/.asset-hashes.json']}")[0]
        from app.static_media import asset_hashes
        self.assertEqual(json.loads(hashes), asset_hashes())
        self.assertEqual(len(self.pub['files']), len(BP.tree_files(REPO)) + 1)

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
        # The list of mechanical commits is published with the tree and checked like the other content files.
        self.assertIn('app/content/.mechanical-commits', self.pub['files'])
        self.assertTrue((self.tree / 'app/content/.mechanical-commits').is_file())
        for rel in ('docs/review-ledger.tsv', 'app/content/bibliography/overrides.json', 'app/content/pages.lock.json',
                    'app/content/.mechanical-commits'):
            f = self.tree / rel
            saved = f.read_bytes()
            f.write_bytes(saved.replace(b'a', b'b', 1) if rel.endswith('.tsv') else
                          saved + b'f' * 40 + b'\n' if rel.endswith('.mechanical-commits') else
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
        from app import dense
        if all((dense.DENSE_DIR / f).exists() for f in dense.FILES):   # CI and a full local setup
            self.assertIsNotNone(meta['dense'])
            self.assertTrue((gen / B.VECTORS).exists())
            hybrid_site = routes.build_site(generation=gen, root=self.tree, strict=True, environ={})
            self.assertTrue(hybrid_site.searcher.hybrid)   # the generation's own vectors match its pages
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


class Retries(unittest.TestCase):
    def test_reads_retry_and_writes_do_not(self):
        """A read whose connection fails is tried twice more (one dropped connection stopped a publication,
        2026-12-29); a write is not, since a conditional PUT whose answer was lost would return as a conflict."""
        import urllib.error
        from unittest import mock
        store = BP.HttpStore(sas_url='https://h/store?sig=secret')
        calls, sleeps = [], []

        class Answer:
            status = 200
            headers = {'ETag': '"e"'}

            def read(self):
                return b'ok'

            def __enter__(self):
                return self

            def __exit__(self, *a):
                return False

        def flaky(failures):
            def urlopen(req, timeout):
                calls.append(req.get_method())
                if len(calls) <= failures:
                    raise urllib.error.URLError('dropped')
                return Answer()
            return urlopen
        with mock.patch.object(BP.time, 'sleep', sleeps.append):
            with mock.patch.object(BP.urllib.request, 'urlopen', flaky(2)):
                self.assertEqual(store.get('current.json'), (b'ok', '"e"'))
            self.assertEqual((calls, sleeps), (['GET'] * 3, [2, 5]))
            calls.clear()
            with mock.patch.object(BP.urllib.request, 'urlopen', flaky(3)):
                with self.assertRaises(OSError) as e:
                    store.get('current.json')
            self.assertEqual(len(calls), 3)
            self.assertNotIn('secret', str(e.exception))
            calls.clear()
            with mock.patch.object(BP.urllib.request, 'urlopen', flaky(1)):
                with self.assertRaises(OSError):
                    store._request('PUT', 'objects/x', data=b'x')
            self.assertEqual(calls, ['PUT'])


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
        gone.READ_RETRIES = (0, 0)   # retried, then raised (test_reads_retry_and_writes_do_not)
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
