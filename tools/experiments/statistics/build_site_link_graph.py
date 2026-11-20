"""Freeze the site's own link graph at one commit, for the library article `markov-chains`.

Standard library only; any Python; needs git (run inside the repository). Writes
data/site-link-graph.json, which markov-chains.py reads, so that the article's numbers do not move
when pages are added later. Run from the repository root:

    python tools/experiments/statistics/build_site_link_graph.py [COMMIT]

COMMIT defaults to cce51f7 (main on 2026-11-19, after the Study Design unit). The pages are the
Markdown files of app/content/wiki and app/content/library at that commit. A page's out-links are the
targets of its [[slug]] and [[slug|text]] links, collected exactly as app/wiki.py collects them (the
regular expression _WIKILINK over the body after the front matter), keeping only targets that are
pages at that commit (links to planned pages render as plain text), dropping self-links, and
counting each target once per page (a set, as app/wiki.py does).
"""
import json
import re
import subprocess
import sys
from pathlib import Path

COMMIT = sys.argv[1] if len(sys.argv) > 1 else 'cce51f7'
ROOT = Path(__file__).resolve().parents[3]
OUT = Path(__file__).resolve().parent / 'data' / 'site-link-graph.json'
WIKILINK = re.compile(r'\[\[([^\]|]+)(?:\|([^\]]+))?\]\]')          # as app/wiki.py
FRONTMATTER = re.compile(r'^---\s*\n(.*?)\n---\s*\n', re.S)


def git(*args):
    return subprocess.run(['git', *args], cwd=ROOT, check=True, capture_output=True).stdout


def main():
    full = git('rev-parse', COMMIT).decode().strip()
    pages = {}
    for section in ('wiki', 'library'):
        rows = git('ls-tree', full, f'app/content/{section}/').decode().splitlines()
        blobs = [(r.split('\t')[1], r.split()[2]) for r in rows if r.split('\t')[1].endswith('.md')]
        # one `git cat-file --batch` call reads every blob of the section
        raw = subprocess.run(['git', 'cat-file', '--batch'], cwd=ROOT, check=True, capture_output=True,
                             input=''.join(b + '\n' for _, b in blobs).encode()).stdout
        pos, texts = 0, []
        for _ in blobs:
            nl = raw.index(b'\n', pos)
            size = int(raw[pos:nl].split()[2])
            texts.append(raw[nl + 1:nl + 1 + size].decode('utf-8'))
            pos = nl + 1 + size + 1
        for (name, _), text in zip(blobs, texts):
            slug = Path(name).stem
            m = FRONTMATTER.match(text)
            meta, body = {}, text
            if m:
                body = text[m.end():]
                for line in m.group(1).splitlines():
                    if ':' in line:
                        k, v = line.split(':', 1)
                        meta[k.strip()] = v.strip()
            assert slug not in pages, slug
            pages[slug] = {'section': section, 'type': meta.get('type', 'article'),
                           'topic': meta.get('topic', ''), 'course': meta.get('course', ''),
                           'links': {x.group(1).strip() for x in WIKILINK.finditer(body)}}
    slugs = sorted(pages)
    index = {s: i for i, s in enumerate(slugs)}
    out = [sorted(index[t] for t in pages[s]['links'] if t in index and t != s) for s in slugs]
    data = {'commit': full, 'note': 'pages of app/content/wiki and app/content/library; out[i] = sorted '
            'indices of the pages that page i links to with [[...]] (existing pages only, no self-links)',
            'slugs': slugs, 'section': [pages[s]['section'] for s in slugs],
            'topic_page': [int(pages[s]['type'] == 'topic') for s in slugs],
            'topic': [pages[s]['topic'] for s in slugs], 'course': [pages[s]['course'] for s in slugs], 'out': out}
    OUT.write_text(json.dumps(data, separators=(',', ':')), encoding='utf-8')
    edges = sum(len(o) for o in out)
    print(f'{full[:7]}: {len(slugs)} pages, {edges} links, {sum(not o for o in out)} without out-links -> {OUT}')


if __name__ == '__main__':
    main()
