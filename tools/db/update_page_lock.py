"""Update app/content/pages.lock.json, the permanent identity (page_uid, a GUID) of every page.

    python tools/db/update_page_lock.py                 # add new pages, record renames
    python tools/db/update_page_lock.py --check         # exit 1 if the lock is out of date (CI)
    python tools/db/update_page_lock.py --retire SLUG   # mark a removed page retired
    python tools/db/update_page_lock.py --forget SLUG   # drop a removed page that never shipped

The lock maps each slug to its uid: {"pages": {"<slug>": {"uid": "..."}}}. The warehouse loader
(tools/db/load.py) reads it, so a page keeps its database identity when its file is renamed or moved
between the wiki and the library.

- A new page gets a new uid.
- A rename is recorded by adding `'old-slug': 'new-slug'` to SLUG_ALIASES in app/routes.py (which keeps
  the old URL working) and then running this script: the uid moves from the old slug to the new one.
- A locked page whose file is gone is refused, unless it is renamed as above or retired with --retire.
  A retired entry keeps its uid; if a file with that slug comes back, the page is reactivated.
- A page that was added and removed again before it ever reached main (so no warehouse holds its uid) may be dropped
  from the lock with --forget instead of retired. Never forget a page that was deployed.

Needs only the standard library (it runs in CI).
"""
import argparse
import ast
import json
import sys
import uuid
from pathlib import Path

REPO = Path(__file__).resolve().parents[2]
SECTIONS = ('wiki', 'library')
ABOUT = ('Permanent page ids for the warehouse (tools/db/load.py): slug -> uid. '
         'Update with python tools/db/update_page_lock.py; a rename also goes in SLUG_ALIASES (app/routes.py).')


def lock_path(root):
    return Path(root) / 'app' / 'content' / 'pages.lock.json'


def slug_aliases(routes_source):
    """SLUG_ALIASES from the source of app/routes.py, read without importing the site."""
    for node in ast.parse(routes_source).body:
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == 'SLUG_ALIASES' for t in node.targets):
            return ast.literal_eval(node.value)
    return {}


def content_slugs(root):
    """Every page slug in the working tree: app/content/{wiki,library}/<slug>.md."""
    return {p.stem for s in SECTIONS for p in (Path(root) / 'app' / 'content' / s).glob('*.md')}


def read_lock(text):
    return json.loads(text).get('pages', {}) if text else {}


def lock_json(pages):
    """One page per line, sorted by slug, so a diff shows exactly the pages that changed."""
    lines = [f'  {json.dumps(s)}: {json.dumps(pages[s], sort_keys=True)}' for s in sorted(pages)]
    return ('{\n  "_about": ' + json.dumps(ABOUT) + ',\n  "pages": {\n'
            + ',\n'.join('  ' + line for line in lines) + '\n  }\n}\n')


def problems(pages, slugs):
    """What makes a lock invalid for the given slugs (an empty list when it is up to date)."""
    out = []
    uids = [e['uid'] for e in pages.values()]
    if len(uids) != len(set(uids)):
        out.append('two slugs share a uid')
    for s in sorted(slugs):
        if s not in pages:
            out.append(f'page without a lock entry: {s}')
        elif pages[s].get('retired'):
            out.append(f'retired page has a file again: {s}')
    for s in sorted(set(pages) - slugs):
        if not pages[s].get('retired'):
            out.append(f'locked page has no file (rename it via SLUG_ALIASES, or --retire it): {s}')
    return out


def update(pages, slugs, aliases, retire=(), forget=()):
    """The new lock. Raises ValueError for a locked page that would disappear."""
    pages = {s: dict(e) for s, e in pages.items()}
    for s in forget:
        if s in slugs:
            raise ValueError(f'{s!r} still has a file: only a removed page can be forgotten')
        pages.pop(s, None)
    for old in sorted(set(pages) - slugs):
        entry = pages[old]
        new = aliases.get(old)
        if entry.get('retired'):
            continue
        if new in slugs and new not in pages:
            pages[new] = pages.pop(old)                  # rename: the uid follows the page
        elif old in retire:
            entry['retired'] = True
        else:
            raise ValueError(f'locked page {old!r} has no file: add it to SLUG_ALIASES if it was renamed, '
                             'or pass --retire to retire it')
    for s in sorted(slugs):
        if s not in pages:
            pages[s] = {'uid': str(uuid.uuid4())}
        pages[s].pop('retired', None)                    # a restored file reactivates its uid
    return pages


def main(argv=None, root=REPO):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--check', action='store_true', help='only report whether the lock is up to date')
    ap.add_argument('--retire', action='append', default=[], metavar='SLUG', help='retire a removed page')
    ap.add_argument('--forget', action='append', default=[], metavar='SLUG',
                    help='drop a removed page that never shipped (never on main)')
    args = ap.parse_args(argv)
    path = lock_path(root)
    current = path.read_text(encoding='utf-8') if path.is_file() else ''
    pages, slugs = read_lock(current), content_slugs(root)
    if args.check:
        bad = problems(pages, slugs)
        for b in bad:
            print(b)
        print('page lock up to date' if not bad else 'page lock out of date: run tools/db/update_page_lock.py')
        return 1 if bad else 0
    aliases = slug_aliases((Path(root) / 'app' / 'routes.py').read_text(encoding='utf-8'))
    try:
        new = update(pages, slugs, aliases, set(args.retire), set(args.forget))
    except ValueError as e:
        print(e)
        return 1
    text = lock_json(new)
    if text != current:
        path.write_text(text, encoding='utf-8', newline='\n')
    retired = sum(1 for e in new.values() if e.get('retired'))
    print(f'{path.relative_to(root)}: {len(new) - retired} pages, {retired} retired'
          + (' (unchanged)' if text == current else ''))
    return 0


if __name__ == '__main__':
    sys.exit(main())
