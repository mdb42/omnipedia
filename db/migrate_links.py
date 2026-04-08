"""
db/migrate_links.py
-------------------
Creates the wiki_links table that tracks internal [[wikilinks]] between articles.
Safe to run multiple times.

Usage:
    python db/migrate_links.py
"""

import sys
import os
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app import app
from app.extensions import db
from sqlalchemy import text

DDL = """
CREATE TABLE wiki_links (
    source_id INT NOT NULL,
    target_id INT NOT NULL,
    CONSTRAINT pk_wiki_links PRIMARY KEY (source_id, target_id),
    CONSTRAINT fk_wiki_links_source FOREIGN KEY (source_id) REFERENCES articles(id),
    CONSTRAINT fk_wiki_links_target FOREIGN KEY (target_id) REFERENCES articles(id)
)
"""

with app.app_context():
    try:
        with db.engine.connect() as conn:
            conn.execute(text(DDL))
            conn.commit()
        print("Migration complete: 'wiki_links' table created.")
    except Exception as e:
        if 'already exists' in str(e).lower() or 'there is already an object' in str(e).lower():
            print("Table 'wiki_links' already exists — nothing to do.")
        else:
            raise
