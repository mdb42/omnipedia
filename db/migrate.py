"""
db/migrate.py
-------------
Adds the 'category' column to the articles table.
Safe to run on a database already containing data — existing rows get NULL category.
Safe to run multiple times — skips if column already exists.

Usage:
    python db/migrate.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app
from app.extensions import db
from sqlalchemy import text

with app.app_context():
    try:
        with db.engine.connect() as conn:
            conn.execute(text("ALTER TABLE articles ADD category NVARCHAR(200) NULL"))
            conn.commit()
        print("Migration complete: 'category' column added to articles.")
    except Exception as e:
        msg = str(e).lower()
        if 'already exists' in msg or 'duplicate column' in msg or 'column names in each table must be unique' in msg:
            print("Column 'category' already exists — nothing to do.")
        else:
            raise
