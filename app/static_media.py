"""Where wiki figures and demos are served from: Azure blob storage when it holds the same file, else /static.

`tools/storage/sync_static.py` uploads app/static/wiki/** to the public `images` container and records the SHA-256 of
each uploaded file in `app/static/wiki/blob-manifest.json`. A path is served from blob only when the manifest lists it
with the hash of the local file, so a figure added or changed after the last sync falls back to /static until the next
one.

**Blobs by hash** (manifest format 2; fix 2 of the review of 2026-12-29, docs/design/pipeline.md): a file's blob lives
at a path that names its hash, `wiki/<slug>/<first 16 hex>/<name>` (`blob_name`), written once and never overwritten.
A sync before a pull request therefore adds new blobs beside the live ones and changes nothing the live site shows; a
rollback serves the old bytes again; and the year of `immutable` caching is true of every URL. Format 1 kept one blob
per path (`wiki/<slug>/<name>`, overwritten by each sync, with `?v=` only to pass caches), so a figure synced for a pull
request replaced the live one at once. Its blobs are left in place for cached and older pages. A manifest in format 1
reads as empty here (everything from /static), and format 2 keeps its entries under a new key (`objects`), so code
that knows only format 1 reads it as empty too: either way a mismatch falls back to /static, never to a wrong blob.

STATIC_MEDIA_BASE_URL overrides the base URL; set it empty to serve everything from /static.

**Published figures** (pipeline redesign, change 2; docs/design/pipeline.md): the publisher puts the blob manifest and
the hashes of every file under app/static/wiki/ at the published commit (`app/content/.asset-hashes.json`) into the
content state. A build of a published tree (app/tree.py) chooses with those two files instead of the deployed manifest
and local files (`use_tree`), by the same rule: blob only when the manifest's hash is the committed file's. So a figure
synced before its pull request reaches the site through the store, without a deploy; one not synced falls back to
/static, which then needs a deploy (tools/deploy_needed.py decides by the same rule).
"""
import hashlib
import json
import os
from pathlib import Path

STATIC_DIR = Path(__file__).parent / 'static'
MANIFEST = STATIC_DIR / 'wiki' / 'blob-manifest.json'
DEFAULT_BASE_URL = 'https://omnipediastorage0.blob.core.windows.net/images/'


TEXT_SUFFIXES = {'.svg', '.js', '.json', '.css', '.html', '.txt'}


def media_bytes(path):
    """A file's content as uploaded and hashed. Text files are read with LF line ends, because a Windows
    checkout (core.autocrlf) has CRLF where the repository and the Linux deploy have LF; without this,
    a sync run on Windows would record hashes that never match on the server."""
    path = Path(path)
    data = path.read_bytes()
    return data.replace(b'\r\n', b'\n') if path.suffix.lower() in TEXT_SUFFIXES else data


def file_sha256(path):
    return hashlib.sha256(media_bytes(path)).hexdigest()


def asset_hashes(static_dir=STATIC_DIR):
    """{path below app/static: sha256} of every file under wiki/ but the blob manifest (published with the tree)."""
    static_dir = Path(static_dir)
    manifest = static_dir / MANIFEST.relative_to(STATIC_DIR)
    return {f.relative_to(static_dir).as_posix(): file_sha256(f)
            for f in sorted((static_dir / 'wiki').rglob('*')) if f.is_file() and f != manifest}


MANIFEST_FORMAT = 2


def manifest_objects(data):
    """{path below app/static: sha256} from a parsed manifest; empty for any format but 2 (above)."""
    if not isinstance(data, dict) or data.get('format') != MANIFEST_FORMAT or not isinstance(data.get('objects'), dict):
        return {}
    return data['objects']


def load_manifest(path=MANIFEST):
    try:
        return manifest_objects(json.loads(Path(path).read_text(encoding='utf-8')))
    except (OSError, ValueError):
        return {}


def blob_name(path, sha256):
    """The blob of a file at app/static/<path> with this hash: `wiki/<slug>/<first 16 hex>/<name>`."""
    parent, _, name = path.rpartition('/')
    return f'{parent}/{sha256[:16]}/{name}'


class StaticMedia:
    def __init__(self, base_url=None, manifest=None, static_dir=STATIC_DIR):
        if base_url is None:
            base_url = os.environ.get('STATIC_MEDIA_BASE_URL', DEFAULT_BASE_URL)
        self.base_url = base_url.strip()
        if self.base_url and not self.base_url.endswith('/'):
            self.base_url += '/'
        self.static_dir = Path(static_dir)
        self.manifest = load_manifest() if manifest is None else manifest
        self._local = {}  # path -> local hash (None if missing), computed once per path
        self._published = False   # hashes from a published tree only (use_published), never from local files

    def use_published(self, manifest, hashes):
        """Choose with a published tree's blob manifest and committed file hashes; local files are not read."""
        self.manifest, self._local, self._published = dict(manifest), dict(hashes), True

    def use_deployed(self):
        """Choose with the deployed manifest and local files again (the default)."""
        self.manifest, self._local, self._published = load_manifest(), {}, False

    def _local_hash(self, path):
        if self._published:
            return self._local.get(path)
        if path not in self._local:
            file = self.static_dir / path
            self._local[path] = file_sha256(file) if file.is_file() else None
        return self._local[path]

    def add_known_hashes(self, hashes):
        """Local hashes computed earlier ({path: sha256}, from the render cache, app/render_cache.py, which
        passes only files whose size and modification time still match), so they need not be hashed again.
        Ignored while a published tree's hashes are in use: the local files are not that tree's."""
        if self._published:
            return
        for path, sha in hashes.items():
            self._local.setdefault(path, sha)

    def on_blob(self, path):
        """True if `path` (relative to app/static) is served from blob storage."""
        if not self.base_url or not path.startswith('wiki/'):
            return False
        recorded = self.manifest.get(path)
        return recorded is not None and recorded == self._local_hash(path)

    def url(self, path):
        """The URL for a file at app/static/<path>."""
        if self.on_blob(path):
            return self.base_url + blob_name(path, self.manifest[path])
        return f'/static/{path}'


media = StaticMedia()


def use_tree(tree, m=None):
    """Before rendering a tree's pages: a published tree (one with committed asset hashes) chooses with its own blob
    manifest and hashes; any other tree with the deployed manifest and local files. Returns whether it is published."""
    m = media if m is None else m
    try:
        hashes = json.loads(Path(tree.asset_hashes).read_text(encoding='utf-8'))
        manifest = manifest_objects(json.loads(Path(tree.blob_manifest).read_text(encoding='utf-8')))
        if not isinstance(hashes, dict):
            raise ValueError('not a mapping')
    except (OSError, ValueError, AttributeError):
        m.use_deployed()
        return False
    m.use_published(manifest, hashes)
    return True
