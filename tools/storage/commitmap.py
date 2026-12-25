"""Commit ids from before the move to mdb42/omnipedia (2026-12-25).

The history was copied with git filter-repo (a password, old credentials and personal paths removed), which gave
every commit a new id. Records made before the move (the store's pointer, an open staleness issue) still name old
ids; `current(c)` gives the id in this repository through commit-map.tsv, and any other id unchanged.
"""
from pathlib import Path

_MAP = None


def current(commit):
    global _MAP
    if _MAP is None:
        _MAP = {}
        path = Path(__file__).with_name('commit-map.tsv')
        if path.exists():
            for line in path.read_text(encoding='utf-8').splitlines():
                if line and not line.startswith('#'):
                    old, new = line.split('\t')
                    _MAP[old] = new
    return _MAP.get(commit, commit)
