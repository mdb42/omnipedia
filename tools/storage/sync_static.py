"""Upload the wiki's figures and demos to Azure blob storage and record them in the manifest.

    .venv\\Scripts\\python.exe tools\\storage\\sync_static.py            # upload new and changed files
    .venv\\Scripts\\python.exe tools\\storage\\sync_static.py --dry-run  # list what would be uploaded
    .venv\\Scripts\\python.exe tools\\storage\\sync_static.py --force    # check every file's blob again

Every file under app/static/wiki/ (SVG figures in <slug>/, demo scripts in demos/, any images) goes to
the public `images` container at a path that names its hash, `wiki/<slug>/<first 16 hex>/<name>`
(`blob_name` in app/static_media.py; manifest format 2), with its Content-Type and
`Cache-Control: public, max-age=31536000, immutable`. A blob is written once and never overwritten: a sync before a
pull request adds blobs beside the live ones and changes nothing the live site shows (fix 2 of the review of
2026-12-29, docs/design/pipeline.md). A blob that already exists is kept if it holds the same bytes, and a failure if
not. Every file to record is checked by a public HTTPS GET of its blob URL (status 200 and the same bytes) before the
manifest names it. The SHA-256 of each is written to app/static/wiki/blob-manifest.json, which is committed: the site
serves a file from blob only while the manifest's hash matches the local file. Files already in the manifest with
their current hash are skipped. Format 1's blobs (`wiki/<slug>/<name>`) are never touched; cached and older pages
still use them.

The storage account is reached through APPSETTING_STORAGE_SAS_URL (tools/db/common.py); it is never
printed.
"""
import argparse
import json
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from app.static_media import (  # noqa: E402
    DEFAULT_BASE_URL, MANIFEST, MANIFEST_FORMAT, STATIC_DIR, blob_name, file_sha256, load_manifest, media_bytes)

CONTAINER = 'images'
WIKI_DIR = STATIC_DIR / 'wiki'
CACHE_CONTROL = 'public, max-age=31536000, immutable'
CONTENT_TYPES = {
    '.svg': 'image/svg+xml',
    '.js': 'application/javascript',
    '.png': 'image/png',
    '.jpg': 'image/jpeg',
    '.jpeg': 'image/jpeg',
    '.gif': 'image/gif',
    '.webp': 'image/webp',
    '.json': 'application/json',
    '.css': 'text/css',
    '.html': 'text/html; charset=utf-8',
}


def local_files():
    """{path relative to app/static: absolute path} for every file to sync."""
    out = {}
    for f in sorted(WIKI_DIR.rglob('*')):
        if f.is_file() and f != MANIFEST:
            if f.suffix.lower() not in CONTENT_TYPES:
                sys.exit(f'no Content-Type known for {f.relative_to(ROOT)}; add its extension to CONTENT_TYPES')
            out[f.relative_to(STATIC_DIR).as_posix()] = f
    return out


def write_manifest(files):
    data = {
        'about': 'Written by tools/storage/sync_static.py: SHA-256 of each file uploaded to blob storage, at '
                 'wiki/<slug>/<first 16 hex of the hash>/<name> (written once, never overwritten). A path is served '
                 'from blob only while its local file has this hash.',
        'format': MANIFEST_FORMAT,
        'base_url': DEFAULT_BASE_URL,
        'objects': dict(sorted(files.items())),
    }
    MANIFEST.write_text(json.dumps(data, indent=1) + '\n', encoding='utf-8', newline='\n')


def upload_and_verify(container, http, path, file, digest):
    from azure.core.exceptions import ResourceExistsError
    from azure.storage.blob import ContentSettings
    body = media_bytes(file)  # text with LF line ends, as in the repository and on the server
    name = blob_name(path, digest)
    settings = ContentSettings(content_type=CONTENT_TYPES[file.suffix.lower()], cache_control=CACHE_CONTROL)
    try:
        container.upload_blob(name, body, overwrite=False, content_settings=settings)
    except ResourceExistsError:
        pass   # written before (an earlier sync, another branch): kept if it holds the same bytes, checked below
    except Exception as e:  # the SDK's messages are not printed, in case one carries the SAS
        return f'upload failed ({type(e).__name__}, status {getattr(e, "status_code", "?")})'
    r = http.get(DEFAULT_BASE_URL + name, timeout=30)
    if r.status_code != 200:
        return f'public GET returned {r.status_code}'
    if r.content != body:
        return f'the blob {name} holds different bytes (never overwritten; resolve by hand)'
    return None


def main():
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--dry-run', action='store_true', help='list what would be uploaded; change nothing')
    ap.add_argument('--force', action='store_true', help="check every file's blob again (never overwrites)")
    args = ap.parse_args()

    files = local_files()
    old = load_manifest()
    digests = {p: file_sha256(f) for p, f in files.items()}
    todo = [p for p in files if args.force or old.get(p) != digests[p]]
    gone = sorted(set(old) - set(files))
    size = sum(files[p].stat().st_size for p in todo)
    print(f'{len(files)} files; {len(todo)} to upload ({size / 1e6:.1f} MB); '
          f'{len(gone)} manifest entries without a local file (dropped; their blobs are left in place)')
    if args.dry_run:
        for p in todo:
            print('  would upload', p)
        return

    manifest = {p: h for p, h in old.items() if p in files and h == digests[p]}
    failures = []
    if todo:
        import requests
        from tools.db.common import container as get_container
        container = get_container(CONTAINER)
        http = requests.Session()
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = pool.map(lambda p: (p, upload_and_verify(container, http, p, files[p], digests[p])), todo)
            for i, (p, error) in enumerate(results, 1):
                if error:
                    failures.append((p, error))
                    manifest.pop(p, None)
                else:
                    manifest[p] = digests[p]
                if i % 50 == 0 or i == len(todo):
                    print(f'  {i}/{len(todo)} done')
    write_manifest(manifest)
    print(f'manifest: {len(manifest)} files -> {MANIFEST.relative_to(ROOT).as_posix()}')
    for p, error in failures:
        print('FAILED', p, error)
    if failures:
        sys.exit(1)


if __name__ == '__main__':
    main()
