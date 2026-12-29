"""Whether a change needs the test jobs: not when every changed file is documentation (pipeline redesign, change 3;
docs/design/pipeline.md). Used by the first job of .github/workflows/main_omniverse.yml.

    python tools/ci_scope.py BASE HEAD

Prints one line with the reason; the last word is `tests=yes` or `tests=no`. Documentation is the deploy rule's
(tools/deploy_needed.py): files under docs/ except the review ledger and the pass registry (the site and the tests read
both), and Markdown at the top of the repository. No test reads those files; the personal-paths check, which does,
runs in the first job on every change. Anything uncertain runs the tests: no base (a manual run, a new branch), a base
this clone lacks, git failing, or nothing changed.
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from deploy_needed import _DOCS, IMPORTED  # noqa: E402


def documentation_only(changed):
    return bool(changed) and all(_DOCS.match(f) and f not in IMPORTED for f in changed)


def decide(base, head, git=None):
    """(tests?, reason)."""
    git = git or (lambda *a: subprocess.run(['git', *a], capture_output=True, text=True))
    if not base or set(base) == {'0'}:
        return True, 'no base commit to compare with'
    diff = git('diff', '--name-only', base, head)
    if diff.returncode != 0:
        return True, f'the changed files since {base[:7]} could not be listed'
    changed = [f for f in diff.stdout.splitlines() if f]
    if not changed:
        return True, f'no files changed since {base[:7]}'
    if documentation_only(changed):
        return False, f'only documentation changed since {base[:7]} ({len(changed)} files)'
    other = [f for f in changed if not documentation_only([f])]
    return True, f'{len(other)} of {len(changed)} changed files are not documentation, e.g. {other[0]}'


if __name__ == '__main__':
    base, head = (sys.argv[1:] + ['', ''])[:2]
    tests, reason = decide(base, head or 'HEAD')
    print(f'{reason}: tests={"yes" if tests else "no"}')
