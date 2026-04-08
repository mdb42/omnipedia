"""
db/reset.py
-----------
Drops ALL tables and recreates them from the current models.
Use during development when schema changes are easier to wipe than migrate.

Usage:
    python db/reset.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app
from app.extensions import db
from app.wiki import models  # noqa: F401 — registers models with SQLAlchemy

confirm = input("This will DROP all tables and all data. Type 'yes' to continue: ")
if confirm.strip().lower() != 'yes':
    print("Aborted.")
    sys.exit(0)

with app.app_context():
    db.drop_all()
    print("Tables dropped.")
    db.create_all()
    print("Tables recreated.")
