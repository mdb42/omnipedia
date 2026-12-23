"""This site's own content as a knowledge graph, read from one pinned git commit.

The test bed of the pages under `knowledge-stores-and-memory`. Pages are entities; their `[[links]]`,
`topic:` parents, `course:` and tags are relations; the works of the bibliography (parsed by the site's own
`app/bibliography.py`) and their authors are entities too. Everything is read from the commit `COMMIT`
with `git cat-file`, never from the working tree, so pages written later (including these pages' revisions) do not
change any number computed from it. Pass another commit to `build()` to study a later state.

Runs under the system Python (3.13) and the repository's Python 3.11 with the standard library only.
The first build of a commit takes about half a minute (the bibliography parse); the result is cached in
the system temp folder, keyed by commit and by the hash of this file.

Usage (from any directory):

    import sys; sys.path.insert(0, 'tools/experiments/knowledge-stores')
    import sitegraph
    g = sitegraph.build()                 # SiteGraph at COMMIT
    g.triples                             # sorted list of (h, r, t) strings
    g.entities['page:okapi-bm25']         # {'kind': 'page', 'label': 'Okapi BM25', ...}
    g.out('page:okapi-bm25', 'links_to')  # sorted tails
    g.match([('?a', 'links_to', '?b'), ('?b', 'links_to', '?a')])   # basic graph pattern
    g.mentions                            # [[link]] mentions: source, target, anchor text, offset
    sitegraph.verbalize(triples, g)       # triples as short English lines

Entity ids carry their kind as a prefix:
    page:<slug>        a wiki or library page; attributes section, type (article/topic), title, summary,
                       date, authors, source (reading notes have source)
    tag:<label>        a frontmatter tag (lower-cased)
    course:<slug>      a group named by a topic page's `course:` field (grouping field of the pinned commit) (a grouping field of the pinned commit)
    work:<id>          a work of the bibliography (its published id)
    person:<name>      an author of a work, as the bibliography gives the name ("Bordes, A.")
    class:<name>       a class used by the `type` relation (Article, Topic, ReadingNote, Work, Person, Tag, Course)

Relations (head kind -> tail kind):
    links_to   page -> page     the body links to that page (links to unwritten pages are kept apart, in
                                `dangling`); several links between one pair count once
    in_topic   page -> page     the page's `topic:` field names that page
    in_course  page -> course   a topic page's `course:` field
    tagged     page -> tag
    cites      page -> work     an entry in the page's References names that work
    notes_on   page -> work     a library reading note whose `source:` is that work
    has_author work -> person
    type       any -> class     one class per entity (pages: Article, Topic or ReadingNote)
"""
import gzip
import hashlib
import importlib.util
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import defaultdict
from pathlib import Path

COMMIT = '0c5cb000a4a4d8fe5f24ffef072195b5f390168f'
REPO = Path(__file__).resolve().parents[3]
CACHE = Path(tempfile.gettempdir()) / 'sitegraph-cache'
SECTIONS = ('wiki', 'library')

# The two regular expressions and the frontmatter rule of app/wiki.py (copied, so this module does not
# import the Flask app); test_sitegraph_matches_wiki() in knowledge-graphs.py checks them against the file.
FRONTMATTER = re.compile(r'\A---\s*\n(.*?)\n---\s*\n', re.S)
WIKILINK = re.compile(r'\[\[([^\]|]+)(?:\|([^\]]+))?\]\]')
# What app/wiki.py stashes before it resolves links (code, then math): a [[...]] inside them is not a link.
_PROTECTED = [re.compile(r'^```.*?^```[^\n]*$', re.S | re.M),
              re.compile(r'(?<!`)(`+)(?!`)[^\n]+?(?<!`)\1(?!`)'),
              re.compile(r'\$\$(.+?)\$\$', re.S),
              re.compile(r'(?<![\\$])\$(?!\s)([^$\n]+?)(?<!\s)\$(?!\d)')]

RELATIONS = ('links_to', 'in_topic', 'in_course', 'tagged', 'cites', 'notes_on', 'has_author', 'type')


def git(*args, input=None):
    return subprocess.run(['git', '-C', str(REPO), *args], input=input, capture_output=True, check=True).stdout


def read_tree(commit, prefixes):
    """{path: bytes} for every blob under the prefixes at the commit, read in one git cat-file batch."""
    listing = git('ls-tree', '-r', '--format=%(objectname) %(path)', commit, *prefixes).decode('utf-8')
    items = [line.split(' ', 1) for line in listing.splitlines() if line]
    if not items:
        return {}
    out = git('cat-file', '--batch', input=''.join(f'{oid}\n' for oid, _ in items).encode())
    files, pos = {}, 0
    for oid, path in items:
        nl = out.index(b'\n', pos)
        header = out[pos:nl].split()
        size = int(header[2])
        files[path] = out[nl + 1:nl + 1 + size]
        pos = nl + 1 + size + 1
    return files


def parse_page(text):
    """(meta, body) as app/wiki.py's _parse reads them; tags as a list."""
    meta, body = {}, text
    m = FRONTMATTER.match(text)
    if m:
        body = text[m.end():]
        for line in m.group(1).splitlines():
            if ':' in line:
                key, value = line.split(':', 1)
                meta[key.strip()] = value.strip()
    meta['tags'] = [t.strip() for t in meta.get('tags', '').split(',') if t.strip()]
    return meta, body


def load_pages(commit=COMMIT):
    """{slug: page} for every wiki and library page at the commit, with the fields app/wiki.py loads."""
    files = read_tree(commit, [f'app/content/{s}/' for s in SECTIONS])
    pages = {}
    for path in sorted(files):
        parts = path.split('/')
        if len(parts) != 4 or not parts[3].endswith('.md'):
            continue
        section, slug = parts[2], parts[3][:-3]
        meta, body = parse_page(files[path].decode('utf-8'))
        pages[slug] = {
            'slug': slug, 'section': section, 'url': f'/{section}/{slug}',
            'title': meta.get('title', slug.replace('-', ' ').title()),
            'summary': meta.get('summary', ''), 'tags': meta['tags'],
            'type': meta.get('type', 'article'), 'topic': meta.get('topic'), 'course': meta.get('course'),
            'date': meta.get('date', ''), 'authors': meta.get('authors', ''), 'source': meta.get('source', ''),
            'body': body,
            'links': {m.group(1).strip() for m in WIKILINK.finditer(body)},
        }
    return pages


def load_bibliography(pages, commit=COMMIT):
    """The site's Bibliography object built from the pages, with app/bibliography.py and its lock,
    overrides and enrichment files all taken from the commit (no parse cache)."""
    files = read_tree(commit, ['app/bibliography.py', 'app/content/bibliography/'])
    work = CACHE / commit[:12]
    work.mkdir(parents=True, exist_ok=True)
    for path, data in files.items():
        target = work / Path(path).name
        target.write_bytes(data)
    spec = importlib.util.spec_from_file_location(f'sitegraph_bibliography_{commit[:12]}', work / 'bibliography.py')
    mod = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod.Bibliography(pages, overrides_path=work / 'overrides.json', lock_path=work / 'ids.lock.json',
                            enrichment_path=work / 'enrichment.json', parse_cache=None)


def mask_protected(body):
    """The body with code and math blanked (same length, newlines kept), in app/wiki.py's order."""
    for rx in _PROTECTED:
        body = rx.sub(lambda m: re.sub(r'[^\n]', ' ', m.group(0)), body)
    return body


def _mentions(slug, body, pages):
    out, dangling = [], []
    for m in WIKILINK.finditer(mask_protected(body)):
        target = m.group(1).strip()
        # The anchor is read from the unmasked body (same offsets), so math inside a link label is kept.
        given = body[m.start(2):m.end(2)] if m.group(2) is not None else None
        anchor = (given or (pages[target]['title'] if target in pages else target)).strip()
        rec = {'source': slug, 'target': target, 'anchor': anchor, 'explicit_anchor': m.group(2) is not None,
               'offset': m.start()}
        (out if target in pages else dangling).append(rec)
    return out, dangling


def _construct(commit):
    pages = load_pages(commit)
    bib = load_bibliography(pages, commit)
    entities, triples = {}, set()
    mentions, dangling = [], []

    def ent(eid, kind, label, **attrs):
        if eid not in entities:
            entities[eid] = {'kind': kind, 'label': label, **attrs}
        return eid

    for cls in ('Article', 'Topic', 'ReadingNote', 'Work', 'Person', 'Tag', 'Course'):
        ent(f'class:{cls}', 'class', cls)
    for slug, p in pages.items():
        cls = 'Topic' if p['type'] == 'topic' else ('ReadingNote' if p['source'] else 'Article')
        ent(f'page:{slug}', 'page', p['title'], section=p['section'], page_type=p['type'], summary=p['summary'],
            date=p['date'], authors=p['authors'], source=p['source'])
        triples.add((f'page:{slug}', 'type', f'class:{cls}'))
    for slug, p in pages.items():
        h = f'page:{slug}'
        found, missing = _mentions(slug, p['body'], pages)
        mentions += found
        dangling += missing
        for rec in found:
            if rec['target'] != slug:
                triples.add((h, 'links_to', f"page:{rec['target']}"))
        if p['topic'] and p['topic'] in pages:
            triples.add((h, 'in_topic', f"page:{p['topic']}"))
        if p['course']:
            c = ent(f"course:{p['course']}", 'course', p['course'])
            triples.add((c, 'type', 'class:Course'))
            triples.add((h, 'in_course', c))
        for tag in p['tags']:
            t = ent(f'tag:{tag.lower()}', 'tag', tag.lower())
            triples.add((t, 'type', 'class:Tag'))
            triples.add((h, 'tagged', t))
    for wid, w in bib.works.items():
        we = ent(f'work:{wid}', 'work', w['title'] or wid, year=w['year'], container=w['container'] or '',
                 doi=w['doi'] or '', arxiv=w['arxiv'] or '')
        triples.add((we, 'type', 'class:Work'))
        for a in w['authors']:
            pe = ent(f'person:{a}', 'person', a)
            triples.add((pe, 'type', 'class:Person'))
            triples.add((we, 'has_author', pe))
        for c in w['citations']:
            triples.add((f"page:{c['page']}", 'cites', we))
        for note in w.get('notes', []):
            triples.add((f'page:{note}', 'notes_on', we))
    return {'commit': commit, 'entities': entities, 'triples': sorted(triples),
            'mentions': mentions, 'dangling': dangling}


class SiteGraph:
    def __init__(self, data, pages=None):
        self.commit = data['commit']
        self.entities = data['entities']
        self.triples = [tuple(t) for t in data['triples']]
        self.mentions = data['mentions']
        self.dangling = data['dangling']
        self.pages = pages
        self._out = defaultdict(lambda: defaultdict(list))
        self._in = defaultdict(lambda: defaultdict(list))
        self._by_rel = defaultdict(list)
        for h, r, t in self.triples:
            self._out[h][r].append(t)
            self._in[t][r].append(h)
            self._by_rel[r].append((h, t))

    def relations(self):
        return sorted(self._by_rel)

    def pairs(self, r):
        """[(h, t)] of relation r, sorted."""
        return list(self._by_rel.get(r, []))

    def out(self, h, r=None):
        d = self._out.get(h, {})
        return sorted(d.get(r, [])) if r else sorted({t for ts in d.values() for t in ts})

    def inn(self, t, r=None):
        d = self._in.get(t, {})
        return sorted(d.get(r, [])) if r else sorted({h for hs in d.values() for h in hs})

    def kind(self, eid):
        return self.entities[eid]['kind']

    def match(self, pattern, injective=False):
        """Evaluate a basic graph pattern: a list of (h, r, t) whose terms are constants or '?variables'.
        Returns the list of solution mappings {var: term}, sorted, under homomorphism semantics (SPARQL's)
        or, with injective=True, requiring distinct variables to take distinct values.
        Patterns are joined in the given order by index nested loops."""
        sols = [{}]
        for tp in pattern:
            nxt = []
            for mu in sols:
                h, r, t = (mu.get(x, x) if isinstance(x, str) and x.startswith('?') else x for x in tp)
                for cand in self._candidates(h, r, t):
                    nu = dict(mu)
                    ok = True
                    for var, val in zip(tp, cand):
                        if isinstance(var, str) and var.startswith('?'):
                            if nu.setdefault(var, val) != val:
                                ok = False
                                break
                        elif var != val:
                            ok = False
                            break
                    if ok:
                        nxt.append(nu)
            sols = nxt
        if injective:
            sols = [mu for mu in sols if len(set(mu.values())) == len(mu)]
        return sorted(sols, key=lambda mu: sorted(mu.items()))

    def _candidates(self, h, r, t):
        var = lambda x: x.startswith('?')  # noqa: E731
        if not var(h) and not var(r):
            return [(h, r, x) for x in self._out.get(h, {}).get(r, [])]
        if not var(t) and not var(r):
            return [(x, r, t) for x in self._in.get(t, {}).get(r, [])]
        if not var(r):
            return [(a, r, b) for a, b in self._by_rel.get(r, [])]
        if not var(h):
            return [(h, rr, x) for rr, xs in self._out.get(h, {}).items() for x in xs]
        if not var(t):
            return [(x, rr, t) for rr, xs in self._in.get(t, {}).items() for x in xs]
        return list(self.triples)

    def neighborhood(self, eid, hops=1, relations=None):
        """The triples within `hops` steps of eid, ignoring edge direction; optionally only some relations."""
        frontier, seen, found = {eid}, {eid}, set()
        for _ in range(hops):
            nxt = set()
            for x in frontier:
                for r, ts in self._out.get(x, {}).items():
                    if relations and r not in relations:
                        continue
                    for t in ts:
                        found.add((x, r, t))
                        nxt.add(t)
                for r, hs in self._in.get(x, {}).items():
                    if relations and r not in relations:
                        continue
                    for h in hs:
                        found.add((h, r, x))
                        nxt.add(h)
            frontier = nxt - seen
            seen |= nxt
        return sorted(found)


PHRASES = {'links_to': 'links to', 'in_topic': 'belongs to the topic', 'in_course': 'belongs to the course',
           'tagged': 'is tagged', 'cites': 'cites', 'notes_on': 'is a reading note on',
           'has_author': 'has the author', 'type': 'is a'}


def label(g, eid):
    e = g.entities[eid]
    if e['kind'] == 'page':
        return f"the page \"{e['label']}\""
    if e['kind'] == 'work':
        return f"the work \"{e['label']}\"" + (f" ({e['year']})" if e.get('year') else '')
    if e['kind'] == 'tag':
        return f"\"{e['label']}\""
    if e['kind'] == 'class':
        return {'Article': 'an article', 'Topic': 'a topic page', 'ReadingNote': 'a reading note',
                'Work': 'a cited work', 'Person': 'a person', 'Tag': 'a tag', 'Course': 'a course'}[e['label']]
    return e['label']


def verbalize(triples, g):
    """Each triple as one English sentence built from a fixed phrase per relation."""
    out = []
    for h, r, t in triples:
        head = label(g, h)
        tail = label(g, t)
        line = f'{head[0].upper()}{head[1:]} {"is" if r == "type" else PHRASES[r]} {tail}'
        out.append(line if line.endswith('.') else line + '.')
    return out


def _cache_key(commit):
    me = hashlib.sha256(Path(__file__).read_bytes()).hexdigest()[:12]
    return CACHE / f'{commit[:12]}-{me}.json.gz'


def build(commit=COMMIT, with_pages=False):
    """The SiteGraph at the commit (cached). with_pages=True also attaches the parsed pages (bodies)."""
    path = _cache_key(commit)
    if path.exists():
        data = json.loads(gzip.decompress(path.read_bytes()))
    else:
        data = _construct(commit)
        CACHE.mkdir(parents=True, exist_ok=True)
        path.write_bytes(gzip.compress(json.dumps(data, sort_keys=True).encode('utf-8'), mtime=0))
    return SiteGraph(data, load_pages(commit) if with_pages else None)


def digest(g):
    """SHA-256 of the sorted triples, one per line: identifies the graph a result was computed on."""
    return hashlib.sha256(''.join(f'{h}\t{r}\t{t}\n' for h, r, t in g.triples).encode('utf-8')).hexdigest()


if __name__ == '__main__':
    g = build()
    print('commit', g.commit)
    print('entities', len(g.entities), 'triples', len(g.triples), 'digest', digest(g)[:16])
    counts = defaultdict(int)
    for _, r, _ in g.triples:
        counts[r] += 1
    for r in RELATIONS:
        print(f'  {r:<11} {counts[r]}')
    kinds = defaultdict(int)
    for e in g.entities.values():
        kinds[e['kind']] += 1
    print('  kinds', dict(sorted(kinds.items())))
    print('mentions', len(g.mentions), 'dangling', len(g.dangling))
