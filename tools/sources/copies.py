"""Private copies of the experiment scripts' external data (pipeline change 6, part 3; docs/design/pipeline.md).

Copies every source in `tools/sources/sources.tsv` that the inventory classed `copy OK` or `copy OK, private only`
(owner, decision 3, 2026-12-29) into the private blob container `sources`, so the bytes behind published numbers
survive a source that moves, changes or disappears. The copies make results reproducible for the owner, not for
readers: the container is private and nothing in it is published.

Each file is stored once, by its SHA-256 (`objects/<sha256>`), never overwritten, and read back and hashed after the
upload. What was copied is recorded in `tools/sources/copies.tsv` (url, sha256, bytes, origin, copied; committed) and
the same file is written to the container as `copies.tsv`. A source whose bytes later change gets a second row; the
first copy stays.

Covered: the fixed files (rows checked by HEAD). Left out, each with a reason in SKIP: the USGS query (its extract is
committed) and the rows with no fixed file (the CDC WONDER queries, the Wikipedia API, the MT-Bench rows API; their
loaders pin canonical tables or commit the text). The CDC weekly deaths export answers each request with new bytes, so
its copy is the local cache, which must hold the bytes `distdata.WEEKLY_BYTES_SHA` pins.

    python tools/sources/copies.py --dry-run       # what would be copied
    python tools/sources/copies.py --create        # create the container (private) if missing, then copy
    python tools/sources/copies.py --only nhanes   # rows whose URL contains the text (case ignored)
    python tools/sources/copies.py --refresh       # fetch again even where a recorded copy exists

A download whose length differs from the length the source list recorded is refused (the source changed since it was
reviewed: check it, `monitor.py --update`, then copy). The storage account is reached through
APPSETTING_STORAGE_SAS_URL (tools/db/common.py), never printed. Tests: `tools/sources/test_copies.py`.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import shutil
import sys
import tempfile
import urllib.parse
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import monitor  # noqa: E402

CONTAINER = 'sources'
RECORD = Path(__file__).with_name('copies.tsv')
RECORD_COLUMNS = ['url', 'sha256', 'bytes', 'origin', 'copied']
COPY_CLASSES = {'copy OK', 'copy OK, private only'}
CHUNK = 4 << 20

WEEKLY_URL = 'https://data.cdc.gov/api/v3/views/3yf8-kanr/export.csv'
WEEKLY_BYTES_SHA = '53fd696f8a6120a8b2f45cb8dee59e89da59ea88346f25a9cc2439d2b29a0517'  # = distdata.WEEKLY_BYTES_SHA
# Sources copied from a local cache instead of the network: url -> (cache file name in the temp folder, pinned sha256)
LOCAL = {WEEKLY_URL: ('nchs-weekly-deaths-2014-2019-3yf8-kanr-v3.csv', WEEKLY_BYTES_SHA)}
# Copyable rows that are not copied, by URL prefix
SKIP = {
    'https://earthquake.usgs.gov/fdsnws/event/1/query':
        'a query answered afresh each time; its extract is committed (statistics/data/usgs-m6-1975-2024.csv)',
}


def selected(rows: list[dict]) -> tuple[list[dict], list[tuple[dict, str]]]:
    """(rows to copy, [(row, reason not copied)]) among the rows whose classification allows a copy."""
    take, left = [], []
    for r in rows:
        if r['classification'] not in COPY_CLASSES:
            continue
        reason = next((why for prefix, why in SKIP.items() if r['url'].startswith(prefix)), None)
        if reason is None and r['check'] != 'head' and r['url'] not in LOCAL:
            reason = 'no fixed file (a query or paged API); its loader pins the parsed table or commits the text'
        if reason:
            left.append((r, reason))
        else:
            take.append(r)
    return take, left


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for block in iter(lambda: f.read(CHUNK), b''):
            h.update(block)
    return h.hexdigest()


def download(url: str, dest: Path) -> None:
    req = urllib.request.Request(url, headers={'User-Agent': monitor.USER_AGENT})
    with urllib.request.urlopen(req, timeout=120, context=monitor.CONTEXT) as resp, open(dest, 'wb') as out:
        shutil.copyfileobj(resp, out, CHUNK)


def obtain(row: dict, workdir: Path, fetch=download, tmp: Path | None = None) -> tuple[Path, str]:
    """(file holding the source's bytes, origin). Raises ValueError when the bytes are not the reviewed ones."""
    url = row['url']
    if url in LOCAL:
        name, pinned = LOCAL[url]
        path = (tmp or Path(tempfile.gettempdir())) / name
        if not path.exists():
            raise ValueError(f'no local cache {name} (run the loader that writes it first)')
        got = sha256_file(path)
        if got != pinned:
            raise ValueError(f'local cache {name} has SHA-256 {got}, not the pinned {pinned}')
        return path, 'cache'
    dest = workdir / hashlib.sha256(url.encode()).hexdigest()[:16]
    fetch(url, dest)
    want = row['content_length'] if 'content_length' in row['compare'].split(',') else ''
    size = dest.stat().st_size
    if want and str(size) != want:
        raise ValueError(f'{size} bytes, but the source list recorded {want} (the source changed: review it first)')
    return dest, 'download'


class BlobStore:
    """The container, through the Azure SDK. Only the four operations the copy needs."""

    def __init__(self, container):
        self.c = container

    def size(self, name: str) -> int | None:
        from azure.core.exceptions import ResourceNotFoundError
        try:
            return self.c.get_blob_client(name).get_blob_properties().size
        except ResourceNotFoundError:
            return None

    def put(self, name: str, path: Path, metadata: dict) -> None:
        with open(path, 'rb') as f:
            self.c.upload_blob(name, f, overwrite=False, metadata=metadata, max_concurrency=4)

    def put_bytes(self, name: str, data: bytes) -> None:
        self.c.upload_blob(name, data, overwrite=True)

    def sha256(self, name: str) -> str:
        h = hashlib.sha256()
        for block in self.c.download_blob(name, max_concurrency=4).chunks():
            h.update(block)
        return h.hexdigest()


class DirStore:
    """A local directory in place of the container (tests, trials)."""

    def __init__(self, root: Path):
        self.root = Path(root)

    def _p(self, name):
        return self.root / name

    def size(self, name):
        p = self._p(name)
        return p.stat().st_size if p.exists() else None

    def put(self, name, path, metadata):
        p = self._p(name)
        if p.exists():
            raise FileExistsError(name)
        p.parent.mkdir(parents=True, exist_ok=True)
        shutil.copyfile(path, p)

    def put_bytes(self, name, data):
        self._p(name).parent.mkdir(parents=True, exist_ok=True)
        self._p(name).write_bytes(data)

    def sha256(self, name):
        return sha256_file(self._p(name))


def read_record(path: Path = RECORD) -> list[dict]:
    if not path.exists():
        return []
    with open(path, encoding='utf-8', newline='') as f:
        return list(csv.DictReader(f, delimiter='\t'))


def record_text(rows: list[dict]) -> str:
    import io
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=RECORD_COLUMNS, delimiter='\t', lineterminator='\n')
    w.writeheader()
    w.writerows(sorted(rows, key=lambda r: (r['url'], r['copied'], r['sha256'])))
    return buf.getvalue()


def copy_all(rows: list[dict], store, record: list[dict], workdir: Path, refresh: bool = False,
             fetch=download, tmp: Path | None = None, today: str | None = None,
             log=lambda s: print(s, file=sys.stderr)) -> tuple[list[dict], list[str]]:
    """Copy each row into store. Returns (the updated record, failures). A row whose latest recorded copy is in the
    store is skipped unless refresh."""
    today = today or dt.date.today().isoformat()
    record = [dict(r) for r in record]
    failures = []
    for row in rows:
        url = row['url']
        known = [r for r in record if r['url'] == url]
        if known and not refresh:
            last = max(known, key=lambda r: r['copied'])
            if store.size(f"objects/{last['sha256']}") == int(last['bytes']):
                log(f'kept    {url}')
                continue
        try:
            path, origin = obtain(row, workdir, fetch=fetch, tmp=tmp)
            sha, size = sha256_file(path), path.stat().st_size
            name = f'objects/{sha}'
            have = store.size(name)
            if have is None:
                store.put(name, path, {'sha256': sha, 'source': urllib.parse.quote(url, safe=''),
                                       'classification': urllib.parse.quote(row['classification'])})
                if store.sha256(name) != sha:
                    raise ValueError('the stored blob does not read back with the same SHA-256')
                log(f'copied  {url} ({size:,} bytes)')
            elif have != size:
                raise ValueError(f'{name} exists with {have} bytes, not {size}')
            else:
                log(f'present {url}')
            if not any(r['url'] == url and r['sha256'] == sha for r in record):
                record.append({'url': url, 'sha256': sha, 'bytes': str(size), 'origin': origin, 'copied': today})
            if origin == 'download':
                path.unlink(missing_ok=True)
        except (OSError, ValueError) as e:
            failures.append(f'{monitor.host(url)}: {type(e).__name__}: {e}: {url}')
            log(f'FAILED  {url}: {e}')
    return record, failures


def create_container(service, name: str = CONTAINER) -> None:
    """Create the container with no public access, or confirm an existing one has none."""
    from azure.core.exceptions import ResourceExistsError
    c = service.get_container_client(name)
    try:
        c.create_container()  # no public_access argument: private
        print(f'created container {name} (private)', file=sys.stderr)
    except ResourceExistsError:
        pass
    access = c.get_container_properties().public_access
    if access:
        raise SystemExit(f'container {name} allows public access ({access}); refusing to copy into it')


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--dry-run', action='store_true', help='list what would be copied, and why the rest is not')
    ap.add_argument('--create', action='store_true', help='create the container (private) if it is missing')
    ap.add_argument('--only', help='only rows whose URL contains this text (case ignored)')
    ap.add_argument('--refresh', action='store_true', help='fetch again even where a recorded copy exists')
    ap.add_argument('--store-dir', type=Path, help='a local directory in place of the container')
    args = ap.parse_args(argv)

    rows, left = selected(monitor.read_list())
    if args.only:
        rows = [r for r in rows if args.only.lower() in r['url'].lower()]
    if args.dry_run:
        total = 0
        for r in rows:
            n = int(r['content_length']) if r['content_length'].isdigit() else 0
            total += n
            print(f"copy  {n:>13,}  {r['classification']:<22}  {r['url']}")
        for r, why in left:
            print(f"skip  {'':>13}  {r['classification']:<22}  {r['url']}  ({why})")
        print(f'{len(rows)} to copy, {total:,} bytes of known length; {len(left)} left out', file=sys.stderr)
        return 0

    if args.store_dir:
        store = DirStore(args.store_dir)
    else:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'db'))
        from common import blob_service  # noqa: E402  (loads .env; the SAS is never printed)
        service = blob_service()
        if args.create:
            create_container(service)
        else:
            if service.get_container_client(CONTAINER).get_container_properties().public_access:
                raise SystemExit(f'container {CONTAINER} allows public access; refusing to copy into it')
        store = BlobStore(service.get_container_client(CONTAINER))

    with tempfile.TemporaryDirectory(prefix='source-copies-') as work:
        record, failures = copy_all(rows, store, read_record(), Path(work), refresh=args.refresh)
    text = record_text(record)
    RECORD.write_text(text, encoding='utf-8', newline='')
    store.put_bytes('copies.tsv', text.encode('utf-8'))
    for f in failures:
        print(f)
    print(f'{len(rows) - len(failures)} of {len(rows)} sources copied or kept; record: {len(record)} copies',
          file=sys.stderr)
    return 3 if failures else 0


if __name__ == '__main__':
    sys.exit(main())
