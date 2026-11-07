"""Watch one page for changes to one part of it.

Local only; not deployed. Requires requests and beautifulsoup4.

    python monitor.py URL [CSS_SELECTOR] [STATE_FILE]

Each run fetches the page once, sending the validators saved from the last run,
and reports whether the selected part of the page has changed. Schedule it with
cron or Task Scheduler rather than looping. Only monitor sites whose terms allow it.
"""
import hashlib, json, sys, time
from pathlib import Path
from urllib.parse import urljoin, urlsplit
from urllib.robotparser import RobotFileParser

import requests
from bs4 import BeautifulSoup

AGENT = "omnipedia-monitor/0.1 (+https://omnipedia.tech)"


def allowed(url):
    rp = RobotFileParser()
    r = requests.get(urljoin(url, "/robots.txt"), headers={"User-Agent": AGENT}, timeout=10)
    if r.status_code >= 500:
        return False  # server error: treat the whole site as disallowed for now
    rp.parse(r.text.splitlines() if r.status_code == 200 else [])
    return rp.can_fetch(AGENT, url)


def check(url, selector=None, state_file="monitor_state.json"):
    path = Path(state_file)
    state = json.loads(path.read_text()) if path.exists() else {}
    old = state.get(url, {})
    if not allowed(url):
        return "disallowed by robots.txt"

    headers = {"User-Agent": AGENT}
    if "etag" in old: headers["If-None-Match"] = old["etag"]
    if "last_modified" in old: headers["If-Modified-Since"] = old["last_modified"]
    r = requests.get(url, headers=headers, timeout=20)
    if r.status_code == 304:
        return "not modified (304)"
    r.raise_for_status()

    soup = BeautifulSoup(r.text, "html.parser")
    part = soup.select_one(selector) if selector else soup.body or soup
    if part is None:
        return f"selector {selector!r} matched nothing; the page layout may have changed"
    text = " ".join(part.get_text(" ").split())
    digest = hashlib.sha256(text.encode()).hexdigest()

    new = {"digest": digest, "checked": time.strftime("%Y-%m-%dT%H:%M:%S"), "text": text[:2000]}
    if "ETag" in r.headers: new["etag"] = r.headers["ETag"]
    if "Last-Modified" in r.headers: new["last_modified"] = r.headers["Last-Modified"]
    state[url] = new
    path.write_text(json.dumps(state, indent=1))

    if "digest" not in old:
        return "first check, baseline saved"
    if old["digest"] == digest:
        return "fetched (200), selected content unchanged"
    return f"CHANGED: was {old['text'][:80]!r}, now {text[:80]!r}"


if __name__ == "__main__":
    args = sys.argv[1:]
    print(check(*args))
