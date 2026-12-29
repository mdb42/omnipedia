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
- Content whose tree breaks the tree rules (app/tree_rules.py: one parent per page, every page reaching a root) is
  refused (exit 74), recorded in `OUT.failed.json` like a resource failure: not retried for the same content and code.
- A previous generation (--cache) lends its rendered pages only if it was built by the same code (its build
  identity), so a change anywhere in the code renders every page again.
- The directory is written as `OUT.tmp-<pid>` and renamed to OUT only when complete, so a reader never sees half
  a generation. An existing OUT is replaced only by a complete new one; the watchdog cannot end the run during the
  replacement, and a failed rename puts the old one back. One builder runs per OUT at a time (the caller's lock,
  step 3c): a run first removes the `.tmp-*` and `.old-*` directories that crashed runs left beside OUT.
  The server reads a generation once, at startup; a pointer to immutable generation directories, for reading one
  while another is written, comes with background reconciliation (step 3c).
- If the working tree changes while the run reads it, the run is abandoned (exit 73): the content state it would
  record would not describe the pages it rendered.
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
VECTORS = 'vectors.npz'   # the dense search's passage vectors (app/dense.py), when the model is here
META = 'generation.json'
PROVENANCE = 'provenance.json'   # slug -> the source hashes its artifacts draw on (app/suppression.py)
EXIT_MEMORY, EXIT_TIME, EXIT_COMPATIBILITY, EXIT_CHANGED, EXIT_TREE = 70, 71, 72, 73, 74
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
    try:   # macOS: the standard library's figure, in bytes (Windows has neither: None)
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
        self._halt = threading.Event()

    def run(self):
        while not self._halt.wait(self.interval):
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
        self._halt.set()


def failed_path(out):
    out = Path(out)
    return out.with_name(out.name + '.failed.json')


class Guard:
    """What a resource failure records, and the commit window it may not interrupt.
    The watchdog calls fail(); build() calls commit() before it replaces OUT. Whichever takes the lock first wins:
    a failure ends the process before the replacement starts, and a failure during the replacement is ignored
    (the run is finishing)."""

    def __init__(self, out):
        self.out = Path(out)
        self.state = {'content_state': None, 'build_identity': None}
        self._lock = threading.Lock()

    def fail(self, reason, code, detail):
        if not self._lock.acquire(blocking=False):
            return
        self.record(reason, code, detail)
        try:   # straight to the descriptor: sys.stderr's lock may be held by the main thread
            os.write(2, f'builder: resource failure ({reason}): {detail}\n'.encode())
        except OSError:
            pass
        os._exit(code)

    def record(self, reason, code, detail):
        """Write OUT.failed.json for the content state and build identity (read by app/startup.py, failed_before)."""
        record = {'format': FORMAT, 'reason': reason, 'exit_code': code, 'detail': detail, 'at': time.time(),
                  **self.state}
        path = failed_path(self.out)
        try:
            tmp = path.with_name(path.name + f'.{os.getpid()}')
            tmp.write_text(json.dumps(record), encoding='utf-8')
            os.replace(tmp, path)
        except OSError:
            pass

    def commit(self):
        self._lock.acquire()


def slug_aliases():
    """SLUG_ALIASES from the source of app/routes.py, read without importing the site (as tools/db does)."""
    for node in ast.parse((_APP_DIR / 'routes.py').read_text(encoding='utf-8')).body:
        targets = node.targets if isinstance(node, ast.Assign) else [node.target] if isinstance(node, ast.AnnAssign) else []
        if any(getattr(t, 'id', None) == 'SLUG_ALIASES' for t in targets) and node.value is not None:
            return ast.literal_eval(node.value)
    raise RuntimeError('SLUG_ALIASES not found in app/routes.py')


# The dense step is optional, so it has its own budget inside the watchdog's: it stops (BM25F alone for the generation)
# rather than let the watchdog end the build, which would record a resource failure and block the content state.
DENSE_TIME_SHARE = 0.5     # of the time left when it starts
DENSE_ENCODER_MB = 250     # resident memory the encoder needs on top of the build's
_limits = {'budget_mb': None, 'time_limit_s': None, 'start': time.monotonic()}


def _dense(articles, out, cache, identity=None):
    """The generation's passage vectors (app/dense.py build_vectors), reusing the deploy's and those of the previous
    generation when this code built it; None (search falls back to BM25F for this generation) when the model is
    missing, the step would pass its own memory or time budget, or anything fails. One thread, like the server: the
    builder runs beside it on one CPU."""
    from app import dense
    if not all((dense.DENSE_DIR / f).exists() for f in dense.FILES):
        print('builder: no dense model here; this generation searches with BM25F alone', file=sys.stderr)
        return None
    sources = [dense.VECTORS_PATH]   # built by this code at the deploy
    if cache and identity and (read_meta(cache) or {}).get('build_identity') == identity:
        sources.append(Path(cache) / VECTORS)
    deadline = None
    if _limits['time_limit_s']:
        left = _limits['start'] + _limits['time_limit_s'] - time.monotonic()
        deadline = time.monotonic() + max(0.0, left) * DENSE_TIME_SHARE

    def memory_check(n):
        mb = rss_mb()
        if _limits['budget_mb'] and mb is not None and mb + DENSE_ENCODER_MB > 0.9 * _limits['budget_mb']:
            raise dense.OverBudget(f'{mb:.0f} MB resident leaves no room for the encoder ({n} passages to encode)')
    try:
        info = dense.build_vectors(articles, out, sources=[p for p in sources if p.exists()], threads=1,
                                   deadline=deadline, before_encoding=memory_check)
    except Exception as e:   # noqa: BLE001 - never fail a build for its dense half
        print(f'builder: dense vectors not built ({type(e).__name__}: {e}); BM25F alone', file=sys.stderr)
        Path(out).unlink(missing_ok=True)
        return None
    finally:
        dense._encoders.clear()   # the rest of the build does not need the model's memory
    print(f"builder: {info['passages']} passage vectors, {info['encoded']} encoded", file=sys.stderr)
    return info


def reusable(cache, identity):
    """The render cache of a previous generation, if that generation was built by this code; else None."""
    if not cache:
        return None
    meta = read_meta(cache)
    if meta is None or meta['build_identity'] != identity:
        print(f'builder: {cache} is not a generation built by this code; rendering every page', file=sys.stderr)
        return None
    return Path(cache) / RENDER


def _rename(src, dst, tries=20):
    """Rename, retrying briefly on Windows, where a sync client or virus scanner may hold a new file for a moment."""
    for i in range(tries):
        try:
            return src.rename(dst)
        except PermissionError:
            if os.name != 'nt' or i == tries - 1:
                raise
            time.sleep(0.25)


def _remove_leftovers(out):
    for pattern in (f'{out.name}.tmp-*', f'{out.name}.old-*'):
        for p in out.parent.glob(pattern):
            if p.is_dir():
                shutil.rmtree(p, ignore_errors=True)


def build(out, cache=None, commit=None, guard=None, root=None):
    """Build one generation into the directory `out` (in this process; main() adds the watchdog and its guard)."""
    from app import bibliography as bib
    from app import manifest as M
    from app import render_cache
    from app import suppression as S
    from app.search import SearchIndex
    from app.wiki import Wiki

    out = Path(out).resolve()
    guard = guard or Guard(out)
    t0 = time.perf_counter()
    identity = M.build_identity()
    aliases = slug_aliases()
    from app.tree import REPO, Tree
    tree = REPO if root is None else Tree(root)   # where content is read (app/tree.py)
    record = S.load(tree.suppression)   # once: for the manifest and for what the generation withholds
    manifest = M.for_tree(tree.root, aliases=aliases, git_commit=commit, suppression_record=record)
    state = M.content_state(manifest)
    guard.state.update(content_state=state, build_identity=identity)
    if manifest['compatibility_version'] > M.SUPPORTED_COMPATIBILITY:
        print(f"builder: content needs compatibility {manifest['compatibility_version']}, this code supports "
              f'{M.SUPPORTED_COMPATIBILITY}', file=sys.stderr)
        sys.exit(EXIT_COMPATIBILITY)
    from app import tree_rules
    # The rules check the bytes the manifest hashed: a page that changed since is the retryable exit 73, never a tree
    # failure recorded (and never retried) against a content state the pages no longer have.
    files = tree_rules.sources(tree.root)
    read = sorted((section, slug, M.sha256(data.replace(b'\r\n', b'\n'))) for section, slug, _, data in files)
    if read != sorted((p['section'], p['slug'], p['source_sha256']) for p in manifest['pages']):
        print('builder: the working tree changed during the run; abandoned', file=sys.stderr)
        sys.exit(EXIT_CHANGED)
    pages = tree_rules.pages_from(files)
    del files, read   # the raw corpus must not stay resident through rendering (the watchdog's budget)
    problems = tree_rules.check(pages, aliases)
    del pages
    if problems:   # recorded like a resource failure: the same content and code fail the same way
        for line in problems[:20]:
            print(f'builder: tree: {line}', file=sys.stderr)
        print(f'builder: the tree breaks {len(problems)} rules (app/tree_rules.py); refused', file=sys.stderr)
        out.parent.mkdir(parents=True, exist_ok=True)
        guard.record('tree', EXIT_TREE, {'problems': problems[:20], 'count': len(problems)})
        sys.exit(EXIT_TREE)
    out.parent.mkdir(parents=True, exist_ok=True)
    _remove_leftovers(out)
    tmp = out.with_name(f'{out.name}.tmp-{os.getpid()}')
    tmp.mkdir()
    timings = {'manifest_s': round(time.perf_counter() - t0, 2)}
    try:
        t = time.perf_counter()
        from app import static_media
        static_media.use_tree(tree)   # a published tree's figures (pipeline redesign, change 2)
        wiki = Wiki(cache=reusable(cache, identity), sections=tree.sections)
        reused = wiki.cache_hits
        render_cache.write_pages(wiki, tmp / RENDER)
        timings['pages_s'] = round(time.perf_counter() - t, 2)
        t = time.perf_counter()
        articles = wiki.all()
        render_cache.write_search(articles, SearchIndex(articles), tmp / SEARCH)
        timings['search_s'] = round(time.perf_counter() - t, 2)
        t = time.perf_counter()
        n_entries = bib.write_parse_cache(wiki.articles, tmp / BIBPARSE)
        timings['bibliography_s'] = round(time.perf_counter() - t, 2)
        t = time.perf_counter()
        dense_info = _dense(articles, tmp / VECTORS, cache, identity)
        timings['dense_s'] = round(time.perf_counter() - t, 2)
        hashes = {p['slug']: M.page_identities(p) for p in manifest['pages']}
        prov = S.provenance(wiki.articles, hashes)
        (tmp / PROVENANCE).write_text(json.dumps({s: sorted(h) for s, h in sorted(prov.items())}), encoding='utf-8')
        sup = S.apply(record, wiki.articles, hashes)
        if M.content_state(M.for_tree(tree.root, aliases=aliases, git_commit=commit)) != state:   # reads it all again
            print('builder: the working tree changed during the run; abandoned', file=sys.stderr)
            shutil.rmtree(tmp, ignore_errors=True)
            sys.exit(EXIT_CHANGED)
        meta = {'format': FORMAT, 'manifest': manifest, 'content_state': state, 'build_identity': identity,
                'pages': len(wiki.articles), 'pages_reused': reused, 'bibliography_entries': n_entries,
                'dense': dense_info,
                'suppression': {'version': sup.version, 'redacted': sorted(sup.redacted),
                                'withheld': sorted(sup.withheld)},
                'timings': timings, 'peak_rss_mb': _peak_mb(), 'built_at': time.time()}
        (tmp / META).write_text(json.dumps(meta, indent=1), encoding='utf-8')
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise

    guard.commit()   # from here the watchdog cannot end the run
    old = out.with_name(f'{out.name}.old-{os.getpid()}')
    if out.exists():
        _rename(out, old)
    try:
        _rename(tmp, out)
    except OSError:
        if old.exists() and not out.exists():
            _rename(old, out)
        raise
    shutil.rmtree(old, ignore_errors=True)
    failed_path(out).unlink(missing_ok=True)
    return meta


def read_meta(directory):
    """generation.json of a generation directory, or None if it is missing, unreadable, of another format or
    without its identities."""
    try:
        meta = json.loads((Path(directory) / META).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return None
    if not isinstance(meta, dict) or meta.get('format') != FORMAT:
        return None
    if not all(isinstance(meta.get(k), str) and meta[k] for k in ('content_state', 'build_identity')):
        return None
    return meta


def main(argv=None):
    import argparse
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('out')
    p.add_argument('--cache', help='a previous generation directory to reuse rendered pages from')
    p.add_argument('--budget-mb', type=float, default=DEFAULT_BUDGET_MB)
    p.add_argument('--time-limit-s', type=float, default=DEFAULT_TIME_LIMIT_S)
    p.add_argument('--commit')
    p.add_argument('--root', help='the tree to build from (app/tree.py; default: this working tree)')
    args = p.parse_args(argv)
    priority = lower_priority()
    out = Path(args.out).resolve()
    out.parent.mkdir(parents=True, exist_ok=True)
    if rss_mb() is None:
        print('builder: no /proc on this platform: the memory budget is not enforced', file=sys.stderr)
    guard = Guard(out)
    dog = Watchdog(args.budget_mb, args.time_limit_s, guard.fail)
    _limits.update(budget_mb=args.budget_mb, time_limit_s=args.time_limit_s, start=time.monotonic())
    dog.start()
    try:
        meta = build(out, cache=args.cache, commit=args.commit, guard=guard, root=args.root)
    finally:
        dog.stop()
        dog.join(timeout=1)
    print(json.dumps({'out': str(out), 'content_state': meta['content_state'], 'pages': meta['pages'],
                      'pages_reused': meta['pages_reused'], 'timings': meta['timings'],
                      'peak_rss_mb': meta['peak_rss_mb'], 'priority': priority}))


if __name__ == '__main__':
    main()
