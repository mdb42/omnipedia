"""Step 0 of the content store (docs/design/content-store.md, section 14): measurements on B1.

TEMPORARY. Deployed only for the measurements and removed afterwards (owner, 2026-12-16: the site may go
down while they run). Linux-only facts read as None elsewhere, so the module imports anywhere.

GET  /api/step0                 passive facts: /tmp, cgroup memory, limits, process memory, startup time,
                                and the results of any runs so far
POST /api/step0/run?test=NAME   starts one active test in a background thread (header X-Step0-Token):
     rebuild   today's search rebuilt in a child process (the future builder) while this process serves;
               peak memory of both and of the container, and the result written to /tmp
     handoff   the child's result loaded into this process beside the live index, then dropped: how much
               memory a swap needs and how much returns afterwards (with and without malloc_trim)
     exhaust   a child with oom_score_adj 1000 and nice 10 allocates until it is killed or reaches the cap:
               who the kernel kills, and whether this process survives

Results are kept in memory and written to /home/LogFiles/step0/results.json (persistent) when /home exists.
"""
import ctypes
import gc
import hashlib
import json
import os
import subprocess
import sys
import threading
import time
from pathlib import Path

from flask import jsonify, request

try:
    import resource
except ImportError:  # Windows
    resource = None

from app import app

IMPORTED_AT = time.time()
TOKEN_SHA256 = '2725e0a04d86e279e437e758020c021b29567d205c9d53f847bbd618115cca2c'
RESULTS_DIR = Path('/home/LogFiles/step0')
TMP_SEARCH = Path('/tmp/step0-search.pickle.gz')
EXHAUST_CAP_MB = 4096
CHILD = Path(__file__).resolve().parent / 'step0_child.py'

_results = {}
_lock = threading.Lock()
_running = {}
_first_request_at = None


def _read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return None


def _kv(text):
    if not text:
        return None
    out = {}
    for line in text.splitlines():
        parts = line.split()
        if len(parts) == 2:
            out[parts[0]] = int(parts[1]) if parts[1].lstrip('-').isdigit() else parts[1]
    return out


def _status(pid='self'):
    """VmRSS and VmHWM in MB from /proc/<pid>/status."""
    text = _read(f'/proc/{pid}/status')
    if not text:
        return None
    out = {}
    for line in text.splitlines():
        key, _, rest = line.partition(':')
        if key in ('VmRSS', 'VmHWM', 'Threads'):
            v = rest.split()[0]
            out[key] = int(v) / 1024 if key != 'Threads' else int(v)
    return out


def _cgroup():
    """Container memory: cgroup v2 if present, else v1."""
    if Path('/sys/fs/cgroup/memory.max').exists():
        base = Path('/sys/fs/cgroup')
        stat = _kv(_read(base / 'memory.stat')) or {}
        return {
            'version': 2,
            'memory.max': _read(base / 'memory.max'),
            'memory.current_mb': _mb(_read(base / 'memory.current')),
            'memory.peak_mb': _mb(_read(base / 'memory.peak')),
            'memory.swap.max': _read(base / 'memory.swap.max'),
            'memory.events': _kv(_read(base / 'memory.events')),
            'memory.stat': {k: stat.get(k) for k in ('anon', 'file', 'shmem', 'file_mapped', 'kernel')},
            'pids.max': _read(base / 'pids.max'),
            'pids.current': _read(base / 'pids.current'),
            'cpu.max': _read(base / 'cpu.max'),
        }
    base = Path('/sys/fs/cgroup/memory')
    if base.exists():
        stat = _kv(_read(base / 'memory.stat')) or {}
        return {
            'version': 1,
            'memory.limit_in_bytes': _read(base / 'memory.limit_in_bytes'),
            'memory.usage_mb': _mb(_read(base / 'memory.usage_in_bytes')),
            'memory.max_usage_mb': _mb(_read(base / 'memory.max_usage_in_bytes')),
            'memory.failcnt': _read(base / 'memory.failcnt'),
            'memory.oom_control': _kv(_read(base / 'memory.oom_control')),
            'memory.stat': {k: stat.get(k) for k in ('rss', 'cache', 'shmem', 'mapped_file', 'total_rss')},
            'pids.max': _read('/sys/fs/cgroup/pids/pids.max'),
        }
    return None


def _container_mb():
    c = _cgroup() or {}
    return c.get('memory.current_mb', c.get('memory.usage_mb'))


def _mb(v):
    try:
        return round(int(v) / 2**20, 1)
    except (TypeError, ValueError):
        return None


def _mount(path):
    """Filesystem type and source of the mount holding path, from /proc/self/mountinfo."""
    text = _read('/proc/self/mountinfo')
    if not text:
        return None
    best = None
    for line in text.splitlines():
        left, _, right = line.partition(' - ')
        fields = left.split()
        point = fields[4]
        if str(path) == point or str(path).startswith(point.rstrip('/') + '/'):
            if best is None or len(point) > len(best['mount_point']):
                fstype, source = (right.split() + [None, None])[:2]
                best = {'mount_point': point, 'fstype': fstype, 'source': source}
    return best


def _disk(path):
    try:
        s = os.statvfs(path)
    except (OSError, AttributeError):
        return None
    return {'free_mb': round(s.f_bavail * s.f_frsize / 2**20), 'total_mb': round(s.f_blocks * s.f_frsize / 2**20),
            'mount': _mount(path)}


def _limits():
    out = {}
    for name in ('RLIMIT_NPROC', 'RLIMIT_NOFILE', 'RLIMIT_AS'):
        if resource and hasattr(resource, name):
            out[name] = resource.getrlimit(getattr(resource, name))
    out['threads-max'] = _read('/proc/sys/kernel/threads-max')
    out['pid_max'] = _read('/proc/sys/kernel/pid_max')
    out['cpu_count'] = os.cpu_count()
    return out


def _process_start():
    """Seconds this process has run, from /proc (clock ticks since boot)."""
    stat, uptime = _read('/proc/self/stat'), _read('/proc/uptime')
    if not stat or not uptime:
        return None
    start_ticks = int(stat.rsplit(')', 1)[1].split()[19])
    return round(float(uptime.split()[0]) - start_ticks / os.sysconf('SC_CLK_TCK'), 1)


def _priority_readback():
    """Whether a child can lower its priority and offer itself to the OOM killer, read back."""
    code = ('import os,json;os.nice(10);'
            'open("/proc/self/oom_score_adj","w").write("1000");'
            'print(json.dumps({"nice":os.nice(0),"oom_score_adj":open("/proc/self/oom_score_adj").read().strip()}))')
    try:
        out = subprocess.run([sys.executable, '-c', code], capture_output=True, text=True, timeout=30)
        return json.loads(out.stdout) if out.returncode == 0 else {'error': out.stderr[-500:]}
    except Exception as e:  # noqa: BLE001 - a measurement, report anything
        return {'error': repr(e)}


def facts():
    return {
        'commit': os.environ.get('SCM_COMMIT_ID') or None,
        'python': sys.version.split()[0],
        'pid': os.getpid(),
        'process_age_s': _process_start(),
        'import_to_first_request_s': (round(_first_request_at - IMPORTED_AT, 1) if _first_request_at else None),
        'process_age_at_import_s': _AGE_AT_IMPORT,
        'tmp': _disk('/tmp'),
        'home': _disk('/home'),
        'cgroup': _cgroup(),
        'limits': _limits(),
        'server': _status(),
        'server_oom_score_adj': _read('/proc/self/oom_score_adj'),
        'priority_child': _priority_readback(),
        'gunicorn_cmd_args': os.environ.get('GUNICORN_CMD_ARGS'),
        'web_concurrency': os.environ.get('WEB_CONCURRENCY'),
    }


_AGE_AT_IMPORT = _process_start()


def _save():
    try:
        RESULTS_DIR.mkdir(parents=True, exist_ok=True)
        (RESULTS_DIR / 'results.json').write_text(json.dumps(_results, indent=1, default=str))
    except OSError:
        pass


def _record(test, data):
    with _lock:
        _results.setdefault(test, []).append(data)
        _save()


class _Sampler:
    """Samples this process's RSS and the container's memory every interval; keeps the peaks."""

    def __init__(self, interval=0.25, child=None):
        self.interval, self.child = interval, child
        self.peak = {'server_rss_mb': 0, 'container_mb': 0, 'child_rss_mb': 0}
        self._stop = threading.Event()
        self._t = threading.Thread(target=self._run, daemon=True)

    def _run(self):
        while not self._stop.is_set():
            s = _status() or {}
            self.peak['server_rss_mb'] = max(self.peak['server_rss_mb'], s.get('VmRSS', 0))
            self.peak['container_mb'] = max(self.peak['container_mb'], _container_mb() or 0)
            if self.child:
                c = _status(self.child) or {}
                self.peak['child_rss_mb'] = max(self.peak['child_rss_mb'], c.get('VmRSS', 0))
            time.sleep(self.interval)

    def __enter__(self):
        self._t.start()
        return self

    def __exit__(self, *exc):
        self._stop.set()
        self._t.join()


def _latency_probe(stop, out):
    """Times a search on the live index while the test runs: does the server stay responsive?"""
    from app import routes
    times = []
    while not stop.is_set():
        t0 = time.perf_counter()
        try:
            routes.search_index.search('information retrieval', limit=10)
        except Exception:  # noqa: BLE001
            pass
        times.append((time.perf_counter() - t0) * 1000)
        time.sleep(1)
    times.sort()
    out.update({'n': len(times), 'median_ms': round(times[len(times) // 2], 1) if times else None,
                'max_ms': round(times[-1], 1) if times else None})


def _child_env():
    env = dict(os.environ)
    env.update(OMP_NUM_THREADS='1', OPENBLAS_NUM_THREADS='1', MKL_NUM_THREADS='1')
    return env


def test_rebuild(render=False):
    before = {'server': _status(), 'container_mb': _container_mb()}
    args = [sys.executable, str(CHILD), 'rebuild', str(TMP_SEARCH)] + (['--render'] if render else [])
    t0 = time.time()
    proc = subprocess.Popen(args, stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=_child_env(),
                            cwd=str(Path(__file__).resolve().parent.parent))
    stop, lat = threading.Event(), {}
    lt = threading.Thread(target=_latency_probe, args=(stop, lat), daemon=True)
    lt.start()
    with _Sampler(child=proc.pid) as s:
        out, err = proc.communicate(timeout=1800)
    stop.set()
    lt.join()
    try:
        child = json.loads(out.strip().splitlines()[-1])
    except (ValueError, IndexError):
        child = {'stdout_tail': out[-1000:]}
    _record('rebuild', {'render': render, 'wall_s': round(time.time() - t0, 1), 'returncode': proc.returncode,
                        'before': before, 'peaks': s.peak, 'child': child, 'server_search_latency': lat,
                        'stderr_tail': err[-1500:], 'after': {'server': _status(), 'container_mb': _container_mb(),
                                                               'cgroup_events': (_cgroup() or {}).get('memory.events')}})


def _malloc_trim():
    try:
        return ctypes.CDLL('libc.so.6').malloc_trim(0)
    except OSError:
        return None


def test_handoff():
    from app import routes
    from app.search import SearchIndex
    if not TMP_SEARCH.exists():
        _record('handoff', {'error': 'run rebuild first'})
        return
    gc.collect()
    r0 = (_status() or {}).get('VmRSS')
    t0 = time.perf_counter()
    with _Sampler() as s:
        new = SearchIndex(routes.wiki.all(), cache=TMP_SEARCH)
        load_ms = (time.perf_counter() - t0) * 1000
        r1 = (_status() or {}).get('VmRSS')
        from_cache = new.from_cache
        del new
        gc.collect()
        r2 = (_status() or {}).get('VmRSS')
        trimmed = _malloc_trim()
        r3 = (_status() or {}).get('VmRSS')
    _record('handoff', {'from_cache': from_cache, 'load_ms': round(load_ms), 'rss_before_mb': r0,
                        'rss_with_both_mb': r1, 'rss_after_drop_mb': r2, 'rss_after_malloc_trim_mb': r3,
                        'malloc_trim_returned': trimmed, 'peaks': s.peak, 'container_mb': _container_mb()})


def test_exhaust():
    progress = Path('/tmp/step0-exhaust.txt')
    progress.unlink(missing_ok=True)
    before = {'server': _status(), 'container_mb': _container_mb(), 'cgroup_events': (_cgroup() or {}).get('memory.events')}
    proc = subprocess.Popen([sys.executable, str(CHILD), 'exhaust', str(progress), str(EXHAUST_CAP_MB)],
                            stdout=subprocess.PIPE, stderr=subprocess.PIPE, text=True, env=_child_env())
    with _Sampler(interval=0.1, child=proc.pid) as s:
        out, err = proc.communicate(timeout=900)
    last = (_read(progress) or '').splitlines()[-1:] or [None]
    _record('exhaust', {'returncode': proc.returncode, 'killed_by_signal': -proc.returncode if proc.returncode < 0 else None,
                        'child_last_progress': last[0], 'child_stdout_tail': out[-500:], 'stderr_tail': err[-800:],
                        'peaks': s.peak, 'before': before,
                        'after': {'server': _status(), 'container_mb': _container_mb(),
                                  'cgroup_events': (_cgroup() or {}).get('memory.events')},
                        'server_survived': True})


TESTS = {'rebuild': test_rebuild, 'rebuild-render': lambda: test_rebuild(render=True),
         'handoff': test_handoff, 'exhaust': test_exhaust}


@app.before_request
def _mark_first_request():
    global _first_request_at
    if _first_request_at is None:
        _first_request_at = time.time()


@app.route('/api/step0')
def step0_facts():
    return jsonify({'facts': facts(), 'running': sorted(_running), 'results': _results})


@app.route('/api/step0/run', methods=['POST'])
def step0_run():
    token = request.headers.get('X-Step0-Token', '')
    if hashlib.sha256(token.encode()).hexdigest() != TOKEN_SHA256:
        return jsonify({'error': 'forbidden'}), 403
    name = request.args.get('test', '')
    if name not in TESTS:
        return jsonify({'error': f'unknown test; one of {sorted(TESTS)}'}), 400
    if _running:
        return jsonify({'error': f'busy: {sorted(_running)}'}), 409

    def run():
        try:
            TESTS[name]()
        except Exception as e:  # noqa: BLE001 - record any failure as a result
            _record(name, {'error': repr(e)})
        finally:
            _running.pop(name, None)

    _running[name] = time.time()
    threading.Thread(target=run, daemon=True).start()
    return jsonify({'started': name}), 202
