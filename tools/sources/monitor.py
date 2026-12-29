"""Weekly check of the experiment scripts' external data sources (pipeline change 6; docs/design/pipeline.md).

Reads the committed source list `tools/sources/sources.tsv`, sends each row whose `check` is `head` one HEAD request
(or, where a server refuses HEAD, a GET for the first byte, closed at once), and compares what comes back with the
recorded `status`, `etag`, `last_modified` and `content_length`, but only the fields the row's `compare` names (some
sources answer every request with a new date or tag). A `Deprecation` or `Sunset` header is always a problem. It
downloads no file and is never part of a build or deploy.

    python tools/sources/monitor.py            # report: one line per problem, "<host>: <message>"; exit 3 if any
    python tools/sources/monitor.py --update   # write what was observed into the list (after a change is reviewed)

Exit 0 when every source answers as recorded, 3 when a problem was found, 1 when the check itself could not run. The
workflow (`.github/workflows/sources.yml`) opens one issue per host ("Sources: <host>") unless one is open. Tests:
`tools/sources/test_monitor.py`.
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import ssl
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path

LIST = Path(__file__).with_name('sources.tsv')
COLUMNS = ['url', 'check', 'compare', 'status', 'etag', 'last_modified', 'content_length', 'checked',
           'classification', 'licence', 'publisher', 'notes', 'scripts']
OBSERVED = ['status', 'etag', 'last_modified', 'content_length']
USER_AGENT = 'Mozilla/5.0 (research archive script)'
TIMEOUT_S = 30
RETRY_AFTER_S = 10
REFUSES_HEAD = {403, 405, 501}


def _context() -> ssl.SSLContext:
    # certifi's bundle where it is installed: some Windows Pythons lack intermediates the system store would supply.
    try:
        import certifi
        return ssl.create_default_context(cafile=certifi.where())
    except ImportError:
        return ssl.create_default_context()


CONTEXT = _context()


def read_list(path: Path = LIST) -> list[dict]:
    with open(path, encoding='utf-8', newline='') as f:
        rows = list(csv.DictReader(f, delimiter='\t'))
    if rows and list(rows[0].keys()) != COLUMNS:
        raise SystemExit(f'{path}: columns are {list(rows[0].keys())}, expected {COLUMNS}')
    for r in rows:
        if r['check'] not in ('head', 'none'):
            raise SystemExit(f"{path}: check must be head or none, not {r['check']!r} ({r['url']})")
        unknown = set(filter(None, r['compare'].split(','))) - set(OBSERVED)
        if unknown:
            raise SystemExit(f"{path}: unknown compare field(s) {sorted(unknown)} ({r['url']})")
    return rows


def write_list(rows: list[dict], path: Path = LIST) -> None:
    with open(path, 'w', encoding='utf-8', newline='') as f:
        w = csv.DictWriter(f, fieldnames=COLUMNS, delimiter='\t', lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def fetch(url: str) -> dict:
    """What the server says about URL without sending its body: status, the four observed headers, and the
    deprecation headers. Redirects are followed. Raises OSError when no answer came."""
    def ask(method: str) -> tuple[int, object]:
        req = urllib.request.Request(url, method=method, headers={'User-Agent': USER_AGENT})
        if method == 'GET':
            req.add_header('Range', 'bytes=0-0')
        try:
            resp = urllib.request.urlopen(req, timeout=TIMEOUT_S, context=CONTEXT)
        except urllib.error.HTTPError as e:
            return e.code, e.headers
        try:
            if method == 'GET':
                resp.read(1)  # a server that ignores Range would send it all: read one byte and hang up
            return resp.status, resp.headers
        finally:
            resp.close()

    status, headers = ask('HEAD')
    if status in REFUSES_HEAD:
        status, headers = ask('GET')
        if status == 206:
            status = 200
    length = headers.get('Content-Length', '') or ''
    if status == 206 or headers.get('Content-Range'):
        length = (headers.get('Content-Range') or '').rpartition('/')[2]
    return {
        'status': str(status),
        'etag': (headers.get('X-Linked-ETag') or headers.get('ETag') or '').strip(),
        'last_modified': headers.get('Last-Modified', '') or '',
        'content_length': (headers.get('X-Linked-Size') or length).strip(),
        'deprecation': headers.get('Deprecation', '') or '',
        'sunset': headers.get('Sunset', '') or '',
    }


def transient(status: str) -> bool:
    return status == '429' or status.startswith('5')


def host(url: str) -> str:
    return urllib.parse.urlsplit(url).hostname or url


def problems(row: dict, seen: dict | None, error: str | None = None) -> list[str]:
    """The problems with one source, from what was recorded (row) and what came back (seen)."""
    if error is not None:
        return [f"no answer ({error}): {row['url']}"]
    out = []
    if not seen['status'].startswith('2'):
        out.append(f"status {seen['status']} (recorded {row['status'] or 'none'}): {row['url']}")
    for field in filter(None, row['compare'].split(',')):
        if field == 'status' or not seen['status'].startswith('2'):
            continue
        if seen[field] != row[field]:
            out.append(f"{field.replace('_', '-')} {seen[field] or 'none'} (recorded {row[field] or 'none'}): "
                       f"{row['url']}")
    if seen['deprecation']:
        out.append(f"Deprecation header {seen['deprecation']}: {row['url']}")
    if seen['sunset']:
        out.append(f"Sunset header {seen['sunset']}: {row['url']}")
    return out


def check(rows: list[dict], fetcher=fetch, sleep=time.sleep, update: bool = False,
          today: str | None = None) -> list[str]:
    """Problem lines, "<host>: <message> (scripts: ...)", in list order. With update, the rows take what was seen."""
    today = today or dt.date.today().isoformat()
    lines = []
    for row in rows:
        if row['check'] != 'head':
            continue
        seen, error = None, None
        for attempt in (1, 2):
            try:
                seen = fetcher(row['url'])
                if not transient(seen['status']):
                    break
                error, seen = f"status {seen['status']}", None  # rate limited or a server error: not the source's state
                if attempt == 1:
                    sleep(RETRY_AFTER_S)
            except OSError as e:  # URLError, timeouts, resets
                error = type(e).__name__ + (f': {e.reason}' if getattr(e, 'reason', None) else '')
                if isinstance(getattr(e, 'reason', e), ssl.SSLCertVerificationError):
                    break  # a certificate does not get better in ten seconds
                if attempt == 1:
                    sleep(RETRY_AFTER_S)
        found = problems(row, seen, None if seen else error)
        scripts = [s for s in row['scripts'].split(';') if s]
        tail = f" (scripts: {len(scripts)}, e.g. {scripts[0]})" if scripts else ''
        lines += [f"{host(row['url'])}: {p}{tail}" for p in found]
        if update and seen:
            for field in OBSERVED:
                row[field] = seen[field]
            row['checked'] = today
    return lines


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--update', action='store_true', help='write the observed values into the list')
    ap.add_argument('--list', type=Path, default=LIST)
    args = ap.parse_args(argv)
    rows = read_list(args.list)
    lines = check(rows, update=args.update)
    for line in lines:
        print(line)
    if args.update:
        write_list(rows, args.list)
    monitored = sum(r['check'] == 'head' for r in rows)
    print(f'{monitored} sources checked, {len(rows) - monitored} not checkable, {len(lines)} problem(s)',
          file=sys.stderr)
    return 3 if lines else 0


if __name__ == '__main__':
    sys.exit(main())
