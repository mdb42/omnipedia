"""The manifest and the three identities (content store step 3a; docs/design/content-store.md, section 7.1).

The **manifest** names every input a generation is built from: each page (permanent uid, slug, section, the SHA-256
of its source), its routes, and digests of the other content the site reads (the review ledger and pass registry,
the bibliography's lock, overrides and enrichment, the list of mechanical commits, the wiki's static files). This module makes it from a working
tree: the **file provider**. Step 4's blob provider makes the same manifest from blob storage.

The three identities, never confused:
- **content state**: the digest of the manifest's content (everything except the provider's own metadata: which
  provider, which version of its state, which git commit). Two commits with the same content have the same state.
- **build identity**: one conservative digest of the code that builds artifacts: everything under `app/` except the
  content and the static files, the pinned requirements, and the dense encoder's model files. Any change to any of
  them is a new build identity.
- **generation digest**: the digest of what a running `Site` serves (app/site.py).

**Compatibility.** `app/content/COMPATIBILITY` holds a small integer, raised by hand when content starts to need
something older code cannot handle (a new shortcode, a new frontmatter field). `SUPPORTED_COMPATIBILITY` is the
highest this code handles; an instance does not activate content above it (step 3c), and CI checks that the
repository's content never declares more than its own code supports.

Text files are hashed with CRLF normalized to LF, so a Windows checkout and the Linux deploy agree.
"""
import functools
import hashlib
import json
from pathlib import Path

from app import suppression as _suppression

APP_DIR = Path(__file__).parent
ROOT = APP_DIR.parent
CONTENT = APP_DIR / 'content'
COMPATIBILITY_FILE = CONTENT / 'COMPATIBILITY'
SUPPORTED_COMPATIBILITY = 2   # 2: the tree migration (parent:, one library directory; release 3)
FORMAT = 1

# Content files other than pages, by manifest field.
REVIEWS = ('docs/review-ledger.tsv', 'docs/review-passes.tsv')
BIBLIOGRAPHY = ('app/content/bibliography/ids.lock.json', 'app/content/bibliography/overrides.json',
                'app/content/bibliography/enrichment.json')
ASSETS_DIR = 'app/static/wiki'
PAGE_LOCK = 'app/content/pages.lock.json'
# The commits the git dates and revision counts leave out (app/lastmod.py, MECHANICAL). The dates and counts are
# computed where the history is (the deploy, the publisher) and published with the tree; this list is their only input
# besides the pages, so a change to it alone is a new content state and reaches the site through the store.
MECHANICAL = ('app/content/.mechanical-commits',)

# The build identity: what the builder can execute or read besides content.
BUILD_EXCLUDE = ('app/content', 'app/static')
BUILD_EXTRA = ('requirements.txt',)
DENSE_MODEL = ('app/content/.dense/model.onnx', 'app/content/.dense/vocab.txt')
TEXT_SUFFIXES = {'.py', '.html', '.sql', '.txt', '.json', '.md', '.js', '.css', '.svg', '.tsv', ''}


def _bytes(path):
    """A file's bytes, CRLF normalized to LF for text; None if it does not exist."""
    p = Path(path)
    try:
        data = p.read_bytes()
    except OSError:
        return None
    return data.replace(b'\r\n', b'\n') if p.suffix.lower() in TEXT_SUFFIXES else data


def sha256(data):
    return None if data is None else hashlib.sha256(data).hexdigest()


def page_identities(page):
    """A manifest page's source hash, then its predecessors' (app/suppression.py): what a redaction may name. A tuple,
    its own hash first."""
    return (page['source_sha256'], *page.get('predecessor_sha256', ()))


def _digest_files(root, rels):
    """One digest over named files (missing ones count as missing)."""
    h = hashlib.sha256()
    for rel in rels:
        h.update(f'{rel}\0{sha256(_bytes(Path(root) / rel))}\n'.encode('utf-8'))
    return h.hexdigest()


def _digest_tree(root, rel_dir, exclude=(), skip_names=('__pycache__',)):
    """One digest over every file under a directory, by relative path."""
    base = Path(root)
    h = hashlib.sha256()
    for p in sorted((base / rel_dir).rglob('*')):
        rel = p.relative_to(base).as_posix()
        parts = p.relative_to(base).parts
        if not p.is_file() or any(part in skip_names or part.startswith('.') for part in parts):
            continue
        if any(rel == e or rel.startswith(e + '/') for e in exclude):
            continue
        h.update(f'{rel}\0{sha256(_bytes(p))}\n'.encode('utf-8'))
    return h.hexdigest()


def compatibility_version(root=ROOT):
    """The content's declared compatibility version (1 when the file is absent)."""
    raw = _bytes(Path(root) / 'app/content/COMPATIBILITY')
    return int(raw.decode('ascii').strip()) if raw else 1


def page_sources(root=ROOT):
    """[(section, slug, path)] for every page source, as app/wiki.py finds them."""
    out = []
    for section in ('wiki', 'library'):
        for p in sorted((Path(root) / 'app/content' / section).glob('*.md')):
            out.append((section, p.stem, p))
    return out


def build_manifest(root=ROOT, aliases=None, git_commit=None, suppression_record=None):
    """The manifest of a working tree (the file provider). aliases: {old slug: current slug} (routes.SLUG_ALIASES)."""
    root = Path(root)
    lock = json.loads(_bytes(root / PAGE_LOCK) or b'{"pages": {}}').get('pages', {})
    suppression_version, suppressed = (suppression_record if suppression_record is not None else
                                       _suppression.load(_suppression.record_path(None if root == ROOT else root)))
    # A rewritten page's previous hashes (app/suppression.py, Predecessors): a redaction of any of them holds.
    # Read strictly: only a missing file is no map; an unreadable one raises (fail closed).
    predecessors = _suppression.load_predecessors(root)
    pages, routes = [], {}
    for section, slug, path in page_sources(root):
        uid = (lock.get(slug) or {}).get('uid')
        digest = sha256(_bytes(path))
        ids = _suppression.identities(digest, predecessors) if digest else frozenset([digest])
        page = {'page_uid': uid, 'slug': slug, 'section': section, 'source_sha256': digest,
                'publication_status': 'redacted' if ids & suppressed else 'published'}
        if len(ids) > 1:
            page['predecessor_sha256'] = sorted(ids - {digest})
        pages.append(page)
        routes[f'/library/{slug}'] = uid   # one URL space since the tree migration
    by_slug = {p['slug']: p for p in pages}
    for old, new in sorted((aliases or {}).items()):
        if new in by_slug:
            routes[f'/library/{old}'] = by_slug[new]['page_uid']
    return {
        'format': FORMAT,
        'provider_incarnation': 'file',
        'state_version': None,
        'git_commit': git_commit,
        'compatibility_version': compatibility_version(root),
        'pages': pages,
        'routes': dict(sorted(routes.items())),
        'reviews': _digest_files(root, REVIEWS),
        'bibliography': _digest_files(root, BIBLIOGRAPHY),
        'mechanical_commits': _digest_files(root, MECHANICAL),
        'assets': _digest_tree(root, ASSETS_DIR),
        'suppression': suppression_version,   # the suppression record's version (app/suppression.py)
    }


PROVIDER_FIELDS = ('provider_incarnation', 'state_version', 'git_commit')
PUBLISHED = 'manifest.json'   # in a tree materialized from the blob provider (app/blob_provider.py)


def for_tree(root=ROOT, aliases=None, git_commit=None, suppression_record=None):
    """The manifest a build of `root` uses: the published one in a materialized tree, else one built from the working
    tree. A materialized tree is checked against its manifest by building the manifest of its files again: the pages
    (hash, uid from the page lock, publication status), the review files, the bibliography's files, the compatibility
    version, the suppression version and the mechanical commits must all match (the last only when the published
    manifest has it: a publisher before it left it out). Not compared: the provider fields, `routes` (they include the
    code's slug aliases, which may differ by a deploy) and `assets` (figures come with the deploy, not the tree).
    Raises ValueError when a materialized tree does not match its manifest."""
    published = Path(root) / PUBLISHED
    built = build_manifest(root, aliases=aliases, git_commit=git_commit, suppression_record=suppression_record)
    if not published.exists():
        return built
    man = json.loads(published.read_text(encoding='utf-8'))
    for field in TREE_CHECKED:
        if field in TREE_CHECKED_IF_PUBLISHED and field not in man:
            continue
        if man.get(field) != built.get(field):
            if field == 'pages':
                want = {json.dumps(p, sort_keys=True) for p in man.get('pages') or []}
                have = {json.dumps(p, sort_keys=True) for p in built['pages']}
                detail = sorted(want ^ have)[:2]
            else:
                detail = [man.get(field), built.get(field)]
            raise ValueError(f'tree {root} does not match its published manifest in {field!r} (e.g. {detail})')
    return man


TREE_CHECKED = ('format', 'pages', 'reviews', 'bibliography', 'compatibility_version', 'suppression',
                'mechanical_commits')
TREE_CHECKED_IF_PUBLISHED = ('mechanical_commits',)   # added 2026-12-19 (docs/plan.md 6a)


def content_state(manifest):
    """The digest of the manifest's content, without the provider's metadata."""
    body = {k: v for k, v in manifest.items() if k not in PROVIDER_FIELDS}
    return hashlib.sha256(json.dumps(body, sort_keys=True, separators=(',', ':')).encode('utf-8')).hexdigest()


@functools.lru_cache(maxsize=4)   # the code does not change while a process runs
def build_identity(root=ROOT):
    """One conservative digest of the code that builds artifacts."""
    h = hashlib.sha256(f'format={FORMAT}\n'.encode('utf-8'))
    h.update(_digest_tree(root, 'app', exclude=BUILD_EXCLUDE).encode('utf-8'))
    h.update(_digest_files(root, BUILD_EXTRA + DENSE_MODEL).encode('utf-8'))
    return h.hexdigest()
