"""
db/init_db.py
-------------
Creates all database tables defined in the SQLAlchemy models.
Safe to run multiple times — existing tables are left untouched.

Usage:
    python db/init_db.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app
from app.extensions import db
import app.wiki.models  # ensure models are registered  # noqa: F401

with app.app_context():
    db.create_all()
    print("Tables created (or already exist).")
