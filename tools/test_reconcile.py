"""Tests for reconciliation with the blob provider (app/reconcile.py; content store step 4).

    python tools/test_reconcile.py

The last test publishes an edited copy of this working tree to a local store, starts the site against it in a
subprocess and waits until the edit is served (about two minutes: one background build).
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

# The tests are independent of the store settings in the environment. In this process the site is imported with
# its own reconciliation off (STORE=off, during the import only: routes decides once), so no store a developer has
# configured is polled; the tests drive reconciliation with their own stores. The end-to-end test's subprocess gets
# a clean set of store variables of its own (STORE_ENV below).
STORE_ENV = ('STORE', 'STORE_DIR', 'STORE_SAS_URL', 'STORE_ACCOUNT_URL', 'STORE_CONTAINER')
with mock.patch.dict(os.environ, {'STORE': 'off'}):
    from app import blob_provider as BP  # noqa: E402
    from app import manifest as M  # noqa: E402
    from app import reconcile as RC  # noqa: E402
    from app import routes  # noqa: E402
    from app import startup  # noqa: E402
    from app import suppression as S_  # noqa: E402
    from app.tree import REPO, Tree  # noqa: E402


class FakeSuppression:
    def __init__(self, version):
        self.version = version
        self.sources = None


class FakeSite:
    def __init__(self, state, suppression=0):
        self.identities = {'content_state': state}
        self.generation = 'f' * 64
        self.suppression = FakeSuppression(suppression)


FIGURE = 'store-only-figure.svg'   # in no deployed app/static: only the published manifest and hashes name it
FIGURE_HASH = 'e' * 64


def edited_copy(directory, slug_marker):
    """This working tree's content in `directory`, one page edited, with a figure that only the published blob manifest
    and asset hashes know (pipeline redesign, change 2), as the publisher writes them; returns (files, manifest, slug)."""
    files = BP.tree_files(REPO)
    page = next(p for p in sorted(files) if p.startswith('app/content/library/') and p.endswith('.md'))
    slug = Path(page).stem
    files[page] = files[page] + f'\n\n{slug_marker}\n\n{{{{figure: {FIGURE} | A figure from the store}}}}\n'.encode()
    blob = json.loads(files['app/static/wiki/blob-manifest.json'])
    blob['objects'][f'wiki/{slug}/{FIGURE}'] = FIGURE_HASH
    files['app/static/wiki/blob-manifest.json'] = json.dumps(blob).encode()
    files['app/content/.asset-hashes.json'] = json.dumps({f'wiki/{slug}/{FIGURE}': FIGURE_HASH}).encode()
    for path, data in files.items():
        out = Path(directory) / path
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
    man = M.build_manifest(directory, aliases=routes.SLUG_ALIASES)
    return files, man, slug


class Once(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.store = BP.DirStore(self.dir / 'store')
        self.work = self.dir / 'work'
        RC._backoff.clear()
        RC._skipped.clear()
        RC._compatible_state['last'] = None
        RC._active.update(dir=None, tree=None, gen_name=None, previous=set(), depth=None)
        RC.state.pop('last_build', None)
        saved_wh = dict(RC._wh)
        self.addCleanup(RC._wh.update, saved_wh)
        RC._wh.update(depth=-1, handed={})
        saved = dict(startup.state)
        self.addCleanup(startup.state.update, saved)
        startup.state['status'] = 'loaded'

    def publish(self, man, commit='a' * 40, files=None, depth=None):
        BP.publish(self.store, files or {}, man, commit, log=lambda m: None, commit_depth=depth)
        return BP.read_pointer(self.store)[0]

    def once(self, site, rebuild=None, deployed_depth=-1):
        activated = []
        out = RC.once(self.store, routes.build_site, routes.GenerationRefused, activated.append, lambda: site,
                      work=self.work, rebuild=rebuild, lock=self.dir / 'build.lock', deployed_depth=deployed_depth)
        return out, activated

    def test_never_behind_the_deploy_or_the_suppression_record(self):
        ptr = self.publish({'format': 1, 'pages': [], 'compatibility_version': 1}, depth=10)
        never = lambda *a, **k: self.fail('built')   # noqa: E731
        self.assertEqual(self.once(FakeSite('x'), rebuild=never, deployed_depth=11)[0], 'behind')
        self.assertEqual(RC.state['status'], 'behind')
        self.assertEqual(self.once(FakeSite(ptr['content_state']), deployed_depth=11)[0], 'current')   # same content
        self.publish({'format': 1, 'pages': [], 'compatibility_version': 1, 'suppression': 1}, commit='b' * 40)
        self.assertEqual(self.once(FakeSite('x'), rebuild=never, deployed_depth=11)[0], 'behind')   # no depth
        self.assertEqual(self.once(FakeSite('x', suppression=2), rebuild=never)[0], 'behind')

        def ok(*a, **k):
            return True
        self.publish({'format': 1, 'pages': [], 'compatibility_version': 1, 'suppression': 2}, commit='c' * 40,
                     depth=12)
        self.assertEqual(self.once(FakeSite('x', suppression=2), rebuild=ok, deployed_depth=11)[0], 'activated')
        self.assertEqual(RC._active['depth'], 12)
        self.publish({'format': 1, 'pages': [], 'compatibility_version': 1, 'y': 1}, commit='d' * 40, depth=11)
        self.assertEqual(self.once(FakeSite('x'), rebuild=never, deployed_depth=11)[0], 'behind')   # behind 12

    def test_the_last_build_is_reported_with_the_builders_own_figures(self):
        """status()['last_build']: the activation's detail and the builder's generation.json (pipeline, change 5)."""
        import json
        from app import builder
        self.assertIsNone(RC.status().get('last_build'))
        ptr = self.publish({'format': 1, 'pages': [], 'compatibility_version': 1}, depth=3)

        def built(*a, rebuilt=None, status=None, **k):
            rebuilt.mkdir(parents=True, exist_ok=True)
            (rebuilt / builder.META).write_text(json.dumps({
                'format': builder.FORMAT, 'content_state': ptr['content_state'], 'build_identity': 'b' * 64,
                'pages': 970, 'pages_reused': 967, 'timings': {'pages_s': 12.5, 'search_s': 30.0},
                'peak_rss_mb': 610.2}), encoding='utf-8')
            status('loaded', 'rebuilt in 81.3 s')
            return True
        self.assertEqual(self.once(FakeSite('x'), rebuild=built)[0], 'activated')
        last = RC.status()['last_build']
        self.assertEqual({k: last[k] for k in ('state_version', 'content_state', 'detail', 'pages', 'pages_reused',
                                               'timings', 'peak_rss_mb')},
                         {'state_version': ptr['state_version'], 'content_state': ptr['content_state'][:12],
                          'detail': 'rebuilt in 81.3 s', 'pages': 970, 'pages_reused': 967,
                          'timings': {'pages_s': 12.5, 'search_s': 30.0}, 'peak_rss_mb': 610.2})
        self.assertEqual(self.once(FakeSite(ptr['content_state']))[0], 'current')
        self.assertEqual(RC.status()['last_build']['detail'], 'rebuilt in 81.3 s')   # kept across passes

    def test_the_newer_warehouse_snapshot_is_handed_to_the_load_once(self):
        """The pointer's snapshot or the deploy's, whichever is newer by commit depth (a tie: the pointer's), once per
        snapshot and suppression version, never older than one handed before, only while the record is known."""
        from app import site as site_mod
        from app import warehouse_load as WL
        BP.publish(self.store, {}, {'format': 1, 'pages': [], 'compatibility_version': 1}, 'a' * 40,
                   log=lambda m: None, warehouse=b'snapshot bytes', commit_depth=12)
        ptr = BP.read_pointer(self.store)[0]
        deployed = self.dir / 'deployed.json.gz'
        deployed.write_bytes(b'deployed snapshot')
        handed = []

        def apply(path, key, **kw):
            handed.append((Path(path).read_bytes(), key))
            WL._published['done'] = key
            return object()
        saved = dict(WL._settings), dict(WL._published), dict(RC._record), dict(RC._wh), site_mod._floor['record']
        self.addCleanup(WL._settings.update, saved[0])
        self.addCleanup(WL._published.update, saved[1])
        self.addCleanup(RC._record.update, saved[2])
        self.addCleanup(RC._wh.update, saved[3])
        self.addCleanup(site_mod._floor.update, record=saved[4])
        RC._wh['depth'] = -1
        RC._record.update(ok_at=None, error=None)
        site = FakeSite(ptr['content_state'])
        with mock.patch.object(WL, 'apply_published', apply), mock.patch.object(WL, 'SNAPSHOT_PATH', deployed):
            self.assertEqual(self.once(site, deployed_depth=11)[0], 'current')
            self.assertEqual(handed, [])   # this process does not load the warehouse
            WL._settings['url'] = 'mssql+pyodbc://example'
            self.once(site, deployed_depth=11)
            self.assertEqual(handed, [])   # the suppression record is not known yet
            RC._record['ok_at'] = 1.0
            self.once(site, deployed_depth=11)
            self.once(site, deployed_depth=11)
            self.assertEqual(handed, [(b'snapshot bytes', (ptr['warehouse_sha256'], 0))])   # verified, once per key
            site_mod._floor['record'] = (3, frozenset())   # a redaction: the same snapshot again, under it
            self.once(site, deployed_depth=11)
            self.assertEqual(handed[-1][1], (ptr['warehouse_sha256'], 3))
            # A deploy newer than the pointer wins; after it, the older pointer's snapshot is never handed again.
            self.once(site, deployed_depth=13)
            self.assertEqual(handed[-1], (b'deployed snapshot', ('deployed', 3)))
            WL._published['done'] = None
            self.once(site, deployed_depth=11)
            self.assertEqual(len(handed), 3)
            # A pointer without a snapshot: the deploy's.
            BP.publish(self.store, {}, {'format': 1, 'pages': [], 'compatibility_version': 1, 'x': 1}, 'b' * 40,
                       log=lambda m: None, commit_depth=14)
            WL._published['done'] = None
            RC._wh['depth'] = -1
            self.once(FakeSite('other'), rebuild=lambda *a, **k: False, deployed_depth=13)
            self.assertEqual(handed[-1], (b'deployed snapshot', ('deployed', 3)))
        snaps = list(self.work.glob('warehouse-*'))
        self.assertEqual([p.name for p in snaps], [f'warehouse-{ptr["warehouse_sha256"][:16]}.json.gz'])

    def test_a_snapshot_being_loaded_is_kept(self):
        from app import warehouse_load as WL
        self.work.mkdir(parents=True)
        busy, other = self.work / 'warehouse-busy.json.gz', self.work / 'warehouse-old.json.gz'
        busy.write_bytes(b'x')
        other.write_bytes(b'y')
        BP.publish(self.store, {}, {'format': 1, 'pages': [], 'compatibility_version': 1}, 'a' * 40,
                   log=lambda m: None, warehouse=b'new', commit_depth=1)
        ptr = BP.read_pointer(self.store)[0]
        saved = dict(WL._settings), dict(RC._record), dict(RC._wh)
        self.addCleanup(WL._settings.update, saved[0])
        self.addCleanup(RC._record.update, saved[1])
        self.addCleanup(RC._wh.update, saved[2])
        WL._settings['url'] = 'x'
        RC._record.update(ok_at=1.0, error=None)
        RC._wh['depth'] = -1
        with mock.patch.object(WL, 'apply_published', lambda *a, **k: None), mock.patch.object(WL, 'busy_with',
                                                                                          lambda: busy):
            RC._warehouse(self.store, ptr, self.work, deployed_depth=0)
        self.assertEqual(sorted(p.name for p in self.work.iterdir()),
                         sorted(['warehouse-busy.json.gz', f'warehouse-{ptr["warehouse_sha256"][:16]}.json.gz']))

    def test_prune_keeps_the_active_and_previous_states_and_recent_failure_records(self):
        self.work.mkdir(parents=True)
        for name in ('tree-a', 'gen-a', 'tree-b', 'gen-b', 'tree-c', 'gen-c', 'tree-x.tmp-1', 'gen-x.tmp-2'):
            (self.work / name).mkdir()
        (self.work / 'gen-f.failed.json').write_text('{}')
        RC._active.update(tree='tree-b', gen_name='gen-b', previous={'tree-a', 'gen-a'})
        RC._prune(self.work, keep={'tree-n', 'gen-n'})
        self.assertEqual(sorted(p.name for p in self.work.iterdir()),
                         ['gen-a', 'gen-b', 'gen-f.failed.json', 'tree-a', 'tree-b'])

    def test_the_build_lock_is_startups(self):
        self.assertEqual(startup.build_lock(), startup.REBUILT.with_name(startup.REBUILT.name + '.lock'))

    def test_no_pointer_and_a_current_site(self):
        self.assertEqual(self.once(FakeSite('x'))[0], 'none')
        ptr = self.publish({'format': 1, 'pages': [], 'compatibility_version': 1})
        self.assertEqual(self.once(FakeSite(ptr['content_state']))[0], 'current')
        self.assertEqual(RC.state['published']['state_version'], 1)

    def test_content_needing_newer_code_waits_for_a_deploy(self):
        self.publish({'format': 1, 'pages': [], 'compatibility_version': M.SUPPORTED_COMPATIBILITY + 1})
        self.assertEqual(self.once(FakeSite('x'), rebuild=lambda *a, **k: self.fail('built'))[0], 'incompatible')
        reads = []
        real = BP.read_published
        BP.read_published = lambda *a: reads.append(1) or real(*a)
        self.addCleanup(setattr, BP, 'read_published', real)
        self.assertEqual(self.once(FakeSite('x'))[0], 'incompatible')
        self.assertEqual(reads, [])   # not downloaded again every 30 s

    def test_content_needing_newer_code_never_reaches_the_warehouse(self):
        """Compatibility is checked before the warehouse sees the publication: the deploy's snapshot loads instead."""
        from app import site as site_mod
        from app import warehouse_load as WL
        BP.publish(self.store, {}, {'format': 1, 'pages': [], 'compatibility_version': M.SUPPORTED_COMPATIBILITY + 1},
                   'a' * 40, log=lambda m: None, warehouse=b'newer content', commit_depth=12)
        deployed = self.dir / 'deployed.json.gz'
        deployed.write_bytes(b'deployed snapshot')
        handed = []

        def apply(path, key, **kw):
            handed.append(Path(path).read_bytes())
            WL._published['done'] = key
            return object()
        saved = dict(WL._settings), dict(WL._published), dict(RC._record), dict(RC._wh), site_mod._floor['record']
        self.addCleanup(WL._settings.update, saved[0])
        self.addCleanup(WL._published.update, saved[1])
        self.addCleanup(RC._record.update, saved[2])
        self.addCleanup(RC._wh.update, saved[3])
        self.addCleanup(site_mod._floor.update, record=saved[4])
        WL._settings['url'] = 'mssql+pyodbc://example'
        WL._published['done'] = None
        RC._wh['depth'] = -1
        RC._record.update(ok_at=1.0, error=None)
        with mock.patch.object(WL, 'apply_published', apply), mock.patch.object(WL, 'SNAPSHOT_PATH', deployed):
            out = self.once(FakeSite('x'), rebuild=lambda *a, **k: self.fail('built'), deployed_depth=11)[0]
            self.assertEqual(out, 'incompatible')
            self.once(FakeSite('x'), rebuild=lambda *a, **k: self.fail('built'), deployed_depth=11)
        self.assertEqual(handed, [b'deployed snapshot'])
        self.assertFalse(list(self.work.glob('warehouse-*')) if self.work.exists() else [])

    def warehouse_harness(self):
        """A configured warehouse load whose hand-offs are recorded; the deploy's snapshot in place."""
        from app import site as site_mod
        from app import warehouse_load as WL
        deployed = self.dir / 'deployed.json.gz'
        deployed.write_bytes(b'deployed snapshot')
        handed = []

        def apply(path, key, **kw):
            handed.append(Path(path).read_bytes())
            WL._published['done'] = key
            return object()
        saved = dict(WL._settings), dict(WL._published), dict(RC._record), dict(RC._wh), site_mod._floor['record']
        self.addCleanup(WL._settings.update, saved[0])
        self.addCleanup(WL._published.update, saved[1])
        self.addCleanup(RC._record.update, saved[2])
        self.addCleanup(RC._wh.update, saved[3])
        self.addCleanup(site_mod._floor.update, record=saved[4])
        WL._settings['url'] = 'mssql+pyodbc://example'
        WL._published['done'] = None
        RC._wh['depth'] = -1
        RC._record.update(ok_at=1.0, error=None)
        for p in (mock.patch.object(WL, 'apply_published', apply), mock.patch.object(WL, 'SNAPSHOT_PATH', deployed)):
            p.start()
            self.addCleanup(p.stop)
        return handed

    def test_an_unreadable_manifest_still_offers_the_deployed_snapshot(self):
        handed = self.warehouse_harness()
        ptr = self.publish({'format': 1, 'pages': [], 'compatibility_version': 1}, depth=12)
        BP.publish(self.store, {}, {'format': 1, 'pages': [], 'compatibility_version': 1, 'x': 1}, 'b' * 40,
                   log=lambda m: None, warehouse=b'published snapshot', commit_depth=12)
        ptr = BP.read_pointer(self.store)[0]
        (self.dir / 'store' / ptr['manifest']).unlink()   # the manifest is gone
        with self.assertRaises(ValueError):   # the error ends the pass (logged, retried by the loop)
            self.once(FakeSite('x'), rebuild=lambda *a, **k: self.fail('built'), deployed_depth=11)
        self.assertEqual(handed, [b'deployed snapshot'])

    def test_no_manifest_read_for_the_warehouse_when_the_published_snapshot_cannot_win(self):
        handed = self.warehouse_harness()
        BP.publish(self.store, {}, {'format': 1, 'pages': [], 'compatibility_version': 1}, 'a' * 40,
                   log=lambda m: None, warehouse=b'older snapshot', commit_depth=10)
        reads = []
        real = BP.read_published
        with mock.patch.object(BP, 'read_published', lambda *a: reads.append(1) or real(*a)):
            out = self.once(FakeSite('x'), rebuild=lambda *a, **k: self.fail('built'), deployed_depth=11)[0]
        self.assertEqual((out, reads), ('behind', []))   # older than the deploy: nothing read
        self.assertEqual(handed, [b'deployed snapshot'])

    def test_a_fresh_process_whose_pointer_is_its_deployed_commit_hands_the_published_snapshot(self):
        """2026-12-19 (afa95a1d): the pointer already at the deployed commit when the process starts, the site current.
        The first pass hands the published snapshot over (a tie goes to the pointer's), before the current check."""
        handed = self.warehouse_harness()
        BP.publish(self.store, {}, {'format': 1, 'pages': [], 'compatibility_version': 2}, 'a' * 40,
                   log=lambda m: None, warehouse=b'published snapshot', commit_depth=12)
        ptr = BP.read_pointer(self.store)[0]
        self.assertEqual(self.once(FakeSite(ptr['content_state']), deployed_depth=12)[0], 'current')
        self.assertEqual(handed, [b'published snapshot'])

    def real_loads(self, outcomes):
        """The real apply_published, its autoload answering from `outcomes` ({snapshot bytes: status}) and recording
        which snapshot it was given; returns (loads, pass) where pass() runs once() and waits for the load."""
        from app import site as site_mod
        from app import warehouse_load as WL
        deployed = self.dir / 'deployed.json.gz'
        deployed.write_bytes(b'deployed snapshot')
        saved = dict(WL._settings), dict(WL._published), dict(RC._record), site_mod._floor['record'], WL._view
        self.addCleanup(WL._settings.update, saved[0])
        self.addCleanup(WL._published.update, saved[1])
        self.addCleanup(RC._record.update, saved[2])
        self.addCleanup(site_mod._floor.update, record=saved[3])
        self.addCleanup(setattr, WL, '_view', saved[4])
        WL._settings.update(url='mssql+pyodbc://example', on_success=None, suppression=None)
        WL._published.update(done=None, thread=None, retry=None, path=None, final={}, fallbacks={})
        WL._note(path='store', handoff=None, last=None, running=None, retry=None)
        RC._record.update(ok_at=1.0, error=None)
        loads = []

        def auto(eng, path, *a, **k):
            data = Path(path).read_bytes()
            loads.append(data)
            return outcomes[data], None
        for p in (mock.patch.object(WL, 'SNAPSHOT_PATH', deployed), mock.patch.object(WL, 'autoload', auto),
                  mock.patch.object(WL, 'make_engine', return_value=mock.Mock()),
                  mock.patch.object(WL, '_snapshot_commit', lambda path: None)):
            p.start()
            self.addCleanup(p.stop)

        def one_pass(ptr, deployed_depth):
            out = self.once(FakeSite(ptr['content_state']), deployed_depth=deployed_depth)[0]
            t = WL._published['thread']
            if t is not None:
                t.join(10)
            return out
        return loads, one_pass

    def publish_snapshot(self, data, depth, commit='a' * 40):
        BP.publish(self.store, {}, {'format': 1, 'pages': [], 'compatibility_version': 1, 'd': depth,
                                    'data': data.decode()}, commit,
                   log=lambda m: None, warehouse=data, commit_depth=depth)
        return BP.read_pointer(self.store)[0]

    def test_an_unusable_published_snapshot_falls_back_to_the_deployed_one(self):
        """The published snapshot ends 'unreadable' or 'incompatible' (final for its key): the deployed one, at the
        same commit depth, is handed next, once, and /api/version shows the fallback."""
        from app import warehouse_load as WL
        for status in WL.UNUSABLE:
            with self.subTest(status=status):
                RC._wh.update(depth=-1, handed={})
                loads, one_pass = self.real_loads({b'published ' + status.encode(): status,
                                                   b'deployed snapshot': 'loaded'})
                ptr = self.publish_snapshot(b'published ' + status.encode(), 12, commit=status[0] * 40)
                label = WL.key_label((ptr['warehouse_sha256'], 0))
                one_pass(ptr, 12)
                self.assertEqual(loads, [b'published ' + status.encode()])
                self.assertEqual(WL.status()['last']['fallback'], None)
                one_pass(ptr, 12)
                self.assertEqual(loads[-1], b'deployed snapshot')   # the fallback
                last = WL.status()['last']
                self.assertEqual((last['status'], last['key'], last['fallback']),
                                 ('loaded', 'deployed s0', {'from': label, 'status': status}))
                for _ in range(2):
                    one_pass(ptr, 12)
                self.assertEqual(len(loads), 2)   # each key once
                self.assertEqual(WL.status()['handoff']['reason'], 'published unusable')
                self.assertEqual(WL.outcome((ptr['warehouse_sha256'], 0)), status)   # still final for its own key

    def test_no_fallback_below_a_successful_load_and_none_while_the_published_one_is_pending(self):
        from app import warehouse_load as WL
        loads, one_pass = self.real_loads({b'good': 'loaded', b'bad': 'unreadable', b'slow': 'unreachable',
                                           b'deployed snapshot': 'loaded'})
        ptr = self.publish_snapshot(b'good', 12)
        one_pass(ptr, 11)
        self.assertEqual(loads, [b'good'])
        ptr = self.publish_snapshot(b'bad', 14, commit='b' * 40)
        one_pass(ptr, 11)
        one_pass(ptr, 11)   # the deploy (11) is older than the successful load (12): never handed
        one_pass(ptr, 12)   # nor one at the same depth: not newer than it
        self.assertEqual(loads, [b'good', b'bad'])
        self.assertEqual(WL.status()['handoff'], {'reason': 'published unusable', 'snapshot': 'published',
                                                  'since': WL.status()['handoff']['since']})
        # A published load still being retried holds the floor: the deployed one waits rather than racing it.
        ptr = self.publish_snapshot(b'slow', 16, commit='c' * 40)
        one_pass(ptr, 15)
        one_pass(ptr, 15)
        self.assertEqual(loads, [b'good', b'bad', b'slow'])
        self.assertEqual(WL.status()['handoff']['reason'], 'backing off')

    def test_the_hand_off_says_why_it_started_no_load(self):
        """/api/version's `warehouse.handoff`: record unknown, already done, no snapshot, older than handed, error."""
        from app import warehouse_load as WL
        handed = self.warehouse_harness()
        self.addCleanup(setattr, WL, '_view', WL._view)
        WL._note(handoff=None)
        reason = lambda: (WL.status()['handoff'] or {}).get('reason')   # noqa: E731
        ptr = self.publish({'format': 1, 'pages': [], 'compatibility_version': 1}, depth=12)
        RC._record['ok_at'] = None
        self.once(FakeSite(ptr['content_state']), deployed_depth=11)
        self.assertEqual((reason(), handed), ('record unknown', []))
        RC._record['ok_at'] = 1.0
        self.once(FakeSite(ptr['content_state']), deployed_depth=11)   # no published snapshot: the deploy's
        self.assertEqual(len(handed), 1)
        self.once(FakeSite(ptr['content_state']), deployed_depth=11)
        self.assertEqual(WL.status()['handoff']['reason'], 'already done')
        self.assertEqual(WL.status()['handoff']['snapshot'], 'deployed')
        WL._published['done'] = None
        RC._wh['depth'] = 20
        self.once(FakeSite(ptr['content_state']), deployed_depth=11)
        self.assertEqual(reason(), 'older than handed')
        RC._wh['depth'] = -1
        with mock.patch.object(WL, 'SNAPSHOT_PATH', self.dir / 'missing.json.gz'):
            self.once(FakeSite(ptr['content_state']), deployed_depth=11)
        self.assertEqual(reason(), 'no snapshot')
        BP.publish(self.store, {}, {'format': 1, 'pages': [], 'compatibility_version': 1, 'x': 1}, 'b' * 40,
                   log=lambda m: None, warehouse=b'published snapshot', commit_depth=12)
        ptr = BP.read_pointer(self.store)[0]
        (self.dir / 'store' / 'objects' / ptr['warehouse_sha256']).write_bytes(b'corrupt: Pwd=hunter2')
        self.once(FakeSite(ptr['content_state']), deployed_depth=11)
        self.assertEqual({k: v for k, v in WL.status()['handoff'].items() if k != 'since'},
                         {'reason': 'error', 'snapshot': 'published', 'error': 'ValueError'})
        self.assertNotIn('hunter2', json.dumps(WL.status()))

    def test_startups_own_rebuild_goes_first(self):
        self.publish({'format': 1, 'pages': []})
        startup.state['status'] = 'rebuilding'
        self.assertEqual(self.once(FakeSite('x'))[0], 'waiting')

    def test_a_failure_backs_off_and_a_moved_pointer_starts_over(self):
        self.publish({'format': 1, 'pages': [], 'compatibility_version': 1})
        calls = []

        def failing(*a, **k):
            calls.append(k['root'])
            k['status']('failed', 'builder exit 1')
            return False
        out, act = self.once(FakeSite('x'), rebuild=failing)
        self.assertEqual((out, act, len(calls)), ('failed', [], 1))
        self.assertEqual(calls[0].name, f'tree-{BP.read_pointer(self.store)[0]["content_state"][:16]}')
        self.assertFalse(calls[0].exists())   # a tree that failed is materialized again next time
        self.assertEqual(self.once(FakeSite('x'), rebuild=failing)[0], 'waiting')
        self.assertEqual(len(calls), 1)

        def moving(*a, **k):
            self.publish({'format': 1, 'pages': [], 'compatibility_version': 1, 'other': 1}, commit='b' * 40)
            return False
        RC._backoff.clear()
        self.assertEqual(self.once(FakeSite('x'), rebuild=moving)[0], 'moved')

    def test_a_recorded_resource_failure_is_not_materialized_again(self):
        ptr = self.publish({'format': 1, 'pages': [], 'compatibility_version': 1})
        gen = self.work / f'gen-{ptr["content_state"][:16]}'
        self.work.mkdir(parents=True)
        startup.builder.failed_path(gen).write_text(json.dumps({
            'exit_code': startup.builder.EXIT_MEMORY, 'content_state': ptr['content_state'],
            'build_identity': M.build_identity()}))
        self.assertEqual(self.once(FakeSite('x'), rebuild=lambda *a, **k: self.fail('built'))[0], 'failed')
        self.assertFalse(any(p.name.startswith('tree-') for p in self.work.iterdir()))

    def test_a_timeout_is_recorded_and_not_retried(self):
        rebuilt = self.dir / 'gen'

        def hang(cmd, timeout, pass_fds):
            raise subprocess.TimeoutExpired(cmd, timeout)
        ok = startup.rebuild(routes.build_site, routes.GenerationRefused, lambda s: None, rebuilt=rebuilt,
                             run=hang, identities=('s' * 64, 'b' * 64), status=lambda *a: None)
        self.assertFalse(ok)
        self.assertEqual(startup.failed_before(rebuilt, 's' * 64, 'b' * 64)['reason'], 'time')


class RecordStatus(unittest.TestCase):
    def test_a_store_without_a_record_counts_as_read(self):
        """No record yet is a successful read: status reports when it was last read, so the staleness check does
        not take an absent record for a stopped thread."""
        saved = dict(RC._record)
        self.addCleanup(RC._record.update, saved)
        RC._record.update(latest=None, read_at=None, ok_at=None, error=None)
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        self.assertIsNone(RC.status()['record_read_at'])
        self.assertIsNone(RC.read_record(BP.DirStore(d)))
        self.assertIsNotNone(RC.status()['record_read_at'])
        self.assertIsNone(RC.status()['record'])
        self.assertTrue(RC.record_known())


class SuppressionPoll(unittest.TestCase):
    """A newer blob record applies to the active generation at once, without a rebuild (design 7.2, step 1)."""

    @classmethod
    def setUpClass(cls):
        cls.site = routes.build_site(environ={'SEARCH_HYBRID': '0'})

    def setUp(self):
        from app import site as site_mod
        self.site_mod = site_mod
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.store = BP.DirStore(self.dir / 'store')
        saved_site, saved_floor = site_mod.current(), site_mod.floor()
        self.addCleanup(site_mod.activate, saved_site)
        self.addCleanup(site_mod._floor.update, record=saved_floor)
        self.addCleanup(RC._record.update, latest=None, read_at=None)
        site_mod._floor['record'] = (0, frozenset())
        site_mod.activate(self.site)

    def poll(self):
        return RC.poll_record(self.store, self.site_mod.current, self.site_mod.activate)

    def test_a_newer_record_is_applied_at_once(self):
        arts = self.site.wiki.articles
        slug = next(s for s in sorted(arts) if arts[s]['links'])
        digest = S_._own(self.site.suppression.sources[slug])
        self.assertEqual(self.poll(), 'none')
        BP.add_to_record(self.store, [digest])
        self.assertEqual(self.poll(), 'applied')
        new = self.site_mod.current()
        self.assertEqual((new.suppression.version, new.suppression.redacted), (1, {slug}))
        self.assertTrue(new.suppression.withheld)
        self.assertNotEqual(new.generation, self.site.generation)
        self.assertIs(new.wiki, self.site.wiki)   # the same generation's pages: no rebuild
        self.assertEqual(self.poll(), 'same')
        self.assertEqual(RC.status()['record'], 1)
        self.site_mod.activate(self.site)   # any later activation (startup's, say) is served under the floor
        self.assertEqual(self.site_mod.current().suppression.redacted, {slug})
        (self.dir / 'store' / BP.RECORD).write_text('not json')
        with self.assertRaises(ValueError):   # unreadable: the pass stops (fail closed)
            self.poll()

    def test_hashes_count_not_only_the_version(self):
        arts = self.site.wiki.articles
        a, b = sorted(arts)[:2]
        # The site serves (2, {a}) from its mirror; the blob holds (2, {b}): same version, another hash.
        self.site_mod.raise_floor((2, frozenset([S_._own(self.site.suppression.sources[a])])))
        self.site_mod.activate(self.site)
        self.store.put(BP.RECORD, S_.to_bytes((2, frozenset([S_._own(self.site.suppression.sources[b])]))))
        self.assertEqual(self.poll(), 'applied')
        sup = self.site_mod.current().suppression
        self.assertEqual((sup.version, sup.redacted), (2, {a, b}))   # no invented version

    def test_a_built_generation_is_activated_only_after_the_record_is_read_again(self):
        activated = []
        go = RC._checked_activation(self.store, activated.append)
        go('generation')
        self.assertEqual(activated, ['generation'])
        (self.dir / 'store' / 'visibility').mkdir(parents=True, exist_ok=True)
        (self.dir / 'store' / BP.RECORD).write_text('{')
        with self.assertRaises(ValueError):
            go('another')
        self.assertEqual(activated, ['generation'])


class EndToEnd(unittest.TestCase):
    def test_an_edit_published_to_the_store_is_served_without_a_deploy(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        marker = 'Reconciled-from-the-store-marker'
        files, man, slug = edited_copy(d / 'src', marker)
        store = BP.DirStore(d / 'store')
        BP.publish(store, files, man, 'c' * 40, log=lambda m: None)
        ptr = BP.read_pointer(store)[0]
        # STORE=off inherited from the caller would leave the site without a store, and the subprocess would wait
        # out its 900 s loop for a content state that never comes: every store variable is set here.
        env = {k: v for k, v in os.environ.items() if k not in STORE_ENV}
        env.pop('STATIC_MEDIA_BASE_URL', None)   # the default: blob storage
        env = {**env, 'STORE_DIR': str(d / 'store'), 'WAREHOUSE_AUTOLOAD': '0',
               'APPSETTING_SQL_CONNECTION_STRING': '', 'SEARCH_HYBRID': '0', 'TMP': str(d), 'TEMP': str(d),
               'TMPDIR': str(d)}
        env.pop('WEBSITE_SITE_NAME', None)
        code = f'''
import json, time
t = time.time()
from app import app, reconcile, routes
from app.site import current
if routes._store is None:
    raise SystemExit('no store configured in the subprocess: nothing would ever be reconciled')
c = app.test_client()
before = '{marker}' in c.get('/library/{slug}').get_data(as_text=True)
while time.time() - t < 900 and (current().identities['content_state'] != '{ptr["content_state"]}'
                                 or reconcile.state['status'] != 'current'):   # activated, then reported
    time.sleep(1)
r = c.get('/library/{slug}')
v = c.get('/api/version').get_json()
html = r.get_data(as_text=True)
print('RESULT ' + json.dumps({{'before': before, 'after': '{marker}' in html,
      'figure': 'blob.core.windows.net/images/wiki/{slug}/{FIGURE_HASH[:16]}/{FIGURE}' in html,
      'status': r.status_code, 'content_state': v['content_state'], 'store': v['store']['status']}}))
'''
        r = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, cwd=str(ROOT), env=env,
                           timeout=1200)
        line = [x for x in r.stdout.splitlines() if x.startswith('RESULT ')]
        self.assertTrue(line, r.stderr[-3000:])
        out = json.loads(line[-1][7:])
        self.assertEqual(out, {'before': False, 'after': True, 'figure': True, 'status': 200,
                               'content_state': ptr['content_state'], 'store': 'current'}, r.stderr[-3000:])


if __name__ == '__main__':
    unittest.main(verbosity=1)
