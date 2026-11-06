"""
tools/vault/extract_authors.py
---------------------
Many article bodies already contain a line like:

    **Authors:** Bai, Kadavath, Kundu, Askell, ...
    **arXiv:** 2212.08073 — 2022

This script parses those lines and writes the names/ID into the article's
YAML frontmatter (authors:, arxiv:). It does NOT touch the body — the
**Authors:** line stays in place for now (user can clean up later).

Run after normalize_frontmatter.py.

Usage:
    python tools/vault/extract_authors.py             # apply
    python tools/vault/extract_authors.py --dry-run   # report only
"""

import argparse
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT         = Path(__file__).resolve().parents[2]
RESEARCH_DIR = ROOT / "wiki-vault" / "Anthropic" / "Research"


AUTHOR_LINE_RE = re.compile(r"\*\*Authors[:\*]+\s*([^\n*]+)")
ARXIV_LINE_RE  = re.compile(r"\*\*arXiv[:\*]+\s*([\d.]+)")


def parse_authors(line):
    """Return list of author last names from a comma-separated string."""
    # Drop trailing parenthetical like "(Anthropic)"
    line = re.sub(r"\s*\([^)]*\)\s*", "", line).strip()
    # Split on commas, strip each, drop empties
    names = [n.strip() for n in line.split(",")]
    return [n for n in names if n]


def update_frontmatter(text, authors=None, arxiv=None):
    """Replace the `authors:` and/or `arxiv:` entries in the YAML frontmatter."""
    if not text.startswith("---\n"):
        return text, False
    end = text.find("\n---", 4)
    if end == -1:
        return text, False

    fm_block = text[4:end]
    rest     = text[end:]
    changed  = False

    if authors:
        # Replace `authors: []` or empty `authors:` block
        new_authors_block = "authors:\n" + "\n".join(f"  - {a}" for a in authors)
        # Match either `authors: []` or `authors:` followed by indented list lines
        m = re.search(r"^authors:\s*(\[\])?\s*$(?:\n  -.*$)*", fm_block, re.MULTILINE)
        if m:
            fm_block = fm_block[:m.start()] + new_authors_block + fm_block[m.end():]
            changed = True

    if arxiv:
        m = re.search(r'^arxiv:\s*"?[^"\n]*"?\s*$', fm_block, re.MULTILINE)
        new_line = f'arxiv: "{arxiv}"'
        if m and m.group(0).strip() != new_line:
            fm_block = fm_block[:m.start()] + new_line + fm_block[m.end():]
            changed = True

    return "---\n" + fm_block + rest, changed


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dry-run", action="store_true")
    args = p.parse_args()

    updated = skipped = no_authors = 0

    for folder in sorted(RESEARCH_DIR.iterdir()):
        if not folder.is_dir():
            continue
        md_files = list(folder.glob("*.md"))
        if not md_files:
            continue
        path = md_files[0]
        text = path.read_text(encoding="utf-8")

        am = AUTHOR_LINE_RE.search(text)
        xm = ARXIV_LINE_RE.search(text)

        if not am and not xm:
            no_authors += 1
            continue

        authors = parse_authors(am.group(1)) if am else None
        arxiv_id = xm.group(1) if xm else None

        new_text, changed = update_frontmatter(text, authors=authors, arxiv=arxiv_id)

        if not changed:
            skipped += 1
            continue

        label_parts = []
        if authors:
            label_parts.append(f"{len(authors)} authors")
        if arxiv_id:
            label_parts.append(f"arxiv:{arxiv_id}")
        label = ", ".join(label_parts)

        if args.dry_run:
            print(f"  [dry] {path.name}  ({label})")
        else:
            path.write_text(new_text, encoding="utf-8")
            print(f"  [ok]  {path.name}  ({label})")

        updated += 1

    print(f"\n  updated         : {updated}")
    print(f"  no-author-line  : {no_authors}")
    print(f"  unchanged       : {skipped}")


if __name__ == "__main__":
    main()
