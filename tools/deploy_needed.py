"""Decide whether a push to main needs a deploy: not when every file changed since the commit the live
site runs is documentation. Used by the deploy job (.github/workflows/main_omniverse.yml).

    python tools/deploy_needed.py <commit to deploy> [--site https://omnipedia.tech]

Prints one line with the reason and exits 0; the last word of the line is `deploy=yes` or `deploy=no`.
The live commit comes from /api/version (written at deploy as app/content/.commit). Anything uncertain
deploys: the site not answering, a commit this clone does not have, a live commit that is not an ancestor
of the one to deploy. A restart costs a minute of slower responses and a warehouse load, which a change
to docs/ never needs.

What counts as documentation: files under docs/ and Markdown files at the top of the repository. The
review ledger and the pass registry are the exceptions: the warehouse imports the ledger and the site reads
both at startup for each page's review status (app/review_status.py), so a change to either deploys. tools/ changes deploy
too (the deploy job builds the warehouse snapshot with tools/db/load.py). Tests: tools/test_responses.py.
"""
import argparse
import json
import re
import subprocess
import urllib.request

IMPORTED = {'docs/review-ledger.tsv', 'docs/review-passes.tsv'}
_DOCS = re.compile(r'^(docs/.+|[^/]+\.md)$')


def needs_deploy(changed):
    """The changed files that make a deploy necessary (empty: none do)."""
    return [f for f in changed if f in IMPORTED or not _DOCS.match(f)]


def live_commit(site, timeout=20):
    try:
        with urllib.request.urlopen(f'{site}/api/version', timeout=timeout) as r:
            commit = json.load(r).get('commit')
        return commit if isinstance(commit, str) and re.fullmatch(r'[0-9a-f]{40}', commit) else None
    except Exception:  # noqa: BLE001 - not answering, not JSON, an older site without the route: deploy
        return None


def _git(*args):
    return subprocess.run(['git', *args], capture_output=True, text=True)


def decide(head, live):
    """(deploy?, reason)."""
    if not live:
        return True, 'the live site did not say which commit it runs'
    if live == head:
        return False, f'the live site already runs {head[:7]}'
    if _git('merge-base', '--is-ancestor', live, head).returncode != 0:
        return True, f'the live commit {live[:7]} is not an ancestor of {head[:7]}'
    diff = _git('diff', '--name-only', live, head)
    if diff.returncode != 0:
        return True, 'the changed files could not be listed'
    changed = [f for f in diff.stdout.splitlines() if f]
    need = needs_deploy(changed)
    if need:
        return True, f'{len(need)} of {len(changed)} changed files since {live[:7]} are deployed, e.g. {need[0]}'
    return False, f'only documentation changed since {live[:7]} ({len(changed)} files)'


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('head')
    p.add_argument('--site', default='https://omnipedia.tech')
    a = p.parse_args()
    deploy, reason = decide(a.head, live_commit(a.site))
    print(f'{reason}: deploy={"yes" if deploy else "no"}')
