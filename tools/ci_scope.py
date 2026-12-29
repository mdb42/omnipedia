"""Whether a change needs the test jobs: not when every changed file is documentation (pipeline redesign, change 3;
docs/design/pipeline.md). Used by the first job of .github/workflows/main_omniverse.yml.

    python tools/ci_scope.py BASE HEAD        (a pull request: BASE is the base branch's commit)
    python tools/ci_scope.py --live HEAD      (a push to main: BASE is the commit the live site runs)

Prints one line with the reason; the last word is `tests=yes` or `tests=no`. Documentation is the deploy rule's
(tools/deploy_needed.py): files under docs/ except the review ledger and the pass registry (the site and the tests read
both), and Markdown at the top of the repository. No test reads those files; the personal-paths check, which does,
runs in the first job on every change. Anything uncertain runs the tests: no base (a manual run, a new branch), a base
this clone lacks, git failing, or nothing changed.

A push to main compares with the live commit, the same base as the deploy decision (fix 1 of the review of
2026-12-29, docs/design/pipeline.md). Comparing with the commit before the push let a documentation push skip the tests
while the deploy, comparing with the live commit, shipped an earlier code commit whose own run had been cancelled. With
one base the two agree: documentation alone since the live commit means no tests and no deploy. The live commit must
be an ancestor of HEAD; the site not answering, or a live commit off this line, runs the tests. Every live commit passed
the tests on main, since the deploy job refuses to deploy after skipped tests (the second guard, in the workflow).
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
from deploy_needed import _DOCS, IMPORTED, live_commit  # noqa: E402


def documentation_only(changed):
    return bool(changed) and all(_DOCS.match(f) and f not in IMPORTED for f in changed)


def decide(base, head, git=None, ancestor=False):
    """(tests?, reason). With ancestor=True, BASE must be an ancestor of HEAD (the live commit)."""
    git = git or (lambda *a: subprocess.run(['git', *a], capture_output=True, text=True))
    if not base or set(base) == {'0'}:
        return True, 'no base commit to compare with'
    if ancestor and git('merge-base', '--is-ancestor', base, head).returncode != 0:
        return True, f'{base[:7]} is not an ancestor of {head[:7]}'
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


def decide_live(head, site='https://omnipedia.tech', git=None):
    """(tests?, reason) for a push to main: compared with the commit the live site runs."""
    live = live_commit(site)
    if not live:
        return True, 'the live site did not say which commit it runs'
    tests, reason = decide(live, head, git, ancestor=True)
    return tests, f'{reason} (the live commit)'


if __name__ == '__main__':
    args = sys.argv[1:]
    if args[:1] == ['--live']:
        tests, reason = decide_live((args[1:] + ['HEAD'])[0] or 'HEAD')
    else:
        base, head = (args + ['', ''])[:2]
        tests, reason = decide(base, head or 'HEAD')
    print(f'{reason}: tests={"yes" if tests else "no"}')
