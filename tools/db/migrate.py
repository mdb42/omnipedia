"""Apply the SQL migrations in tools/db/migrations/ to the Azure SQL database, in order
(or to the database in DB_URL, e.g. a local SQL Server; see common.py).

    .venv\\Scripts\\python.exe tools\\db\\migrate.py            # show applied and pending migrations
    .venv\\Scripts\\python.exe tools\\db\\migrate.py --apply    # apply every pending migration

Each migration is `NNNN_name.sql`, T-SQL with batches separated by lines containing only `GO`. A migration
runs in one transaction and is recorded in `meta.schema_migrations` with its SHA-256; an applied migration
whose file later changes is reported and blocks further applies (write a new migration instead). Back up
first (`backup.py`) before any migration that drops or deletes data.
"""
import argparse
import hashlib
import re
from pathlib import Path

from sqlalchemy import text

from common import engine

DIR = Path(__file__).parent / 'migrations'
_FILE = re.compile(r'^(\d{4})_[a-z0-9_]+\.sql$')
_GO = re.compile(r'^\s*GO\s*$', re.I | re.M)

BOOTSTRAP = """
IF SCHEMA_ID('meta') IS NULL EXEC('CREATE SCHEMA meta');
IF OBJECT_ID('meta.schema_migrations') IS NULL
    CREATE TABLE meta.schema_migrations (
        id          int           NOT NULL PRIMARY KEY,
        name        nvarchar(200) NOT NULL,
        sha256      char(64)      NOT NULL,
        applied_at  datetime2(0)  NOT NULL DEFAULT SYSUTCDATETIME()
    );
"""


def migrations():
    out = []
    for f in sorted(DIR.glob('*.sql')):
        if not _FILE.match(f.name):
            raise SystemExit(f'bad migration file name: {f.name}')
        body = f.read_bytes().replace(b'\r\n', b'\n')   # line endings differ between checkouts
        out.append((int(f.name[:4]), f.name, hashlib.sha256(body).hexdigest(), body.decode('utf-8')))
    ids = [m[0] for m in out]
    if len(ids) != len(set(ids)):
        raise SystemExit('two migrations share a number')
    return out


def main(apply, to=None):
    with engine().begin() as conn:
        for batch in _GO.split(BOOTSTRAP):
            if batch.strip():
                conn.execute(text(batch))
        applied = {r[0]: (r[1], r[2]) for r in conn.execute(
            text('SELECT id, sha256, applied_at FROM meta.schema_migrations'))}
    changed = False
    pending = []
    for mid, name, sha, body in migrations():
        if mid in applied:
            ok = applied[mid][0] == sha
            changed |= not ok
            print(f'  applied  {name}  {applied[mid][1]}' + ('' if ok else '  CHANGED SINCE APPLIED'))
        elif to is not None and mid > to:
            print(f'  skipped  {name}  (--to {to})')
        else:
            pending.append((mid, name, sha, body))
            print(f'  pending  {name}')
    if not apply or not pending:
        return
    if changed:
        raise SystemExit('an applied migration has changed; restore its file or write a new migration')
    for mid, name, sha, body in pending:
        with engine().begin() as conn:
            for batch in _GO.split(body):
                if batch.strip():
                    conn.execute(text(batch))
            conn.execute(text('INSERT INTO meta.schema_migrations (id, name, sha256) VALUES (:i, :n, :s)'),
                         {'i': mid, 'n': name, 's': sha})
        print(f'applied {name}')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--apply', action='store_true')
    p.add_argument('--to', type=int, default=None, help='apply no migration numbered above this')
    a = p.parse_args()
    main(a.apply, a.to)
