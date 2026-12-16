"""The blob provider (content store step 4; docs/design/content-store.md, sections 4, 7 and 11).

Git stays the authority. A publishing job (tools/storage/publish.py, run by GitHub Actions without a build) writes the
tip of `main` to a private blob container; instances poll it and build each new content state in the background.

Layout of the container:

    objects/<sha256>                content-addressed bytes (page sources, the ledger, the lock files, ...)
    manifests/<content state>.json  {"manifest": <the manifest, app/manifest.py>, "files": {tree path: sha256}}
    current.json                    the pointer: {"format", "incarnation", "state_version", "content_state",
                                    "git_commit", "manifest": "manifests/<content state>.json"}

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
import json
import os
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


def sha256(data):
    return hashlib.sha256(data).hexdigest()


# ---- stores ---------------------------------------------------------------------------------------------------

class DirStore:
    """A store in a local directory. ETags are content hashes; conditional writes are checked under a lock file."""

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
        tmp = p.with_name(p.name + f'.tmp-{os.getpid()}')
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
            parts = urllib.parse.urlsplit(sas_url)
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

    def _request(self, method, name, data=None, headers=None):
        h = {'x-ms-version': self.API_VERSION, **self._auth(), **(headers or {})}
        req = urllib.request.Request(self._url(name), data=data, method=method, headers=h)
        try:
            with urllib.request.urlopen(req, timeout=self.timeout) as r:
                return r.status, r.read(), r.headers.get('ETag')
        except urllib.error.HTTPError as e:
            return e.code, None, None
        # Never include the URL in a message: it may carry the SAS.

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
    """The published record a pointer names: {"manifest", "files"}, verified against the pointer's content state."""
    from app import manifest as M
    data, _ = store.get(ptr['manifest'])
    if data is None:
        raise ValueError(f'the pointer names a missing manifest {ptr["manifest"]}')
    pub = json.loads(data)
    if M.content_state(pub['manifest']) != ptr['content_state']:
        raise ValueError('the published manifest does not match the pointer')
    return pub


# ---- publishing -----------------------------------------------------------------------------------------------

def publish(store, files, manifest, git_commit, is_ancestor=None, log=print):
    """Publish one tree: files {tree path: bytes}, its manifest (app/manifest.py, provider fields filled here).
    is_ancestor(a, b): whether commit a is an ancestor of b (git); None skips the ordering test (tests).
    Returns 'published', 'unchanged' or 'newer' (a later commit is already published). Raises Conflict when another
    publisher moved the pointer meanwhile (the caller starts again), ValueError when history was rewritten."""
    from app import manifest as M
    ptr, etag = read_pointer(store)
    if ptr is not None:
        if ptr['git_commit'] == git_commit:
            return 'unchanged'
        if is_ancestor is not None:
            if is_ancestor(git_commit, ptr['git_commit']):
                return 'newer'
            if not is_ancestor(ptr['git_commit'], git_commit):
                raise ValueError(f'the published commit {ptr["git_commit"][:12]} is not an ancestor of '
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
    state_version = (ptr['state_version'] if ptr else 0) + 1
    man = {**manifest, 'provider_incarnation': INCARNATION, 'state_version': state_version, 'git_commit': git_commit}
    state = M.content_state(man)
    unchanged_content = ptr is not None and ptr['content_state'] == state
    mname = f'manifests/{state}.json'
    if not store.exists(mname):
        store.put(mname, json.dumps({'manifest': man, 'files': names}, sort_keys=True).encode('utf-8'))
    new_ptr = {'format': FORMAT, 'incarnation': INCARNATION, 'state_version': state_version, 'content_state': state,
               'git_commit': git_commit, 'manifest': mname, 'published_at': time.time()}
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
    for path, digest in sorted(pub['files'].items()):
        rel = Path(path)
        if rel.is_absolute() or '..' in rel.parts:
            raise ValueError(f'bad tree path {path!r}')
        data, _ = store.get(f'objects/{digest}')
        if data is None or sha256(data) != digest:
            raise ValueError(f'object for {path} is missing or corrupt')
        out = tmp / rel
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(data)
    (tmp / 'manifest.json').write_text(json.dumps(pub['manifest'], sort_keys=True), encoding='utf-8')
    if directory.exists():
        shutil.rmtree(directory)
    os.replace(tmp, directory)
    return directory


def tree_files(tree, extra=()):
    """{tree path: bytes} of every content file of a tree (app/tree.py) that exists, for publishing."""
    root = Path(tree.root)
    paths = [p for d in tree.sections.values() for p in sorted(Path(d).glob('*.md'))]
    paths += [tree.page_lock, tree.overrides, tree.ids_lock, tree.enrichment, tree.suppression, tree.compatibility,
              tree.lastmod, tree.revisions, tree.ledger, tree.registry, *extra]
    out = {}
    for p in paths:
        p = Path(p)
        if p.is_file():
            out[p.relative_to(root).as_posix()] = p.read_bytes()
    return out
