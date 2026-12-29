"""Whether a change needs the test jobs: not when every changed file is documentation (pipeline redesign, change 3;
docs/design/pipeline.md). Used by the first job of .github/workflows/main_omniverse.yml.

    python tools/ci_scope.py BASE HEAD        (a pull request: BASE is the base branch's commit)
    python tools/ci_scope.py --push BEFORE HEAD   (a push to main: BEFORE is the commit before the push)

Prints one line with the reason; the last word is `tests=yes` or `tests=no`. Documentation is the deploy rule's
(tools/deploy_needed.py): files under docs/ except the review ledger and the pass registry (the site and the tests read
both), and Markdown at the top of the repository. No test reads those files; the personal-paths check, which does,
runs in the first job on every change. Anything uncertain runs the tests: no base (a manual run, a new branch), a base
this clone lacks, git failing, or nothing changed.

A push to main runs the tests when either the push itself (BEFORE..HEAD) changes more than documentation, or the
deploy decision (tools/deploy_needed.py: HEAD against the commit the live site runs, with the store's status) says a
deploy is due; the site not answering runs them too. History:

- Comparing only with the commit before the push let a documentation push skip the tests while the deploy, comparing
  with the live commit, shipped an earlier code commit whose own run had been cancelled (fix 1 of the review of
  2026-12-29, docs/design/pipeline.md). The second condition closes that: such a push makes a deploy due.
- Comparing only with the live commit (fix 1 as first shipped, #21) was safe but rarely skipped: the live commit moves
  only on a deploy, and content reaches the site through the store without one, so live..HEAD usually holds pages and
  every documentation push ran the full tests (Claude Opus 5.6's follow-up on fix 1). Content published through the
  store needs no deploy, so now it does not make a later documentation push test.

What this gives up: if a content merge's own run on main was cancelled or failed, a later documentation push does not
test that content again. Publishing never waited for those tests, and the pull request tested it. Skipped tests mean no
deploy was due when the decision was made; the deploy job still refuses to deploy after skipped tests (the second
guard, in the workflow), so a disagreement later (the store's status changing between the two jobs) fails loudly.
"""
import subprocess
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import deploy_needed  # noqa: E402
from deploy_needed import _DOCS, IMPORTED  # noqa: E402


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


def decide_push(before, head, site='https://omnipedia.tech', git=None, version=None):
    """(tests?, reason) for a push to main (above). `version` stands in for the live site in tests."""
    tests, reason = decide(before, head, git)
    if tests:
        return True, f'{reason} (this push)'
    live, store_live = (version or deploy_needed.live_version)(site)
    if not live:
        return True, f'{reason} (this push), but the live site did not say which commit it runs'
    due, why = deploy_needed.decide(head, live, store_live and deploy_needed.SKIP_PUBLISHED_CONTENT)
    if due:
        return True, f'{reason} (this push), but a deploy is due: {why}'
    return False, f'{reason} (this push), and no deploy is due: {why}'


if __name__ == '__main__':
    args = sys.argv[1:]
    if args[:1] == ['--push']:
        before, head = (args[1:] + ['', ''])[:2]
        tests, reason = decide_push(before, head or 'HEAD')
    else:
        base, head = (args + ['', ''])[:2]
        tests, reason = decide(base, head or 'HEAD')
    print(f'{reason}: tests={"yes" if tests else "no"}')
