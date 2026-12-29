"""The blob provider (content store step 4; docs/design/content-store.md, sections 4, 7 and 11).

Git stays the authority. A publishing job (tools/storage/publish.py, run by GitHub Actions without a build) writes the
tip of `main` to a private blob container; instances poll it and build each new content state in the background.

Layout of the container:

    objects/<sha256>                content-addressed bytes (page sources, the ledger, the lock files, ...)
    manifests/<sha256>.json         {"manifest": <the manifest, app/manifest.py>, "files": {tree path: sha256}},
                                    named by the hash of its bytes (a revert to an earlier content state gets its own
                                    record, with its own commit, dates and state version)
    current.json                    the pointer: {"format", "incarnation", "state_version", "content_state",
                                    "git_commit", "commit_depth", "manifest", "manifest_sha256", "published_at"}

Objects are written first and verified, then the manifest, and last the pointer, with a conditional write (the ETag
read before), so no instance can read a pointer whose inputs are missing, and two publishers cannot both advance it.

`files` names every file a tree needs (app/tree.py): the pages, the page lock, the bibliography's files, the
suppression record, COMPATIBILITY, the git dates and revision counts (computed by the publisher, which has the
history) and the review ledger and registry. Figures and demos are not content objects: they come with the deployed
code and the public `images` container, and the manifest's `assets` digest records which.

Stores: DirStore (a local directory, for tests and trials) and HttpStore (Azure Blob over HTTPS with a SAS URL for
the publisher, or an App Service managed identity for instances; standard library only, so production needs no SDK).
"""
import hashlib
import http.client
import json
import os
import re
import shutil
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

FORMAT = 1
POINTER = 'current.json'
INCARNATION = 'blob-1'   # changes only if the container is rebuilt from scratch
ACCOUNT_URL = 'https://omnipediastorage0.blob.core.windows.net'   # the site's storage account (not a secret)
CONTAINER = 'store'


class Conflict(Exception):
    """A conditional write lost: someone else moved the pointer."""


class HistoryRewritten(Exception):
    """The published commit is not an ancestor of the one to publish."""


DIGEST = re.compile(r'[0-9a-f]{64}')


def sha256(data):
    return hashlib.sha256(data).hexdigest()


# ---- stores ---------------------------------------------------------------------------------------------------

class DirStore:
    """A store in a local directory (tests and trials; one writer at a time). ETags are content hashes."""

    def __init__(self, root):
        self.root = Path(root)

    def _path(self, name):
        p = (self.root / name).resolve()
        if self.root.resolve() not in p.parents:
            raise ValueError(f'bad blob name {name!r}')
        return p

    def get(self, name):
        """(bytes, etag), or (None, None) if absent."""
        try:
            data = self._path(name).read_bytes()
        except FileNotFoundError:
            return None, None
        return data, sha256(data)

    def exists(self, name):
        return self._path(name).exists()

    def put(self, name, data, if_match=None, if_none_match=False):
        p = self._path(name)
        p.parent.mkdir(parents=True, exist_ok=True)
        _, etag = self.get(name)
        if if_none_match and etag is not None:
            raise Conflict(name)
        if if_match is not None and etag != if_match:
            raise Conflict(name)
        tmp = p.with_name(p.name + f'.tmp-{os.getpid()}-{os.urandom(4).hex()}')
        tmp.write_bytes(data)
        os.replace(tmp, p)
        return sha256(data)


class HttpStore:
    """Azure Blob Storage over HTTPS. Either `sas_url` (a container SAS URL: the publisher) or `account_url` and
    `container` with a managed identity token (instances on App Service: IDENTITY_ENDPOINT and IDENTITY_HEADER)."""

    API_VERSION = '2021-08-06'

    def __init__(self, sas_url=None, account_url=None, container=None, environ=None, timeout=30):
        self.environ = os.environ if environ is None else environ
        self.timeout = timeout
        self._token = None
        if sas_url:
            # Never echo the URL: it carries the SAS. A pasted secret often ends in a newline.
            parts = urllib.parse.urlsplit(sas_url.strip())
            local = parts.scheme == 'http' and parts.hostname in ('127.0.0.1', 'localhost')   # tests
            if (parts.scheme != 'https' and not local) or not parts.netloc or not parts.query or not parts.path.strip('/'):
                raise ValueError('the store SAS URL is not https://<account>/<container>?<sas> (not shown)')
            if any(c.isspace() or ord(c) < 32 for c in sas_url.strip()):
                raise ValueError('the store SAS URL contains spaces or control characters (not shown)')
            self.base = f'{parts.scheme}://{parts.netloc}{parts.path.rstrip("/")}'
            self.query = parts.query
        else:
            self.base = f'{account_url.rstrip("/")}/{container}'
            self.query = ''

    def _auth(self):
        if self.query:
            return {}
        if self._token is None or self._token[1] < time.time() + 300:
            endpoint, header = self.environ.get('IDENTITY_ENDPOINT'), self.environ.get('IDENTITY_HEADER')
            if not endpoint or not header:
                raise RuntimeError('no managed identity here (IDENTITY_ENDPOINT, IDENTITY_HEADER)')
            q = urllib.parse.urlencode({'resource': 'https://storage.azure.com/', 'api-version': '2019-08-01'})
            req = urllib.request.Request(f'{endpoint}?{q}', headers={'X-IDENTITY-HEADER': header})
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                tok = json.loads(r.read())
            self._token = (tok['access_token'], int(tok.get('expires_on', time.time() + 3000)))
        return {'Authorization': f'Bearer {self._token[0]}'}

    def _url(self, name):
        url = f'{self.base}/{urllib.parse.quote(name)}'
        return f'{url}?{self.query}' if self.query else url

    READ_RETRIES = (2, 5)   # seconds before each retry of a read whose connection failed

    def _request(self, method, name, data=None, headers=None):
        """(status, body, etag). Never lets an exception carry the URL (it may hold the SAS): transport errors are
        re-raised as OSError naming only the method, the blob and the kind of error.

        A read (GET, HEAD) whose connection fails is tried again, twice: one dropped connection stopped a publication
        (2026-12-29, pipeline redesign change 5). A write is not: a conditional PUT whose answer was lost would come
        back as a conflict on the retry, which its caller would read as another writer."""
        retries = list(self.READ_RETRIES) if method in ('GET', 'HEAD') else []
        attempt = 0
        while True:
            try:
                auth = self._auth()
            except Exception as e:   # noqa: BLE001 - the token endpoint's URL is not secret, but keep messages flat
                raise OSError(f'managed identity token: {type(e).__name__}') from None
            h = {'x-ms-version': self.API_VERSION, **auth, **(headers or {})}
            try:
                req = urllib.request.Request(self._url(name), data=data, method=method, headers=h)
                with urllib.request.urlopen(req, timeout=self.timeout) as r:
                    return r.status, r.read(), r.headers.get('ETag')
            except urllib.error.HTTPError as e:
                if e.code == 401 and not self.query and attempt == 0:
                    self._token = None   # revoked or skewed: fetch a fresh token once
                    attempt += 1
                    continue
                return e.code, None, None
            except (urllib.error.URLError, http.client.HTTPException, ValueError, OSError) as e:
                if retries and not isinstance(e, ValueError):
                    time.sleep(retries.pop(0))
                    continue
                raise OSError(f'blob {method} {name}: {type(e).__name__}') from None

    def get(self, name):
        status, body, etag = self._request('GET', name)
        if status == 404:
            return None, None
        if status != 200:
            raise OSError(f'blob GET {name}: HTTP {status}')
        return body, etag

    def exists(self, name):
        status, _, _ = self._request('HEAD', name)
        if status not in (200, 404):
            raise OSError(f'blob HEAD {name}: HTTP {status}')
        return status == 200

    def put(self, name, data, if_match=None, if_none_match=False):
        headers = {'x-ms-blob-type': 'BlockBlob', 'Content-Type': 'application/octet-stream'}
        if if_match is not None:
            headers['If-Match'] = if_match
        if if_none_match:
            headers['If-None-Match'] = '*'
        status, _, etag = self._request('PUT', name, data=data, headers=headers)
        if status in (409, 412):
            raise Conflict(name)
        if status not in (200, 201):
            raise OSError(f'blob PUT {name}: HTTP {status}')
        return etag


def store_from_environ(environ=None):
    """The instance's store: STORE_DIR (a local directory), STORE_SAS_URL, or STORE_ACCOUNT_URL (+ STORE_CONTAINER)
    with the managed identity. On App Service with a managed identity, the site's own account and container by
    default (STORE=off turns it off). None otherwise: the file provider (local runs, tests)."""
    env = os.environ if environ is None else environ
    if env.get('STORE', '').lower() == 'off':
        return None
    if env.get('STORE_DIR'):
        return DirStore(env['STORE_DIR'])
    if env.get('STORE_SAS_URL'):
        return HttpStore(sas_url=env['STORE_SAS_URL'], environ=env)
    if env.get('STORE_ACCOUNT_URL'):
        return HttpStore(account_url=env['STORE_ACCOUNT_URL'], container=env.get('STORE_CONTAINER', CONTAINER),
                         environ=env)
    if env.get('WEBSITE_SITE_NAME') and env.get('IDENTITY_ENDPOINT') and env.get('IDENTITY_HEADER'):
        return HttpStore(account_url=ACCOUNT_URL, container=CONTAINER, environ=env)
    return None


def explicit_store(environ=None):
    """The store a tool was pointed at explicitly, STORE_DIR or STORE_SAS_URL, whatever STORE says (STORE=off turns off
    the site's reconciliation, not a tool's view of the redactions): a tool that must know every redaction (the tree
    migration, the warehouse loader) reads the blob record there and never drops quietly to the git mirror. None when
    neither is set."""
    env = os.environ if environ is None else environ
    if env.get('STORE_DIR'):
        return DirStore(env['STORE_DIR'])
    if env.get('STORE_SAS_URL'):
        return HttpStore(sas_url=env['STORE_SAS_URL'], environ=env)
    return None


# ---- the pointer and manifests ----------------------------------------------------------------------------------

def read_pointer(store):
    """(pointer dict or None, etag)."""
    data, etag = store.get(POINTER)
    if data is None:
        return None, None
    ptr = json.loads(data)
    if not isinstance(ptr, dict) or ptr.get('format') != FORMAT:
        raise ValueError('the store pointer has an unknown format')
    return ptr, etag


def read_published(store, ptr):
    """The published record a pointer names: {"manifest", "files"}, verified byte for byte against the pointer's
    manifest_sha256 (which covers `files` too) and against its content state."""
    from app import manifest as M
    name = ptr.get('manifest', '')
    want = ptr.get('manifest_sha256', '')
    if not DIGEST.fullmatch(str(want)) or name != f'manifests/{want}.json':
        raise ValueError('the pointer does not name a manifest by its hash')
    data, _ = store.get(name)
    if data is None:
        raise ValueError(f'the pointer names a missing manifest {name}')
    if sha256(data) != want:
        raise ValueError(f'the manifest {name} does not match its hash')
    pub = json.loads(data)
    if M.content_state(pub['manifest']) != ptr['content_state']:
        raise ValueError('the published manifest does not match the pointer')
    return pub


# ---- the suppression record (design section 10) -----------------------------------------------------------------

RECORD = 'visibility/suppressed.json'   # the authoritative record through step 4; app/content/suppressed.json mirrors it


def read_record(store):
    """((version, hashes) or None when absent, etag). Raises ValueError when malformed (fail closed)."""
    from app import suppression as S
    data, etag = store.get(RECORD)
    if data is None:
        return None, None
    return S.parse(data, RECORD), etag


def merge_record(store, record, tries=5):
    """Write the union of `record` and the blob's (conditional writes, retried on a conflict). Returns the union,
    which is what the blob holds afterwards; nothing is written when the blob already holds it."""
    from app import suppression as S
    for _ in range(tries):
        current, etag = read_record(store)
        if current is not None and not etag:
            raise OSError(f'{RECORD}: no ETag, so a conditional write is impossible')
        merged = S.union(current or (0, frozenset()), record)
        if current is not None and merged == (current[0], frozenset(current[1])):
            return merged
        if merged == (0, frozenset()) and current is None:
            return merged   # nothing to record
        try:
            if current is None:
                store.put(RECORD, S.to_bytes(merged), if_none_match=True)
            else:
                store.put(RECORD, S.to_bytes(merged), if_match=etag)
            return merged
        except Conflict:
            continue
    raise Conflict(RECORD)


def add_to_record(store, hashes, tries=5):
    """Add redacted hashes to the blob record (a new version unless it already holds them all). Returns the record."""
    hashes = frozenset(hashes)
    if not all(isinstance(h, str) and DIGEST.fullmatch(h) for h in hashes):
        raise ValueError('a redacted hash must be 64 lowercase hex characters')
    current, _ = read_record(store)
    current = current or (0, frozenset())
    if hashes <= current[1]:
        return current
    return merge_record(store, (current[0] + 1, current[1] | hashes), tries)


# ---- publishing -----------------------------------------------------------------------------------------------

def publish(store, files, manifest, git_commit, is_ancestor=None, log=print, commit_depth=None, warehouse=None,
            before_pointer=None):
    """Publish one tree: files {tree path: bytes}, its manifest (app/manifest.py, provider fields filled here).
    is_ancestor(a, b): whether commit a is an ancestor of b (git); None skips the ordering test (tests).
    commit_depth: the commit's first-parent depth on main (`git rev-list --count --first-parent`), which lets an
    instance tell a pointer older than its deploy (app/reconcile.py).
    warehouse: the warehouse load's snapshot of the commit (tools/db/load.py --snapshot), an object the pointer names
    by its hash (`warehouse_sha256`), which one instance applies (app/warehouse_load.py, apply_published).
    before_pointer(ptr): called last before the pointer is written, with the pointer read at the start (None if none);
    an exception from it ends the publication without moving the pointer (tools/storage/publish.py re-reads the
    suppression record there).
    Returns 'published', 'unchanged' or 'newer' (a later commit is already published). Raises Conflict when another
    publisher moved the pointer meanwhile (the caller starts again), HistoryRewritten when history was rewritten."""
    from app import manifest as M
    ptr, etag = read_pointer(store)
    if ptr is not None:
        if ptr['git_commit'] == git_commit:
            # The same commit with other content: the blob suppression record changed (a redaction without a
            # commit yet), so the same commit is published again as a new state.
            # Also the same content again when the pointer lacks a warehouse snapshot and this run has one.
            if ptr['content_state'] == M.content_state(manifest) and (warehouse is None
                                                                       or ptr.get('warehouse_sha256')):
                return 'unchanged'
        elif is_ancestor is not None:
            if is_ancestor(git_commit, ptr['git_commit']):
                return 'newer'
            if not is_ancestor(ptr['git_commit'], git_commit):
                raise HistoryRewritten(f'the published commit {ptr["git_commit"][:12]} is not an ancestor of '
                                       f'{git_commit[:12]}: history was rewritten; re-publish deliberately')
    names = {}
    for path, data in sorted(files.items()):
        digest = sha256(data)
        names[path] = digest
        obj = f'objects/{digest}'
        if not store.exists(obj):
            store.put(obj, data)
            back, _ = store.get(obj)
            if back is None or sha256(back) != digest:
                raise OSError(f'object {digest[:12]} did not read back intact')
    # A run without a snapshot keeps the pointer's for the same commit (a redaction republished while the parse
    # failed); APPLY refuses the newly redacted text anyway.
    wdigest = ptr.get('warehouse_sha256') if ptr is not None and ptr['git_commit'] == git_commit else None
    if warehouse is not None:
        wdigest = sha256(warehouse)
        if not store.exists(f'objects/{wdigest}'):
            store.put(f'objects/{wdigest}', warehouse)
            back, _ = store.get(f'objects/{wdigest}')
            if back is None or sha256(back) != wdigest:
                raise OSError(f'warehouse snapshot {wdigest[:12]} did not read back intact')
    state_version = (ptr['state_version'] if ptr else 0) + 1
    man = {**manifest, 'provider_incarnation': INCARNATION, 'state_version': state_version, 'git_commit': git_commit}
    state = M.content_state(man)
    unchanged_content = ptr is not None and ptr['content_state'] == state
    record = json.dumps({'manifest': man, 'files': names}, sort_keys=True).encode('utf-8')
    mdigest = sha256(record)
    mname = f'manifests/{mdigest}.json'
    if not store.exists(mname):
        store.put(mname, record)
        back, _ = store.get(mname)
        if back is None or sha256(back) != mdigest:
            raise OSError(f'manifest {mdigest[:12]} did not read back intact')
    new_ptr = {'format': FORMAT, 'incarnation': INCARNATION, 'state_version': state_version, 'content_state': state,
               'git_commit': git_commit, 'commit_depth': commit_depth, 'manifest': mname, 'manifest_sha256': mdigest,
               'warehouse_sha256': wdigest, 'published_at': time.time()}
    if before_pointer is not None:
        before_pointer(ptr)
    if ptr is None:
        store.put(POINTER, json.dumps(new_ptr).encode('utf-8'), if_none_match=True)
    else:
        store.put(POINTER, json.dumps(new_ptr).encode('utf-8'), if_match=etag)
    log(f'publish: {git_commit[:12]} as state {state_version} ({state[:12]}'
        f'{", content unchanged" if unchanged_content else ""}), {len(names)} files')
    return 'published'


# ---- materializing (instances) ----------------------------------------------------------------------------------

def materialize(store, pub, directory):
    """Write the tree a published record names into `directory` (replaced only when complete). Each object is
    verified against its name. Returns the directory."""
    directory = Path(directory)
    tmp = directory.with_name(directory.name + f'.tmp-{os.getpid()}')
    shutil.rmtree(tmp, ignore_errors=True)
    tmp.mkdir(parents=True)
    try:
        base = tmp.resolve()
        for path, digest in sorted(pub['files'].items()):
            if (not isinstance(path, str) or not SAFE_PATH.fullmatch(path)
                    or any(part in ('', '.', '..') for part in path.split('/'))):
                raise ValueError(f'bad tree path {path!r}')
            if not isinstance(digest, str) or not DIGEST.fullmatch(digest):
                raise ValueError(f'bad digest for {path!r}')
            out = (tmp / path).resolve()
            if base not in out.parents or out.name == 'manifest.json' and out.parent == base:
                raise ValueError(f'bad tree path {path!r}')
            data, _ = store.get(f'objects/{digest}')
            if data is None or sha256(data) != digest:
                raise ValueError(f'object for {path} is missing or corrupt')
            out.parent.mkdir(parents=True, exist_ok=True)
            out.write_bytes(data)
        (tmp / 'manifest.json').write_text(json.dumps(pub['manifest'], sort_keys=True), encoding='utf-8')
        if directory.exists():
            shutil.rmtree(directory)
        os.replace(tmp, directory)
    except BaseException:
        shutil.rmtree(tmp, ignore_errors=True)
        raise
    return directory


SAFE_PATH = re.compile(r'[A-Za-z0-9_.\-]+(/[A-Za-z0-9_.\-]+)*')   # relative, forward slashes, no drive or backslash


def tree_files(tree, extra=()):
    """{tree path: bytes} of every content file of a tree (app/tree.py) that exists, for publishing."""
    root = Path(tree.root)
    paths = [p for d in tree.sections.values() for p in sorted(Path(d).glob('*.md'))]
    paths += [tree.page_lock, tree.overrides, tree.ids_lock, tree.enrichment, tree.suppression, tree.predecessors,
              tree.compatibility, tree.lastmod, tree.revisions, tree.mechanical, tree.ledger, tree.registry,
              tree.blob_manifest, tree.asset_hashes, *extra]
    out = {}
    for p in paths:
        p = Path(p)
        if p.is_file():
            out[p.relative_to(root).as_posix()] = p.read_bytes()
    return out
