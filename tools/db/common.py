"""Shared connections for the tools in tools/db: the Azure SQL engine and the blob storage account.

Both come from settings loaded from `.env` (locally) or the environment (App Service); neither is ever
printed. `APPSETTING_SQL_CONNECTION_STRING` is a SQLAlchemy URL; `APPSETTING_STORAGE_SAS_URL` is an
account-level Blob service SAS URL, so one setting reaches every container.
"""
import os
import sys

from dotenv import load_dotenv

load_dotenv()


def _setting(name):
    value = os.environ.get(name)
    if not value:
        sys.exit(f'{name} is not set (in .env or the environment).')
    return value


def engine():
    from sqlalchemy import create_engine
    return create_engine(_setting('APPSETTING_SQL_CONNECTION_STRING'))


def blob_service():
    from azure.storage.blob import BlobServiceClient
    return BlobServiceClient(account_url=_setting('APPSETTING_STORAGE_SAS_URL'))


def container(name):
    return blob_service().get_container_client(name)
