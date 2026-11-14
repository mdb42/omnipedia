"""Read-only inventory of the site's Azure SQL database.

Prints the database name, edition and service tier, every table with its row count, the number of views
and stored procedures, and the space used. Changes nothing. Never prints the connection string.

    .venv\\Scripts\\python.exe tools\\db\\inventory.py
"""
import os
import sys

from dotenv import load_dotenv
from sqlalchemy import create_engine, text

load_dotenv()
url = os.environ.get('APPSETTING_SQL_CONNECTION_STRING')
if not url:
    sys.exit('APPSETTING_SQL_CONNECTION_STRING is not set (in .env or the environment).')

engine = create_engine(url)
with engine.connect() as c:
    name, edition, tier = c.execute(text(
        "SELECT DB_NAME(), CAST(SERVERPROPERTY('Edition') AS nvarchar(100)), "
        "CAST(DATABASEPROPERTYEX(DB_NAME(), 'ServiceObjective') AS nvarchar(50))")).fetchone()
    print(f'database {name} | edition {edition} | tier {tier}')
    rows = c.execute(text(
        "SELECT s.name, t.name, SUM(p.rows) FROM sys.tables t "
        "JOIN sys.schemas s ON s.schema_id = t.schema_id "
        "JOIN sys.partitions p ON p.object_id = t.object_id AND p.index_id IN (0, 1) "
        "GROUP BY s.name, t.name ORDER BY s.name, t.name")).fetchall()
    print(f'{len(rows)} tables:')
    for schema, table, count in rows:
        print(f'  {schema}.{table}: {count} rows')
    views = c.execute(text('SELECT COUNT(*) FROM sys.views WHERE is_ms_shipped = 0')).scalar()
    procs = c.execute(text('SELECT COUNT(*) FROM sys.procedures WHERE is_ms_shipped = 0')).scalar()
    size = c.execute(text('SELECT SUM(reserved_page_count) * 8 / 1024.0 FROM sys.dm_db_partition_stats')).scalar()
    print(f'{views} views, {procs} stored procedures, {size:.1f} MB used')
