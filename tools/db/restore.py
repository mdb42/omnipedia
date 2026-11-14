"""Restore a backup made by backup.py into a schema of the Azure SQL database, and verify it.

    .venv\\Scripts\\python.exe tools\\db\\restore.py <backup> --into restore_test       # test restore
    .venv\\Scripts\\python.exe tools\\db\\restore.py <backup> --into restore_test --verify-against dbo
    .venv\\Scripts\\python.exe tools\\db\\restore.py <backup> --into restore_test --drop  # remove the test schema

<backup> is a timestamp from `backup.py --list` (e.g. 2026-11-14T095853Z). Every table is recreated in the
target schema from the backup's column definitions (types, nullability, identity, primary and unique keys),
rows are loaded with their original identity values, foreign keys are added last when the backup recorded
them, and the restored rows are compared value by value with the backup files. With --verify-against, the
restored tables are also compared with the live tables in that schema.

The target schema must not exist yet (or must be empty); restore never writes into a schema that has tables.
"""
import argparse
import base64
import datetime as dt
import decimal
import gzip
import json
import re

from sqlalchemy import text

from backup import CONTAINER, PREFIX, _jsonable
from common import container, engine

_NAME = re.compile(r'^[A-Za-z_][A-Za-z0-9_]*$')
_SIZED = {'char', 'varchar', 'nchar', 'nvarchar', 'binary', 'varbinary'}


def _q(name):
    return '[' + name.replace(']', ']]') + ']'


def sql_type(c):
    t = c['type']
    if t in _SIZED:
        n = c['max_length']
        return f'{t}(max)' if n in (-1, None) else f'{t}({n})'
    if t in ('decimal', 'numeric'):
        return f'{t}({c["precision"]},{c["scale"]})'
    return t


def from_json(v, t):
    if v is None:
        return None
    if isinstance(v, dict) and 'base64' in v:
        return base64.b64decode(v['base64'])
    if t in ('datetime', 'datetime2', 'smalldatetime'):
        return dt.datetime.fromisoformat(v)
    if t == 'datetimeoffset':
        return dt.datetime.fromisoformat(v)
    if t == 'date':
        return dt.date.fromisoformat(v)
    if t == 'time':
        return dt.time.fromisoformat(v)
    if t in ('decimal', 'numeric', 'money', 'smallmoney'):
        return decimal.Decimal(v)
    return v


def load_backup(stamp):
    box = container(CONTAINER)
    base = f'{PREFIX}{stamp}/'
    manifest = json.loads(box.download_blob(f'{base}manifest.json').readall())
    data = {}
    for t in manifest['tables']:
        raw = gzip.decompress(box.download_blob(t['file']).readall()).decode('utf-8')
        data[(t['schema'], t['table'])] = [json.loads(line) for line in raw.splitlines() if line]
    return manifest, data


def create_table(conn, schema, t):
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
            cols.append(f'CONSTRAINT {_q(name + "_r")} {k["type"]} ({", ".join(_q(x) for x in k["columns"])})')
    conn.execute(text(f'CREATE TABLE {_q(schema)}.{_q(t["table"])} ({", ".join(cols)})'))


def load_rows(conn, schema, t, rows):
    if not rows:
        return
    names = [c['name'] for c in t['columns']]
    types = {c['name']: c['type'] for c in t['columns']}
    identity = any(c['identity'] for c in t['columns'])
    target = f'{_q(schema)}.{_q(t["table"])}'
    params = [{f'p{i}': from_json(r.get(n), types[n]) for i, n in enumerate(names)} for r in rows]
    insert = text(f'INSERT INTO {target} ({", ".join(_q(n) for n in names)}) '
                  f'VALUES ({", ".join(f":p{i}" for i in range(len(names)))})')
    if identity:
        conn.execute(text(f'SET IDENTITY_INSERT {target} ON'))
    conn.execute(insert, params)
    if identity:
        conn.execute(text(f'SET IDENTITY_INSERT {target} OFF'))


def add_foreign_keys(conn, schema, t, source_schema):
    added = 0
    for name, k in t['constraints'].items():
        ref = k.get('references')
        if k['type'] != 'FOREIGN KEY' or not ref:
            continue
        rschema = schema if ref['schema'] == source_schema else ref['schema']
        conn.execute(text(
            f'ALTER TABLE {_q(schema)}.{_q(t["table"])} ADD CONSTRAINT {_q(name + "_r")} '
            f'FOREIGN KEY ({", ".join(_q(c) for c in k["columns"])}) '
            f'REFERENCES {_q(rschema)}.{_q(ref["table"])} ({", ".join(_q(c) for c in ref["columns"])})'))
        added += 1
    return added


def snapshot(conn, schema, table):
    result = conn.execute(text(f'SELECT * FROM {_q(schema)}.{_q(table)}'))
    names = list(result.keys())
    return sorted(json.dumps({k: _jsonable(v) for k, v in zip(names, row)}, sort_keys=True, ensure_ascii=False)
                  for row in result)


def canonical(rows):
    return sorted(json.dumps(r, sort_keys=True, ensure_ascii=False) for r in rows)


def restore(stamp, into, verify_against):
    if not _NAME.match(into):
        raise SystemExit(f'bad schema name: {into}')
    manifest, data = load_backup(stamp)
    with engine().begin() as conn:
        exists = conn.execute(text('SELECT COUNT(*) FROM sys.tables t JOIN sys.schemas s ON s.schema_id = t.schema_id '
                                   'WHERE s.name = :s'), {'s': into}).scalar()
        if exists:
            raise SystemExit(f'schema {into} already has {exists} tables; restore writes only into an empty schema')
        if not conn.execute(text('SELECT 1 FROM sys.schemas WHERE name = :s'), {'s': into}).scalar():
            conn.execute(text(f'CREATE SCHEMA {_q(into)}'))
        for t in manifest['tables']:
            create_table(conn, into, t)
            load_rows(conn, into, t, data[(t['schema'], t['table'])])
        fks = sum(add_foreign_keys(conn, into, t, t['schema']) for t in manifest['tables'])
    problems = 0
    with engine().connect() as conn:
        for t in manifest['tables']:
            restored = snapshot(conn, into, t['table'])
            ok_backup = restored == canonical(data[(t['schema'], t['table'])])
            line = f'  {into}.{t["table"]}: {len(restored)} rows, matches backup: {ok_backup}'
            if verify_against:
                ok_live = restored == snapshot(conn, verify_against, t['table'])
                line += f', matches {verify_against}: {ok_live}'
                problems += not ok_live
            problems += not ok_backup
            print(line)
    print(f'restored {stamp} into {into}: {len(manifest["tables"])} tables, {fks} foreign keys, '
          f'{"all verified" if not problems else f"{problems} MISMATCHES"}')
    return problems


def drop_schema(into):
    if not _NAME.match(into) or into.lower() in ('dbo', 'sys', 'information_schema', 'guest'):
        raise SystemExit(f'refusing to drop schema {into}')
    with engine().begin() as conn:
        fks = conn.execute(text(
            'SELECT OBJECT_NAME(fk.parent_object_id), fk.name FROM sys.foreign_keys fk '
            'JOIN sys.tables t ON t.object_id = fk.parent_object_id JOIN sys.schemas s ON s.schema_id = t.schema_id '
            'WHERE s.name = :s'), {'s': into}).fetchall()
        for table, name in fks:
            conn.execute(text(f'ALTER TABLE {_q(into)}.{_q(table)} DROP CONSTRAINT {_q(name)}'))
        tables = conn.execute(text('SELECT t.name FROM sys.tables t JOIN sys.schemas s ON s.schema_id = t.schema_id '
                                   'WHERE s.name = :s'), {'s': into}).fetchall()
        for (table,) in tables:
            conn.execute(text(f'DROP TABLE {_q(into)}.{_q(table)}'))
        conn.execute(text(f'DROP SCHEMA {_q(into)}'))
    print(f'dropped schema {into} ({len(tables)} tables)')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('backup')
    p.add_argument('--into', required=True)
    p.add_argument('--verify-against', default=None)
    p.add_argument('--drop', action='store_true', help='drop the target schema and its tables instead')
    a = p.parse_args()
    if a.drop:
        drop_schema(a.into)
    else:
        raise SystemExit(1 if restore(a.backup, a.into, a.verify_against) else 0)
