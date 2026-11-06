"""
tools/vault/scrape_anthropic.py
----------------------
Populates wiki-vault/_notes/Anthropic/Research/*.md files by fetching content from
the URLs listed in wiki-vault/_notes/Anthropic/Anthropic.md.

Usage:
    python tools/vault/scrape_anthropic.py                  # fetch all empty files
    python tools/vault/scrape_anthropic.py --limit 3        # fetch only 3 (testing)
    python tools/vault/scrape_anthropic.py --slug attention # only URLs containing 'attention'
    python tools/vault/scrape_anthropic.py --refresh        # re-fetch files even if already populated
    python tools/vault/scrape_anthropic.py --dry-run        # show plan, don't fetch
    python tools/vault/scrape_anthropic.py --check-updates  # re-fetch and report hash diffs

Requirements: requests, beautifulsoup4, markdownify
"""

import argparse
import hashlib
import re
import sys
import time
from datetime import datetime
from pathlib import Path

import requests
from bs4 import BeautifulSoup
from markdownify import markdownify as html_to_md

# Make stdout safe for unicode output on Windows consoles (cp1252 default)
try:
    sys.stdout.reconfigure(encoding="utf-8", errors="replace")
except Exception:
    pass

# ── Configuration ────────────────────────────────────────────────────────────

ROOT          = Path(__file__).resolve().parents[2]
from vault_paths import ANTHROPIC_DIR as VAULT_ROOT, RESEARCH_DIR  # noqa: E402
INDEX_FILE    = RESEARCH_DIR / "Research.md"

USER_AGENT = (
    "omnipedia-vault-scraper/1.0 "
    "(personal wiki; contact: owner@example.com)"
)
REQUEST_DELAY  = 1.5   # seconds between requests
REQUEST_TIMEOUT = 30


# ── Index parsing ────────────────────────────────────────────────────────────

def parse_index():
    """Return list of (iso_date, title, url) tuples from Anthropic.md."""
    text = INDEX_FILE.read_text(encoding="utf-8")
    entries, seen = [], set()

    # Split into blocks at every '## YYYY-MM-DD' heading
    for block in re.split(r"\n(?=## \d{4}-\d{2}-\d{2})", text):
        m = re.match(r"## (\d{4}-\d{2}-\d{2}) (.+?)\n", block)
        if not m:
            continue
        iso, title = m.group(1), m.group(2).strip()

        url_m = re.search(r"(https?://\S+)", block)
        if not url_m:
            continue                # skip the duplicate "Article text" block
        url = url_m.group(1).rstrip(".,)")

        key = (iso, title)
        if key in seen:
            continue
        seen.add(key)
        entries.append((iso, title, url))

    return entries


# ── Filename matching ────────────────────────────────────────────────────────

INVALID_FS_CHARS = re.compile(r'[:\*\?"<>|/\\]')

def expected_filename(iso, title):
    cleaned = INVALID_FS_CHARS.sub("", title)
    cleaned = re.sub(r"\s+", " ", cleaned).strip()
    return f"{iso} {cleaned}.md"


def normalize(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def find_file(iso, title):
    """Find the markdown file in Research/ matching this entry."""
    direct = RESEARCH_DIR / expected_filename(iso, title)
    if direct.exists():
        return direct

    target = normalize(title)
    for f in RESEARCH_DIR.glob(f"{iso}*.md"):
        actual = normalize(f.stem[len(iso) + 1:])    # strip "YYYY-MM-DD "
        if actual == target:
            return f
    return None


# ── Fetching and extraction ──────────────────────────────────────────────────

def fetch(url):
    headers = {"User-Agent": USER_AGENT}
    return requests.get(url, headers=headers, timeout=REQUEST_TIMEOUT, allow_redirects=True)


RELATED_HEADINGS = re.compile(
    r"^(related (content|research|posts|articles)|more to explore|see also|further reading)$",
    re.I,
)

def strip_related_sections(article):
    """Remove 'Related content' style sidebars (heading + all following siblings)."""
    for heading_level in ("h2", "h3", "h4"):
        for h in article.find_all(heading_level):
            text = h.get_text(strip=True)
            if RELATED_HEADINGS.match(text):
                sibling = h.find_next_sibling()
                while sibling:
                    next_sib = sibling.find_next_sibling()
                    sibling.decompose()
                    sibling = next_sib
                h.decompose()
                return  # only one such block expected at end


def extract_article(soup):
    """Return the BeautifulSoup tag holding the main article body."""
    # Strip noise
    for tag in soup(["script", "style", "noscript", "nav", "footer", "header"]):
        tag.decompose()

    candidates = [
        soup.find("article"),
        soup.find("main"),
        soup.find(class_=re.compile(r"^(post|article|content|entry)", re.I)),
        soup.find(id=re.compile(r"^(post|article|content|main)", re.I)),
    ]
    article = next((c for c in candidates if c), None) or soup.body or soup
    strip_related_sections(article)
    return article


def find_pdf_link(article, base_url):
    for a in article.find_all("a", href=True):
        href = a["href"].strip()
        if href.lower().endswith(".pdf"):
            if href.startswith("/"):
                m = re.match(r"(https?://[^/]+)", base_url)
                if m:
                    href = m.group(1) + href
            return href
    return None


def detect_format(response, soup, article=None):
    """Classify article format. Returns (format_label, external_url_or_None)."""
    final_url = response.url.lower()
    if "transformer-circuits.pub" in final_url:
        return "distill-external", response.url
    if soup.find(class_=re.compile(r"distill", re.I)):
        return "distill-style", None
    if article is not None:
        for a in article.find_all("a", href=True):
            if "transformer-circuits.pub" in a["href"]:
                return "distill-external", a["href"]
    return "blog", None


def strip_duplicate_title(md, title):
    """If body starts with an H1 matching the article title, remove it."""
    title_norm = re.sub(r"[^a-z0-9]", "", title.lower())
    lines = md.split("\n")
    for i, line in enumerate(lines[:6]):
        m = re.match(r"^#\s+(.+?)\s*$", line)
        if m:
            line_norm = re.sub(r"[^a-z0-9]", "", m.group(1).lower())
            if line_norm == title_norm:
                del lines[i]
                if i < len(lines) and not lines[i].strip():
                    del lines[i]
                return "\n".join(lines)
    return md


RELATED_CARD_PATTERN = re.compile(
    r"\[Read more\]\(/(?:research|news|topics|features)/[^)]+\)",
    re.IGNORECASE,
)

def strip_trailing_related_cards(md):
    """Trim trailing 'Read more' card sections (Anthropic related-content sidebars)."""
    lines = md.split("\n")
    for i, line in enumerate(lines):
        if RELATED_CARD_PATTERN.search(line):
            for j in range(i - 1, max(i - 8, -1), -1):
                if re.match(r"^#{2,4}\s", lines[j]):
                    return "\n".join(lines[:j]).rstrip()
            return "\n".join(lines[:i]).rstrip()
    return md


def clean_markdown(md):
    md = re.sub(r"\xa0", " ", md)                  # non-breaking space -> space
    md = re.sub(r"[ \t]+\n", "\n", md)             # trailing whitespace
    md = re.sub(r"\n{3,}", "\n\n", md)             # collapse blank-line runs
    md = strip_trailing_related_cards(md)
    return md.strip()


# ── Writing ──────────────────────────────────────────────────────────────────

def write_file(file_path, iso, title, url, body_md, pdf_url, fmt, prev_hash=None):
    content_hash = hashlib.sha256(body_md.encode("utf-8")).hexdigest()[:16]
    today = datetime.now().strftime("%Y-%m-%d")

    fm = ["---", f"source: {url}", f"fetched: {today}",
          f"content_hash: {content_hash}", f"format: {fmt}"]
    if pdf_url:
        fm.append(f"pdf: {pdf_url}")
    fm += ["---", ""]

    output = "\n".join(fm) + f"## {iso} {title}\n\n{body_md}\n"
    file_path.write_text(output, encoding="utf-8")
    return content_hash


def write_distill_stub(file_path, iso, title, url, external_url=None):
    today = datetime.now().strftime("%Y-%m-%d")
    fm_lines = [
        "---",
        f"source: {url}",
        f"fetched: {today}",
        "format: distill-external",
    ]
    if external_url:
        fm_lines.append(f"external: {external_url}")
    fm_lines += ["---", ""]
    fm = "\n".join(fm_lines)

    target = external_url or url
    body = (
        f"## {iso} {title}\n\n"
        f"This article is published as a Distill-style interactive piece at "
        f"[{target}]({target}). It is not well-suited to plain markdown extraction; "
        f"see also the Anthropic landing page at [{url}]({url}).\n"
    )
    file_path.write_text(fm + body, encoding="utf-8")


# ── Main loop ────────────────────────────────────────────────────────────────

def is_populated(file_path):
    """A file is 'populated' once it has frontmatter with 'fetched:'."""
    return "fetched:" in file_path.read_text(encoding="utf-8")[:400]


def existing_hash(file_path):
    text = file_path.read_text(encoding="utf-8")[:400]
    m = re.search(r"^content_hash:\s*(\w+)", text, re.MULTILINE)
    return m.group(1) if m else None


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--limit", type=int, help="Process at most N entries")
    p.add_argument("--slug", help="Only entries whose URL contains this substring")
    p.add_argument("--refresh", action="store_true",
                   help="Re-fetch even files already populated")
    p.add_argument("--check-updates", action="store_true",
                   help="Re-fetch populated files and report when content_hash changes")
    p.add_argument("--dry-run", action="store_true", help="Show plan only")
    args = p.parse_args()

    entries = parse_index()
    print(f"[index] {len(entries)} entries parsed from {INDEX_FILE.name}")

    fetched = skipped = unchanged = changed = missing = errors = 0

    for iso, title, url in entries:
        if args.slug and args.slug not in url:
            continue

        path = find_file(iso, title)
        if not path:
            print(f"  [missing-file] {iso} {title!r}")
            missing += 1
            continue

        already = is_populated(path)
        if already and not args.refresh and not args.check_updates:
            skipped += 1
            continue

        if args.dry_run:
            tag = "[refresh]" if already else "[new]"
            print(f"  {tag} {url}")
            fetched += 1
            if args.limit and fetched >= args.limit:
                break
            continue

        try:
            print(f"  [fetch] {url}")
            response = fetch(url)
            response.raise_for_status()
            soup = BeautifulSoup(response.text, "html.parser")
            article = extract_article(soup)
            fmt, external_url = detect_format(response, soup, article)

            if fmt == "distill-external":
                write_distill_stub(path, iso, title, url, external_url)
                print(f"           ->distill stub ({path.name})"
                      + (f" -> {external_url}" if external_url else ""))
            else:
                pdf = find_pdf_link(article, response.url)
                body = clean_markdown(html_to_md(
                    str(article), heading_style="ATX", bullets="-",
                    code_language=""))
                body = strip_duplicate_title(body, title)
                prev = existing_hash(path) if args.check_updates else None
                new_hash = write_file(path, iso, title, url, body, pdf, fmt)

                if args.check_updates and prev:
                    if prev == new_hash:
                        unchanged += 1
                        print(f"           ->unchanged ({path.name})")
                    else:
                        changed += 1
                        print(f"           ->CHANGED ({prev} -> {new_hash})")
                else:
                    print(f"           ->wrote {path.name}"
                          + (f" [pdf: {pdf}]" if pdf else ""))

            fetched += 1
            time.sleep(REQUEST_DELAY)

        except Exception as e:
            print(f"  [error] {url}: {e}")
            errors += 1

        if args.limit and fetched >= args.limit:
            break

    print()
    print(f"  fetched : {fetched}")
    print(f"  skipped : {skipped}     (already populated)")
    if args.check_updates:
        print(f"  unchanged: {unchanged}")
        print(f"  changed : {changed}")
    print(f"  missing : {missing}    (no matching file in Research/)")
    print(f"  errors  : {errors}")


if __name__ == "__main__":
    main()
