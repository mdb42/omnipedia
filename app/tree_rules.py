"""The tree validator: one set of rules for the shape of the content (docs/design/tree-migration.md).

Every page has at most one parent and every chain of parents ends at a root. Run by CI (tools/analysis/check_text.py),
by the publisher before it writes anything (tools/storage/publish.py) and by the builder (app/builder.py, exit 74).

It reads each page's raw frontmatter block itself (the same block app/wiki.py finds, split into `key: value` lines the
same way), because wiki.py substitutes defaults (order 999) and keeps only the last of duplicate keys.

Rules (the parent layout, since release 3 of the migration):
- every page is in the library directory (app/content/library/); no slug in two files; no duplicate frontmatter keys;
- `parent:` is the only edge: `topic:` and `course:` (the old layout) are refused, and an empty `parent:` is an error;
- every parent exists, is a `type: topic` page and is not an old slug in SLUG_ALIASES;
- no cycles; every page reaches a root (a `type: topic` page without a parent): a collection;
- `listed:` is allowed only on a root, and only as `listed: false` (an unlisted collection: off /library and the
  per-collection tables, everything else as any collection);
- listed collections have distinct integer `order:`; an unlisted one needs none, and an order it gives must be an
  integer not shared with another collection.
"""
import re
from collections import Counter
from pathlib import Path

_FRONTMATTER = re.compile(r'\A---\s*\n(.*?)\n---\s*\n', re.S)   # as app/wiki.py
_ORDER = re.compile(r'\d+')
SECTIONS = ('wiki', 'library')   # the directories read; pages are allowed only in the library one
OLD_KEYS = ('topic', 'course')


def frontmatter(text):
    """[(key, value)] of a page's frontmatter block, in order and with duplicates kept ([] without a block)."""
    m = _FRONTMATTER.match(text.replace('\r\n', '\n'))
    if not m:
        return []
    pairs = []
    for line in m.group(1).splitlines():
        if ':' in line:
            key, value = line.split(':', 1)
            pairs.append((key.strip(), value.strip()))
    return pairs


def sources(root):
    """[(section, slug, path, bytes)] of every page file of the tree at `root` (app/content/{wiki,library}/*.md: the
    old wiki directory is read so that a page left there is reported), read once: the builder checks these bytes
    against its manifest's hashes."""
    out = []
    for section in SECTIONS:
        for path in sorted((Path(root) / 'app' / 'content' / section).glob('*.md')):
            out.append((section, path.stem, path, path.read_bytes()))
    return out


def pages_from(files):
    """{slug: {'section', 'pairs', 'paths'}} from sources(); a slug found twice keeps its first page, and `paths` lists
    every file (check() reports it)."""
    pages = {}
    for section, slug, path, data in files:
        if slug in pages:
            pages[slug]['paths'].append(str(path))
            continue
        pages[slug] = {'section': section, 'pairs': frontmatter(data.decode('utf-8')), 'paths': [str(path)]}
    return pages


def read_pages(root):
    """{slug: {'section', 'pairs', 'paths'}} for every page of the tree at `root`."""
    return pages_from(sources(root))


def check(pages, aliases=()):
    """The problems of a tree, one line each ([] when it passes). pages: as read_pages returns; aliases: the old slugs
    of SLUG_ALIASES (a mapping or any collection of its keys)."""
    problems = []
    meta, parent = {}, {}
    for slug, page in sorted(pages.items()):
        if len(page.get('paths', ())) > 1:
            problems.append(f'{slug}: one slug in several files {page["paths"]}')
        if page['section'] != 'library':
            problems.append(f'{slug}: a page outside the library directory ({page["section"]})')
        keys = [k for k, _ in page['pairs']]
        dups = sorted(k for k, n in Counter(keys).items() if n > 1)
        if dups:
            problems.append(f'{slug}: duplicate frontmatter keys {dups}')
        meta[slug] = m = dict(page['pairs'])
        for key in OLD_KEYS:
            if key in m:
                problems.append(f'{slug}: {key}: belongs to the old layout (use parent:)')
        if 'parent' in m:
            if m['parent']:
                parent[slug] = m['parent']
            else:
                problems.append(f'{slug}: an empty parent:')
    for slug, target in sorted(parent.items()):
        if target in aliases:
            problems.append(f'{slug}: its parent {target!r} is an old slug (SLUG_ALIASES)')
        elif target not in pages:
            problems.append(f'{slug}: its parent {target!r} does not exist')
        elif meta[target].get('type') != 'topic':
            problems.append(f'{slug}: its parent {target!r} is not a type: topic page')
    broken = {s for s, t in parent.items() if t in aliases or t not in pages or meta[t].get('type') != 'topic'}
    reported_cycles = set()
    for slug in sorted(pages):
        seen, node = [], slug
        while node in parent and node not in broken:
            if node in seen:
                cycle = seen[seen.index(node):]
                key = frozenset(cycle)
                if key not in reported_cycles:
                    reported_cycles.add(key)
                    problems.append(f'cycle: {" -> ".join(cycle + [node])}')
                break
            seen.append(node)
            node = parent[node]
        else:
            if node in broken:
                continue   # reported at the broken edge
            if meta[node].get('type') != 'topic':
                problems.append(f'{slug}: does not reach a root (ends at {node!r}, not a type: topic page)'
                                if node != slug else f'{slug}: has no parent and is not a type: topic page')
    orders = {}
    for slug in sorted(pages):
        m = meta[slug]
        root = slug not in parent and 'parent' not in m and m.get('type') == 'topic'
        if 'listed' in m and not root:
            problems.append(f'{slug}: listed: is allowed only on a collection (a topic page without a parent)')
        elif 'listed' in m and m['listed'] != 'false':
            problems.append(f'{slug}: listed: takes only the value false (has {m["listed"]!r})')
        if not root:
            continue
        value = m.get('order')
        unlisted = m.get('listed') == 'false'
        if value is None and unlisted:
            continue
        if value is None or not _ORDER.fullmatch(value):
            problems.append(f'{slug}: a collection needs an integer order: (has {value!r})')
            continue
        orders.setdefault(int(value), []).append(slug)
    for value, slugs in sorted(orders.items()):
        if len(slugs) > 1:
            problems.append(f'collections {slugs} share order {value}')
    return problems


def check_tree(root, aliases=()):
    """check() over the tree at `root` (a repository or a materialized tree)."""
    return check(read_pages(root), aliases)


def _routes_value(name):
    import ast
    source = (Path(__file__).resolve().parent / 'routes.py').read_text(encoding='utf-8')
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == name for t in node.targets):
            return ast.literal_eval(node.value)
    raise RuntimeError(f'{name} not found in app/routes.py')


def code_aliases():
    """SLUG_ALIASES of this code (app/routes.py beside this file), read from its source without importing the site."""
    return _routes_value('SLUG_ALIASES')
