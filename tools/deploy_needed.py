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
both at startup for each page's review status (app/review_status.py), so a change to either deploys. tools/ is never deployed; only what the deploy
job runs from it deploys: tools/db/ (the warehouse snapshot, tools/db/load.py, with its migrations and chunker) and
tools/search/ (the dense index, tools/search/dense_build.py, and the query files the snapshot reads). Experiment
scripts, figure scripts, analysis, vault and storage tools, and requirements-dev.txt change nothing the site runs
(pipeline redesign, docs/design/pipeline.md). Tests: tools/test_responses.py.

Published content (content store step 4): once the live site reports that it reconciles with the blob provider
(`store.status` in /api/version is `current`, or `building`: it is building a published state, usually the very
commit being decided, since publishing takes about 10 minutes and the build job 20), a change to content alone (pages, the page lock, the bibliography's
files, the suppression record, the list of mechanical commits, the ledger and registry) need not deploy: the publishing job
(.github/workflows/publish.yml) publishes it and the site builds it in the background. Figures, demos, code and
COMPATIBILITY still deploy.

Figures and demos (pipeline redesign, change 2): the blob manifest is published with the content, with the committed
hashes of every file under app/static/wiki/, and a build of a published tree serves a file from blob when the manifest
holds its committed hash (app/static_media.py, use_tree). So while the store is live, a changed figure or demo needs no
deploy when the manifest at this commit lists it with its hash (synced before the pull request, as the style guide
asks), nor when it was removed; one not synced still deploys, so that /static has it. On (SKIP_PUBLISHED_CONTENT) since the publishing test of 2026-12-17 (IR unit 9, #366: the
store served the new pages 23 minutes after the merge, before the fallback deploy landed), after step 4 part 2 loaded
the warehouse per publication and the staleness check began alerting when publication stops. A manual run of the
workflow still deploys.
"""
import argparse
import hashlib
import json
import re
import subprocess
import urllib.request
from pathlib import Path

SKIP_PUBLISHED_CONTENT = True    # on since the publishing test (2026-12-17, #366)
IMPORTED = {'docs/review-ledger.tsv', 'docs/review-passes.tsv'}
_DOCS = re.compile(r'^(docs/.+|[^/]+\.md)$')
# Local tooling: never deployed, and nothing the deploy job runs (it runs tools/db/ and tools/search/ only).
_LOCAL = re.compile(r'^(tools/(?!db/|search/).+|requirements-dev\.txt)$')
STORE_LIVE = ('current', 'building')   # the site reconciles with the store (app/reconcile.py statuses)
# What the publishing job publishes (app/blob_provider.py, tree_files): served without a deploy once the store is live.
_PUBLISHED = re.compile(r'^(app/content/(wiki|library)/[^/]+\.md|app/content/pages\.lock\.json'
                        r'|app/content/bibliography/(ids\.lock|overrides|enrichment)\.json'
                        r'|app/content/suppressed\.json|app/content/\.mechanical-commits'
                        r'|app/static/wiki/blob-manifest\.json'
                        r'|docs/review-ledger\.tsv|docs/review-passes\.tsv)$')
ROOT = Path(__file__).resolve().parents[1]
_ASSET = re.compile(r'^app/static/(wiki/.+)$')
_TEXT = {'.svg', '.js', '.json', '.css', '.html', '.txt'}   # hashed with LF line ends (app/static_media.py, TEXT_SUFFIXES)


def asset_sha256(path):
    data = Path(path).read_bytes()
    return hashlib.sha256(data.replace(b'\r\n', b'\n') if Path(path).suffix.lower() in _TEXT else data).hexdigest()


def synced_asset(f, root=ROOT, _manifest={}):
    """Whether a changed file under app/static/wiki/ reaches the site through the store: removed, or listed in the
    blob manifest at this commit with its hash."""
    m = _ASSET.match(f)
    if not m:
        return False
    file = Path(root) / f
    if not file.exists():
        return True
    if root not in _manifest:
        try:
            data = json.loads((Path(root) / 'app/static/wiki/blob-manifest.json').read_text(encoding='utf-8'))
            # Format 2 only (blobs by hash, app/static_media.py manifest_objects): a format 1 manifest names
            # overwritten blobs, which the site no longer serves, so its figures need /static and a deploy.
            _manifest[root] = data['objects'] if data.get('format') == 2 and isinstance(data.get('objects'), dict) else {}
        except (OSError, ValueError, KeyError, AttributeError):
            _manifest[root] = {}
    try:
        return _manifest[root].get(m.group(1)) == asset_sha256(file)
    except OSError:
        return False


def needs_deploy(changed, store_live=False, root=ROOT):
    """The changed files that make a deploy necessary (empty: none do)."""
    return [f for f in changed if not (store_live and (_PUBLISHED.match(f) or synced_asset(f, root)))
            and not _LOCAL.match(f) and (f in IMPORTED or not _DOCS.match(f))]


def live_version(site, timeout=20):
    """(commit or None, whether the site reconciles with the store)."""
    try:
        with urllib.request.urlopen(f'{site}/api/version', timeout=timeout) as r:
            v = json.load(r)
        commit = v.get('commit')
        store = v.get('store') or {}
        ok = isinstance(commit, str) and re.fullmatch(r'[0-9a-f]{40}', commit)
        return (commit if ok else None), isinstance(store, dict) and store.get('status') in STORE_LIVE
    except Exception:  # noqa: BLE001 - not answering, not JSON, an older site without the route: deploy
        return None, False


def live_commit(site, timeout=20):
    return live_version(site, timeout)[0]


def _git(*args):
    return subprocess.run(['git', *args], capture_output=True, text=True)


def decide(head, live, store_live=False):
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
    need = needs_deploy(changed, store_live)
    if need:
        return True, f'{len(need)} of {len(changed)} changed files since {live[:7]} are deployed, e.g. {need[0]}'
    kinds = ['documentation']
    if store_live and any(_PUBLISHED.match(f) for f in changed):
        kinds.append('published content')
    if store_live and any(_ASSET.match(f) and not _PUBLISHED.match(f) for f in changed):
        kinds.append('synced figures')
    if any(_LOCAL.match(f) for f in changed):
        kinds.append('local tooling')
    what = kinds[0] if len(kinds) == 1 else ', '.join(kinds[:-1]) + ' and ' + kinds[-1]
    return False, f'only {what} changed since {live[:7]} ({len(changed)} files)'


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('head')
    p.add_argument('--site', default='https://omnipedia.tech')
    a = p.parse_args()
    commit, store_live = live_version(a.site)
    deploy, reason = decide(a.head, commit, store_live and SKIP_PUBLISHED_CONTENT)
    print(f'{reason}: deploy={"yes" if deploy else "no"}')
