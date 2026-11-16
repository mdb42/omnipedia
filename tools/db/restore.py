"""Restore a backup made by backup.py, and verify it value by value. Two uses:

Recovery, into a database that `migrate.py` has prepared (point DB_URL at it; see common.py):

    .venv\\Scripts\\python.exe tools\\db\\migrate.py --apply          # the same migrations the backup recorded
    .venv\\Scripts\\python.exe tools\\db\\restore.py <backup>

  The migrations make the schema (keys, CHECKs, indexes, collations, views), so nothing is lost that the
  backup does not record; restore loads the rows with their identity values and then re-validates every
  foreign key and CHECK. The database must hold the migrations the backup recorded, no more and no fewer
  (`migrate.py --apply --to N` stops early for an older backup). A table that already has rows must hold
  exactly the backup's rows (as `meta.table_class` does after the migrations); otherwise nothing is written.
  A table the migrations did not make is created from the backup's column definitions.

A test restore, beside the live tables of the same database:

    .venv\\Scripts\\python.exe tools\\db\\restore.py <backup> --into restore_test                 # copies
    .venv\\Scripts\\python.exe tools\\db\\restore.py <backup> --into restore_test --verify-live   # and compare
    .venv\\Scripts\\python.exe tools\\db\\restore.py <backup> --into restore_test --drop          # remove them

  Each source schema S is restored as the schema `restore_test_S` (so `content.page` and `stage.page` do not
  collide), from the backup's column definitions: types, nullability, identity, collation, primary, unique
  and foreign keys, but no CHECKs, indexes or views. None of those schemas may hold a table beforehand.

<backup> is a timestamp from `backup.py --list` (e.g. 2026-11-14T095853Z). Every file is checked against the
manifest's SHA-256 before anything is written, and all writes are one transaction. Tests: `test_backup.py`.
"""
import argparse
import base64
import datetime as dt
import decimal
import gzip
import hashlib
import json
import re

from sqlalchemy import create_engine, text

from backup import CONTAINER, PREFIX, _jsonable
from common import container, db_url

_NAME = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')
_SIZED = {'char', 'varchar', 'nchar', 'nvarchar', 'binary', 'varbinary'}
_TEXT = {'char', 'varchar', 'nchar', 'nvarchar', 'text', 'ntext'}
_FRACTIONAL = {'datetime2', 'datetimeoffset', 'time'}
MIGRATIONS = ('meta', 'schema_migrations')
# A backup made before collations were recorded: a binary collation tells apart every two values that any
# collation tells apart, so every unique key that held in the source still holds.
_UNRECORDED_COLLATION = 'Latin1_General_100_BIN2'
_BATCH = 500


def _q(name):
    return '[' + name.replace(']', ']]') + ']'


def _engine():
    # fast_executemany: rows go to the server as arrays, not one round trip each.
    return create_engine(db_url(), fast_executemany=True)


def target_schema(source, into):
    """Where a source schema is restored: itself (recovery) or a prefixed copy (test restore)."""
    return f'{into}_{source}' if into else source


def sql_type(c):
    t = c['type']
    if t in _SIZED:
        n = c['max_length']
        out = f'{t}(max)' if n in (-1, None) else f'{t}({n})'
    elif t in ('decimal', 'numeric'):
        out = f'{t}({c["precision"]},{c["scale"]})'
    elif t in _FRACTIONAL and c.get('datetime_precision') is not None:
        out = f'{t}({c["datetime_precision"]})'
    else:
        out = t
    if t in _TEXT:
        collation = c['collation'] if 'collation' in c else _UNRECORDED_COLLATION
        if collation:
            if not _NAME.match(collation):
                raise SystemExit(f'bad collation name in the backup: {collation!r}')
            out += f' COLLATE {collation}'
    return out


def from_json(v, t):
    if v is None:
        return None
    if isinstance(v, dict) and 'base64' in v:
        return base64.b64decode(v['base64'])
    if t in ('datetime', 'datetime2', 'smalldatetime', 'datetimeoffset'):
        return dt.datetime.fromisoformat(v)
    if t == 'date':
        return dt.date.fromisoformat(v)
    if t == 'time':
        return dt.time.fromisoformat(v)
    if t in ('decimal', 'numeric', 'money', 'smallmoney'):
        return decimal.Decimal(v)
    return v


def load_backup(stamp, box=None):
    """The manifest and every table's rows, each file checked against the manifest first."""
    box = box or container(CONTAINER)
    base = f'{PREFIX}{stamp}/'
    manifest = json.loads(box.download_blob(f'{base}manifest.json').readall())
    data = {}
    for t in manifest['tables']:
        blob = box.download_blob(t['file']).readall()
        if hashlib.sha256(blob).hexdigest() != t['sha256']:
            raise SystemExit(f'checksum mismatch: {t["file"]}; nothing was restored')
        rows = [json.loads(line) for line in gzip.decompress(blob).decode('utf-8').splitlines() if line]
        if len(rows) != t['rows']:
            raise SystemExit(f'row count mismatch: {t["file"]} has {len(rows)}, the manifest says {t["rows"]}')
        data[(t['schema'], t['table'])] = rows
    return manifest, data


def create_table(conn, schema, t, suffix):
    cols = []
    for c in t['columns']:
        col = f'{_q(c["name"])} {sql_type(c)}'
        if c['identity']:
            col += ' IDENTITY(1,1)'
        col += ' NULL' if c['nullable'] else ' NOT NULL'
        if c['default'] and not c['identity']:
            col += f' DEFAULT {c["default"]}'
        cols.append(col)
    for name, k in t['constraints'].items():
        if k['type'] in ('PRIMARY KEY', 'UNIQUE'):
            cols.append(f'CONSTRAINT {_q(name + suffix)} {k["type"]} ({", ".join(_q(x) for x in k["columns"])})')
    conn.execute(text(f'CREATE TABLE {_q(schema)}.{_q(t["table"])} ({", ".join(cols)})'))


def load_rows(conn, schema, t, rows):
    if not rows:
        return
    names = [c['name'] for c in t['columns']]
    types = {c['name']: c['type'] for c in t['columns']}
    identity = any(c['identity'] for c in t['columns'])
    target = f'{_q(schema)}.{_q(t["table"])}'
    insert = text(f'INSERT INTO {target} ({", ".join(_q(n) for n in names)}) '
                  f'VALUES ({", ".join(f":p{i}" for i in range(len(names)))})')
    if identity:
        conn.execute(text(f'SET IDENTITY_INSERT {target} ON'))
    for start in range(0, len(rows), _BATCH):
        conn.execute(insert, [{f'p{i}': from_json(r.get(n), types[n]) for i, n in enumerate(names)}
                              for r in rows[start:start + _BATCH]])
    if identity:
        conn.execute(text(f'SET IDENTITY_INSERT {target} OFF'))


def add_foreign_keys(conn, t, into, suffix):
    added = 0
    for name, k in t['constraints'].items():
        ref = k.get('references')
        if k['type'] != 'FOREIGN KEY' or not ref:
            continue
        conn.execute(text(
            f'ALTER TABLE {_q(target_schema(t["schema"], into))}.{_q(t["table"])} ADD CONSTRAINT {_q(name + suffix)} '
            f'FOREIGN KEY ({", ".join(_q(c) for c in k["columns"])}) '
            f'REFERENCES {_q(target_schema(ref["schema"], into))}.{_q(ref["table"])} '
            f'({", ".join(_q(c) for c in ref["columns"])})'))
        added += 1
    return added


def snapshot(conn, schema, table):
    result = conn.execute(text(f'SELECT * FROM {_q(schema)}.{_q(table)}'))
    names = list(result.keys())
    return sorted(json.dumps({k: _jsonable(v) for k, v in zip(names, row)}, sort_keys=True, ensure_ascii=False)
                  for row in result)


def canonical(rows):
    return sorted(json.dumps(r, sort_keys=True, ensure_ascii=False) for r in rows)


def _tables(conn, schemas):
    found = conn.execute(text('SELECT s.name, t.name FROM sys.tables t JOIN sys.schemas s ON s.schema_id = t.schema_id'))
    return {(s, t) for s, t in found if s in schemas}


def _create_schemas(conn, schemas):
    for s in sorted(schemas):
        if not conn.execute(text('SELECT 1 FROM sys.schemas WHERE name = :s'), {'s': s}).scalar():
            conn.execute(text(f'CREATE SCHEMA {_q(s)}'))


def _check_names(manifest, into):
    if into is not None and not _NAME.match(into):
        raise SystemExit(f'bad schema name: {into}')
    for t in manifest['tables']:
        for name in (t['schema'], t['table']):
            if ']' in name or '\x00' in name:
                raise SystemExit(f'bad name in the backup: {name!r}')


def restore(stamp, into=None, verify_live=False, box=None):
    """Restore the backup; returns the number of tables that did not verify (0 is success)."""
    manifest, data = load_backup(stamp, box)
    _check_names(manifest, into)
    eng = _engine()
    try:
        if into:
            return _restore_copies(eng, stamp, manifest, data, into, verify_live)
        return _restore_in_place(eng, stamp, manifest, data)
    finally:
        eng.dispose()


def _restore_copies(eng, stamp, manifest, data, into, verify_live):
    """A test restore: every table recreated from the backup's definitions in prefixed schemas."""
    schemas = {target_schema(t['schema'], into) for t in manifest['tables']}
    with eng.begin() as conn:
        taken = _tables(conn, schemas)
        if taken:
            raise SystemExit(f'{len(taken)} tables already exist in {", ".join(sorted({s for s, _ in taken}))}; '
                             f'a test restore writes only into empty schemas (remove them with --drop)')
        _create_schemas(conn, schemas)
        for t in manifest['tables']:
            create_table(conn, target_schema(t['schema'], into), t, '_r')
            load_rows(conn, target_schema(t['schema'], into), t, data[(t['schema'], t['table'])])
        fks = sum(add_foreign_keys(conn, t, into, '_r') for t in manifest['tables'])
    problems = 0
    with eng.connect() as conn:
        for t in manifest['tables']:
            schema = target_schema(t['schema'], into)
            restored = snapshot(conn, schema, t['table'])
            ok_backup = restored == canonical(data[(t['schema'], t['table'])])
            line = f'  {schema}.{t["table"]}: {len(restored)} rows, matches backup: {ok_backup}'
            if verify_live:
                ok_live = restored == snapshot(conn, t['schema'], t['table'])
                line += f', matches {t["schema"]}.{t["table"]}: {ok_live}'
                problems += not ok_live
            problems += not ok_backup
            print(line)
    print(f'restored {stamp} into {into}_*: {len(manifest["tables"])} tables in {len(schemas)} schemas, '
          f'{fks} foreign keys, {"all verified" if not problems else f"{problems} MISMATCHES"}')
    return problems


def _restore_in_place(eng, stamp, manifest, data):
    """Recovery: rows loaded into the schema the migrations made; nothing is written unless every table is
    empty, absent, or already holds the backup's rows."""
    schemas = {t['schema'] for t in manifest['tables']}
    create, load, present, refused = [], [], [], []
    with eng.connect() as conn:
        existing = _tables(conn, schemas)
        for t in manifest['tables']:
            key = (t['schema'], t['table'])
            name = f'{key[0]}.{key[1]}'
            if key not in existing:
                create.append(t)
            elif key == MIGRATIONS:
                here = {(r[0], r[1]) for r in conn.execute(text('SELECT id, sha256 FROM meta.schema_migrations'))}
                there = {(r['id'], r['sha256']) for r in data[key]}
                if here != there:
                    refused.append(f'{name}: the database has migrations {sorted(i for i, _ in here)}, the backup '
                                   f'{sorted(i for i, _ in there)} (or a migration file has changed); prepare the '
                                   f'database with `migrate.py --apply --to {max((i for i, _ in there), default=0)}`')
            elif not conn.execute(text(f'SELECT COUNT(*) FROM {_q(key[0])}.{_q(key[1])}')).scalar():
                (load if data[key] else present).append(t)   # empty in both: nothing to do
            elif snapshot(conn, *key) == canonical(data[key]):
                present.append(t)
            else:
                refused.append(f'{name}: has rows that differ from the backup')
    if refused:
        raise SystemExit('nothing was restored; restore writes only into empty tables:\n  ' + '\n  '.join(refused))
    with eng.begin() as conn:
        _create_schemas(conn, {t['schema'] for t in create})
        for t in create:
            create_table(conn, t['schema'], t, '')
        # Foreign keys and CHECKs off while the rows go in (tables reference each other in cycles), then
        # every one re-validated: WITH CHECK reads the rows, so the constraints end up trusted.
        for t in load:
            conn.execute(text(f'ALTER TABLE {_q(t["schema"])}.{_q(t["table"])} NOCHECK CONSTRAINT ALL'))
        for t in create + load:
            load_rows(conn, t['schema'], t, data[(t['schema'], t['table'])])
        fks = sum(add_foreign_keys(conn, t, None, '') for t in create)
        for t in load:
            conn.execute(text(f'ALTER TABLE {_q(t["schema"])}.{_q(t["table"])} WITH CHECK CHECK CONSTRAINT ALL'))
    problems = 0
    with eng.connect() as conn:
        for t in manifest['tables']:
            key = (t['schema'], t['table'])
            if key == MIGRATIONS and t not in create:
                print(f'  {key[0]}.{key[1]}: kept (the same {len(data[key])} migrations)')
                continue
            restored = snapshot(conn, *key)
            ok = restored == canonical(data[key])
            problems += not ok
            how = 'created' if t in create else 'already present' if t in present else 'loaded'
            print(f'  {key[0]}.{key[1]}: {len(restored)} rows {how}, matches backup: {ok}')
        views = {(s, n) for s, n in conn.execute(text(
            'SELECT s.name, v.name FROM sys.views v JOIN sys.schemas s ON s.schema_id = v.schema_id'))}
    missing = [f'{v["schema"]}.{v["name"]}' for v in manifest.get('views', []) if (v['schema'], v['name']) not in views]
    if missing:
        print(f'  views in the backup but not in this database (their definitions are in the manifest): {missing}')
    print(f'restored {stamp}: {len(load)} tables loaded, {len(create)} created ({fks} foreign keys), '
          f'{len(present)} already present, {"all verified" if not problems else f"{problems} MISMATCHES"}')
    return problems


def drop_copies(stamp, into, box=None):
    """Remove a test restore: the schemas `<into>_<S>` for the backup's schemas S, and nothing else."""
    manifest, _ = load_backup(stamp, box)
    _check_names(manifest, into)
    schemas = sorted({target_schema(t['schema'], into) for t in manifest['tables']})
    eng = _engine()
    dropped = 0
    with eng.begin() as conn:
        for schema in schemas:
            fks = conn.execute(text(
                'SELECT t.name, fk.name FROM sys.foreign_keys fk '
                'JOIN sys.tables t ON t.object_id = fk.parent_object_id JOIN sys.schemas s ON s.schema_id = t.schema_id '
                'WHERE s.name = :s'), {'s': schema}).fetchall()
            for table, name in fks:
                conn.execute(text(f'ALTER TABLE {_q(schema)}.{_q(table)} DROP CONSTRAINT {_q(name)}'))
        for schema in schemas:
            for _, table in sorted(_tables(conn, {schema})):
                conn.execute(text(f'DROP TABLE {_q(schema)}.{_q(table)}'))
                dropped += 1
            if conn.execute(text('SELECT 1 FROM sys.schemas WHERE name = :s'), {'s': schema}).scalar():
                conn.execute(text(f'DROP SCHEMA {_q(schema)}'))
    eng.dispose()
    print(f'dropped {into}_*: {dropped} tables in {len(schemas)} schemas')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('backup')
    p.add_argument('--into', default=None, help='test restore into schemas named <INTO>_<schema>')
    p.add_argument('--verify-live', action='store_true', help='with --into: also compare with the live tables')
    p.add_argument('--drop', action='store_true', help='with --into: remove the test restore instead')
    a = p.parse_args()
    if (a.drop or a.verify_live) and not a.into:
        p.error('--drop and --verify-live need --into')
    if a.drop:
        drop_copies(a.backup, a.into)
    else:
        raise SystemExit(1 if restore(a.backup, a.into, a.verify_live) else 0)
