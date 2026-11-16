"""Back up the Azure SQL database to the private `backups` blob container.

For every table: its column definitions and its rows, as gzipped JSON Lines, under
`backups/sql/<UTC timestamp>/`. Also writes `manifest.json` (tables, row counts, checksums). Then reads
every file back from blob storage and checks it against the manifest. Nothing in the database changes.
All tables are read in one SNAPSHOT transaction where the database allows it (Azure SQL does), so the
backup is one consistent moment even while a load runs; the manifest records whether it was (`consistent`).

    .venv\\Scripts\\python.exe tools\\db\\backup.py             # back up every table
    .venv\\Scripts\\python.exe tools\\db\\backup.py --list      # list existing backups

Restore is `restore.py`: into a database prepared by `migrate.py` (recovery), or into copies of the
schemas beside the live ones (a test restore). Run a backup before any change that drops or deletes data.
Tests: `test_backup.py` (a local SQL Server and a folder in place of blob storage; never Azure).
"""
import argparse
import base64
import datetime as dt
import decimal
import gzip
import hashlib
import json
import uuid

from sqlalchemy import text

from common import container, engine

CONTAINER = 'backups'
PREFIX = 'sql/'


def _jsonable(v):
    if isinstance(v, (dt.datetime, dt.date, dt.time)):
        return v.isoformat()
    if isinstance(v, decimal.Decimal):
        return str(v)
    if isinstance(v, (bytes, bytearray, memoryview)):
        return {'base64': base64.b64encode(bytes(v)).decode('ascii')}
    if isinstance(v, uuid.UUID):
        return str(v)
    return v


def columns(conn, schema, table):
    rows = conn.execute(text(
        "SELECT COLUMN_NAME, DATA_TYPE, CHARACTER_MAXIMUM_LENGTH, NUMERIC_PRECISION, NUMERIC_SCALE, "
        "IS_NULLABLE, COLUMN_DEFAULT, "
        "COLUMNPROPERTY(OBJECT_ID(QUOTENAME(TABLE_SCHEMA) + '.' + QUOTENAME(TABLE_NAME)), COLUMN_NAME, 'IsIdentity'), "
        "COLLATION_NAME, DATETIME_PRECISION "
        "FROM INFORMATION_SCHEMA.COLUMNS WHERE TABLE_SCHEMA = :s AND TABLE_NAME = :t "
        "ORDER BY ORDINAL_POSITION"), {'s': schema, 't': table}).fetchall()
    return [{'name': r[0], 'type': r[1], 'max_length': r[2], 'precision': r[3], 'scale': r[4],
             'nullable': r[5] == 'YES', 'default': r[6], 'identity': bool(r[7]),
             'collation': r[8], 'datetime_precision': r[9]} for r in rows]


def keys(conn, schema, table):
    rows = conn.execute(text(
        "SELECT tc.CONSTRAINT_NAME, tc.CONSTRAINT_TYPE, kcu.COLUMN_NAME "
        "FROM INFORMATION_SCHEMA.TABLE_CONSTRAINTS tc "
        "JOIN INFORMATION_SCHEMA.KEY_COLUMN_USAGE kcu ON kcu.CONSTRAINT_NAME = tc.CONSTRAINT_NAME "
        "AND kcu.TABLE_SCHEMA = tc.TABLE_SCHEMA "
        "WHERE tc.TABLE_SCHEMA = :s AND tc.TABLE_NAME = :t ORDER BY tc.CONSTRAINT_NAME, kcu.ORDINAL_POSITION"),
        {'s': schema, 't': table}).fetchall()
    out = {}
    for name, kind, col in rows:
        out.setdefault(name, {'type': kind, 'columns': []})['columns'].append(col)
    refs = conn.execute(text(
        "SELECT fk.name, rs.name, rt.name, rc.name, fkc.constraint_column_id "
        "FROM sys.foreign_keys fk "
        "JOIN sys.foreign_key_columns fkc ON fkc.constraint_object_id = fk.object_id "
        "JOIN sys.tables rt ON rt.object_id = fkc.referenced_object_id "
        "JOIN sys.schemas rs ON rs.schema_id = rt.schema_id "
        "JOIN sys.columns rc ON rc.object_id = fkc.referenced_object_id AND rc.column_id = fkc.referenced_column_id "
        "WHERE fk.parent_object_id = OBJECT_ID(:o) ORDER BY fk.name, fkc.constraint_column_id"),
        {'o': f'[{schema}].[{table}]'}).fetchall()
    for name, rschema, rtable, rcol, _ in refs:
        if name in out:
            ref = out[name].setdefault('references', {'schema': rschema, 'table': rtable, 'columns': []})
            ref['columns'].append(rcol)
    return out


def backup(box=None):
    """Back up every table; returns the backup's timestamp. `box` stands in for the blob container in tests."""
    stamp = dt.datetime.now(dt.timezone.utc).strftime('%Y-%m-%dT%H%M%SZ')
    base = f'{PREFIX}{stamp}/'
    box = box or container(CONTAINER)
    manifest = {'created_utc': stamp, 'tables': []}
    eng = engine()
    with eng.connect() as conn:
        consistent = bool(conn.execute(text(
            'SELECT snapshot_isolation_state FROM sys.databases WHERE name = DB_NAME()')).scalar())
    with eng.connect().execution_options(isolation_level='SNAPSHOT' if consistent else 'READ COMMITTED') as conn:
        db = conn.execute(text('SELECT DB_NAME()')).scalar()
        manifest['database'] = db
        manifest['consistent'] = consistent
        tables = conn.execute(text(
            "SELECT TABLE_SCHEMA, TABLE_NAME FROM INFORMATION_SCHEMA.TABLES "
            "WHERE TABLE_TYPE = 'BASE TABLE' ORDER BY TABLE_SCHEMA, TABLE_NAME")).fetchall()
        views = conn.execute(text(
            "SELECT s.name, v.name, m.definition FROM sys.views v JOIN sys.schemas s ON s.schema_id = v.schema_id "
            "JOIN sys.sql_modules m ON m.object_id = v.object_id WHERE v.is_ms_shipped = 0")).fetchall()
        manifest['views'] = [{'schema': s, 'name': n, 'definition': d} for s, n, d in views]
        for schema, table in tables:
            result = conn.execute(text(f'SELECT * FROM [{schema}].[{table}]'))
            names = list(result.keys())
            lines = [json.dumps({k: _jsonable(v) for k, v in zip(names, row)}, ensure_ascii=False)
                     for row in result]
            data = gzip.compress(('\n'.join(lines) + ('\n' if lines else '')).encode('utf-8'), mtime=0)
            path = f'{base}{schema}.{table}.jsonl.gz'
            box.upload_blob(path, data, overwrite=False)
            manifest['tables'].append({
                'schema': schema, 'table': table, 'rows': len(lines), 'file': path,
                'sha256': hashlib.sha256(data).hexdigest(), 'bytes': len(data),
                'columns': columns(conn, schema, table), 'constraints': keys(conn, schema, table)})
            print(f'  {schema}.{table}: {len(lines)} rows')
    box.upload_blob(f'{base}manifest.json', json.dumps(manifest, indent=1, default=str).encode('utf-8'),
                    overwrite=False)
    eng.dispose()
    verify(base, box)
    total = sum(t['rows'] for t in manifest['tables'])
    print(f'backup {base} of {db}: {len(manifest["tables"])} tables, {total} rows, verified'
          + ('' if consistent else ' (not one consistent moment: the database has no snapshot isolation)'))
    return stamp


def verify(base, box=None):
    box = box or container(CONTAINER)
    manifest = json.loads(box.download_blob(f'{base}manifest.json').readall())
    for t in manifest['tables']:
        data = box.download_blob(t['file']).readall()
        if hashlib.sha256(data).hexdigest() != t['sha256']:
            raise SystemExit(f'checksum mismatch: {t["file"]}')
        n = sum(1 for line in gzip.decompress(data).decode('utf-8').splitlines() if line)
        if n != t['rows']:
            raise SystemExit(f'row count mismatch: {t["file"]} has {n}, manifest says {t["rows"]}')


def list_backups():
    seen = sorted({b.name.split('/')[1] for b in container(CONTAINER).list_blobs(name_starts_with=PREFIX)
                   if b.name.endswith('manifest.json')})
    for s in seen:
        print(s)
    print(f'{len(seen)} backups')


if __name__ == '__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--list', action='store_true')
    a = p.parse_args()
    list_backups() if a.list else backup()
