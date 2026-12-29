"""Reconciling with the blob provider (content store step 4; docs/design/content-store.md, section 7.2).

When a store is configured (app/blob_provider.py, store_from_environ: on App Service, STORE_ACCOUNT_URL with the
site's managed identity), a background thread in each worker polls the pointer every POLL_S seconds. When the
published content state differs from the active generation's:

1. the published manifest's compatibility version must be one this code supports (else: log once, keep serving,
   and reconcile again after the next deploy); this is checked before anything else sees the publication, so the
   warehouse load keeps to the deploy's snapshot meanwhile;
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
import os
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
_record = {'latest': None, 'read_at': None, 'ok_at': None}   # the blob suppression record as read; when it was
# last read with a record in it; when it was last read at all (absent counts)
# The warehouse hand-off in this process: `handed`, the commit depth of each snapshot key handed to the load (its outcome
# is WL.outcome(key)); `depth`, a floor set by hand (tests). A snapshot older than one handed whose outcome is pending,
# retried or a success is never handed; one whose snapshot proved unusable no longer holds the floor (`_handed_floor`).
_wh = {'depth': -1, 'handed': {}}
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
    # Compatibility first: content needing newer code reaches neither the warehouse nor the builder (the warehouse
    # keeps to the deploy's snapshot meanwhile). The manifest is read for the warehouse only when the published
    # snapshot could win; if it cannot be read, the deploy's snapshot is still offered and the error ends the pass.
    offered = ptr
    if ptr is not None and _published_snapshot_wins(ptr, deployed_depth):
        try:
            if not _compatible(store, ptr):
                offered = None
        except Exception:
            _warehouse(store, None, work, deployed_depth)
            raise
    _warehouse(store, offered, work, deployed_depth)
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
    if not _compatible(store, ptr):
        if state['status'] != 'incompatible':
            _set('incompatible', f'needs compatibility above {M.SUPPORTED_COMPATIBILITY}')
        return 'incompatible'
    key = ptr['content_state'][:16]
    gen = work / f'gen-{key}'
    if startup.failed_before(gen, ptr['content_state'], M.build_identity()) is not None:
        _set('failed', 'recorded failure for this content and code (not retried)')
        return 'failed'
    pub = BP.read_published(store, ptr)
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
        _note_build(ptr, gen, statuses)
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


def _note_build(ptr, gen, statuses):
    """Keep the last activated build's figures for /api/version (pipeline redesign, change 5: the site's own build,
    measured where it runs): the activation's detail ("rebuilt in N s", or loaded from another worker's build) and the
    builder's own record (generation.json: stage timings, peak memory, pages lent by the previous generation)."""
    from app import builder
    meta = builder.read_meta(gen) or {}
    state['last_build'] = {
        'state_version': ptr.get('state_version'), 'content_state': ptr['content_state'][:12], 'at': time.time(),
        'detail': statuses[-1][1] if statuses else None, 'pages': meta.get('pages'),
        'pages_reused': meta.get('pages_reused'), 'timings': meta.get('timings'), 'peak_rss_mb': meta.get('peak_rss_mb')}


def read_record(store):
    """Read the blob record and raise the process's suppression floor to it (app/site.py). Returns the record or None.
    Raises when it cannot be read."""
    from app import site as site_mod
    from app import suppression as S
    rec, _ = BP.read_record(store)
    _record['ok_at'] = time.time()
    if rec is None:
        return None
    _record['latest'] = S.cover(_record['latest'] or (0, frozenset()), rec)
    _record['read_at'] = time.time()
    site_mod.raise_floor(rec)
    return rec


def record_known():
    """Whether the blob record has been read (or found absent) and no read has failed since."""
    return _record['ok_at'] is not None and not _record.get('error')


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


def _compatible(store, ptr):
    """Whether this code supports the compatibility version of the content the pointer names (design 7.2, step 1).
    Checked before the warehouse or the builder sees the publication; the published manifest is read once per content
    state, and an incompatible state is logged once."""
    from app import manifest as M
    if ptr['content_state'] in _skipped:
        return False
    if _compatible_state['last'] == ptr['content_state']:
        return True
    need = BP.read_published(store, ptr)['manifest'].get('compatibility_version', 1)
    if need > M.SUPPORTED_COMPATIBILITY:
        _skipped.add(ptr['content_state'])
        log(f'state {ptr["state_version"]} needs compatibility {need}; this code supports '
            f'{M.SUPPORTED_COMPATIBILITY}: waiting for a deploy')
        _set('incompatible', f'needs {need}')
        return False
    _compatible_state['last'] = ptr['content_state']
    return True


_compatible_state = {'last': None}   # the last content state found compatible


def _published_snapshot_wins(ptr, deployed_depth=None):
    """Whether _warehouse would hand over the pointer's snapshot rather than the deploy's: it has one, with a commit
    depth not behind the deploy's."""
    digest, depth, deployed = ptr.get('warehouse_sha256'), ptr.get('commit_depth'), _floor(deployed_depth)
    return bool(digest and BP.DIGEST.fullmatch(str(digest)) and isinstance(depth, int)
                and (deployed is None or depth >= deployed))


def _warehouse(store, ptr, work, deployed_depth=None):
    """Hand the warehouse load (app/warehouse_load.py, apply_published) the newer by commit depth of the pointer's
    snapshot and the one the deploy shipped (a tie goes to the pointer's), once per snapshot and suppression version,
    never one older than a snapshot handed before in this process (unless that one's own snapshot proved unusable:
    `_handed_floor`); the startup load is deferred to this when a store is configured, so the two never race or roll
    the warehouse back. When the published snapshot ends unusable ('unreadable' or 'incompatible', final for its key),
    the deployed one is handed instead (a fallback, shown in /api/version), provided it is newer than every snapshot
    this process loaded successfully and not older than any still pending. Only while the suppression record is known
    (`record_known`). The published one is fetched into `work` and verified by its hash. Nothing when this process
    does not load the warehouse. Errors are logged once and retried on the next pass. Each time it starts no load, the
    reason is recorded for /api/version (`WL.note_handoff`)."""
    from app import site as site_mod
    from app import warehouse_load as WL
    if not WL._settings['url']:
        return None
    if not record_known():
        WL.note_handoff('record unknown')
        return None
    version = site_mod.floor()[0]
    deployed = _floor(deployed_depth)
    digest = ptr.get('warehouse_sha256') if ptr else None
    depth = ptr.get('commit_depth') if ptr else None
    published = ptr is not None and _published_snapshot_wins(ptr, deployed_depth)
    fallback = None
    try:
        if published and WL.outcome((digest, version)) in WL.UNUSABLE:
            failed = WL.outcome((digest, version))
            if deployed is not None and WL.SNAPSHOT_PATH.is_file() and deployed > _loaded_depth(WL) \
                    and deployed >= _handed_floor(WL):
                published = False
                fallback = {'from': WL.key_label((digest, version)), 'status': failed}
            else:
                WL.note_handoff('published unusable', 'published')
                return None
        floor = _handed_floor(WL)
        if published:
            key, path = (digest, version), work / f'warehouse-{digest[:16]}.json.gz'
            if depth < floor or WL.is_done(key):
                WL.note_handoff('older than handed' if depth < floor else 'already done', 'published')
                return None
            if not path.exists():
                data, _ = store.get(f'objects/{digest}')
                if data is None or BP.sha256(data) != digest:
                    raise ValueError(f'warehouse snapshot {digest[:12]} is missing or corrupt')
                work.mkdir(parents=True, exist_ok=True)
                tmp = path.with_name(f'{path.name}.tmp-{os.getpid()}-{os.urandom(4).hex()}')
                tmp.write_bytes(data)
                tmp.replace(path)
            busy = WL.busy_with()
            for old in work.glob('warehouse-*.json.gz'):   # the one to load and one still being read are kept
                if old != path and old != busy:
                    old.unlink(missing_ok=True)
        else:
            depth = deployed if deployed is not None else -1
            key, path = ('deployed', version), WL.SNAPSHOT_PATH
            if depth < floor or WL.is_done(key) or not path.is_file():
                WL.note_handoff('older than handed' if depth < floor else
                                'already done' if WL.is_done(key) else 'no snapshot', 'deployed')
                return None
        WL.note_fallback(key, fallback)
        # The depth goes with it: the database refuses a snapshot older than its latest load (WL.check_watermark), and
        # a snapshot written before headers carried a depth is compared by this one.
        thread = WL.apply_published(path, key, depth=depth if isinstance(depth, int) and depth >= 0 else None)
        if thread is not None:
            _wh['handed'] = {**_wh['handed'], key: depth}
        return thread
    except Exception as e:   # noqa: BLE001 - the warehouse never stops reconciliation
        if _record.get('warehouse_error') != repr(e):
            log(f'warehouse snapshot: {e!r}')
            _record['warehouse_error'] = repr(e)
        WL.note_handoff('error', 'published' if published else 'deployed', error=type(e).__name__)
        return None


def _handed_floor(WL):
    """The depth no hand-off may go below: the newest snapshot handed in this process whose outcome is pending, retried
    or a success (one that proved unusable does not count), or the floor set by hand."""
    return max([_wh['depth'], *(d for k, d in _wh['handed'].items() if WL.outcome(k) not in WL.UNUSABLE)])


def _loaded_depth(WL):
    """The depth of the newest snapshot this process loaded successfully ('loaded' or 'already loaded'), or -1."""
    return max([-1, *(d for k, d in _wh['handed'].items() if WL.outcome(k) in WL.SUCCESS)])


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
            'record_read_at': _record['ok_at'], 'last_pass': state.get('last_pass'), 'since': state['since'],
            'last_build': state.get('last_build')}
