"""Update app/content/bibliography/ids.lock.json, the published bibliography ids.

    python tools/bibliography/update_lock.py           # write the lock for the current works
    python tools/bibliography/update_lock.py --check   # exit 1 if the lock is out of date

Each work id is locked to the fingerprints (page:hash) of its entries, so the
id survives edits to the pages: a work keeps the locked id of any entry it
still contains (app/bibliography.py, apply_lock). New works get their derived
id; locked ids absorbed into another work are kept as redirects ("retired").

A locked id that no longer exists anywhere (every entry citing it was removed
or rewritten) is refused: add an alias for it to overrides.json first
("aliases": {"old-id": "current-id"}), so its URL keeps working.
"""
import argparse
import sys
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]


def load_app_module(name):
    """app/<name>.py as a module, without importing the `app` package (which builds the site). The modules
    use relative imports (app/wiki.py: `from . import render_cache`), so they are loaded through the
    stand-in package of tools/analysis/corpus.py, not as lone files."""
    sys.path.insert(0, str(REPO))
    from tools.analysis.corpus import load_app_module as load
    return load(name)


def build():
    wiki = load_app_module('wiki').Wiki()
    B = load_app_module('bibliography')
    return B, B.Bibliography(wiki.articles)


def lost_ids(B, bib):
    """Locked ids that are neither a current work, an alias nor removed."""
    old = B.load_json(B.LOCK).get('works', {})
    return sorted(set(old) - set(bib.works) - set(bib.aliases) - set(bib.removed))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--check', action='store_true', help='only report whether the lock is up to date')
    args = ap.parse_args(argv)
    B, bib = build()
    lost = lost_ids(B, bib)
    if lost:
        print('Locked ids that would disappear; add each to overrides.json as an alias (a successor work) '
              'or under "removed" (no longer cited):')
        for wid in lost:
            print('  ', wid)
        return 1
    text = bib.lock_json()
    current = B.LOCK.read_text(encoding='utf-8') if B.LOCK.is_file() else ''
    if args.check:
        print('lock up to date' if text == current else 'lock out of date: run tools/bibliography/update_lock.py')
        return 0 if text == current else 1
    B.LOCK.write_text(text, encoding='utf-8', newline='\n')
    print(f'{B.LOCK.relative_to(REPO)}: {len(bib.works)} works, {len(bib.lock_aliases)} retired ids'
          + ('' if text != current else ' (unchanged)'))
    return 0


if __name__ == '__main__':
    sys.exit(main())
