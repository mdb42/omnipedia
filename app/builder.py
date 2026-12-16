"""The builder: one generation from the working tree, in its own process (content store step 3b).

    python app/builder.py OUT [--cache PREV] [--budget-mb 850] [--time-limit-s 1800] [--commit SHA]

Writes a **generation directory** OUT: the render cache, the search cache and the bibliography's parse cache that
the server loads instead of building (app/routes.py, `build_site(generation=...)`), and `generation.json` with the
manifest, the content state, the build identity and the run's measurements. PREV, a previous generation directory,
lets unchanged pages skip rendering (the render cache's per-page keys decide what is unchanged).

Rules (docs/design/content-store.md, section 9.1, and Appendix B):
- It imports only what it builds from, never the site (`app/__init__.py` builds the whole site).
- It lowers its priority and offers itself to the kernel's OOM killer, and numerical libraries use one thread.
  On B1 these only influence the kernel: the server did not survive a memory exhaustion in step 0.
- So a **watchdog** thread checks the process's resident memory four times a second and ends the run when it
  passes the budget (850 MB to start), and ends it too when the time limit passes. Either is a **resource
  failure**: exit code 70 (memory) or 71 (time), written to `OUT.failed.json`; the caller does not retry the
  same content and code.
- Content declaring a compatibility version above this code's is refused (exit 72).
- The directory is written as `OUT.tmp-<pid>` and renamed to OUT only when complete, so a reader never sees half
  a generation. An existing OUT is replaced only by a complete new one.
"""
import ast
import json
import os
import shutil
import sys
import threading
import time
import types
from pathlib import Path

for _var in ('OMP_NUM_THREADS', 'OPENBLAS_NUM_THREADS', 'MKL_NUM_THREADS'):
    os.environ.setdefault(_var, '1')

_APP_DIR = Path(__file__).resolve().parent
if 'app' not in sys.modules:   # run as a script: a bare package, so app.* modules import without the site
    _pkg = types.ModuleType('app')
    _pkg.__path__ = [str(_APP_DIR)]
    sys.modules['app'] = _pkg

FORMAT = 1
RENDER = 'render-cache.json.gz'
SEARCH = 'search-cache.pickle.gz'
BIBPARSE = 'bib-parse-cache.json.gz'
META = 'generation.json'
EXIT_MEMORY, EXIT_TIME, EXIT_COMPATIBILITY = 70, 71, 72
DEFAULT_BUDGET_MB = 850
DEFAULT_TIME_LIMIT_S = 1800


def rss_mb(pid='self'):
    """Resident memory in MB from /proc (None where there is no /proc)."""
    try:
        for line in Path(f'/proc/{pid}/status').read_text().splitlines():
            if line.startswith('VmRSS:'):
                return int(line.split()[1]) / 1024
    except OSError:
        return None
    return None


def _peak_mb():
    try:
        for line in Path('/proc/self/status').read_text().splitlines():
            if line.startswith('VmHWM:'):
                return round(int(line.split()[1]) / 1024, 1)
    except OSError:
        pass
    try:   # Windows and macOS: the standard library's figure, in different units
        import resource
        peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
        return round(peak / (1024 * 1024 if sys.platform == 'darwin' else 1024), 1)
    except ImportError:
        return None


def lower_priority():
    out = {}
    try:
        out['nice'] = os.nice(10)
    except (OSError, AttributeError):
        out['nice'] = None
    try:
        Path('/proc/self/oom_score_adj').write_text('1000')
        out['oom_score_adj'] = 1000
    except OSError:
        out['oom_score_adj'] = None
    return out


class Watchdog(threading.Thread):
    """Ends the process when resident memory passes the budget or the time limit passes."""

    def __init__(self, budget_mb, time_limit_s, on_failure, interval=0.25, measure=rss_mb):
        super().__init__(daemon=True)
        self.budget_mb, self.time_limit_s, self.on_failure = budget_mb, time_limit_s, on_failure
        self.interval, self.measure = interval, measure
        self.start_time = time.monotonic()
        self.peak_seen = 0.0
        self._stop = threading.Event()

    def run(self):
        while not self._stop.wait(self.interval):
            mb = self.measure()
            if mb is not None:
                self.peak_seen = max(self.peak_seen, mb)
                if mb > self.budget_mb:
                    self.on_failure('memory', EXIT_MEMORY, {'rss_mb': round(mb, 1), 'budget_mb': self.budget_mb})
                    return
            if time.monotonic() - self.start_time > self.time_limit_s:
                self.on_failure('time', EXIT_TIME, {'limit_s': self.time_limit_s})
                return

    def stop(self):
        self._stop.set()


def _fail(out, reason, code, detail):
    """Record a resource failure beside OUT and end the process at once (no cleanup that could allocate)."""
    record = {'format': FORMAT, 'reason': reason, 'exit_code': code, 'detail': detail, 'at': time.time()}
    try:
        Path(str(out) + '.failed.json').write_text(json.dumps(record), encoding='utf-8')
    except OSError:
        pass
    print(f'builder: resource failure ({reason}): {detail}', file=sys.stderr, flush=True)
    os._exit(code)


def slug_aliases():
    """SLUG_ALIASES from the source of app/routes.py, read without importing the site (as tools/db does)."""
    for node in ast.parse((_APP_DIR / 'routes.py').read_text(encoding='utf-8')).body:
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == 'SLUG_ALIASES' for t in node.targets):
            return ast.literal_eval(node.value)
    return {}


def build(out, cache=None, commit=None):
    """Build one generation into the directory `out` (in this process; main() adds the watchdog)."""
    from app import bibliography as bib
    from app import manifest as M
    from app import render_cache
    from app.search import SearchIndex
    from app.wiki import Wiki

    out = Path(out)
    t0 = time.perf_counter()
    manifest = M.build_manifest(aliases=slug_aliases(), git_commit=commit)
    if manifest['compatibility_version'] > M.SUPPORTED_COMPATIBILITY:
        print(f"builder: content needs compatibility {manifest['compatibility_version']}, this code supports "
              f'{M.SUPPORTED_COMPATIBILITY}', file=sys.stderr)
        sys.exit(EXIT_COMPATIBILITY)
    tmp = out.with_name(f'{out.name}.tmp-{os.getpid()}')
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    timings = {'manifest_s': round(time.perf_counter() - t0, 2)}

    t = time.perf_counter()
    wiki = Wiki(cache=Path(cache) / RENDER if cache else None)
    timings['pages_s'] = round(time.perf_counter() - t, 2)
    reused = wiki.cache_hits
    t = time.perf_counter()
    render_cache.write_pages(wiki, tmp / RENDER)
    articles = wiki.all()
    render_cache.write_search(articles, SearchIndex(articles), tmp / SEARCH)
    timings['search_s'] = round(time.perf_counter() - t, 2)
    t = time.perf_counter()
    n_entries = bib.write_parse_cache(wiki.articles, tmp / BIBPARSE)
    timings['bibliography_s'] = round(time.perf_counter() - t, 2)

    meta = {'format': FORMAT, 'manifest': manifest, 'content_state': M.content_state(manifest),
            'build_identity': M.build_identity(), 'pages': len(wiki.articles), 'pages_reused': reused,
            'bibliography_entries': n_entries, 'timings': timings, 'peak_rss_mb': _peak_mb(), 'built_at': time.time()}
    (tmp / META).write_text(json.dumps(meta, indent=1), encoding='utf-8')
    old = out.with_name(f'{out.name}.old-{os.getpid()}')
    if out.exists():
        out.rename(old)
    tmp.rename(out)
    shutil.rmtree(old, ignore_errors=True)
    Path(str(out) + '.failed.json').unlink(missing_ok=True)
    return meta


def read_meta(directory):
    """generation.json of a generation directory, or None if it is missing, unreadable or of another format."""
    try:
        meta = json.loads((Path(directory) / META).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    return meta if meta.get('format') == FORMAT else None


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('out')
    p.add_argument('--cache', help='a previous generation directory to reuse rendered pages from')
    p.add_argument('--budget-mb', type=float, default=DEFAULT_BUDGET_MB)
    p.add_argument('--time-limit-s', type=float, default=DEFAULT_TIME_LIMIT_S)
    p.add_argument('--commit')
    args = p.parse_args(argv)
    priority = lower_priority()
    dog = Watchdog(args.budget_mb, args.time_limit_s, lambda r, c, d: _fail(args.out, r, c, d))
    dog.start()
    meta = build(args.out, cache=args.cache, commit=args.commit)
    dog.stop()
    print(json.dumps({'out': str(args.out), 'content_state': meta['content_state'], 'pages': meta['pages'],
                      'pages_reused': meta['pages_reused'], 'timings': meta['timings'],
                      'peak_rss_mb': meta['peak_rss_mb'], 'priority': priority}))


if __name__ == '__main__':
    main()
