"""The tree validator: one set of rules for the shape of the content (docs/design/tree-migration.md, release 1).

Every page has at most one parent and every chain of parents ends at a root. Run by CI (tools/analysis/check_text.py),
by the publisher before it writes anything (tools/storage/publish.py) and by the builder (app/builder.py, exit 74).

It reads each page's raw frontmatter block itself (the same block app/wiki.py finds, split into `key: value` lines the
same way), because wiki.py substitutes defaults (order 999) and keeps only the last of duplicate keys.

Rules, for both layouts:
- no duplicate frontmatter keys; not both `topic` and `parent`;
- every parent (`topic:` or `parent:`) exists, is a `type: topic` page and is not an old slug in SLUG_ALIASES;
- no cycles; every page reaches a root (a `type: topic` page without a parent);
- roots that are collections (every root but a course topic) have distinct integer `order:`.

**Layouts.** LEGACY is today's tree: the code reads `topic:` only (a `parent:` key is refused, since it would be
ignored); a wiki topic page with `course:` is a course topic, whose course (app/routes.py COURSES) is its root; and the
library pages in UNPARENTED may stand alone without being topics (release 3 removes them). PARENT is the tree after the
migration (release 3): one directory, `parent:` for the edge, no `course:` anywhere, no exceptions.
"""
import re
from collections import Counter
from pathlib import Path

LEGACY, PARENT = 'legacy', 'parent'
# Library pages allowed without a parent in the legacy layout; release 3 gives them a collection and removes this.
UNPARENTED = ('how-this-search-works', 'how-the-content-analysis-tools-work')
_FRONTMATTER = re.compile(r'\A---\s*\n(.*?)\n---\s*\n', re.S)   # as app/wiki.py
_ORDER = re.compile(r'\d+')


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


def read_pages(root):
    """{slug: {'section': ..., 'pairs': [(key, value)]}} for every page of the tree at `root`, as app/wiki.py finds
    them (app/content/{wiki,library}/*.md)."""
    pages = {}
    for section in ('wiki', 'library'):
        for path in sorted((Path(root) / 'app' / 'content' / section).glob('*.md')):
            pages[path.stem] = {'section': section,
                                'pairs': frontmatter(path.read_bytes().decode('utf-8'))}
    return pages


def check(pages, aliases=(), layout=LEGACY):
    """The problems of a tree, one line each ([] when it passes). pages: as read_pages returns; aliases: the old slugs
    of SLUG_ALIASES (a mapping or any collection of its keys); layout: LEGACY or PARENT."""
    if layout not in (LEGACY, PARENT):
        raise ValueError(f'unknown layout {layout!r}')
    legacy = layout == LEGACY
    problems = []
    meta, parent = {}, {}
    for slug, page in sorted(pages.items()):
        keys = [k for k, _ in page['pairs']]
        dups = sorted(k for k, n in Counter(keys).items() if n > 1)
        if dups:
            problems.append(f'{slug}: duplicate frontmatter keys {dups}')
        meta[slug] = m = dict(page['pairs'])
        if 'topic' in m and 'parent' in m:
            problems.append(f'{slug}: both topic and parent')
        if legacy and 'parent' in m:
            problems.append(f'{slug}: parent: is not read in the legacy layout (use topic:)')
        if 'course' in m and not legacy:
            problems.append(f'{slug}: course: belongs to the legacy layout')
        edge = m.get('parent', m.get('topic'))
        if edge is not None:
            parent[slug] = edge
    for slug, target in sorted(parent.items()):
        if target in aliases:
            problems.append(f'{slug}: its parent {target!r} is an old slug (SLUG_ALIASES)')
        elif target not in pages:
            problems.append(f'{slug}: its parent {target!r} does not exist')
        elif meta[target].get('type') != 'topic':
            problems.append(f'{slug}: its parent {target!r} is not a type: topic page')
    broken = {s for s, t in parent.items() if t in aliases or t not in pages or meta[t].get('type') != 'topic'}

    def course_topic(slug):
        return legacy and pages[slug]['section'] == 'wiki' and meta[slug].get('type') == 'topic' and bool(
            meta[slug].get('course'))

    for slug in sorted(pages):
        if legacy and meta[slug].get('course') and not (course_topic(slug) and slug not in parent):
            problems.append(f'{slug}: course: is allowed only on a wiki topic page without a parent')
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
            if meta[node].get('type') != 'topic' and not (legacy and node in UNPARENTED
                                                          and pages[node]['section'] == 'library'):
                problems.append(f'{slug}: does not reach a root (ends at {node!r}, not a type: topic page)'
                                if node != slug else f'{slug}: has no parent and is not a type: topic page')
            elif legacy and pages[node]['section'] == 'wiki' and not course_topic(node):
                problems.append(f'{slug}: its root {node!r} is a wiki topic without a course')
    orders = {}
    for slug in sorted(pages):
        if slug in parent or meta[slug].get('type') != 'topic' or course_topic(slug):
            continue
        if legacy and pages[slug]['section'] != 'library':
            continue   # reported above
        value = meta[slug].get('order')
        if value is None or not _ORDER.fullmatch(value):
            problems.append(f'{slug}: a collection needs an integer order: (has {value!r})')
            continue
        orders.setdefault(int(value), []).append(slug)
    for value, slugs in sorted(orders.items()):
        if len(slugs) > 1:
            problems.append(f'collections {slugs} share order {value}')
    return problems


def check_tree(root, aliases=(), layout=LEGACY):
    """check() over the tree at `root` (a repository or a materialized tree)."""
    return check(read_pages(root), aliases, layout)


def code_aliases():
    """SLUG_ALIASES of this code (app/routes.py beside this file), read from its source without importing the site."""
    import ast
    source = (Path(__file__).resolve().parent / 'routes.py').read_text(encoding='utf-8')
    for node in ast.parse(source).body:
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == 'SLUG_ALIASES' for t in node.targets):
            return ast.literal_eval(node.value)
    raise RuntimeError('SLUG_ALIASES not found in app/routes.py')
