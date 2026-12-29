"""Tests for tools/ci_scope.py: documentation alone skips the test jobs; anything uncertain runs them."""
import sys
import unittest
import unittest.mock
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import ci_scope  # noqa: E402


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


if __name__ == '__main__':
    unittest.main(verbosity=1)
