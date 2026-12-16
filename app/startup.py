"""Startup and background recovery (content store step 3c; docs/design/content-store.md, sections 9.3 and 9.4).

Startup only loads. The deploy job runs the builder (app/builder.py) after everything the build identity reads is in
place and ships its output as the **shipped generation**, `app/content/.generation`; a build that fails fails the
deploy (the deploy gate). At startup the site loads that generation with `build_site(strict=True)`, which refuses
rather than render or index anything inside the worker.

If it is refused (missing, unreadable, built by other code or from other content):
- on App Service, the site starts **unavailable**: every page answers 503 except `/api/version`, while the builder
  runs in a background process; when it succeeds, its generation is loaded and activated. A resource failure (the
  builder's exit 70 or 71) for the same content state and build identity is not retried; any other failure is
  retried at most twice. Each outcome is one log line.
- locally (no WEBSITE_SITE_NAME), the site is built in this process, as before, so development needs no builder.

Levels 1 and 3 of section 9.4 (the newest bundle in blob storage; an older build's bundle) come with the blob
provider (step 4); with the file provider the shipped generation is the only one.
"""
import gc
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

from flask import render_template, request

from app import builder

APP_DIR = Path(__file__).resolve().parent
# OMNIPEDIA_GENERATION points startup at another directory (tests, local trials outside a synced folder).
GENERATION = Path(os.environ.get('OMNIPEDIA_GENERATION') or APP_DIR / 'content' / '.generation')
ALWAYS_SERVED = ('/api/version',)
RETRIES = 2

state = {'status': 'starting', 'detail': None, 'since': time.time()}
_lock = threading.Lock()


def log(msg):
    print(f'startup: {msg}', file=sys.stderr, flush=True)


def on_app_service(environ=None):
    return bool((os.environ if environ is None else environ).get('WEBSITE_SITE_NAME'))


def initial(build_site, refused, activate, environ=None, generation=GENERATION, start_rebuild=None):
    """Activate the first generation. Returns the status: 'loaded', 'built' (locally), or 'unavailable'."""
    try:
        activate(build_site(generation=generation, strict=True))
        _set('loaded', str(generation))
        return 'loaded'
    except refused as e:
        reason = str(e)
    if not on_app_service(environ):
        log(f'{reason}; building in this process (local development)')
        activate(build_site())
        _set('built', reason)
        return 'built'
    log(f'{reason}; serving 503 while the builder runs in the background')
    _set('unavailable', reason)
    (start_rebuild or start_background_rebuild)(build_site, activate, generation)
    return 'unavailable'


def _set(status, detail):
    state.update(status=status, detail=detail, since=time.time())


def failed_before(generation, content_state, build_identity):
    """The resource failure recorded for this content state and build identity, if any (not retried: 9.1)."""
    try:
        rec = json.loads(builder.failed_path(generation).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    if (isinstance(rec, dict) and rec.get('exit_code') in (builder.EXIT_MEMORY, builder.EXIT_TIME)
            and rec.get('content_state') == content_state and rec.get('build_identity') == build_identity):
        return rec
    return None


def rebuild(build_site, activate, generation=GENERATION, run=subprocess.run, identities=None):
    """Run the builder in its own process, then load and activate what it wrote. Returns True on success."""
    from app import manifest as M
    from app.routes import SLUG_ALIASES
    if identities is None:
        identities = (M.content_state(M.build_manifest(aliases=SLUG_ALIASES)), M.build_identity())
    rec = failed_before(generation, *identities)
    if rec is not None:
        log(f'not rebuilding: the builder failed for this content and code ({rec.get("reason")}: {rec.get("detail")})')
        _set('unavailable', f'resource failure: {rec.get("reason")}')
        return False
    commit = None
    try:
        commit = (APP_DIR / 'content' / '.commit').read_text(encoding='utf-8').strip() or None
    except OSError:
        pass
    cmd = [sys.executable, str(APP_DIR / 'builder.py'), str(generation), '--cache', str(generation)]
    if commit:
        cmd += ['--commit', commit]
    for attempt in range(1 + RETRIES):
        t = time.perf_counter()
        r = run(cmd, capture_output=True, text=True)
        took = round(time.perf_counter() - t, 1)
        if r.returncode == 0:
            break
        log(f'builder exit {r.returncode} after {took} s (attempt {attempt + 1}): {(r.stderr or "")[-500:].strip()}')
        if r.returncode in (builder.EXIT_MEMORY, builder.EXIT_TIME, builder.EXIT_COMPATIBILITY):
            _set('unavailable', f'builder exit {r.returncode}')
            return False
    else:
        _set('unavailable', 'builder failed')
        return False
    try:
        new = build_site(generation=generation, strict=True)
    except Exception as e:   # noqa: BLE001 - one log line, then stay unavailable
        log(f'the rebuilt generation was refused: {e}')
        _set('unavailable', f'rebuilt generation refused: {e}')
        return False
    activate(new)
    _set('loaded', f'rebuilt in {took} s')
    log(f'rebuilt in {took} s and activated {new.generation[:12]}')
    release_memory()
    return True


def start_background_rebuild(build_site, activate, generation=GENERATION):
    def _run():
        if not _lock.acquire(blocking=False):
            return
        try:
            rebuild(build_site, activate, generation)
        except Exception as e:   # noqa: BLE001
            log(f'background rebuild failed: {e!r}')
            _set('unavailable', f'background rebuild failed: {e!r}')
        finally:
            _lock.release()
    threading.Thread(target=_run, name='generation-rebuild', daemon=True).start()


def release_memory():
    """After a swap, free the old generation (its backlinks form cycles) and give the memory back (step 0)."""
    gc.collect()
    try:
        import ctypes
        ctypes.CDLL('libc.so.6').malloc_trim(0)
    except (OSError, AttributeError):
        pass


def unavailable_response():
    """The before_request hook while no generation is active: 503 for everything but ALWAYS_SERVED."""
    from app.site import current
    if current() is not None or request.path in ALWAYS_SERVED:
        return None
    if request.path.startswith('/api/') or request.path == '/mcp':
        return {'error': 'starting up', 'status': state['status']}, 503, {'Retry-After': '120'}
    body = render_template('error.html', code=503, title='Starting up',
                           message='The site is preparing its pages. Please try again in a few minutes.', q='')
    return body, 503, {'Retry-After': '120'}
