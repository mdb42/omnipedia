"""Tests for serving wiki figures and demos from blob storage (app/static_media.py).

    python tools/storage/test_static_media.py

1. The URL choice: blob only when the manifest's hash matches the local file, else /static.
2. The committed manifest against the local files. Entries whose file is missing or changed are
   reported, not failed: those files fall back to /static until tools/storage/sync_static.py runs.
"""
import hashlib
import os
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from app.static_media import (  # noqa: E402
    DEFAULT_BASE_URL, MANIFEST, STATIC_DIR, StaticMedia, file_sha256, load_manifest, media)


def test_url_choice():
    with tempfile.TemporaryDirectory() as tmp:
        static = Path(tmp)
        (static / 'wiki' / 'demo-slug').mkdir(parents=True)
        (static / 'wiki' / 'demos').mkdir()
        fig = static / 'wiki' / 'demo-slug' / 'a.svg'
        fig.write_bytes(b'<svg>\r\none</svg>\r\n')
        js = static / 'wiki' / 'demos' / 'd.js'
        js.write_bytes(b'var x = 1;\n')
        (static / 'wiki' / 'demo-slug' / 'new.svg').write_bytes(b'<svg/>')
        (static / 'artifacts').mkdir()
        (static / 'artifacts' / 'p.html').write_bytes(b'<p>')

        h_fig = hashlib.sha256(b'<svg>\none</svg>\n').hexdigest()  # CRLF counts as LF, as in git
        assert file_sha256(fig) == h_fig
        manifest = {
            'wiki/demo-slug/a.svg': h_fig,
            'wiki/demos/d.js': hashlib.sha256(b'stale content').hexdigest(),
            'wiki/demo-slug/gone.svg': h_fig,
            'artifacts/p.html': file_sha256(static / 'artifacts' / 'p.html'),
        }
        base = 'https://example.blob.core.windows.net/images'  # no trailing slash: one is added
        m = StaticMedia(base, manifest, static)
        assert m.url('wiki/demo-slug/a.svg') == f'{base}/wiki/demo-slug/a.svg?v={h_fig[:12]}'
        assert m.url('wiki/demos/d.js') == '/static/wiki/demos/d.js'            # changed since the sync
        assert m.url('wiki/demo-slug/new.svg') == '/static/wiki/demo-slug/new.svg'  # never synced
        assert m.url('wiki/demo-slug/gone.svg') == '/static/wiki/demo-slug/gone.svg'  # no local file
        assert m.url('artifacts/p.html') == '/static/artifacts/p.html'          # only wiki/ is synced
        for off in ('', '   '):
            assert StaticMedia(off, manifest, static).url('wiki/demo-slug/a.svg') == '/static/wiki/demo-slug/a.svg'
        saved = os.environ.pop('STATIC_MEDIA_BASE_URL', None)
        try:
            assert StaticMedia(None, manifest, static).base_url == DEFAULT_BASE_URL
            os.environ['STATIC_MEDIA_BASE_URL'] = ''
            assert StaticMedia(None, manifest, static).url('wiki/demo-slug/a.svg') == '/static/wiki/demo-slug/a.svg'
            os.environ['STATIC_MEDIA_BASE_URL'] = base + '/'
            assert StaticMedia(None, manifest, static).url('wiki/demo-slug/a.svg').startswith(base + '/wiki/')
        finally:
            os.environ.pop('STATIC_MEDIA_BASE_URL', None)
            if saved is not None:
                os.environ['STATIC_MEDIA_BASE_URL'] = saved
    print('URL choice: ok')


def test_manifest():
    manifest = load_manifest()
    assert manifest, f'{MANIFEST} is missing or empty'
    missing, changed = [], []
    for path, digest in sorted(manifest.items()):
        assert len(digest) == 64 and all(c in '0123456789abcdef' for c in digest), (path, digest)
        file = STATIC_DIR / path
        if not file.is_file():
            missing.append(path)
        elif file_sha256(file) != digest:
            changed.append(path)
    local = [f.relative_to(STATIC_DIR).as_posix() for f in (STATIC_DIR / 'wiki').rglob('*')
             if f.is_file() and f != MANIFEST]
    unsynced = sorted(set(local) - set(manifest))
    print(f'manifest: {len(manifest)} entries, {len(manifest) - len(missing) - len(changed)} match local files')
    for label, paths in (('stale (local file changed; served from /static until synced)', changed),
                         ('stale (no local file)', missing),
                         ('not yet synced (served from /static)', unsynced)):
        if paths:
            print(f'  {label}: {len(paths)}')
            for p in paths[:20]:
                print('   ', p)
    if media.base_url:
        sample = next((p for p in sorted(manifest) if p not in changed and p not in missing), None)
        if sample:
            assert media.url(sample).startswith(media.base_url), media.url(sample)


if __name__ == '__main__':
    test_url_choice()
    test_manifest()
    print('static media tests passed')
