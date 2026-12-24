"""
tools/vault/anthropic_discover.py
---------------------------------
Lists Anthropic publications that are not yet in vault-library/anthropic/. Read-only: it fetches public
index pages and prints what is missing; it writes nothing into the vault.

Where it looks:
  - www.anthropic.com/sitemap.xml: /research/, /engineering/ and /institute/ pages (news only with --news,
    since the vault keeps a selection of news posts);
  - alignment.anthropic.com: the front page and its /reports/, /fellows/ and /training/ sections;
  - transformer-circuits.pub: the front page (posts from 2025 on);
  - www.anthropic.com/system-cards: every card listed;
  - risk reports: Risk Reports and Risk Updates are top-level pages (/aug-2026-risk-report,
    /dec-2026-aird-risk-update, ...) that the sitemap does not list. They are found through the links
    in the vault's own clips and in the pages above, by the pattern RISK_RE. Each one found is listed
    with whether a PDF of it is in the vault.

An item counts as present when a vault note's frontmatter (source, pdf, external) or a library note's
`source:` (app/content/library/) has its URL, or a vault note's title matches the page title. URLs merely mentioned in a note's text do not count.

Usage:
    python tools/vault/anthropic_discover.py            # research, alignment, circuits, cards, risk reports
    python tools/vault/anthropic_discover.py --news     # also news posts
    python tools/vault/anthropic_discover.py --json OUT # also write the list as JSON
"""
import argparse
import html
import json
import re
import sys
from pathlib import Path

import requests

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.path.insert(0, str(Path(__file__).resolve().parent))
from vault_paths import ANTHROPIC_DIR  # noqa: E402

UA = {"User-Agent": "Mozilla/5.0 (research archive script)"}
TIMEOUT = 60
RISK_RE = re.compile(r"https?://(?:www\.)?anthropic\.com/([a-z]{3}-20\d\d-[a-z0-9\-]*risk-(?:report|update)[a-z0-9\-]*)")
THREAT_RE = re.compile(r"https?://(?:www\.)?anthropic\.com/(threat-intelligence-report-[a-z0-9\-]+)")


def norm(u):
    u = u.strip().rstrip("/").replace("http://", "https://").replace("://anthropic.com", "://www.anthropic.com")
    return u.split("#")[0].split("?")[0].lower().replace("/index.html", "")


def squash(s):
    return re.sub(r"[^a-z0-9]", "", html.unescape(s).lower())


def get(url):
    r = requests.get(url, headers=UA, timeout=TIMEOUT, allow_redirects=True)
    if "charset" not in r.headers.get("content-type", "").lower():
        r.encoding = "utf-8"
    return r


def vault_state():
    urls, titles, texts = set(), set(), []
    for p in ANTHROPIC_DIR.rglob("*.md"):
        t = p.read_text(encoding="utf-8", errors="replace")
        texts.append(t)
        head = t[:2500]
        for u in re.findall(r"^(?:source|pdf|external):\s*(\S+)", head, re.M):
            urls.add(norm(u))
        m = re.search(r'^title:\s*"?(.+?)"?\s*$', head, re.M)
        if m:
            titles.add(squash(m.group(1)))
        titles.add(squash(re.sub(r"^\d{4}-\d{2}-\d{2} ", "", p.stem)))
    library = Path(__file__).resolve().parents[2] / "app" / "content" / "library"
    for p in library.glob("*.md"):
        for u in re.findall(r"^source:\s*(\S+)", p.read_text(encoding="utf-8", errors="replace")[:2000], re.M):
            urls.add(norm(u))
    pdfs = {squash(p.stem) for p in ANTHROPIC_DIR.rglob("*.pdf")}
    return urls, titles, "\n".join(texts), pdfs


def candidates(news):
    out = set()
    sm = get("https://www.anthropic.com/sitemap.xml").text
    kinds = "research|engineering|institute" + ("|news" if news else "")
    out |= set(re.findall(rf"<loc>(https://www\.anthropic\.com/(?:{kinds})/[a-z0-9\-]+)/?</loc>", sm))
    for sec in ["", "reports/", "fellows/", "training/"]:
        base = f"https://alignment.anthropic.com/{sec}"
        for h in re.findall(r'href="([^"#]+)"', get(base).text):
            if h.startswith(("/assets", "/anthropic-serve", "http")) or h in ("/", "/fellows/", "/reports/", "/training/"):
                continue
            u = "https://alignment.anthropic.com" + h if h.startswith("/") else base + h
            if re.search(r"/(20\d\d|reports|training)/", u):
                out.add(u)
    tc = get("https://transformer-circuits.pub/").text
    out |= {"https://transformer-circuits.pub/" + h.lstrip("/") for h in re.findall(r'href="(/?20(?:2[5-9])/[^"#]+)"', tc)}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--news", action="store_true")
    ap.add_argument("--json")
    a = ap.parse_args()
    urls, titles, alltext, pdfs = vault_state()
    missing = []

    for u in sorted(candidates(a.news)):
        if norm(u) in urls:
            continue
        r = get(u)
        m = re.search(r"<title>(.*?)</title>", r.text, re.S)
        title = html.unescape(m.group(1)).split(" \\ ")[0].split(" | ")[0].strip() if m else "?"
        if squash(title) in titles or norm(r.url) in urls:
            continue
        missing.append({"kind": "page", "url": u, "title": title})

    cards = get("https://www.anthropic.com/system-cards")
    rows = re.findall(r'href="([^"]+)"[^>]*>\s*Read system card', cards.text)
    table = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", cards.text))
    table = table.split("Model Date System card", 1)[-1]
    names = re.findall(r"(Claude [A-Za-z0-9 .()&]+?|Mythos Preview)\s+(?:January|February|March|April|May|June|July|August|"
                       r"September|October|November|December) 20\d\d\s+Read system card",
                       table)
    names = [re.sub(r"\s+", " ", n).strip() for n in names]
    for name in names:
        if squash(name) not in pdfs and squash(name) not in titles:
            missing.append({"kind": "system card", "url": "https://www.anthropic.com/system-cards", "title": name})

    risk = set(RISK_RE.findall(alltext)) | set(RISK_RE.findall(get("https://www.anthropic.com/research").text))
    for slug in sorted(risk):
        words = slug.split("-")
        label = squash(" ".join(words))
        have = any(label[:12] in p or squash(slug.replace("-", " ")) in p for p in pdfs)
        month = {"jan": "january", "feb": "february", "mar": "march", "apr": "april", "may": "may", "jun": "june", "jul": "july",
                 "aug": "august", "sep": "september", "oct": "october", "nov": "november", "dec": "december"}.get(words[0], words[0])
        have = have or any(p.startswith(squash(month + words[1])) and "risk" in p for p in pdfs)
        print(f"risk document {'in vault ' if have else 'MISSING  '} https://www.anthropic.com/{slug}")
        if not have:
            missing.append({"kind": "risk document", "url": f"https://www.anthropic.com/{slug}", "title": slug})

    threat = set(THREAT_RE.findall(alltext)) | set(THREAT_RE.findall(get("https://www.anthropic.com/threat-intelligence").text))
    for slug in sorted(threat):
        have = norm(f"https://www.anthropic.com/{slug}") in urls
        print(f"threat report {'in vault ' if have else 'MISSING  '} https://www.anthropic.com/{slug}")
        if not have:
            missing.append({"kind": "threat report", "url": f"https://www.anthropic.com/{slug}", "title": slug})

    print(f"\n{len(missing)} missing ({len(rows)} system cards listed on the index)")
    for m in missing:
        print(f"  {m['kind']:<14} {m['title'][:70]}  {m['url']}")
    if a.json:
        Path(a.json).write_text(json.dumps(missing, indent=1), encoding="utf-8")


if __name__ == "__main__":
    main()
