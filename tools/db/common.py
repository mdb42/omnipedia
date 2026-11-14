"""Shared connections for the tools in tools/db: the Azure SQL engine and the blob storage account.

Both come from settings loaded from `.env` (locally) or the environment (App Service); neither is ever
printed. `APPSETTING_SQL_CONNECTION_STRING` is a SQLAlchemy URL; `APPSETTING_STORAGE_SAS_URL` is an
account-level Blob service SAS URL, so one setting reaches every container.

`DB_URL`, when set in the environment, overrides the database for every tool here, and `.env` is then
not read at all. Use it to point the tools at a local SQL Server instead of Azure, e.g. SQL Server
Express with Windows authentication (see `local_url`):

    $env:DB_URL = "mssql+pyodbc:///?odbc_connect=DRIVER%3D%7BODBC+Driver+18+for+SQL+Server%7D%3BSERVER%3Dlocalhost%5CSQLEXPRESS%3BDATABASE%3Domni_dev%3BTrusted_Connection%3Dyes%3BTrustServerCertificate%3Dyes"
    .venv\Scripts\python.exe tools\db\migrate.py --apply
"""
import os
import sys
from urllib.parse import quote_plus

if not os.environ.get('DB_URL'):
    from dotenv import load_dotenv
    load_dotenv()


def _setting(name):
    value = os.environ.get(name)
    if not value:
        sys.exit(f'{name} is not set (in .env or the environment).')
    return value


def local_url(database, server=r'localhost\SQLEXPRESS'):
    """A SQLAlchemy URL for a local SQL Server database with Windows authentication."""
    odbc = (f'DRIVER={{ODBC Driver 18 for SQL Server}};SERVER={server};DATABASE={database};'
            'Trusted_Connection=yes;TrustServerCertificate=yes')
    return 'mssql+pyodbc:///?odbc_connect=' + quote_plus(odbc)


def db_url():
    return os.environ.get('DB_URL') or _setting('APPSETTING_SQL_CONNECTION_STRING')


def engine():
    from sqlalchemy import create_engine
    return create_engine(db_url())


def blob_service():
    from azure.storage.blob import BlobServiceClient
    return BlobServiceClient(account_url=_setting('APPSETTING_STORAGE_SAS_URL'))


def container(name):
    return blob_service().get_container_client(name)
