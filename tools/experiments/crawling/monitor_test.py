"""Checks of monitor.check against a local test server (127.0.0.1 only). Requires requests and beautifulsoup4.

The server serves robots.txt (allows all) and test pages, sends a strong ETag (SHA-256 of the body) and answers
a matching If-None-Match with 304. Part 1 is the five-run test in /library/monitoring-websites: a page with a
timestamp and a #price element whose timestamp, price and markup change in turn. Part 2 checks three cases from
the page's section on what a fingerprint of one element misses: an element sent empty and filled by a script, and
whitespace changes (runs and ends collapsed; a space inside a word is a change).

Run:  python monitor_test.py
"""
import hashlib, os, sys, tempfile, threading
from http.server import BaseHTTPRequestHandler, HTTPServer
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import monitor

PAGE = {'stamp': '2026-12-21 09:00', 'price': '20 dollars', 'markup': 'id'}
EXTRA = {}  # path -> html for part 2
COUNT = {'robots': 0, 'page': 0, '304': 0, 'bytes': 0}

def body(path):
    if path in EXTRA:
        return EXTRA[path].encode()
    attr = 'id="price"' if PAGE['markup'] == 'id' else 'class="cost"'
    return (f'<html><body><p class="stamp">Generated {PAGE["stamp"]}</p>'
            f'<p>Price: <span {attr}>{PAGE["price"]}</span></p></body></html>').encode()

class H(BaseHTTPRequestHandler):
    def log_message(self, *a): pass
    def do_GET(self):
        if self.path == '/robots.txt':
            COUNT['robots'] += 1
            b = b'User-agent: *\nAllow: /\n'
            self.send_response(200); self.send_header('Content-Type', 'text/plain')
            self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b); return
        COUNT['page'] += 1
        b = body(self.path); tag = '"' + hashlib.sha256(b).hexdigest()[:16] + '"'
        if self.headers.get('If-None-Match') == tag:
            COUNT['304'] += 1
            self.send_response(304); self.send_header('ETag', tag); self.end_headers(); return
        COUNT['bytes'] += len(b)
        self.send_response(200); self.send_header('Content-Type', 'text/html'); self.send_header('ETag', tag)
        self.send_header('Content-Length', str(len(b))); self.end_headers(); self.wfile.write(b)

srv = HTTPServer(('127.0.0.1', 0), H)
threading.Thread(target=srv.serve_forever, daemon=True).start()
base = f'http://127.0.0.1:{srv.server_port}'
url = base + '/item'
state = os.path.join(tempfile.mkdtemp(), 'state.json')

# ---- Part 1: the five-run test
steps = [('first visit', None),
         ('nothing', None),
         ('a timestamp elsewhere on the page changed', lambda: PAGE.update(stamp='2026-12-21 10:00')),
         ('the price changed from 20 to 18 dollars', lambda: PAGE.update(price='18 dollars')),
         ('the markup changed; #price no longer exists', lambda: PAGE.update(markup='class'))]
results = []
for i, (what, act) in enumerate(steps, 1):
    if act: act()
    r = monitor.check(url, '#price', state)
    results.append(r)
    print(f'run {i}: {what}: {r}')
print(COUNT)
assert results[0] == 'first check, baseline saved'
assert results[1] == 'not modified (304)'
assert results[2] == 'fetched (200), selected content unchanged'
assert results[3] == "CHANGED: was '20 dollars', now '18 dollars'"
assert results[4].startswith("selector '#price' matched nothing")
assert COUNT['robots'] == 5 and COUNT['page'] == 5 and COUNT['304'] == 1

# ---- Part 2: blind spots of a fingerprint of one element
def two_checks(path, first, second):
    """Serve `first`, check, serve `second`, check; return both results."""
    EXTRA[path] = first
    r1 = monitor.check(base + path, '#price', state)
    EXTRA[path] = second
    r2 = monitor.check(base + path, '#price', state)
    return r1, r2

page = lambda inner, extra='': f'<html><body>{extra}<p>Price: <span id="price">{inner}</span></p></body></html>'
script = lambda v: f"<script>document.getElementById('price').textContent = '{v}';</script>"

# (a) the server sends the element empty and a script fills it; the price in the script changes from 20 to 18
r = two_checks('/scripted', page('', script('20 dollars')), page('', script('18 dollars')))
import json
saved = json.loads(open(state).read())[base + '/scripted']['text']
print(f'empty element filled by a script, price 20 -> 18 in the script: {r[0]} / {r[1]}; saved text {saved!r}')
assert r == ('first check, baseline saved', 'fetched (200), selected content unchanged') and saved == ''

# (b) runs of whitespace and spaces at the ends: not a change
r = two_checks('/spaces', page('20 dollars'), page('\n   20 \n\t dollars  '))
print(f'extra whitespace beside existing whitespace and at the ends: {r[1]}')
assert r[1] == 'fetched (200), selected content unchanged'

# (c) a space added inside a word: a change
r = two_checks('/inword', page('20dollars'), page('20 dollars'))
print(f'space added inside a word: {r[1]}')
assert r[1] == "CHANGED: was '20dollars', now '20 dollars'"
srv.shutdown()
print('all asserts passed')
