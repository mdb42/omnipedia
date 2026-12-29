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


class PushToMain(unittest.TestCase):
    """A push to main (tools/ci_scope.py --push): the tests run when the push changes more than documentation or a
    deploy is due. The four cases of Claude Opus 5.6's follow-up on fix 1, in a throwaway repository: L the live code,
    A code whose run was cancelled, B documentation, C a page (content), D documentation."""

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
        self.c = commit('app/content/library/x.md', 'page\n')
        self.d = commit('docs/plan.md', 'plan 2\n')

    def tearDown(self):
        self.tmp.cleanup()

    def push(self, before, head, live, store_live=True):
        with unittest.mock.patch.object(deploy_needed, '_git', self.git):
            return ci_scope.decide_push(before, head, git=self.git, version=lambda site: (live, store_live))

    def test_code_cancelled_then_documentation_tests(self):
        # The hole fix 1 closed: the push is documentation alone, but its deploy would ship A.
        tests, reason = self.push(self.a, self.b, self.live)
        self.assertTrue(tests, reason)
        self.assertIn('a deploy is due', reason)
        self.assertIn('app/routes.py', reason)

    def test_content_then_documentation_skips_while_the_store_is_live(self):
        # The site runs B; the page C reached it through the store. D, documentation, needs no tests.
        tests, reason = self.push(self.c, self.d, self.b)
        self.assertFalse(tests, reason)
        self.assertIn('no deploy is due', reason)

    def test_content_then_documentation_tests_when_the_store_is_not_live(self):
        self.assertTrue(self.push(self.c, self.d, self.b, store_live=False)[0])

    def test_the_site_not_answering_tests(self):
        self.assertTrue(self.push(self.c, self.d, None)[0])

    def test_a_push_with_more_than_documentation_tests(self):
        self.assertTrue(self.push(self.b, self.c, self.b)[0])   # the page itself: tested, though no deploy is due
        self.assertTrue(self.push('', self.d, self.b)[0])         # no commit before the push: uncertain, tested

    def test_skipped_tests_mean_no_deploy(self):
        # The deploy job's guard (no deploy after skipped tests) never fires on an honest run.
        self.assertFalse(self.push(self.c, self.d, self.b)[0])
        with unittest.mock.patch.object(deploy_needed, '_git', self.git):
            self.assertFalse(deploy_needed.decide(self.d, self.b, True)[0])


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
