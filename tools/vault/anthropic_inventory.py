"""Build an inventory of the vault's Anthropic folder (Research, System Cards, Constitution).

Writes Inventory.md and inventory.csv into that folder and matches each document to its
library note (by source URL, slug, or month and title). Writes only those two files.

    python tools/vault/anthropic_inventory.py
"""
import csv, re, pathlib, difflib, datetime

from vault_paths import REPO_ROOT as REPO, ANTHROPIC_DIR as ROOT

LIB = REPO / 'app' / 'content' / 'library'
COLLECTION = LIB / 'anthropic-research.md'
LEDGER = REPO / 'docs' / 'review-ledger.tsv'

FM = re.compile(r'^---\s*\n(.*?)\n---\s*\n', re.S)


def frontmatter(text):
    m = FM.match(text)
    out = {}
    if not m:
        return out, text
    for line in m.group(1).splitlines():
        k, sep, v = line.partition(':')
        if sep and not line.startswith((' ', '-')):
            out[k.strip()] = v.strip().strip('"').strip("'")
    return out, text[m.end():]


def norm_url(u):
    u = (u or '').strip().lower()
    u = re.sub(r'^https?://(www\.)?', '', u)
    u = u.split('#')[0].split('?')[0].rstrip('/')
    return u


def norm_title(t):
    return re.sub(r'[^a-z0-9]+', ' ', (t or '').lower()).strip()


# --- library notes ---------------------------------------------------------
lib = []
for p in LIB.glob('*.md'):
    fm, _ = frontmatter(p.read_text(encoding='utf-8'))
    lib.append({'slug': p.stem, 'title': fm.get('title', ''), 'date': fm.get('date', ''),
                'source': fm.get('source', ''), 'type': fm.get('type', '')})
by_url = {}
for n in lib:
    if n['source']:
        by_url.setdefault(norm_url(n['source']), []).append(n)
collection_text = COLLECTION.read_text(encoding='utf-8')
listed = set(re.findall(r'\[\[([a-z0-9-]+)', collection_text))
reviewed = {}
for row in csv.reader(LEDGER.open(encoding='utf-8'), delimiter='\t'):
    if len(row) > 5 and row[0] != 'date':
        reviewed.setdefault(row[1], []).append(row[2])


slugs = {n['slug'] for n in lib}


def slugify(t):
    return re.sub(r'[^a-z0-9]+', '-', t.lower().replace("'", '').replace('’', '')).strip('-')


def match_note(source, date, title):
    hits = by_url.get(norm_url(source), []) if source else []
    if hits:
        return hits[0]['slug'], 'url'
    if slugify(title) in slugs:
        return slugify(title), 'slug'
    nt = norm_title(title)
    best, score = None, 0.0
    for n in lib:
        if not date or not n['date']:
            continue
        months = lambda d: int(d[:4]) * 12 + int(d[5:7])
        if abs(months(n['date']) - months(date)) > 1:   # vault folders sometimes carry only a month
            continue
        s = difflib.SequenceMatcher(None, nt, norm_title(n['title'])).ratio()
        if s > score:
            best, score = n, s
    if best and score >= 0.6:
        return best['slug'], f'title {score:.2f}'
    return '', ''


# Vault card file stem -> library slug (names differ between generations of cards).
CARD_SLUGS = {
    'Claude 2': 'claude-2-model-card',
    'Claude 3': 'claude-3-model-card',
    'Claude Sonnet 3.5': 'claude-3-5-sonnet-model-card-addendum',
    'Claude Haiku 3.5 and Sonnet 3.5 (new)': 'claude-3-5-haiku-and-upgraded-sonnet-model-card-addendum',
    'Claude Sonnet 3.7': 'claude-3-7-sonnet-system-card',
    'Claude Sonnet 4 and Opus 4': 'claude-opus-4-and-sonnet-4-system-card',
    'Claude Opus 4.1': 'claude-opus-4-1-system-card-addendum',
    'Mythos Preview': 'claude-mythos-preview-system-card',
}


def card_slug(stem):
    s = CARD_SLUGS.get(stem) or slugify(stem) + '-system-card'
    return (s, 'known') if s in slugs else ('', '')


def words(text):
    return len(re.findall(r'\w+', text))


rows = []

# --- Research --------------------------------------------------------------
for d in sorted((ROOT / 'Research').iterdir()):
    if not d.is_dir():
        continue
    m = re.match(r'(\d{4}-\d{2}(?:-\d{2})?) (.*)', d.name)
    date, ftitle = (m.group(1), m.group(2)) if m else ('', d.name)
    files = [f for f in d.rglob('*') if f.is_file()]
    main = d / f'{d.name}.md'
    if not main.exists():
        mds = [f for f in d.glob('*.md') if f.name != 'Questions.md']
        main = mds[0] if mds else None
    fm, body = ({}, '')
    if main:
        fm, body = frontmatter(main.read_text(encoding='utf-8', errors='replace'))
    title = fm.get('title') or ftitle
    source = fm.get('source', '')
    slug, how = match_note(source, date, title)
    ext = lambda e: sum(1 for f in files if f.suffix.lower() == e)
    rows.append({
        'section': 'Research', 'date': date, 'title': title,
        'category': fm.get('category', ''), 'source': source,
        'clipped': fm.get('clipped', ''),
        'main_words': words(body) if main else 0,
        'pdf': ext('.pdf'), 'arxiv_source': ext('.gz'), 'images': ext('.png') + ext('.jpg') + ext('.jpeg') + ext('.svg'),
        'html': ext('.html'),
        'missing_interactive': body.count('Interactive feature not available'),
        'questions_md': 'yes' if (d / 'Questions.md').exists() else '',
        'size_mb': round(sum(f.stat().st_size for f in files) / 1e6, 1),
        'library_note': slug, 'match': how,
        'on_collection_page': 'yes' if slug and slug in listed else '',
        'review_passes': ' '.join(reviewed.get(slug, [])),
        'folder': f'Research/{d.name}',
    })

# --- System cards ----------------------------------------------------------
cards = ROOT / 'System Cards'
for md in sorted(cards.glob('*.md')):
    if md.name == 'System Cards.md':
        continue
    fm, body = frontmatter(md.read_text(encoding='utf-8', errors='replace'))
    pdf = md.with_suffix('.pdf')
    title = fm.get('title') or md.stem
    source = fm.get('source', '')
    slug, how = card_slug(md.stem)
    rows.append({
        'section': 'System Cards', 'date': fm.get('date', ''), 'title': md.stem,
        'category': 'System card', 'source': source, 'clipped': fm.get('clipped', ''),
        'main_words': words(body), 'pdf': 1 if pdf.exists() else 0, 'arxiv_source': 0,
        'images': 0, 'html': 0, 'missing_interactive': 0, 'questions_md': '',
        'size_mb': round((md.stat().st_size + (pdf.stat().st_size if pdf.exists() else 0)) / 1e6, 1),
        'library_note': slug, 'match': how,
        'on_collection_page': 'yes' if slug and slug in listed else '',
        'review_passes': ' '.join(reviewed.get(slug, [])),
        'folder': f'System Cards/{md.name}',
    })

# --- Constitution ----------------------------------------------------------
for f in sorted((ROOT / 'Constitution').iterdir()):
    text = f.read_text(encoding='utf-8', errors='replace') if f.suffix == '.md' else ''
    fm, body = frontmatter(text) if text else ({}, '')
    rows.append({
        'section': 'Constitution', 'date': fm.get('date', ''), 'title': f.stem,
        'category': 'Normative document', 'source': fm.get('source', ''), 'clipped': fm.get('clipped', ''),
        'main_words': words(body), 'pdf': 1 if f.suffix == '.pdf' else 0, 'arxiv_source': 0,
        'images': 0, 'html': 0, 'missing_interactive': 0, 'questions_md': '',
        'size_mb': round(f.stat().st_size / 1e6, 1),
        'library_note': 'claudes-constitution', 'match': 'known',
        'on_collection_page': 'yes' if 'claudes-constitution' in listed else '',
        'review_passes': ' '.join(reviewed.get('claudes-constitution', [])),
        'folder': f'Constitution/{f.name}',
    })

# --- write CSV -------------------------------------------------------------
fields = list(rows[0].keys())
with (ROOT / 'inventory.csv').open('w', newline='', encoding='utf-8') as fh:
    w = csv.DictWriter(fh, fieldnames=fields)
    w.writeheader()
    w.writerows(rows)

# --- write Markdown --------------------------------------------------------
def cell(s):
    return str(s).replace('|', '\\|')

res = [r for r in rows if r['section'] == 'Research']
crd = [r for r in rows if r['section'] == 'System Cards']
con = [r for r in rows if r['section'] == 'Constitution']
no_note = [r for r in rows if not r['library_note']]
by_year = {}
for r in res:
    by_year.setdefault(r['date'][:4], []).append(r)
cats = {}
for r in res:
    cats[r['category'] or '(none)'] = cats.get(r['category'] or '(none)', 0) + 1

out = []
out.append('# Inventory of the Anthropic folder\n')
out.append('Generated from the files by `tools/vault/anthropic_inventory.py` on ' + datetime.date.today().isoformat() + '; regenerate rather than edit. '
           'A sortable copy is in `inventory.csv`. "Library note" is the matching page in '
           '`app/content/library/`, found by source URL or, failing that, by month and title '
           '(the Match column says which); "Reviewed" lists the passes recorded in `docs/review-ledger.tsv`. '
           '`Questions.md` files are reflections by earlier Claude sessions, not the owner\'s writing.\n')
out.append('## Summary\n')
out.append(f'- Research folders: {len(res)} ({sum(1 for r in res if r["library_note"])} with a library note, '
           f'{sum(1 for r in res if r["pdf"])} with a PDF, {sum(1 for r in res if r["arxiv_source"])} with arXiv source, '
           f'{sum(1 for r in res if r["questions_md"])} with Questions.md, '
           f'{sum(1 for r in res if r["missing_interactive"])} with interactive figures marked missing).')
out.append(f'- System cards: {len(crd)} ({sum(1 for r in crd if r["pdf"])} with a PDF; '
           f'{sum(1 for r in crd if r["library_note"])} matched to a library note).')
out.append(f'- Constitution: {len(con)} file(s).')
out.append('- Research by year: ' + ', '.join(f'{y}: {len(v)}' for y, v in sorted(by_year.items())) + '.')
out.append('- Research by category: ' + ', '.join(f'{k}: {v}' for k, v in sorted(cats.items(), key=lambda x: -x[1])) + '.')
out.append(f'- Total size: {sum(r["size_mb"] for r in rows):.0f} MB.\n')

if no_note:
    out.append('## Documents with no matching library note\n')
    out.append('Either not written (by choice or not yet) or not matched automatically; check before acting.\n')
    for r in no_note:
        why = ''
        if r['source'] and r['source'].rstrip('/') in collection_text:
            why = ' (listed on the collection page without a note)'
        out.append(f'- {r["section"]}: {r["date"]} {r["title"]}{why}')
    out.append('')

out.append('## Research\n')
out.append('| Date | Title | Category | Library note | Match | Reviewed | Words | PDF | Src | Img | Missing interactive | Q | MB |')
out.append('|---|---|---|---|---|---|---|---|---|---|---|---|---|')
for r in res:
    t = f'[{cell(r["title"])}]({r["source"]})' if r['source'] else cell(r['title'])
    note = f'`{r["library_note"]}`' if r['library_note'] else ''
    out.append(f'| {r["date"]} | {t} | {cell(r["category"])} | {note} | {r["match"]} | {r["review_passes"]} | '
               f'{r["main_words"]} | {r["pdf"] or ""} | {r["arxiv_source"] or ""} | {r["images"] or ""} | '
               f'{r["missing_interactive"] or ""} | {r["questions_md"] and "Q"} | {r["size_mb"]} |')
out.append('\n## System cards\n')
out.append('| Card | Library note | Match | Reviewed | Words | PDF | MB |')
out.append('|---|---|---|---|---|---|---|')
for r in crd:
    note = f'`{r["library_note"]}`' if r['library_note'] else ''
    out.append(f'| {cell(r["title"])} | {note} | {r["match"]} | {r["review_passes"]} | {r["main_words"]} | {r["pdf"] or ""} | {r["size_mb"]} |')
out.append('\n## Constitution\n')
for r in con:
    out.append(f'- `{r["folder"]}`: {r["main_words"]} words, {r["size_mb"]} MB; library note `{r["library_note"]}` '
               f'(reviewed: {r["review_passes"] or "none recorded"}).')
(ROOT / 'Inventory.md').write_text('\n'.join(out) + '\n', encoding='utf-8')
print(len(res), 'research,', len(crd), 'cards,', len(con), 'constitution;', len(no_note), 'without a note')
for r in no_note:
    print('  NO NOTE:', r['section'], r['date'], r['title'])
for r in rows:
    if r['match'].startswith('title'):
        print('  title-match:', r['date'], r['title'][:60], '->', r['library_note'], r['match'])
