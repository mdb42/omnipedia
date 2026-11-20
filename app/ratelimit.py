"""A per-client request limit on the JSON API and the MCP server, so an assistant calling tools in a loop cannot
slow the site for readers (the site runs one worker). In memory, per process: a sliding window of request times
for each client address. Pages, search pages and static files are not limited. Tests: tools/test_mcp.py.
"""
import time
from collections import deque

from flask import jsonify, request

from app import app

LIMIT = 120            # requests per client per window
WINDOW = 60.0          # seconds
MAX_CLIENTS = 10000    # forget the oldest clients past this many
EXEMPT = {'/api/version'}   # the deploy job's check
_hits = {}


def limited(path):
    return (path.startswith('/api/') or path == '/mcp') and path not in EXEMPT


def client():
    """The client's address. App Service puts it first in X-Forwarded-For, as "ip:port" (IPv6 in brackets)."""
    first = request.headers.get('X-Forwarded-For', '').split(',')[0].strip()
    if first.startswith('['):
        return first[1:].split(']')[0]
    if first.count(':') == 1:
        return first.split(':')[0]
    return first or request.remote_addr or '?'


def check(key, now=None):
    """None if a request from key is allowed now (and records it), else the seconds to wait."""
    now = time.monotonic() if now is None else now
    q = _hits.get(key)
    if q is None:
        if len(_hits) >= MAX_CLIENTS:
            for k in sorted(_hits, key=lambda k: _hits[k][-1] if _hits[k] else 0)[:MAX_CLIENTS // 10]:
                del _hits[k]
        q = _hits[key] = deque()
    while q and q[0] <= now - WINDOW:
        q.popleft()
    if len(q) >= LIMIT:
        return max(1, int(q[0] + WINDOW - now) + 1)
    q.append(now)
    return None


@app.before_request
def _limit():
    if not limited(request.path):
        return None
    wait = check(client())
    if wait is None:
        return None
    resp = jsonify({'error': f'Too many requests: the limit is {LIMIT} a minute. Try again in {wait} s.'})
    resp.status_code = 429
    resp.headers['Retry-After'] = str(wait)
    return resp
