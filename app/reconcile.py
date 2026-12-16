"""Reconciling with the blob provider (content store step 4; docs/design/content-store.md, section 7.2).

When a store is configured (app/blob_provider.py, store_from_environ: on App Service, STORE_ACCOUNT_URL with the
site's managed identity), a background thread in each worker polls the pointer every POLL_S seconds. When the
published content state differs from the active generation's:

1. the published manifest's compatibility version must be one this code supports (else: log once, keep serving,
   and reconcile again after the next deploy);
2. the published tree is materialized into the local temporary directory (TREES/<content state>), every object
   verified against its hash;
3. the builder runs in its own process from that tree (app/builder.py --root), lending the active generation's
   pages, under the same cross-process lock, retries and resource-failure records as startup's recovery
   (app/startup.py: rebuild); the active generation keeps serving all the while;
4. the new generation is loaded strictly and activated in one assignment; trees and generations other than the active
   and the previous one are deleted (the next pass, under the lock).

Never backwards: a pointer at a commit older than the deployed one (by first-parent depth on main, which the deploy
writes to app/content/.commit-depth and the publisher to the pointer), older than the last activated state, or with an
older suppression record is not built (status `behind`): a deploy that ran before its publication keeps serving.

On a failure the pointer is read again first; if it moved, the run starts over rather than recording a failure for a
state that no longer exists. Each outcome is one log line, and /api/version reports the reconciliation status.
The suppression record (design section 10) is read first on every pass, before the pointer: a version newer than the
active generation's is applied to it at once (pages withheld, conservative mode; no rebuild), and every generation
activated here is checked against the newest record read before it serves. A record that cannot be read stops the
pass (nothing new is activated) and the active generation keeps its own (fail closed).
"""
import json
import shutil
import tempfile
import threading
import time
from pathlib import Path

from app import blob_provider as BP

POLL_S = 30
WORK = Path(tempfile.gettempdir()) / 'omnipedia-store'
state = {'status': 'off', 'detail': None, 'since': time.time(), 'published': None}
_started = threading.Lock()
_skipped = set()   # content states refused for compatibility, logged once each
# What reconciliation activated: the generation directory (None: startup's), its tree and generation names, the
# names of the ones before, and the commit depth of the activated state.
_active = {'dir': None, 'tree': None, 'gen_name': None, 'previous': set(), 'depth': None}
_record = {'latest': None, 'read_at': None}   # what the blob suppression record holds, as read; when
_backoff = {}   # content state -> (next attempt, delay): a failed state is retried after 10 minutes, doubling
BACKOFF_S, BACKOFF_MAX_S = 600, 6 * 3600


def log(msg):
    import sys
    print(f'reconcile: {msg}', file=sys.stderr, flush=True)


def _set(status, detail=None):
    state.update(status=status, detail=detail, since=time.time())


def once(store, build_site, refused, activate, current, work=WORK, rebuild=None, lock=None, deployed_depth=None):
    """One reconciliation pass. current(): the active Site (or None). Returns what happened, for logs and tests:
    'none' (no pointer), 'current', 'behind' (the pointer is older than what serves), 'waiting' (backing off or
    startup's own build runs), 'incompatible', 'activated', 'failed', 'moved'.
    lock: the cross-process build lock (startup's by default); deployed_depth: the deployed commit's depth
    (startup.commit_depth() by default)."""
    from app import manifest as M
    from app import startup
    rebuild = rebuild or startup.rebuild
    lock = lock or startup.build_lock()
    if startup.state['status'] == 'rebuilding':   # startup's own recovery build runs: one builder at a time
        return 'waiting'
    ptr, _ = BP.read_pointer(store)
    if ptr is None:
        return 'none'
    state['published'] = {'content_state': ptr['content_state'], 'state_version': ptr['state_version'],
                          'git_commit': ptr['git_commit']}
    site = current()
    if site is not None and site.identities.get('content_state') == ptr['content_state']:
        _set('current', ptr['content_state'][:12])
        return 'current'
    # Never roll back: a pointer older than the deployed commit (its publication failed or is still queued) or than
    # the last activated state, or one with an older suppression record, waits for a newer publication.
    floor = max(d for d in (_floor(deployed_depth), _active['depth'], -1) if d is not None)
    depth = ptr.get('commit_depth')
    sup = getattr(getattr(site, 'suppression', None), 'version', None)
    if (isinstance(depth, int) and depth < floor) or (depth is None and floor >= 0):
        _set('behind', f'published depth {depth}, serving {floor}')
        return 'behind'
    retry_at, delay = _backoff.get(ptr['content_state'], (0, 0))
    if time.time() < retry_at:
        return 'waiting'
    if ptr['content_state'] in _skipped:
        return 'incompatible'
    key = ptr['content_state'][:16]
    gen = work / f'gen-{key}'
    if startup.failed_before(gen, ptr['content_state'], M.build_identity()) is not None:
        _set('failed', 'resource failure for this content and code (not retried)')
        return 'failed'
    pub = BP.read_published(store, ptr)
    need = pub['manifest'].get('compatibility_version', 1)
    if need > M.SUPPORTED_COMPATIBILITY:
        _skipped.add(ptr['content_state'])
        log(f'state {ptr["state_version"]} needs compatibility {need}; this code supports '
            f'{M.SUPPORTED_COMPATIBILITY}: waiting for a deploy')
        _set('incompatible', f'needs {need}')
        return 'incompatible'
    if isinstance(sup, int) and pub['manifest'].get('suppression', 0) < sup:
        _set('behind', f'published suppression {pub["manifest"].get("suppression")}, serving {sup}')
        return 'behind'
    _set('building', ptr['content_state'][:12])
    work.mkdir(parents=True, exist_ok=True)
    tree = work / f'tree-{key}'
    statuses = []
    fd = startup._cross_process_lock(lock)   # one build at a time, across workers and startup's recovery
    try:
        _prune(work, keep={tree.name, gen.name})
        if not (tree / M.PUBLISHED).exists():   # written whole or not at all
            BP.materialize(store, pub, tree)
        ok = rebuild(build_site, refused, _checked_activation(store, activate), generation=_active['dir'] or startup.GENERATION, rebuilt=gen,
                     identities=(ptr['content_state'], M.build_identity()), root=tree,
                     status=lambda name, detail: statuses.append((name, detail)),
                     pass_fds=(fd,) if fd is not None else ())
        if not ok:   # a tree that failed is materialized again next time (it may be what failed)
            shutil.rmtree(tree, ignore_errors=True)
    finally:
        if fd is not None:
            import os
            os.close(fd)
    if ok:
        _active.update(previous={_active['tree'], _active['gen_name']} - {None}, tree=tree.name, gen_name=gen.name,
                       dir=gen, depth=depth if isinstance(depth, int) else _active['depth'])
        _backoff.pop(ptr['content_state'], None)
        _set('current', f'activated state {ptr["state_version"]} ({ptr["content_state"][:12]})')
        log(f'activated state {ptr["state_version"]} ({ptr["content_state"][:12]}, {ptr["git_commit"][:12]})')
        return 'activated'
    now, _ = BP.read_pointer(store)
    if now is not None and now['content_state'] != ptr['content_state']:
        return 'moved'
    if startup.failed_before(gen, ptr['content_state'], M.build_identity()) is not None:
        _set('failed', statuses[-1][1] if statuses else 'resource failure')
        log(f'state {ptr["state_version"]} failed ({state["detail"]}); not retried for this content and code')
        return 'failed'
    delay = min(max(delay * 2, BACKOFF_S), BACKOFF_MAX_S)
    _backoff[ptr['content_state']] = (time.time() + delay, delay)
    _set('failed', statuses[-1][1] if statuses else 'unknown')
    log(f'state {ptr["state_version"]} failed ({state["detail"]}); next attempt in {delay // 60:.0f} min')
    return 'failed'


def read_record(store):
    """Read the blob record and raise the process's suppression floor to it (app/site.py). Returns the record or None.
    Raises when it cannot be read."""
    from app import site as site_mod
    from app import suppression as S
    rec, _ = BP.read_record(store)
    if rec is None:
        return None
    _record['latest'] = S.cover(_record['latest'] or (0, frozenset()), rec)
    _record['read_at'] = time.time()
    site_mod.raise_floor(rec)
    return rec


def poll_record(store, current, activate):
    """Design 7.2, step 1: read the blob suppression record and apply it to the active generation at once when that
    does not already apply every hash in it (activation serves under the floor; app/site.py). Returns 'none' (no
    record), 'applied', 'same', or 'unavailable' (nothing active yet: startup's activation applies the floor).
    Raises when the record cannot be read."""
    from app import site as site_mod
    from app import suppression as S
    if read_record(store) is None:
        return 'none'
    site = current()
    if site is None:
        return 'unavailable'
    if S.covers(site.suppression, site_mod.floor()):
        return 'same'
    activate(site)   # re-activated under the floor: re-applied, or fail closed (app/site.py)
    new = current()
    sup = getattr(new, 'suppression', None)
    log(f'suppression record {site_mod.floor()[0]} applied: '
        + (f'{len(sup.redacted)} redacted, {len(sup.withheld)} withheld' if sup is not None
           else 'the generation cannot re-apply it, so it serves only fixed pages until a rebuild'))
    return 'applied'


def _checked_activation(store, activate):
    """Activation of a newly built generation, after reading the record once more (design 7.2, step 6). If it cannot
    be read, nothing is activated (the error ends the pass; the active generation keeps its own record)."""
    def go(new):
        read_record(store)
        activate(new)
    return go


def _floor(deployed_depth):
    if deployed_depth is not None:
        return deployed_depth
    from app import startup
    return startup.commit_depth()


def _prune(work, keep):
    """Keep the active tree and generation, the ones before them (section 7.5, rule 4), `keep` (the state about to be
    built) and the newest resource-failure records; remove every other tree, generation and leftover."""
    keep = set(keep) | {_active['tree'], _active['gen_name']} | _active['previous']
    failures = []
    for p in work.iterdir():
        if p.name.endswith('.failed.json'):
            failures.append(p)
        elif p.name.startswith(('tree-', 'gen-')) and p.name not in keep:
            shutil.rmtree(p, ignore_errors=True) if p.is_dir() else p.unlink(missing_ok=True)
    for p in sorted(failures, key=lambda p: p.stat().st_mtime, reverse=True)[FAILURES_KEPT:]:
        p.unlink(missing_ok=True)


FAILURES_KEPT = 20


def start(store, build_site, refused, activate, current, poll_s=POLL_S, work=WORK):
    """The background loops (one each per process): the suppression record every poll_s seconds, never backing off
    beyond RECORD_RETRY_S, on its own thread so no build delays it; and content reconciliation."""
    if not _started.acquire(blocking=False):
        return None
    _set('polling')

    def record_loop():
        last = None
        while True:
            try:
                poll_record(store, current, activate)
                last = None
            except Exception as e:   # noqa: BLE001 - fail closed: nothing new is activated meanwhile
                if repr(e) != last:
                    log(f'suppression record: {e!r}')
                    last = repr(e)
                _record['error'] = repr(e)[:200]
            else:
                _record['error'] = None
            time.sleep(poll_s if last is None else min(poll_s, RECORD_RETRY_S))

    def loop():
        errors, last = 0, None
        while True:
            try:
                if _record.get('error'):
                    raise OSError(f'the suppression record cannot be read ({_record["error"]})')
                for _ in range(3):   # a pointer that moved during a build: start over at once
                    if once(store, build_site, refused, activate, current, work) != 'moved':
                        break
                errors = 0
            except Exception as e:   # noqa: BLE001 - the active generation keeps serving
                errors += 1
                if repr(e) != last:   # one log line per kind of error (an access refusal repeats)
                    log(f'pass failed: {e!r}')
                    last = repr(e)
                _set('error', repr(e)[:200])
            state['last_pass'] = time.time()
            time.sleep(min(poll_s * 2 ** min(errors, 7), 3600))
    threads = [threading.Thread(target=record_loop, name='store-suppression', daemon=True),
               threading.Thread(target=loop, name='store-reconcile', daemon=True)]
    for t in threads:
        t.start()
    return threads


RECORD_RETRY_S = 30


def status():
    rec = _record['latest']
    return {**{k: state[k] for k in ('status', 'published')}, 'record': None if rec is None else rec[0],
            'record_read_at': _record['read_at'], 'last_pass': state.get('last_pass'), 'since': state['since']}
