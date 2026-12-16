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
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import blob_provider as BP  # noqa: E402
from app import manifest as M  # noqa: E402
from app import reconcile as RC  # noqa: E402
from app import routes  # noqa: E402
from app import startup  # noqa: E402
from app.tree import REPO, Tree  # noqa: E402


class FakeSuppression:
    def __init__(self, version):
        self.version = version


class FakeSite:
    def __init__(self, state, suppression=0):
        self.identities = {'content_state': state}
        self.generation = 'f' * 64
        self.suppression = FakeSuppression(suppression)


def edited_copy(directory, slug_marker):
    """This working tree's content in `directory`, one page edited; returns (files, manifest, slug)."""
    files = BP.tree_files(REPO)
    page = next(p for p in sorted(files) if p.startswith('app/content/wiki/') and p.endswith('.md'))
    files[page] = files[page] + f'\n\n{slug_marker}\n'.encode()   # a paragraph at the end (CRLF or LF alike)
    for path, data in files.items():
        out = Path(directory) / path
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
    man = M.build_manifest(directory, aliases=routes.SLUG_ALIASES)
    return files, man, Path(page).stem


class Once(unittest.TestCase):
    def setUp(self):
        self.dir = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, self.dir, True)
        self.store = BP.DirStore(self.dir / 'store')
        self.work = self.dir / 'work'
        RC._backoff.clear()
        RC._skipped.clear()
        RC._active.update(dir=None, tree=None, gen_name=None, previous=set(), depth=None)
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


class EndToEnd(unittest.TestCase):
    def test_an_edit_published_to_the_store_is_served_without_a_deploy(self):
        d = Path(tempfile.mkdtemp())
        self.addCleanup(shutil.rmtree, d, True)
        marker = 'Reconciled-from-the-store-marker'
        files, man, slug = edited_copy(d / 'src', marker)
        store = BP.DirStore(d / 'store')
        BP.publish(store, files, man, 'c' * 40, log=lambda m: None)
        ptr = BP.read_pointer(store)[0]
        env = {**os.environ, 'STORE_DIR': str(d / 'store'), 'WAREHOUSE_AUTOLOAD': '0',
               'APPSETTING_SQL_CONNECTION_STRING': '', 'SEARCH_HYBRID': '0', 'TMP': str(d), 'TEMP': str(d),
               'TMPDIR': str(d)}
        env.pop('WEBSITE_SITE_NAME', None)
        code = f'''
import json, time
t = time.time()
from app import app, reconcile
from app.site import current
c = app.test_client()
before = '{marker}' in c.get('/wiki/{slug}').get_data(as_text=True)
while time.time() - t < 900 and (current().identities['content_state'] != '{ptr["content_state"]}'
                                 or reconcile.state['status'] != 'current'):   # activated, then reported
    time.sleep(1)
r = c.get('/wiki/{slug}')
v = c.get('/api/version').get_json()
print('RESULT ' + json.dumps({{'before': before, 'after': '{marker}' in r.get_data(as_text=True),
      'status': r.status_code, 'content_state': v['content_state'], 'store': v['store']['status']}}))
'''
        r = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, cwd=str(ROOT), env=env,
                           timeout=1200)
        line = [x for x in r.stdout.splitlines() if x.startswith('RESULT ')]
        self.assertTrue(line, r.stderr[-3000:])
        out = json.loads(line[-1][7:])
        self.assertEqual(out, {'before': False, 'after': True, 'status': 200, 'content_state': ptr['content_state'],
                               'store': 'current'}, r.stderr[-3000:])


if __name__ == '__main__':
    unittest.main(verbosity=1)
