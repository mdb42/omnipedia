"""Startup and background recovery (content store step 3c; docs/design/content-store.md, sections 9.3 and 9.4).

Startup only loads. The deploy job runs the builder (app/builder.py) after everything the build identity reads is in
place and ships its output as the **shipped generation**, `app/content/.generation`; a build that fails fails the
deploy (the deploy gate). At startup the site loads that generation with `build_site(strict=True)`, which refuses
rather than render or index anything inside the worker.

If it is refused (missing, unreadable, built by other code or from other content), on App Service:
- the site starts **unavailable**: pages answer 503 (JSON for the API and /mcp); `/api/version` (which reports the
  startup status), static files and App Service's warm-up probe still answer;
- a background thread takes a **cross-process lock** (flock on a file in the local temporary directory, passed to the
  builder too, so an orphaned builder of a restarted worker still holds it), loads a generation another process
  finished meanwhile if there is one, and otherwise runs the builder into the **rebuilt generation** in the local
  temporary directory (the container's own disk: the package directory may be read-only, and /home is a network
  share), starting from the shipped one's pages; then loads and activates it.
- A resource failure (the builder's exit 70 or 71, or a kill by the kernel) or a tree the rules refuse (exit 74) for
  the same content state and build identity is not retried, also after a restart (its record is kept beside the
  rebuilt generation); other failures are retried twice, without the cache. Each outcome is one log line; the builder's own output goes to the log live.
Locally (no WEBSITE_SITE_NAME), a refused generation is built in this process, as before.

The thread starts when routes.py is imported; gunicorn here runs without --preload (App Service's default command),
so it starts in the worker. Levels 1 and 3 of section 9.4 (bundles in blob storage) come with step 4.
"""
import gc
import json
import os
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

from flask import render_template, request

from app import builder

APP_DIR = Path(__file__).resolve().parent
# OMNIPEDIA_GENERATION and OMNIPEDIA_REBUILT point startup elsewhere (tests, local trials outside a synced folder).
GENERATION = Path(os.environ.get('OMNIPEDIA_GENERATION') or APP_DIR / 'content' / '.generation')
REBUILT = Path(os.environ.get('OMNIPEDIA_REBUILT') or Path(tempfile.gettempdir()) / 'omnipedia-generation')
ALWAYS_SERVED = ('/api/version', '/robots933456.txt')   # the second: App Service's container warm-up probe
RETRIES = 2
BUILD_TIMEOUT_S = builder.DEFAULT_TIME_LIMIT_S + 120
KILLED = (-9, 137)   # SIGKILL, from the kernel's OOM killer: a memory failure the watchdog did not see

state = {'status': 'starting', 'detail': None, 'since': time.time()}
_thread_lock = threading.Lock()


def log(msg):
    print(f'startup: {msg}', file=sys.stderr, flush=True)


def on_app_service(environ=None):
    return bool((os.environ if environ is None else environ).get('WEBSITE_SITE_NAME'))


def _set(status, detail):
    state.update(status=status, detail=detail, since=time.time())


def _load(build_site, refused, generation, root=None):
    """A strict load; any error reading the generation counts as a refusal. Returns (site, reason)."""
    try:
        if root is None:
            return build_site(generation=generation, strict=True), None
        return build_site(generation=generation, strict=True, root=root), None
    except refused as e:
        return None, str(e)
    except Exception as e:   # noqa: BLE001 - a corrupt cache file must not stop the worker from starting
        return None, f'{generation} could not be read: {e!r}'


def initial(build_site, refused, activate, environ=None, generation=GENERATION, rebuilt=REBUILT, start_rebuild=None):
    """Activate the first generation. Returns the status: 'loaded', 'built' (locally), or 'rebuilding'."""
    new, reason = _load(build_site, refused, generation)
    if new is not None:
        activate(new)
        _set('loaded', str(generation))
        return 'loaded'
    if not on_app_service(environ):
        log(f'{reason}; building in this process (local development)')
        activate(build_site())
        _set('built', reason)
        return 'built'
    log(f'{reason}; serving 503 while a generation is rebuilt in the background')
    _set('rebuilding', reason)
    (start_rebuild or start_background_rebuild)(build_site, refused, activate, generation, rebuilt)
    return 'rebuilding'


def failed_before(rebuilt, content_state, build_identity):
    """The resource failure (or tree refusal, exit 74) recorded for this content state and build identity, if any (not
    retried: 9.1)."""
    try:
        rec = json.loads(builder.failed_path(rebuilt).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    if (isinstance(rec, dict) and rec.get('exit_code') in (builder.EXIT_MEMORY, builder.EXIT_TIME, builder.EXIT_TREE)
            + KILLED
            and rec.get('content_state') == content_state and rec.get('build_identity') == build_identity):
        return rec
    return None


def _record_kill(rebuilt, identities, code, reason='memory', detail=None):
    """Record a resource failure the builder could not record itself (a kernel kill, or our own timeout)."""
    rec = {'format': builder.FORMAT, 'reason': reason, 'exit_code': code, 'at': time.time(),
           'detail': detail or {'killed': 'by a signal, probably the kernel out of memory'},
           'content_state': identities[0], 'build_identity': identities[1]}
    try:
        builder.failed_path(rebuilt).write_text(json.dumps(rec), encoding='utf-8')
    except OSError:
        pass


def _commit():
    try:
        return (APP_DIR / 'content' / '.commit').read_text(encoding='utf-8').strip() or None
    except OSError:
        return None


def commit_depth():
    """The deployed commit's first-parent depth on main (written by the deploy job), or None (local runs)."""
    try:
        return int((APP_DIR / 'content' / '.commit-depth').read_text(encoding='utf-8').strip())
    except (OSError, ValueError):
        return None


def build_lock(rebuilt=REBUILT):
    """The one cross-process build lock, shared by startup's recovery and reconciliation (app/reconcile.py)."""
    return rebuilt.with_name(rebuilt.name + '.lock')


def rebuild(build_site, refused, activate, generation=GENERATION, rebuilt=REBUILT, run=subprocess.run,
            identities=None, pass_fds=(), root=None, status=None):
    """Run the builder in its own process into `rebuilt` (from the tree `root`, by default this working tree),
    then load and activate it. Returns True on success. The caller holds the cross-process lock.
    status(name, detail) reports progress (startup's own state by default; reconciliation passes its own)."""
    status = status or _set
    # Another worker (or this one's predecessor) may have finished one while this one waited for the lock.
    new, _ = _load(build_site, refused, rebuilt, root)
    if new is not None:
        return _activate(activate, new, f'loaded {rebuilt}, built by another process', status)
    if identities is None:
        from app import manifest as M
        from app.routes import SLUG_ALIASES
        identities = (M.content_state(M.for_tree(root or M.ROOT, aliases=SLUG_ALIASES)), M.build_identity())
    rec = failed_before(rebuilt, *identities)
    if rec is not None:
        log(f'not rebuilding: the builder failed for this content and code ({rec.get("reason")}: {rec.get("detail")})')
        status('failed', f'resource failure: {rec.get("reason")}')
        return False
    commit = _commit()
    base = [sys.executable, str(APP_DIR / 'builder.py'), str(rebuilt)] + (['--commit', commit] if commit else [])
    if root is not None:
        base += ['--root', str(root)]
    took = None
    for attempt in range(1 + RETRIES):
        # The shipped generation lends its pages on the first attempt only: a corrupt cache must not fail them all.
        cmd = base + (['--cache', str(generation)] if attempt == 0 else [])
        t = time.perf_counter()
        try:   # the builder's output goes straight to the log (inherited stdout and stderr)
            code = run(cmd, timeout=BUILD_TIMEOUT_S, pass_fds=pass_fds).returncode
        except subprocess.TimeoutExpired:
            code = builder.EXIT_TIME
            # The builder's own watchdog did not end it: record the failure here, so it is not retried (9.1).
            _record_kill(rebuilt, identities, code, 'time', {'timeout_s': BUILD_TIMEOUT_S, 'killed': 'by startup'})
        took = round(time.perf_counter() - t, 1)
        if code == 0:
            break
        log(f'builder exit {code} after {took} s (attempt {attempt + 1})')
        if code in KILLED:
            _record_kill(rebuilt, identities, code)
        if code in (builder.EXIT_MEMORY, builder.EXIT_TIME, builder.EXIT_COMPATIBILITY, builder.EXIT_TREE) + KILLED:
            status('failed', f'builder exit {code}')
            return False
    else:
        status('failed', 'builder failed')
        return False
    new, reason = _load(build_site, refused, rebuilt, root)
    if new is None:
        log(f'the rebuilt generation was refused: {reason}')
        status('failed', f'rebuilt generation refused: {reason}')
        return False
    return _activate(activate, new, f'rebuilt in {took} s', status)


def _activate(activate, new, detail, status=None):
    activate(new)
    (status or _set)('loaded', detail)
    log(f'{detail}; activated {new.generation[:12]}')
    release_memory()
    return True


def _cross_process_lock(path):
    """An exclusive flock on `path`, waiting for it; returns the open descriptor (None where there is no flock)."""
    try:
        import fcntl
    except ImportError:
        return None
    fd = os.open(path, os.O_RDWR | os.O_CREAT, 0o600)
    fcntl.flock(fd, fcntl.LOCK_EX)
    return fd


def start_background_rebuild(build_site, refused, activate, generation=GENERATION, rebuilt=REBUILT):
    def _run():
        if not _thread_lock.acquire(blocking=False):
            return
        fd = None
        try:
            rebuilt.parent.mkdir(parents=True, exist_ok=True)
            fd = _cross_process_lock(build_lock(rebuilt))
            # The builder inherits the locked descriptor: if this worker dies, its builder still holds the lock.
            rebuild(build_site, refused, activate, generation, rebuilt, pass_fds=(fd,) if fd is not None else ())
        except Exception as e:   # noqa: BLE001
            log(f'background rebuild failed: {e!r}')
            _set('failed', f'background rebuild failed: {e!r}')
        finally:
            if fd is not None:
                os.close(fd)
            _thread_lock.release()
    t = threading.Thread(target=_run, name='generation-rebuild', daemon=True)
    t.start()
    return t


def release_memory():
    """After a swap, free the old generation (its backlinks form cycles) and give the memory back (step 0)."""
    gc.collect()
    try:
        import ctypes
        ctypes.CDLL('libc.so.6').malloc_trim(0)
    except (OSError, AttributeError):
        pass


def unavailable_response():
    """The before_request hook while no generation is active (after app/site.py's capture)."""
    from app.site import site
    if site() is not None:
        return None
    path = request.path
    if path == '/robots933456.txt':
        return '', 200
    if path in ALWAYS_SERVED or request.endpoint == 'static':
        return None
    headers = {'Retry-After': '120'} if state['status'] != 'failed' else {}
    if path.startswith('/api/') or path == '/mcp' or path.startswith('/mcp/'):
        return {'error': 'unavailable', 'status': state['status']}, 503, headers
    title, message = (('Starting up', 'The site is preparing its pages. Please try again in a few minutes.')
                      if state['status'] != 'failed' else
                      ('Temporarily unavailable', 'The site could not prepare its pages. It will be back soon.'))
    return render_template('error.html', code=503, title=title, message=message, q=''), 503, headers
