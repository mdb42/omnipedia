"""Child processes for app/step0.py (TEMPORARY; removed with it).

python app/step0_child.py rebuild OUT [--render]   build today's search index as the future builder would,
                                                   write it as a search cache to OUT, print one JSON line
python app/step0_child.py exhaust PROGRESS CAP_MB  allocate 50 MB at a time until killed or CAP_MB
"""
import json
import os
import sys
import time
import types
from pathlib import Path

# Run as a script (python app/step0_child.py ...), not with -m: `app/__init__.py` builds the whole site, which a
# builder would not. A bare package object lets `app.wiki`, `app.search` and `app.render_cache` import alone.
_APP_DIR = Path(__file__).resolve().parent
if 'app' not in sys.modules:
    _pkg = types.ModuleType('app')
    _pkg.__path__ = [str(_APP_DIR)]
    sys.modules['app'] = _pkg


def _hwm():
    try:
        for line in Path('/proc/self/status').read_text().splitlines():
            if line.startswith(('VmHWM', 'VmRSS')):
                yield line.split(':')[0], int(line.split()[1]) / 1024
    except OSError:
        return


def _lower_priority():
    out = {}
    try:
        out['nice'] = os.nice(10)
    except (OSError, AttributeError) as e:
        out['nice_error'] = repr(e)
    try:
        Path('/proc/self/oom_score_adj').write_text('1000')
        out['oom_score_adj'] = Path('/proc/self/oom_score_adj').read_text().strip()
    except OSError as e:
        out['oom_error'] = repr(e)
    return out


def rebuild(out, render):
    prio = _lower_priority()
    t0 = time.perf_counter()
    from app import render_cache
    from app.search import SearchIndex
    from app.wiki import Wiki
    t_import = time.perf_counter() - t0
    t0 = time.perf_counter()
    wiki = Wiki(cache=None) if render else Wiki()
    articles = wiki.all()
    t_pages = time.perf_counter() - t0
    mem_pages = dict(_hwm())
    t0 = time.perf_counter()
    index = SearchIndex(articles)
    t_index = time.perf_counter() - t0
    t0 = time.perf_counter()
    kb = render_cache.write_search(articles, index, Path(out))
    t_write = time.perf_counter() - t0
    print(json.dumps({'priority': prio, 'pages': len(articles), 'import_s': round(t_import, 1),
                      'pages_s': round(t_pages, 1), 'index_s': round(t_index, 1), 'write_s': round(t_write, 1),
                      'cache_kb': kb, 'mem_after_pages_mb': mem_pages, 'mem_end_mb': dict(_hwm())}))


def exhaust(progress, cap_mb):
    prio = _lower_priority()
    blocks = []
    with open(progress, 'a') as f:
        f.write(json.dumps(prio) + '\n')
        f.flush()
        while len(blocks) * 50 < cap_mb:
            block = bytearray(50 * 2**20)
            block[::4096] = b'\x01' * len(range(0, len(block), 4096))  # touch every page: calloc'd zeros are not resident
            blocks.append(block)
            f.write(f'{len(blocks) * 50} MB\n')
            f.flush()
            time.sleep(0.05)
    print(f'reached cap {cap_mb} MB without being killed')


if __name__ == '__main__':
    if sys.argv[1] == 'rebuild':
        rebuild(sys.argv[2], '--render' in sys.argv)
    elif sys.argv[1] == 'exhaust':
        exhaust(sys.argv[2], int(sys.argv[3]))
