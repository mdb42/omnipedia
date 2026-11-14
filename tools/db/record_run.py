"""Record one search run in the warehouse (search.run, run_query and run_result; migration 0006).

    .venv\\Scripts\\python.exe tools\\db\\record_run.py                       # the baseline ranker, every query set
    .venv\\Scripts\\python.exe tools\\db\\record_run.py --ranker NAME --sets topical
    .venv\\Scripts\\python.exe tools\\db\\record_run.py --allow-dirty         # site code with uncommitted changes

The database is the one in DB_URL, or else APPSETTING_SQL_CONNECTION_STRING (see common.py).

Runs a ranker registered in tools/search/eval/rankers.py, with this checkout's site code, over the active
queries the warehouse holds (search.query, each at its current wording), and writes one run:

1. The corpus is the latest succeeded load (meta.[load]). The ranker reads the pages in the working tree, so
   app/content/ there must be exactly that load's commit; otherwise the run is refused (load first).
2. The code is this checkout's HEAD; code_dirty records uncommitted changes under app/ or tools/search/,
   which are refused unless --allow-dirty. The configuration (the ranker's name, the search module's
   weights, and hashes of the code files that rank) is stored as JSON with its SHA-256.
3. The run is inserted as 'running' and committed, the queries are run, and the results go in with the
   status 'succeeded' in one transaction; any failure marks the run 'failed' with the error.

Runs are authoritative (decision 1): only this tool writes them, and it refuses unless meta.table_class says
so. tools/db/load.py never touches them.
"""
import argparse
import hashlib
import json
import subprocess
import sys
import time
import types
from pathlib import Path

from sqlalchemy import text

sys.path.insert(0, str(Path(__file__).parent))
from load import REPO, git  # noqa: E402

RUN_TABLES = [('search', 'run'), ('search', 'run_query'), ('search', 'run_result')]
SETS = ('known', 'legacy', 'topical')
LIMIT = 100                      # as tools/search/evaluate.py: ranks in the top 100
CODE_FILES = ['app/search.py', 'app/query.py', 'app/porter.py', 'app/wiki.py', 'tools/search/eval/rankers.py']


class RunError(Exception):
    pass


def check_authority(conn):
    rows = dict(((s, t), a) for s, t, a in conn.execute(text(
        'SELECT schema_name, table_name, authority FROM meta.table_class')))
    bad = [f'{s}.{t} ({rows.get((s, t), "not classified")})' for s, t in RUN_TABLES
           if rows.get((s, t)) != 'authoritative']
    if bad:
        raise RunError('refusing to write run tables that are not classed authoritative: ' + ', '.join(bad))


def corpus_load(conn, repo=REPO):
    """(load_id, git_sha) of the latest succeeded load, checked against the pages in the working tree."""
    row = conn.execute(text("SELECT TOP 1 load_id, git_sha FROM meta.[load] WHERE status = 'succeeded' "
                            'ORDER BY load_id DESC')).first()
    if row is None:
        raise RunError('no succeeded load to tie the run to; run tools/db/load.py first')
    load_id, sha = row
    differs = subprocess.run(['git', 'diff', '--quiet', sha, '--', 'app/content'], cwd=repo).returncode
    untracked = git(repo, 'ls-files', '--others', '--exclude-standard', '--', 'app/content').strip()
    if differs or untracked:
        raise RunError(f'the pages in the working tree are not those of load {load_id} ({sha[:12]}); '
                       'commit them and load, or check out that commit')
    return load_id, sha


def code_state(repo=REPO):
    sha = git(repo, 'rev-parse', 'HEAD').decode().strip()
    dirty = bool(git(repo, 'status', '--porcelain', '--', 'app', 'tools/search').strip())
    return sha, dirty


def rankers_module():
    """tools/search/eval/rankers.py, importing the site (the `app` package) on first use. app/__init__.py
    calls dotenv.load_dotenv(); a stand-in makes that a no-op while the site is imported, since ranking needs
    no settings and the database settings come from common.py alone."""
    eval_dir = str(REPO / 'tools' / 'search' / 'eval')
    if eval_dir not in sys.path:
        sys.path.insert(0, eval_dir)
    saved = sys.modules.get('dotenv')
    sys.modules['dotenv'] = types.SimpleNamespace(load_dotenv=lambda *a, **k: False)
    try:
        import rankers
        rankers.pages()
        import app.search  # noqa: F401
    finally:
        if saved is None:
            del sys.modules['dotenv']
        else:
            sys.modules['dotenv'] = saved
    return rankers


def configuration(R, name, sets, limit, repo=REPO):
    import app.search as S
    files = {p: hashlib.sha256((Path(repo) / p).read_bytes().replace(b'\r\n', b'\n')).hexdigest()
             for p in CODE_FILES}
    return {'ranker': name, 'doc': R.REGISTRY[name].doc, 'sets': list(sets), 'limit': limit,
            'search_module': {'WEIGHTS': S.WEIGHTS, 'B': S.B, 'K1': S.K1, 'TITLE_BONUS': S.TITLE_BONUS},
            'code_sha256': files}


def record(eng, ranker='baseline', sets=SETS, limit=LIMIT, allow_dirty=False, quiet=False):
    """Run the ranker and record it. Returns the run_id; raises RunError (after recording a failed run, once
    the run row exists)."""
    say = (lambda *a: None) if quiet else print
    t0 = time.perf_counter()
    unknown = set(sets) - set(SETS)
    if unknown:
        raise RunError(f'unknown query sets: {sorted(unknown)}')
    with eng.connect() as conn:
        check_authority(conn)
        load_id, load_sha = corpus_load(conn)
        marks = ', '.join(f':s{i}' for i in range(len(sets)))
        queries = conn.execute(text(
            'SELECT q.query_id, v.query_version_id, v.query_text FROM search.query AS q '
            'JOIN search.query_version AS v ON v.query_version_id = q.current_version_id '
            f"WHERE q.status = 'active' AND q.set_name IN ({marks}) ORDER BY q.query_id"),
            {f's{i}': s for i, s in enumerate(sets)}).all()
        page_ids = dict(conn.execute(text("SELECT slug, page_id FROM content.page WHERE publication_status = 'active'")).all())
    if not queries:
        raise RunError('the warehouse holds no active queries in those sets; run tools/db/load.py first')
    code_sha, dirty = code_state()
    if dirty and not allow_dirty:
        raise RunError('the site code (app/ or tools/search/) has uncommitted changes; commit them, or pass '
                       '--allow-dirty to record the run with code_dirty = 1')
    R = rankers_module()
    if ranker not in R.REGISTRY:
        raise RunError(f'unknown ranker {ranker!r}; registered: {", ".join(sorted(R.REGISTRY))}')
    config = configuration(R, ranker, sets, limit)
    config_json = json.dumps(config, sort_keys=True, separators=(',', ':'), ensure_ascii=False)
    with eng.begin() as conn:
        run_id = conn.execute(text(
            'INSERT INTO search.run (load_id, ranker, code_sha, code_dirty, config_sha256, config_json) '
            'OUTPUT inserted.run_id VALUES (:lid, :r, :sha, :dirty, :csha, :cfg)'),
            {'lid': load_id, 'r': ranker, 'sha': code_sha, 'dirty': dirty,
             'csha': hashlib.sha256(config_json.encode('utf-8')).digest(), 'cfg': config_json}).scalar()
    say(f'run {run_id}: {ranker} on load {load_id} ({load_sha[:12]}), code {code_sha[:12]}'
        + (' (dirty)' if dirty else ''))
    try:
        search = R.build(ranker)
        scored = getattr(search, 'scored', None)
        run_queries, results = [], []
        for query_id, version_id, query_text in queries:
            hits = scored(query_text, limit) if scored else [(s, None) for s in search(query_text, limit)]
            slugs = [s for s, _ in hits]
            if len(set(slugs)) != len(slugs):
                raise RunError(f'{query_id}: the ranker returned a page twice')
            missing = [s for s in slugs if s not in page_ids]
            if missing:
                raise RunError(f'{query_id}: pages not in load {load_id}: {missing[:3]}')
            run_queries.append((run_id, query_id, version_id, len(hits)))
            results += [(run_id, query_id, rank, page_ids[s], score) for rank, (s, score) in enumerate(hits, 1)]
        with eng.begin() as conn:
            cursor = conn.connection.cursor()
            cursor.fast_executemany = True
            cursor.executemany('INSERT INTO search.run_query (run_id, query_id, query_version_id, result_count) '
                               'VALUES (?, ?, ?, ?)', run_queries)
            if results:
                cursor.executemany('INSERT INTO search.run_result (run_id, query_id, rank, page_id, score) '
                                   'VALUES (?, ?, ?, ?, ?)', results)
            conn.execute(text("UPDATE search.run SET status = 'succeeded', finished_at = SYSUTCDATETIME() "
                              'WHERE run_id = :rid'), {'rid': run_id})
    except Exception as e:
        with eng.begin() as conn:
            conn.execute(text("UPDATE search.run SET status = 'failed', finished_at = SYSUTCDATETIME(), "
                              'error = :e WHERE run_id = :rid'), {'e': f'{type(e).__name__}: {e}', 'rid': run_id})
        raise
    say(f'  succeeded: {len(run_queries)} queries, {len(results)} results in {time.perf_counter() - t0:.1f} s')
    with eng.connect() as conn:
        for name, n, ndcg, j10 in conn.execute(text(
                'SELECT judgment_set, COUNT(*), AVG(ndcg10), AVG(j10) FROM search.ndcg10 WHERE run_id = :rid '
                'GROUP BY judgment_set ORDER BY judgment_set'), {'rid': run_id}):
            say(f'  {name}: nDCG@10 {ndcg:.3f}, J@10 {j10:.3f} over {n} queries')
    return run_id


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--ranker', default='baseline')
    ap.add_argument('--sets', default=','.join(SETS), help='comma list of known, legacy, topical (default: all)')
    ap.add_argument('--limit', type=int, default=LIMIT, help=f'results kept per query (default {LIMIT})')
    ap.add_argument('--allow-dirty', action='store_true', help='record a run of uncommitted site code')
    args = ap.parse_args(argv)
    from common import engine
    try:
        record(engine(), args.ranker, args.sets.split(','), args.limit, args.allow_dirty)
    except RunError as e:
        print(f'run failed: {e}')
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
