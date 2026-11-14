"""Draw the target pages for the known-item queries, and check the queries.

Every page on the site is put in one stratum:
  wiki     the course it belongs to (its topic page's course), e.g. wiki:csc-790
  library  the first thread of app/content/library/anthropic-research.md that
           links to it (library:thread:<n>), else its collection
           (library:anthropic-other, library:data-science, ...), else library:other.
The SAMPLE_SIZE targets are allocated to strata in proportion to their size
(largest remainder, at least one each) and drawn at random with SEED. The
tune/held split is then assigned at random within each section (wiki, library),
half and half, with the same seed.

    python tools/search/eval/sample.py            # print the sample (qid, split, section, stratum, slug, title)
    python tools/search/eval/sample.py --dump     # also the summary and headings, for writing queries
    python tools/search/eval/sample.py --check    # check known_items.tsv against the sample and the query rules
    python tools/search/eval/sample.py --split-topical   # (re)assign topical.tsv's split column by SEED

Query rules checked (content words are non-stop tokens, compared by stem):
  - the query is not the title (same set of content words);
  - at most half of the query's content words are title words.
"""
import random
import re
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT))
from app.search import analyze  # noqa: E402
from app.wiki import Wiki  # noqa: E402

SEED = 20261113
SAMPLE_SIZE = 200
HERE = Path(__file__).resolve().parent
_LINK = re.compile(r'\[\[([^\]|]+)(?:\|[^\]]+)?\]\]')


def threads(text):
    """Thread number -> (name, [slugs linked in that section])."""
    out, cur = {}, None
    for line in text.splitlines():
        m = re.match(r'^## Thread: (.+)', line)
        if m:
            cur = len(out) + 1
            out[cur] = (m.group(1).strip(), [])
        elif line.startswith('## '):
            cur = None
        elif cur:
            out[cur][1].extend(s.strip() for s in _LINK.findall(line))
    return out


def strata(pages):
    """slug -> stratum name, and thread number -> thread name."""
    by_slug = {a['slug']: a for a in pages}
    hub = (ROOT / 'app/content/library/anthropic-research.md').read_text(encoding='utf-8')
    th = threads(hub)
    first_thread = {}
    for n in sorted(th):
        for s in th[n][1]:
            first_thread.setdefault(s, n)
    out = {}
    for a in pages:
        if a['section'] == 'wiki':
            course = a.get('course') or by_slug[a['topic']].get('course')
            out[a['slug']] = 'wiki:' + course
        elif a['slug'] in first_thread:
            out[a['slug']] = f"library:thread:{first_thread[a['slug']]:02d}"
        elif a['topic'] == 'anthropic-research':
            out[a['slug']] = 'library:anthropic-other'
        elif a['topic']:
            out[a['slug']] = 'library:' + a['topic']
        else:
            out[a['slug']] = 'library:other'
    return out, {n: name for n, (name, _) in th.items()}


def allocate(sizes, total):
    """Proportional allocation with the largest-remainder rule, at least one per stratum."""
    n = sum(sizes.values())
    quota = {k: total * v / n for k, v in sizes.items()}
    alloc = {k: max(1, int(q)) for k, q in quota.items()}
    for k in sorted(quota, key=lambda k: (-(quota[k] - int(quota[k])), k)):
        if sum(alloc.values()) >= total:
            break
        alloc[k] += 1
    return alloc


def sample(pages=None):
    pages = pages or Wiki().all()
    stratum, names = strata(pages)
    groups = defaultdict(list)
    for slug in sorted(stratum):
        groups[stratum[slug]].append(slug)
    alloc = allocate({k: len(v) for k, v in groups.items()}, SAMPLE_SIZE)
    rng = random.Random(SEED)
    picked = []
    for k in sorted(groups):
        picked += [(k, s) for s in sorted(rng.sample(groups[k], alloc[k]))]
    # split: stratified by section, half and half (an odd one goes to held)
    split = {}
    for section in ('library', 'wiki'):
        slugs = [s for k, s in picked if k.startswith(section + ':')]
        rng.shuffle(slugs)
        for i, s in enumerate(slugs):
            split[s] = 'tune' if i < len(slugs) // 2 else 'held'
    by_slug = {a['slug']: a for a in pages}
    rows = []
    for i, (k, s) in enumerate(picked, 1):
        rows.append({'qid': f'K{i:03d}', 'split': split[s], 'section': by_slug[s]['section'],
                     'stratum': k, 'slug': s, 'title': by_slug[s]['title']})
    return rows, groups, alloc, names, by_slug


def content(text):
    return [t for t in analyze(text)]


def check_query(query, title):
    """Problems with a known-item query for a page with this title ([] if none)."""
    q, t = content(query), set(content(title))
    probs = []
    if not q:
        probs.append('no content words')
        return probs
    if set(q) == t:
        probs.append('query is the title')
    shared = sum(1 for w in q if w in t)
    if shared * 2 > len(q):
        probs.append(f'{shared}/{len(q)} content words from the title')
    return probs


def read_tsv(path):
    lines = [l for l in path.read_text(encoding='utf-8').splitlines() if l.strip() and not l.startswith('#')]
    head = lines[0].split('\t')
    return [dict(zip(head, l.split('\t'))) for l in lines[1:]]


def split_topical(path=None):
    """Assign topical.tsv's split column at random by SEED, half and half within
    each section (an odd one goes to held), and rewrite the file in place."""
    path = path or HERE / 'topical.tsv'
    lines = path.read_text(encoding='utf-8').splitlines()
    comments = [l for l in lines if l.startswith('#')]
    rows = [l.split('\t') for l in lines if l.strip() and not l.startswith('#')]
    head, body = rows[0], rows[1:]
    si, ki = head.index('split'), head.index('section')
    rng = random.Random(SEED)
    for section in sorted({r[ki] for r in body}):
        idx = [i for i, r in enumerate(body) if r[ki] == section]
        rng.shuffle(idx)
        for n, i in enumerate(idx):
            body[i][si] = 'tune' if n < len(idx) // 2 else 'held'
    path.write_text('\n'.join(comments + ['\t'.join(r) for r in [head] + body]) + '\n', encoding='utf-8', newline='\n')
    print(Counter((r[ki], r[si]) for r in body))


def main():
    sys.stdout.reconfigure(encoding='utf-8')
    if '--split-topical' in sys.argv:
        split_topical()
        return
    rows, groups, alloc, names, by_slug = sample()
    if '--check' in sys.argv:
        ki = read_tsv(HERE / 'known_items.tsv')
        want = {r['qid']: r for r in rows}
        bad = 0
        for r in ki:
            w = want.get(r['qid'])
            if not w or any(r[k] != w[k] for k in ('slug', 'split', 'section', 'stratum')):
                print('MISMATCH with sample:', r['qid'], r['slug']); bad += 1
                continue
            for p in check_query(r['query'], w['title']):
                print(f"{r['qid']} {r['slug']}: {p}  [{r['query']!r} / {w['title']!r}]"); bad += 1
        missing = sorted(set(want) - {r['qid'] for r in ki})
        if missing:
            print('no query for:', ' '.join(missing)); bad += 1
        print(f'{len(ki)} queries checked; {bad} problems')
        sys.exit(1 if bad else 0)
    print(f'# seed {SEED}, {SAMPLE_SIZE} targets from {sum(len(v) for v in groups.values())} pages')
    for k in sorted(groups):
        label = names.get(int(k.rsplit(':', 1)[1]), '') if k.startswith('library:thread:') else ''
        print(f'# {k:32s} {len(groups[k]):4d} pages  {alloc[k]:3d} targets  {label}')
    print(Counter((r['section'], r['split']) for r in rows))
    for r in rows:
        print('\t'.join(r[k] for k in ('qid', 'split', 'section', 'stratum', 'slug', 'title')))
        if '--dump' in sys.argv:
            a = by_slug[r['slug']]
            heads = [l.lstrip('#').strip() for l in a['body'].splitlines() if l.startswith('## ')]
            print('    S:', a['summary'])
            print('    H:', ' | '.join(heads))


if __name__ == '__main__':
    main()
