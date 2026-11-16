"""Tests for backup.py and restore.py: a backup of a database with every migration applied restores, value
for value, both ways restore.py works (copies beside the live tables; recovery into a migrated database).

    .venv\\Scripts\\python.exe tools\\db\\test_backup.py

The Units tests need no database and run in CI. The rest need SQL Server on this machine (as test_load.py:
localhost\\SQLEXPRESS, Windows authentication, ODBC Driver 18; DB_TEST_SERVER for another instance) and are
skipped without one. They create the databases omni_backup_test and omni_restore_test and drop them at the
end; a folder stands in for the blob container. Never Azure: DB_URL is set before common.py is imported,
so .env is not read.
"""
import contextlib
import gzip
import io
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from urllib.parse import quote_plus

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
SOURCE, TARGET = 'omni_backup_test', 'omni_restore_test'
SERVER = os.environ.get('DB_TEST_SERVER', r'localhost\SQLEXPRESS')

try:
    import pyodbc
    from sqlalchemy import create_engine, text
except ImportError:
    pyodbc = None


def _odbc(database):
    return (f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER={SERVER};DATABASE={database};'
            'Trusted_Connection=yes;TrustServerCertificate=yes')


def _url(database):
    return 'mssql+pyodbc:///?odbc_connect=' + quote_plus(_odbc(database))


class Folder:
    """A folder with the three container methods backup.py and restore.py use."""

    def __init__(self, root):
        self.root = Path(root)

    def upload_blob(self, name, data, overwrite=False):
        path = self.root / name
        if path.exists() and not overwrite:
            raise FileExistsError(name)
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(data)

    def download_blob(self, name):
        data = (self.root / name).read_bytes()
        return type('Download', (), {'readall': lambda self: data})()


def quiet(fn, *args, **kwargs):
    """Run fn with its printing captured; returns (result, printed text)."""
    out = io.StringIO()
    with contextlib.redirect_stdout(out):
        result = fn(*args, **kwargs)
    return result, out.getvalue()


# Tables the migrations do not make: two schemas with a table of the same name (the collision the old
# restore.py could not survive), an identity column, a foreign key across schemas, and awkward values.
EXTRA = """
CREATE SCHEMA xa;
GO
CREATE SCHEMA xb;
GO
CREATE TABLE xa.thing (
    id       int            IDENTITY(1,1) NOT NULL CONSTRAINT PK_xa_thing PRIMARY KEY,
    label    nvarchar(50)   COLLATE Latin1_General_100_BIN2 NOT NULL CONSTRAINT UQ_xa_thing_label UNIQUE,
    amount   decimal(12,4)  NULL,
    ratio    float          NULL,
    made_at  datetime2(3)   NOT NULL,
    day      date           NULL,
    flag     bit            NOT NULL CONSTRAINT DF_xa_thing_flag DEFAULT 0,
    blob     varbinary(max) NULL,
    body     nvarchar(max)  NULL
);
CREATE TABLE xb.thing (
    id        int NOT NULL CONSTRAINT PK_xb_thing PRIMARY KEY,
    thing_id  int NOT NULL CONSTRAINT FK_xb_thing_xa FOREIGN KEY REFERENCES xa.thing (id),
    note      varchar(20) NULL
);
SET IDENTITY_INSERT xa.thing ON;
INSERT INTO xa.thing (id, label, amount, ratio, made_at, day, flag, blob, body) VALUES
    (3,  N'Ada', 12.3400, 0.1, '2026-11-15T01:02:03.456', '2026-11-15', 1, 0x00FF10, N'naïve — 𝛼 and 😀'),
    (7,  N'ada', NULL, NULL, '1999-12-31T23:59:59.999', NULL, 0, NULL, NULL),
    (40, N'',    -0.0001, -1e300, '2026-01-01T00:00:00', '0001-01-01', 0, 0x, N'');
SET IDENTITY_INSERT xa.thing OFF;
INSERT INTO xb.thing (id, thing_id, note) VALUES (1, 7, 'x'), (2, 3, NULL), (3, 7, '');
INSERT INTO content.tag (name) VALUES (N'Search'), (N'search');
"""


class Units(unittest.TestCase):
    """No database."""

    @classmethod
    def setUpClass(cls):
        if pyodbc is None:
            raise unittest.SkipTest('sqlalchemy or pyodbc is not installed')
        os.environ.setdefault('DB_URL', _url(SOURCE))   # so importing common.py never reads .env
        global backup, restore
        import backup
        import restore

    def test_each_source_schema_gets_its_own_target(self):
        self.assertEqual(restore.target_schema('content', 'rt'), 'rt_content')
        self.assertEqual(restore.target_schema('stage', 'rt'), 'rt_stage')
        self.assertEqual(restore.target_schema('content', None), 'content')

    def test_types(self):
        col = {'type': 'nvarchar', 'max_length': -1, 'collation': 'Latin1_General_100_BIN2'}
        self.assertEqual(restore.sql_type(col), 'nvarchar(max) COLLATE Latin1_General_100_BIN2')
        self.assertEqual(restore.sql_type({'type': 'varchar', 'max_length': 12, 'collation': None}), 'varchar(12)')
        # A backup from before collations were recorded: binary, so unique keys cannot collide.
        self.assertEqual(restore.sql_type({'type': 'char', 'max_length': 64}), 'char(64) COLLATE Latin1_General_100_BIN2')
        self.assertEqual(restore.sql_type({'type': 'decimal', 'precision': 12, 'scale': 4}), 'decimal(12,4)')
        self.assertEqual(restore.sql_type({'type': 'datetime2', 'datetime_precision': 0}), 'datetime2(0)')
        self.assertEqual(restore.sql_type({'type': 'datetime2'}), 'datetime2')
        self.assertEqual(restore.sql_type({'type': 'int', 'precision': 10, 'scale': 0}), 'int')
        with self.assertRaises(SystemExit):
            restore.sql_type({'type': 'varchar', 'max_length': 5, 'collation': 'x; DROP TABLE y'})

    def test_values_survive_the_round_trip(self):
        import datetime as dt
        import decimal
        for value, kind in [(dt.datetime(2026, 11, 15, 1, 2, 3, 456000), 'datetime2'), (dt.date(1, 1, 1), 'date'),
                            (decimal.Decimal('-0.0001'), 'decimal'), (b'\x00\xff', 'varbinary'), (b'', 'varbinary'),
                            (None, 'int'), ('😀', 'nvarchar'), (True, 'bit'), (1e300, 'float')]:
            self.assertEqual(restore.from_json(backup._jsonable(value), kind), value)

    def test_a_changed_backup_file_is_refused(self):
        import hashlib
        import json
        with tempfile.TemporaryDirectory() as tmp:
            box = Folder(tmp)
            data = gzip.compress(b'{"id": 1}\n', mtime=0)
            box.upload_blob('sql/s/a.t.jsonl.gz', data)
            table = {'schema': 'a', 'table': 't', 'rows': 1, 'file': 'sql/s/a.t.jsonl.gz',
                     'sha256': hashlib.sha256(data).hexdigest()}
            box.upload_blob('sql/s/manifest.json', json.dumps({'tables': [table]}).encode())
            _, rows = restore.load_backup('s', box)
            self.assertEqual(rows[('a', 't')], [{'id': 1}])
            box.upload_blob('sql/s/a.t.jsonl.gz', gzip.compress(b'{"id": 2}\n', mtime=0), overwrite=True)
            with self.assertRaises(SystemExit) as e:
                restore.load_backup('s', box)
            self.assertIn('checksum mismatch', str(e.exception))


class RoundTrip(unittest.TestCase):
    """A local SQL Server: back up one database, restore it both ways."""

    @classmethod
    def setUpClass(cls):
        if pyodbc is None:
            raise unittest.SkipTest('sqlalchemy or pyodbc is not installed')
        try:
            master = pyodbc.connect(_odbc('master'), timeout=5, autocommit=True)
        except pyodbc.Error as e:
            raise unittest.SkipTest(f'no local SQL Server at {SERVER}: {e.args[0]}')
        cls.saved_url = os.environ.get('DB_URL')
        os.environ['DB_URL'] = _url(SOURCE)
        global backup, restore, migrate
        import backup
        import migrate
        import restore
        for name in (SOURCE, TARGET):
            cls._drop(master, name)
            master.execute(f'CREATE DATABASE {name}')
        master.close()
        cls.tmp = tempfile.mkdtemp(prefix='omni-backup-test-')
        cls.box = Folder(cls.tmp)
        quiet(migrate.main, apply=True)
        cls.source = create_engine(_url(SOURCE))
        cls.target = create_engine(_url(TARGET))
        with cls.source.begin() as c:
            for batch in migrate._GO.split(EXTRA):
                if batch.strip():
                    c.execute(text(batch))
        cls.stamp, _ = quiet(backup.backup, cls.box)

    @classmethod
    def tearDownClass(cls):
        for e in (getattr(cls, 'source', None), getattr(cls, 'target', None)):
            if e is not None:
                e.dispose()
        if getattr(cls, 'tmp', None):
            shutil.rmtree(cls.tmp, ignore_errors=True)
            master = pyodbc.connect(_odbc('master'), timeout=5, autocommit=True)
            for name in (SOURCE, TARGET):
                cls._drop(master, name)
            master.close()
        if getattr(cls, 'saved_url', None) is None:
            os.environ.pop('DB_URL', None)
        else:
            os.environ['DB_URL'] = cls.saved_url

    @staticmethod
    def _drop(master, name):
        master.execute(f"IF DB_ID('{name}') IS NOT NULL BEGIN "
                       f'ALTER DATABASE {name} SET SINGLE_USER WITH ROLLBACK IMMEDIATE; DROP DATABASE {name}; END')

    def use(self, database):
        os.environ['DB_URL'] = _url(database)

    def tables(self, eng):
        with eng.connect() as c:
            return sorted((s, t) for s, t in c.execute(text(
                'SELECT s.name, t.name FROM sys.tables t JOIN sys.schemas s ON s.schema_id = t.schema_id')))

    def rows(self, eng, schema, table):
        with eng.connect() as c:
            return restore.snapshot(c, schema, table)

    def scalar(self, eng, sql):
        with eng.connect() as c:
            return c.execute(text(sql)).scalar()

    def prepare_target(self):
        """An empty database with every migration applied, as recovery starts."""
        self.target.dispose()
        master = pyodbc.connect(_odbc('master'), timeout=5, autocommit=True)
        self._drop(master, TARGET)
        master.execute(f'CREATE DATABASE {TARGET}')
        master.close()
        self.use(TARGET)
        quiet(migrate.main, apply=True)

    def test_1_backup_records_every_table(self):
        import json
        manifest = json.loads(self.box.download_blob(f'sql/{self.stamp}/manifest.json').readall())
        self.assertEqual(sorted((t['schema'], t['table']) for t in manifest['tables']), self.tables(self.source))
        names = {t['table'] for t in manifest['tables']}
        self.assertTrue({(s, 'page') for s in ('content', 'stage')} <= {(t['schema'], t['table']) for t in manifest['tables']})
        self.assertIn('thing', names)
        tag = next(t for t in manifest['tables'] if (t['schema'], t['table']) == ('content', 'tag'))
        self.assertEqual({c['name']: c['collation'] for c in tag['columns']}['name'], 'Latin1_General_100_BIN2')
        self.assertTrue(manifest['views'])
        quiet(backup.verify, f'sql/{self.stamp}/', self.box)

    def test_2_test_restore_beside_the_live_tables(self):
        self.use(SOURCE)
        before = self.tables(self.source)
        problems, out = quiet(restore.restore, self.stamp, 'rt', True, self.box)
        self.assertEqual(problems, 0, out)
        self.assertIn('all verified', out)
        after = self.tables(self.source)
        self.assertEqual(sorted(after), sorted(before + [('rt_' + s, t) for s, t in before]))
        # Same-named tables of two schemas, each with its own rows, identity values kept.
        self.assertEqual(self.rows(self.source, 'rt_xa', 'thing'), self.rows(self.source, 'xa', 'thing'))
        self.assertEqual(self.rows(self.source, 'rt_xb', 'thing'), self.rows(self.source, 'xb', 'thing'))
        self.assertEqual(self.scalar(self.source, 'SELECT COUNT(*) FROM rt_content.tag'), 2)   # 'Search', 'search'
        # The foreign key points at the copy, not at the live table.
        self.assertEqual(self.scalar(self.source, """
            SELECT SCHEMA_NAME(t.schema_id) FROM sys.foreign_keys fk JOIN sys.tables t ON t.object_id = fk.referenced_object_id
            WHERE fk.parent_object_id = OBJECT_ID('rt_xb.thing')"""), 'rt_xa')
        # A second test restore refuses to write into the occupied schemas.
        with self.assertRaises(SystemExit) as e:
            quiet(restore.restore, self.stamp, 'rt', False, self.box)
        self.assertIn('already exist', str(e.exception))
        # A live table that changed after the backup is reported.
        with self.source.begin() as c:
            c.execute(text("UPDATE xb.thing SET note = 'changed' WHERE id = 1"))
        quiet(restore.drop_copies, self.stamp, 'rt', self.box)
        self.assertEqual(self.tables(self.source), before)
        self.assertIsNone(self.scalar(self.source, "SELECT SCHEMA_ID('rt_content')"))
        problems, out = quiet(restore.restore, self.stamp, 'rt', True, self.box)
        self.assertEqual(problems, 1, out)
        self.assertIn('matches xb.thing: False', out)
        quiet(restore.drop_copies, self.stamp, 'rt', self.box)
        with self.source.begin() as c:
            c.execute(text("UPDATE xb.thing SET note = 'x' WHERE id = 1"))
        self.assertEqual(self.tables(self.source), before)

    def test_3_recovery_into_a_migrated_database(self):
        self.prepare_target()
        problems, out = quiet(restore.restore, self.stamp, None, False, self.box)
        self.assertEqual(problems, 0, out)
        self.assertIn('all verified', out)
        self.assertEqual(self.tables(self.target), self.tables(self.source))
        for schema, table in self.tables(self.source):
            if (schema, table) != ('meta', 'schema_migrations'):   # applied_at differs
                self.assertEqual(self.rows(self.target, schema, table), self.rows(self.source, schema, table), table)
        # The schema is the migrations': CHECKs, indexes, views and collations are all there, and every
        # constraint was re-validated after the load.
        for what in ('check_constraints', 'indexes', 'views', 'foreign_keys'):
            self.assertEqual(self.scalar(self.target, f'SELECT COUNT(*) FROM sys.{what}'),
                             self.scalar(self.source, f'SELECT COUNT(*) FROM sys.{what}'), what)
        self.assertEqual(self.scalar(self.target, 'SELECT COUNT(*) FROM sys.foreign_keys WHERE is_not_trusted = 1 OR is_disabled = 1'), 0)
        self.assertEqual(self.scalar(self.target, 'SELECT COUNT(*) FROM sys.check_constraints WHERE is_not_trusted = 1 OR is_disabled = 1'), 0)
        # Identity values were kept and the next one continues after them.
        with self.target.begin() as c:
            new = c.execute(text("INSERT INTO xa.thing (label, made_at) OUTPUT inserted.id VALUES (N'new', SYSUTCDATETIME())")).scalar()
            c.execute(text('DELETE FROM xa.thing WHERE id = :i'), {'i': new})
        self.assertEqual(new, 41)
        # Running it again changes nothing and still verifies.
        problems, out = quiet(restore.restore, self.stamp, None, False, self.box)
        self.assertEqual(problems, 0, out)
        self.assertIn('0 tables loaded, 0 created', out)

    def test_4_recovery_never_writes_over_other_rows(self):
        self.prepare_target()
        with self.target.begin() as c:
            c.execute(text("INSERT INTO content.tag (name) VALUES (N'already here')"))
        with self.assertRaises(SystemExit) as e:
            quiet(restore.restore, self.stamp, None, False, self.box)
        self.assertIn('content.tag: has rows that differ', str(e.exception))
        self.assertEqual(self.scalar(self.target, 'SELECT COUNT(*) FROM content.tag'), 1)
        self.assertIsNone(self.scalar(self.target, "SELECT OBJECT_ID('xa.thing')"))   # nothing was created either

    def test_5_recovery_needs_the_backups_migrations(self):
        self.target.dispose()
        master = pyodbc.connect(_odbc('master'), timeout=5, autocommit=True)
        self._drop(master, TARGET)
        master.execute(f'CREATE DATABASE {TARGET}')
        master.close()
        self.use(TARGET)
        latest = max(m[0] for m in migrate.migrations())
        _, out = quiet(migrate.main, apply=True, to=latest - 1)
        self.assertIn('skipped', out)
        self.assertEqual(self.scalar(self.target, 'SELECT MAX(id) FROM meta.schema_migrations'), latest - 1)
        with self.assertRaises(SystemExit) as e:
            quiet(restore.restore, self.stamp, None, False, self.box)
        self.assertIn(f'--to {latest}', str(e.exception))
        self.assertEqual(self.scalar(self.target, 'SELECT COUNT(*) FROM meta.table_class WHERE 1 = 0'), 0)
        self.assertIsNone(self.scalar(self.target, "SELECT OBJECT_ID('xa.thing')"))


if __name__ == '__main__':
    unittest.main(verbosity=2)
