"""Tests for tools/ci_scope.py: documentation alone skips the test jobs; anything uncertain runs them."""
import subprocess
import sys
import tempfile
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import ci_scope  # noqa: E402
import deploy_needed  # noqa: E402


def fake_git(stdout, returncode=0):
    return lambda *a: unittest.mock.Mock(returncode=returncode, stdout=stdout)


class CiScope(unittest.TestCase):
    def test_documentation_only(self):
        doc = ci_scope.documentation_only
        self.assertTrue(doc(['docs/plan.md', 'docs/design/pipeline.md', 'README.md', 'CLAUDE.md', 'LICENSE.md']))
        for path in ('docs/review-ledger.tsv', 'docs/review-passes.tsv', 'app/content/library/a.md', 'LICENSE',
                     'app/README.md', 'tools/README.md', '.github/workflows/main_omniverse.yml', 'docs'):
            self.assertFalse(doc(['docs/plan.md', path]), path)
        self.assertFalse(doc([]))

    def test_decisions(self):
        a, b = 'a' * 40, 'b' * 40
        self.assertEqual(ci_scope.decide(a, b, fake_git('docs/plan.md\nREADME.md\n')),
                         (False, 'only documentation changed since aaaaaaa (2 files)'))
        tests, reason = ci_scope.decide(a, b, fake_git('docs/plan.md\napp/routes.py\n'))
        self.assertTrue(tests)
        self.assertIn('app/routes.py', reason)
        self.assertTrue(ci_scope.decide(a, b, fake_git('', returncode=128))[0])   # a base this clone lacks
        self.assertTrue(ci_scope.decide(a, b, fake_git(''))[0])                   # nothing changed
        self.assertTrue(ci_scope.decide('', b, fake_git('docs/plan.md\n'))[0])     # a manual run
        self.assertTrue(ci_scope.decide('0' * 40, b, fake_git('docs/plan.md\n'))[0])   # a new branch

    def test_this_clone(self):
        tests, reason = ci_scope.decide('HEAD', 'HEAD')
        self.assertTrue(tests, reason)   # no change: the tests run

    def test_live_base(self):
        a, b = 'a' * 40, 'b' * 40
        with unittest.mock.patch.object(ci_scope, 'live_commit', return_value=None):
            self.assertTrue(ci_scope.decide_live(b, git=fake_git('docs/plan.md\n'))[0])   # the site not answering
        with unittest.mock.patch.object(ci_scope, 'live_commit', return_value=a):
            self.assertFalse(ci_scope.decide_live(b, git=fake_git('docs/plan.md\n'))[0])
            # A live commit off this line (merge-base --is-ancestor fails): the tests run.
            self.assertTrue(ci_scope.decide_live(b, git=fake_git('docs/plan.md\n', returncode=1))[0])


class CancelledCodeThenDocs(unittest.TestCase):
    """Fix 1 of the review of 2026-12-29: code commit A reaches main but its run is cancelled, so the site still runs L;
    documentation commit B follows. B's run must test, because its deploy ships A."""

    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

        def git(*a):
            return subprocess.run(['git', '-C', str(self.root), *a], capture_output=True, text=True)
        self.git = git
        git('init', '-q')
        git('config', 'user.email', 'test@example.invalid')
        git('config', 'user.name', 'test')
        git('config', 'core.autocrlf', 'false')

        def commit(path, text):
            f = self.root / path
            f.parent.mkdir(parents=True, exist_ok=True)
            f.write_text(text)
            git('add', path)
            git('commit', '-q', '-m', path)
            return git('rev-parse', 'HEAD').stdout.strip()
        self.live = commit('app/routes.py', 'v1\n')
        self.a = commit('app/routes.py', 'v2\n')
        self.b = commit('docs/plan.md', 'plan\n')

    def tearDown(self):
        self.tmp.cleanup()

    def deploy(self, head, live):
        with unittest.mock.patch.object(deploy_needed, '_git', self.git):
            return deploy_needed.decide(head, live)[0]

    def test_the_old_base_skipped_the_tests(self):
        # The hole: compared with the commit before the push, B is documentation alone, but the deploy ships A.
        self.assertFalse(ci_scope.decide(self.a, self.b, self.git)[0])
        self.assertTrue(self.deploy(self.b, self.live))

    def test_the_live_base_tests(self):
        with unittest.mock.patch.object(ci_scope, 'live_commit', return_value=self.live):
            tests, reason = ci_scope.decide_live(self.b, git=self.git)
        self.assertTrue(tests, reason)
        self.assertIn('app/routes.py', reason)

    def test_one_base_agrees(self):
        # From the same base, no tests implies no deploy: the deploy job's guard (no deploy after skipped tests)
        # then never fires on an honest run.
        with unittest.mock.patch.object(ci_scope, 'live_commit', return_value=self.a):
            self.assertFalse(ci_scope.decide_live(self.b, git=self.git)[0])
        self.assertFalse(self.deploy(self.b, self.a))


class Concurrency(unittest.TestCase):
    """Fix 3 of the review of 2026-12-29: no run of main is cancelled (cancelling one partway through its deploy can
    leave no site); pull requests still cancel older runs; deploys queue one at a time. Read as text, since the
    runners' requirements have no YAML parser."""

    def setUp(self):
        text = (Path(__file__).parents[1] / '.github/workflows/main_omniverse.yml').read_text()
        top, _, rest = text.partition('\njobs:')
        self.top = top
        self.deploy = rest.partition('\n  deploy:')[2].partition('\n    steps:')[0]

    def test_main_runs_are_never_cancelled(self):
        # Every run that is not a pull request gets its own group, so cancel-in-progress never meets another run.
        self.assertIn("group: ${{ github.workflow }}-${{ github.event_name == 'pull_request' && github.ref "
                      "|| github.run_id }}", self.top)

    def test_deploys_queue(self):
        self.assertIn('group: production-deploy', self.deploy)
        self.assertIn('cancel-in-progress: false', self.deploy)


if __name__ == '__main__':
    unittest.main(verbosity=1)
