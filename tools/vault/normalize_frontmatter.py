"""
tools/vault/normalize_frontmatter.py
---------------------------
Adds a uniform frontmatter schema to every article in
wiki-vault/Anthropic/Research/<folder>/<article>.md.

Existing fields are preserved verbatim. Missing fields are populated from
Research.md where possible (title, category, source) or derived from the
filename (date, year). Fields that can't be computed automatically are
emitted with empty placeholder values so the user can fill them in later.

Canonical field order
---------------------
    source         preserved
    fetched        preserved
    format         preserved
    external       preserved if present (otherwise omitted)
    pdf            preserved if present (otherwise omitted)
    content_hash   preserved if present (otherwise omitted)
    category       from Research.md, else preserved, else ""
    title          from Research.md, else preserved, else from filename
    authors        preserved if present, else []
    year           parsed from date, else preserved
    date           parsed from filename, else preserved
    arxiv          preserved if present, else ""
    organization   preserved if present, else "Anthropic"
    tags           preserved if present, else []

Usage:
    python tools/vault/normalize_frontmatter.py              # apply to all
    python tools/vault/normalize_frontmatter.py --dry-run    # report only
    python tools/vault/normalize_frontmatter.py --limit 3    # first N articles
"""

import argparse
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")

ROOT          = Path(__file__).resolve().parents[2]
RESEARCH_DIR  = ROOT / "wiki-vault" / "Anthropic" / "Research"
INDEX_FILE    = RESEARCH_DIR / "Research.md"


# ── Research.md parsing ──────────────────────────────────────────────────────

def parse_index():
    """Return list of dicts {iso, title, category, url}."""
    text = INDEX_FILE.read_text(encoding="utf-8")
    entries = []
    seen = set()

    for block in re.split(r"\n(?=## \d{4}-\d{2}-\d{2})", text):
        m = re.match(r"## (\d{4}-\d{2}-\d{2}) (.+?)\n", block)
        if not m:
            continue
        iso = m.group(1)

        # The body of each block contains:
        #   <date string>
        #   <category>
        #   <title>
        #   ...
        #   <url line>
        lines = [l for l in block.split("\n")[1:] if l.strip()]
        if len(lines) < 3:
            continue
        category = lines[1].strip()
        title    = lines[2].strip()

        url_m = re.search(r"(https?://\S+)", block)
        url   = url_m.group(1).rstrip(".,)") if url_m else ""

        key = (iso, title.lower())
        if key in seen:
            continue
        seen.add(key)
        entries.append({
            "iso":      iso,
            "title":    title,
            "category": category,
            "url":      url,
        })

    return entries


# ── Folder / file matching ───────────────────────────────────────────────────

def _norm(s):
    return re.sub(r"[^a-z0-9]", "", s.lower())


def find_article_file(iso, title):
    """Return the .md file inside the folder matching iso + title."""
    target = _norm(title)
    for folder in RESEARCH_DIR.iterdir():
        if not folder.is_dir() or not folder.name.startswith(iso):
            continue
        folder_stem = folder.name[len(iso) + 1:]
        if _norm(folder_stem) != target:
            continue
        md_files = list(folder.glob("*.md"))
        if md_files:
            return md_files[0]
    return None


# ── Frontmatter parsing (lenient, hand-rolled) ───────────────────────────────

def parse_frontmatter(text):
    """Return (fields_dict, body_text). fields preserve insertion order."""
    if not text.startswith("---\n"):
        return {}, text
    end = text.find("\n---", 4)
    if end == -1:
        return {}, text

    fm_text = text[4:end]
    # Body starts after "\n---" plus trailing newline
    rest = text[end + 4:]
    if rest.startswith("\n"):
        rest = rest[1:]

    fields = {}
    current_list_key = None

    for raw_line in fm_text.split("\n"):
        # List item under previous key
        m = re.match(r"^\s+-\s+(.*)$", raw_line)
        if m and current_list_key is not None:
            fields[current_list_key].append(m.group(1).strip())
            continue

        # key: value
        m = re.match(r"^([\w-]+):\s*(.*)$", raw_line)
        if m:
            k = m.group(1)
            v = m.group(2).strip()

            if v == "":
                # Could be the start of a list; defer assignment until we see items
                fields[k] = []
                current_list_key = k
            elif v == "[]":
                fields[k] = []
                current_list_key = None
            else:
                # Strip surrounding quotes
                if (v.startswith('"') and v.endswith('"')) or \
                   (v.startswith("'") and v.endswith("'")):
                    v = v[1:-1]
                # Coerce ints
                if v.isdigit():
                    v = int(v)
                fields[k] = v
                current_list_key = None

    # Empty-key-with-no-items: convert any [] that has nothing to []
    return fields, rest


# ── Frontmatter emission ─────────────────────────────────────────────────────

CANONICAL_ORDER = [
    "source",
    "fetched",
    "format",
    "external",
    "pdf",
    "content_hash",
    "category",
    "title",
    "authors",
    "year",
    "date",
    "arxiv",
    "organization",
    "tags",
]

# Fields that may legitimately be absent; omit them when empty
OPTIONAL_WHEN_EMPTY = {"external", "pdf", "content_hash"}

# Fields where strings should always be quoted (titles, arxiv IDs)
ALWAYS_QUOTE = {"title", "arxiv"}


def _quote(s):
    return '"' + s.replace('\\', '\\\\').replace('"', '\\"') + '"'


def _needs_yaml_quotes(s):
    if s == "":
        return True
    # YAML only treats ':' as a key/value separator when followed by whitespace
    # or end of line; URLs like https://... are fine unquoted.
    if re.search(r":\s", s) or s.endswith(":"):
        return True
    if s.startswith(("[", "{", "&", "*", "!", "|", ">", "%", "@", "`", "-", "#", "?")):
        return True
    return False


def emit_field(key, value):
    if isinstance(value, list):
        if len(value) == 0:
            return f"{key}: []"
        lines = [f"{key}:"]
        for item in value:
            item_str = str(item)
            if _needs_yaml_quotes(item_str):
                lines.append(f"  - {_quote(item_str)}")
            else:
                lines.append(f"  - {item_str}")
        return "\n".join(lines)

    if isinstance(value, int):
        return f"{key}: {value}"

    s = str(value)
    if key in ALWAYS_QUOTE:
        return f"{key}: {_quote(s)}"
    if _needs_yaml_quotes(s):
        return f"{key}: {_quote(s)}"
    return f"{key}: {s}"


def build_frontmatter(existing, iso, idx_title, idx_category, idx_url):
    """Compose the merged frontmatter dict (canonical order)."""
    fm = {}

    # Preserve existing fields that the scraper populated
    for k in ("source", "fetched", "format", "external", "pdf", "content_hash"):
        if existing.get(k):
            fm[k] = existing[k]

    # Backfill source from Research.md if absent
    if "source" not in fm and idx_url:
        fm["source"] = idx_url

    fm["category"]     = existing.get("category") or idx_category or ""
    fm["title"]        = existing.get("title") or idx_title or ""
    fm["authors"]      = existing.get("authors") if isinstance(existing.get("authors"), list) else []
    fm["year"]         = existing.get("year") or int(iso[:4])
    fm["date"]         = existing.get("date") or iso
    fm["arxiv"]        = existing.get("arxiv") if isinstance(existing.get("arxiv"), str) else ""
    fm["organization"] = existing.get("organization") or "Anthropic"
    fm["tags"]         = existing.get("tags") if isinstance(existing.get("tags"), list) else []

    return fm


def emit_frontmatter(fm):
    lines = ["---"]
    for key in CANONICAL_ORDER:
        if key not in fm:
            continue
        value = fm[key]
        if key in OPTIONAL_WHEN_EMPTY and not value:
            continue
        lines.append(emit_field(key, value))
    lines.append("---")
    return "\n".join(lines)


# ── Main ─────────────────────────────────────────────────────────────────────

def main():
    p = argparse.ArgumentParser()
    p.add_argument("--dry-run", action="store_true")
    p.add_argument("--limit", type=int)
    args = p.parse_args()

    entries = parse_index()
    print(f"[index] {len(entries)} entries parsed from Research.md")

    processed = missing = errors = 0

    for entry in entries:
        md_path = find_article_file(entry["iso"], entry["title"])
        if not md_path:
            print(f"  [missing-folder] {entry['iso']} {entry['title']!r}")
            missing += 1
            continue

        try:
            text = md_path.read_text(encoding="utf-8")
            existing_fm, body = parse_frontmatter(text)

            new_fm  = build_frontmatter(existing_fm, entry["iso"], entry["title"],
                                        entry["category"], entry["url"])
            new_fmt = emit_frontmatter(new_fm)
            new_txt = new_fmt + "\n" + body

            if new_txt == text:
                print(f"  [unchanged] {md_path.name}")
            elif args.dry_run:
                print(f"  [dry]       {md_path.name}")
            else:
                md_path.write_text(new_txt, encoding="utf-8")
                print(f"  [updated]   {md_path.name}")

            processed += 1
            if args.limit and processed >= args.limit:
                break

        except Exception as e:
            print(f"  [error] {md_path.name}: {e}")
            errors += 1

    print(f"\n  processed : {processed}")
    print(f"  missing   : {missing}")
    print(f"  errors    : {errors}")


if __name__ == "__main__":
    main()
