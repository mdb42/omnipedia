"""What every response gets on its way out: compression, security headers, cache headers for versioned
static files, and error pages in the site's layout. Imported by app/__init__.py after the routes.

Compression: gzip for text responses of 1 KB or more when the client accepts it (an article is 30 to 380 KB
of HTML, about a fifth of that compressed). Responses that already carry an encoding, such as the
pre-compressed /search-index.json, are left alone.

Static files: `url_for('static', filename=...)` adds `?v=<hash of the file>`; a request whose `v` matches
the file is answered `immutable` for a year, so a browser fetches the stylesheet once per version instead
of revalidating it on every page view. Requests without a matching `v` keep Flask's revalidation.

The Content-Security-Policy names the hosts pages load from: the two CDNs in base.html (pinned by version
and integrity hash), the blob container for figures and demos (app/static_media.py), and YouTube's
no-cookie player. Inline scripts and styles stay allowed ('unsafe-inline'): base.html, KaTeX and the
demos use them, and all content is ours. Tightening that with nonces belongs with the sanitizer that
outside contributions need (docs/reviews/2026-11-15-code-review.md, step 4).

One canonical host: a request to www.omnipedia.tech is redirected, before any route runs, to the same path
and query on omnipedia.tech. GET and HEAD get a 301 (browsers and crawlers update their links); other
methods get a 308, which keeps the method and body (an assistant POSTing to /mcp on the www host). Requests
to any other host (the azurewebsites.net name the platform probes, localhost) are untouched.

Tests: tools/test_responses.py.
"""
import gzip
import hashlib
import os
from urllib.parse import urlsplit

from flask import jsonify, redirect, render_template, request
from werkzeug.exceptions import HTTPException

from app import app
from app.static_media import media

COMPRESSIBLE = {'text/html', 'text/css', 'text/plain', 'text/xml', 'text/javascript', 'application/javascript',
                'application/json', 'application/xml', 'application/x-bibtex', 'image/svg+xml'}
MIN_COMPRESS = 1024
IMMUTABLE = 'public, max-age=31536000, immutable'
CANONICAL_HOST = 'omnipedia.tech'
REDIRECT_HOSTS = {'www.omnipedia.tech'}


@app.before_request
def _canonical_host():
    host = request.host.split(':', 1)[0].lower()
    if host not in REDIRECT_HOSTS:
        return None
    query = request.query_string.decode('latin-1')
    target = f'https://{CANONICAL_HOST}{request.path}' + (f'?{query}' if query else '')
    return redirect(target, 301 if request.method in ('GET', 'HEAD') else 308)


def _origin(url):
    parts = urlsplit(url)
    return f'{parts.scheme}://{parts.netloc}' if parts.scheme and parts.netloc else ''


def content_security_policy(media_origin):
    cdn = 'https://cdn.jsdelivr.net https://cdnjs.cloudflare.com'
    blob = f' {media_origin}' if media_origin else ''
    return '; '.join([
        "default-src 'self'",
        f"script-src 'self' 'unsafe-inline' {cdn}{blob}",
        f"style-src 'self' 'unsafe-inline' {cdn}",
        "font-src 'self' https://cdn.jsdelivr.net",
        f"img-src 'self' data: blob:{blob}",
        "frame-src 'self' https://www.youtube-nocookie.com",
        "connect-src 'self'",
        "object-src 'none'",
        "base-uri 'self'",
        "form-action 'self'",
        "frame-ancestors 'self'",
    ])


CSP = content_security_policy(_origin(media.base_url))
SECURITY_HEADERS = {
    'Content-Security-Policy': CSP,
    'X-Content-Type-Options': 'nosniff',
    'X-Frame-Options': 'SAMEORIGIN',
    'Referrer-Policy': 'strict-origin-when-cross-origin',
    'Permissions-Policy': 'camera=(), microphone=(), geolocation=(), payment=(), usb=()',
    'Cross-Origin-Opener-Policy': 'same-origin',
}

_versions = {}   # static filename -> (mtime_ns, size, version); a few dozen files, bounded by what exists


def static_version(filename):
    """The first 12 hex digits of the file's SHA-256, or None if there is no such static file. Hashed
    once and again only when the file's size or modification time changes."""
    path = os.path.normpath(os.path.join(app.static_folder, filename))
    if not path.startswith(os.path.normpath(app.static_folder) + os.sep):
        return None
    try:
        st = os.stat(path)
    except OSError:
        return None
    known = _versions.get(filename)
    if known is None or known[:2] != (st.st_mtime_ns, st.st_size):
        try:
            with open(path, 'rb') as f:
                digest = hashlib.sha256(f.read()).hexdigest()[:12]
        except OSError:
            return None
        known = _versions[filename] = (st.st_mtime_ns, st.st_size, digest)
    return known[2]


@app.url_defaults
def _version_static_urls(endpoint, values):
    if endpoint == 'static' and 'v' not in values and values.get('filename'):
        version = static_version(values['filename'])
        if version:
            values['v'] = version


def _is_https():
    return request.is_secure or request.headers.get('X-Forwarded-Proto', '').split(',')[0].strip() == 'https'


def _compress(resp):
    if resp.mimetype not in COMPRESSIBLE:
        return
    resp.vary.add('Accept-Encoding')
    if (resp.status_code != 200 or request.method != 'GET' or 'Content-Encoding' in resp.headers
            or request.accept_encodings['gzip'] <= 0):
        return
    length = resp.content_length
    if length is not None and length < MIN_COMPRESS:
        return
    resp.direct_passthrough = False   # a static file is streamed otherwise; read it
    data = resp.get_data()
    if len(data) < MIN_COMPRESS:
        return
    resp.set_data(gzip.compress(data, 5, mtime=0))
    resp.headers['Content-Encoding'] = 'gzip'


def _revalidate(resp):
    """Content responses are revalidated on every use (no-cache) against a weak ETag of their body, generation and
    suppression version, so a revalidation after a redaction never gets a 304 for what must disappear (design,
    section 10). Weak, because compression gives one content two encodings. Redirects and 410s are revalidated too
    (a cached redirect or 410 must not outlive a change); 503s are not stored. Static files and responses that set
    their own caching keep theirs."""
    if request.endpoint == 'static' or 'Cache-Control' in resp.headers:
        return
    if resp.status_code in (301, 308, 410):
        resp.headers['Cache-Control'] = 'no-cache'
        return
    if resp.status_code == 503:
        resp.headers['Cache-Control'] = 'no-store'
        return
    if (request.method not in ('GET', 'HEAD') or resp.status_code != 200 or resp.direct_passthrough
            or resp.is_streamed or 'ETag' in resp.headers or resp.headers.get('Content-Encoding')):
        return
    from app.site import site
    s = site()
    h = hashlib.sha256(resp.get_data())
    h.update(f'\0{s.generation if s else ""}\0{s.suppression.version if s and s.suppression else ""}'.encode())
    resp.headers['Cache-Control'] = 'no-cache'
    resp.set_etag(h.hexdigest()[:32], weak=True)
    resp.make_conditional(request)


@app.after_request
def _finish(resp):
    for name, value in SECURITY_HEADERS.items():
        resp.headers.setdefault(name, value)
    if _is_https():
        resp.headers.setdefault('Strict-Transport-Security', 'max-age=31536000')
    if request.endpoint == 'static' and resp.status_code in (200, 304):
        v = request.args.get('v')
        if v and v == static_version((request.view_args or {}).get('filename', '')):
            resp.headers['Cache-Control'] = IMMUTABLE
    _revalidate(resp)
    _compress(resp)
    return resp


def deployed_commit(path=os.path.join(os.path.dirname(__file__), 'content', '.commit')):
    """The commit this deploy was built from (the deploy job writes the file), or None on a local run."""
    try:
        with open(path, encoding='ascii') as f:
            commit = f.read().strip()
        return commit if len(commit) == 40 and all(c in '0123456789abcdef' for c in commit) else None
    except (OSError, ValueError):
        return None


COMMIT = deployed_commit()


def _store_status():
    from app import reconcile
    return None if reconcile.state['status'] == 'off' else reconcile.status()


def _warehouse_status():
    from app import warehouse_load
    try:
        return warehouse_load.status()
    except Exception:   # noqa: BLE001 - the deploy job's check must answer whatever happens here
        return {'configured': None}


@app.route('/api/version')
def version():
    """Which commit the site runs. The deploy job reads it to skip deploys that change nothing the site
    serves (tools/deploy_needed.py); it also answers "is my change live yet?". `warehouse` is this process's
    warehouse load (app/warehouse_load.py, status)."""
    from app.site import site
    s = site()
    ids = s.identities if s else {}
    from app.startup import state
    return jsonify({'commit': COMMIT, 'content_state': ids.get('content_state'),
                    'build_identity': ids.get('build_identity'), 'generation': s.generation if s else None,
                    'suppression': s.suppression.version if s and s.suppression else None,
                    'startup': state['status'], 'store': _store_status(),
                    'warehouse': _warehouse_status()})


def _wants_json():
    return request.path.startswith('/api/') or request.path == '/mcp'


@app.errorhandler(404)
def _not_found(e):
    if _wants_json():
        return jsonify({'error': 'not found'}), 404
    # The last part of the address as words, offered as a search: /wiki/page-rank -> "page rank".
    words = request.path.rstrip('/').rsplit('/', 1)[-1].replace('-', ' ').replace('_', ' ').strip()[:100]
    return render_template('error.html', code=404, title='Page not found',
                           message='There is no page at this address. It may have been renamed or removed.',
                           q=words), 404


@app.errorhandler(Exception)
def _server_error(e):
    if isinstance(e, HTTPException):
        return e
    app.logger.exception('unhandled error on %s', request.path)
    if _wants_json():
        return jsonify({'error': 'server error'}), 500
    return render_template('error.html', code=500, title='Something went wrong',
                           message='The page could not be shown because of an error on our side. '
                                   'Please try again in a moment.', q=''), 500
