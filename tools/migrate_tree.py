"""The tree migration's structure commit (docs/design/tree-migration.md, release 3, the third commit of the PR).

    python tools/migrate_tree.py            # rewrite the tree in place, then validate it
    python tools/migrate_tree.py --dry-run  # say what would change; write nothing

Run once, after the move commit (every page in app/content/library/). It changes structure only:

1. **Refuses first.** Before reading or writing a page it asks the publisher's suppression gate
   (tools/storage/publish.py, unfixed_redactions) with the blob record when STORE_SAS_URL or STORE_DIR is set (even
   with STORE=off), else the git mirror, and stops if any current page is redacted and not yet fixed: rewriting the frontmatter changes the
   source hash a redaction is keyed on, so the text would no longer be suppressed. It also stops if a page is still in
   app/content/wiki/ (the move comes first) or if a page it would create already exists.
2. **Parents.** Each `topic: X` line becomes `parent: X` in place. A course topic page loses its `course: C` line and
   gains `parent:` its collection there (COURSE_COLLECTIONS). `language-models-from-scratch` becomes the first unit of
   the new `language-models` collection (its `order:` goes to the collection), and the pages about the site go under
   the unlisted `about-this-site`. Only frontmatter lines change, each in place; line endings are kept.
3. **Collections.** Four new collection pages (NEW_PAGES), short, from the removed course pages' own outline
   descriptions (the wording pass comes later), with uids from tools/db/update_page_lock.py.
4. **Order.** Course units come first in each merged collection, in the course outline's order: the list of
   information-retrieval's course units is put in the outline's order (statistics' already is).
5. **Links.** Markdown links to /academics/<course> point at the collection the course became.

6. **Predecessors.** Each rewritten page's new source hash is recorded against its previous one in
   app/content/hash-predecessors.json (app/suppression.py, Predecessors), so a redaction of a page's text as it stood
   before the rewrite, recorded after it, still holds on the site, in the publisher's gate and in the warehouse.

Then it runs the tree validator (app/tree_rules.py) and update_page_lock.py, and stops on any problem. The prose is
otherwise untouched.

    python tools/migrate_tree.py --predecessors BEFORE AFTER   # record the predecessors of a rewrite already made

The release-3 structure commit was made before step 6 existed; its predecessors were recorded in a later commit by
`--predecessors 33c99077 7d270b8b` (the move commit and the structure commit).
"""
import argparse
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / 'tools' / 'storage'))
LIBRARY = ROOT / 'app' / 'content' / 'library'
WIKI = ROOT / 'app' / 'content' / 'wiki'
_FRONTMATTER = re.compile(rb'\A---[ \t]*\r?\n(.*?)\r?\n---[ \t]*\r?\n', re.S)

COURSE_COLLECTIONS = {'csc-790': 'information-retrieval', 'mth-645': 'statistics', 'mth-532': 'abstract-algebra',
                      'csc-742': 'evolutionary-computation'}
REPARENT = {'language-models-from-scratch': 'language-models', 'how-this-search-works': 'about-this-site',
            'how-the-content-analysis-tools-work': 'about-this-site'}
DROP_ORDER = ('language-models-from-scratch',)   # its order goes to its new collection
# The course outlines of the removed course templates (app/templates/academics/<course>.html), in course order.
OUTLINES = {
    'csc-790': ['information-retrieval-foundations', 'text-processing-and-indexing', 'boolean-retrieval',
                'vector-space-model', 'retrieval-evaluation', 'probabilistic-retrieval', 'text-classification',
                'text-clustering', 'web-crawling', 'topic-modeling'],
    'mth-645': ['describing-data', 'rates-and-standardization', 'probability', 'screening-and-diagnostic-tests',
                'theoretical-probability-distributions', 'sampling-distributions', 'confidence-intervals',
                'hypothesis-testing', 'comparison-of-two-means', 'analysis-of-variance', 'nonparametric-methods',
                'inference-on-proportions'],
}

NEW_PAGES = {
    'abstract-algebra': '''---
title: Abstract Algebra
summary: A collection on rings and groups, from the arithmetic of the integers through rings, polynomials and fields, ideals, and groups to quotient groups, with every result proved in full.
tags: abstract algebra, rings, groups, number theory, fields
type: topic
order: 6
---

Abstract algebra studies sets equipped with operations that obey a few stated rules, and asks what follows from the rules alone. The integers with addition and multiplication are the model. Many other systems obey the same rules or a subset of them: the remainders on division by 12, polynomials, matrices, the symmetries of a square, the moves of a Rubik's cube. A theorem proved from the rules holds in all of them at once. Two kinds of structure dominate: a **ring** has an addition and a multiplication that behave much like those of the integers, and a **group** has a single operation that can always be undone, as a symmetry can be reversed.

The units take rings first, following Hungerford's *Abstract Algebra: An Introduction* (3rd ed., 2014). They open with the arithmetic of the integers, define rings to capture what those arguments used, and apply the theory to public-key cryptography and to polynomials, where the same ideas build new number systems such as the finite fields. Groups come last.

## Units

- [[arithmetic-in-the-integers]]: the division algorithm, the greatest common divisor and the Euclidean algorithm, and unique factorization into primes.
- [[congruence-and-modular-arithmetic]]: equivalence relations, congruence modulo $n$, and the integers modulo $n$, with their units and zero divisors.
- [[rings]]: the definition and first properties of a ring, integral domains and fields, subrings and direct products.
- [[public-key-cryptography]]: Fermat's little theorem and the RSA cryptosystem.
- [[polynomial-arithmetic]]: polynomial rings, division with remainder over a field, and irreducible polynomials.
- [[polynomial-congruence-and-field-extensions]]: congruence modulo a polynomial and the fields built from irreducible polynomials.
- [[ring-homomorphisms-and-the-chinese-remainder-theorem]]: maps that respect both ring operations, isomorphisms, and the Chinese remainder theorem.
- [[ideals-and-quotient-rings]]: ideals, principal ideal domains, quotient rings, prime and maximal ideals, and the first isomorphism theorem for rings.
- [[groups]]: dihedral, symmetric and Rubik's cube groups, subgroups, cyclic groups, homomorphisms, and Cayley's theorem.
- [[cosets-and-quotient-groups]]: Lagrange's theorem, quotient groups, and the first isomorphism theorem for groups.
''',
    'evolutionary-computation': '''---
title: Evolutionary Computation
summary: A collection on programs inspired by biological evolution, from a single hill climber to populations, genetic algorithms, multiple objectives, evolved programs and evolved neural networks, evolution strategies and recent applications.
tags: evolutionary computation, genetic algorithms, optimization, artificial life
type: topic
order: 7
---

Evolutionary computation is the study of programs inspired by biological evolution: genetic algorithms and their use in search and optimization, the representation of a problem, the variation operators and the control of a run, and artificial life and evolutionary robotics.

The units follow the standard arc of the field, from a single hill climber to populations, multiple objectives, evolved programs, and evolved neural networks.

## Units

- [[evolutionary-computing-foundations]]: the evolutionary algorithm loop, its history, fitness landscapes, and the No Free Lunch theorems.
- [[local-search]]: hill climbing, local optima, and ways to escape them.
- [[genetic-algorithms]]: encoding, selection, crossover, mutation, and constraint handling.
- [[multi-objective-optimization]]: Pareto dominance, NSGA-II, and measuring the quality of a Pareto front.
- [[genetic-programming]]: evolving program trees, symbolic regression, and bloat.
- [[neuroevolution]]: evolving neural network weights and topologies with NEAT and HyperNEAT.
- [[parallel-and-coevolutionary-algorithms]]: island models, and populations that evolve against or alongside each other.
- [[evolution-strategies]]: self-adaptive mutation and CMA-ES.
- [[evolutionary-computing-frontiers]]: quality diversity, evolutionary robotics, and evolution guided by language models.
''',
    'language-models': '''---
title: Language Models
summary: A collection on how language models are built and trained, starting with a step-by-step build of a small GPT from scratch in PyTorch.
tags: language models, transformers, deep learning
type: topic
order: 1
---

A language model assigns probabilities to sequences of text, and a model that predicts the next token well can be used to generate text one token at a time. This collection is about how such models are built and trained.

## Units

- [[language-models-from-scratch]]: a step-by-step walkthrough of building a character-level GPT in PyTorch and training it on the tiny-shakespeare text, following Andrej Karpathy's "Let's build GPT" lecture, with one complete program per step.
''',
    'about-this-site': '''---
title: About This Site
summary: Pages on how this site works: its search engine, its content analysis tools and the rest of its machinery.
tags: site search, site maintenance, tools
type: topic
listed: false
---

These pages describe how this site works. They are reached from the features they describe, such as the search page, rather than from the Library.

## Pages

- [[how-this-search-works]]: the search engine behind the site's search box, traced on its real index.
- [[how-the-content-analysis-tools-work]]: the local tools that review the site's pages as a whole, traced on one article.
''',
}


class Refused(Exception):
    pass


def store(environ=None):
    """The store whose blob record the gate reads: STORE_SAS_URL or STORE_DIR (as tools/redact.py), whatever STORE says
    (blob_provider.explicit_store: STORE=off never drops the gate quietly to the git mirror), else None."""
    env = os.environ if environ is None else environ
    if not (env.get('STORE_SAS_URL') or env.get('STORE_DIR')):
        return None
    from app import blob_provider as BP
    return BP.explicit_store(env)


def source_hash(data):
    """A page's source hash as the manifest computes it (app/manifest.py: CRLF read as LF)."""
    return hashlib.sha256(data.replace(b'\r\n', b'\n')).hexdigest()


def plan_predecessors(pairs, root=None):
    """(the whole map with {new hash: previous hash} added, the number added), without writing. An entry already there
    stays; one that names a different predecessor for the same hash is refused (Refused)."""
    from app import suppression
    have = suppression.load_predecessors(Path(root or ROOT))
    clash = sorted(k for k, v in pairs.items() if k in have and have[k] != v)
    if clash:
        raise Refused(f'{len(clash)} hashes already have a different predecessor ({clash[0][:12]}...)')
    added = {k: v for k, v in pairs.items() if k != v and k not in have}
    return {**have, **added}, len(added)


def save_predecessors(merged, root=None):
    from app import suppression
    path = Path(root or ROOT) / suppression.PREDECESSORS
    body = {'format': 1, 'predecessors': dict(sorted(merged.items()))}
    path.write_text(json.dumps(body, indent=1) + '\n', encoding='utf-8', newline='\n')


def write_predecessors(pairs, root=None):
    """Add {new hash: previous hash} to the tree's app/content/hash-predecessors.json (`plan_predecessors`); returns
    the number added."""
    merged, n = plan_predecessors(pairs, root)
    save_predecessors(merged, root)
    return n


def apply_changes(changes, root=None):
    """Write the rewritten pages and record their predecessors. Every addition to the map, conflicts included, is
    checked before any page is written, so a refusal leaves the checkout untouched. Returns the number added."""
    pairs = {source_hash(data): source_hash(path.read_bytes()) for path, (data, _) in changes.items() if path.exists()}
    merged, n = plan_predecessors(pairs, root)
    for path, (data, _) in changes.items():
        path.write_bytes(data)
    save_predecessors(merged, root)
    return n


def _git(root, *args):
    """git's output; any failure (an unknown commit, a read error) raises Refused, never reads as an absent page."""
    r = subprocess.run(['git', *args], cwd=root, capture_output=True)
    if r.returncode:
        raise Refused(f'git {" ".join(args[:2])} failed: {r.stderr.decode(errors="replace").strip()[:200]}')
    return r.stdout


def page_hashes_at(commit, root=None):
    """{slug: source hash} of every page at a commit (app/content/library/ or wiki/; library first)."""
    root = Path(root or ROOT)
    sha = _git(root, 'rev-parse', '--verify', f'{commit}^{{commit}}').decode().strip()
    blobs = {}
    for section in ('wiki', 'library'):   # library last: it wins
        for line in _git(root, 'ls-tree', sha, '--', f'app/content/{section}/').decode().splitlines():
            meta, path = line.split('\t', 1)
            if path.endswith('.md') and meta.split()[1] == 'blob':
                blobs[Path(path).stem] = meta.split()[2]
    r = subprocess.run(['git', 'cat-file', '--batch'], cwd=root, capture_output=True,
                       input=''.join(f'{b}\n' for b in blobs.values()).encode())
    if r.returncode:
        raise Refused(f'git cat-file failed: {r.stderr.decode(errors="replace").strip()[:200]}')
    data, at, content = r.stdout, 0, {}
    for _ in blobs:
        end = data.index(b'\n', at)
        head = data[at:end].decode().split()
        if len(head) != 3 or head[1] != 'blob':
            raise Refused(f'git cat-file: {" ".join(head)}')
        oid, size = head[0], head[2]
        content[oid] = data[end + 1:end + 1 + int(size)]
        at = end + 2 + int(size)
    return {slug: source_hash(content[b]) for slug, b in blobs.items()}


def predecessors_between(before, after, root=None):
    """{hash at AFTER: hash at BEFORE} of every page whose text differs between the two commits (a page at AFTER
    found at BEFORE in library/ or wiki/). An unknown commit or a git failure raises Refused."""
    old, new = page_hashes_at(before, root), page_hashes_at(after, root)
    return {h: old[s] for s, h in new.items() if s in old and old[s] != h}


# The tree migration's range: the last commit before it (main before #376) and the last commit of #376 that edits pages
# (the landing-page summaries; the map entries for it follow in the next commit). Every page whose text differs between the two must reach its hash at the base through the map
# (`verify_predecessors`, run in CI). Fixed ids (they survive a merge commit): a later edit of the map or of a page
# never widens the range.
MIGRATION_BASE = '65cd3650b167b0c63692a744cfa50084dedefcff'
MIGRATION_MAP_COMPLETE = '29ad6094581c32691fc84b6ac29321e30435a142'


def verify_predecessors(before=MIGRATION_BASE, after=MIGRATION_MAP_COMPLETE, root=None):
    """(missing, new): pages whose hash at AFTER differs from their hash at BEFORE while the working tree's map does
    not lead back to it, and the pages new since BEFORE."""
    from app import suppression
    root = Path(root or ROOT)
    pred = suppression.load_predecessors(root)
    old, new = page_hashes_at(before, root), page_hashes_at(after, root)
    missing = sorted(s for s, h in new.items() if s in old and old[s] != h
                     and old[s] not in suppression.identities(h, pred))
    return missing, sorted(set(new) - set(old))


def refuse_first():
    """The checks that run before any page is read for editing."""
    import publish
    held = publish.unfixed_redactions(store(), ROOT)
    if held:
        raise Refused(f'{len(held)} current pages are redacted and not yet fixed '
                      f'({", ".join(slug for slug, _ in held[:5])}): land the fix commits first')
    left = sorted(p.name for p in WIKI.glob('*.md')) if WIKI.is_dir() else []
    if left:
        raise Refused(f'{len(left)} pages are still in app/content/wiki/ (move them first: git mv)')
    present = sorted(s for s in NEW_PAGES if (LIBRARY / f'{s}.md').exists())
    if present:
        raise Refused(f'the new collection pages exist already: {present}')


def rewrite_frontmatter(slug, data):
    """The page's bytes with its frontmatter rewritten (topic: -> parent:, course: -> parent: <collection>, the
    re-parented pages), each line in place; the rest of the file byte for byte. Returns (bytes, [change])."""
    m = _FRONTMATTER.match(data)
    if not m:
        raise Refused(f'{slug}: no frontmatter block')
    block = m.group(1)
    eol = b'\r\n' if b'\r\n' in data[:m.end()] else b'\n'
    lines = block.split(eol)
    out, changes, has_parent = [], [], False
    for line in lines:
        key, sep, value = line.partition(b':')
        k, v = key.strip().decode('utf-8'), value.strip().decode('utf-8')
        if sep and k == 'topic':
            out.append(b'parent: ' + v.encode('utf-8'))
            changes.append(f'topic: {v} -> parent: {v}')
            has_parent = True
        elif sep and k == 'course':
            if v not in COURSE_COLLECTIONS:
                raise Refused(f'{slug}: course {v!r} has no collection')
            out.append(b'parent: ' + COURSE_COLLECTIONS[v].encode('utf-8'))
            changes.append(f'course: {v} -> parent: {COURSE_COLLECTIONS[v]}')
            has_parent = True
        elif sep and k == 'order' and slug in DROP_ORDER:
            changes.append(f'order: {v} removed (the collection takes it)')
        elif sep and k == 'parent':
            raise Refused(f'{slug}: has a parent: already (run once, after the move)')
        else:
            out.append(line)
    if slug in REPARENT:
        if has_parent:
            raise Refused(f'{slug}: expected no parent before the migration')
        out.append(b'parent: ' + REPARENT[slug].encode('utf-8'))
        changes.append(f'parent: {REPARENT[slug]} added')
    new = data[:m.start(1)] + eol.join(out) + data[m.end(1):]
    return new, changes


def reorder_course_list(slug, data, course):
    """The page with its list of the course's units in the outline's order (the list items themselves unchanged)."""
    outline = OUTLINES[course]
    text = data.decode('utf-8')
    item = re.compile(r'^- \[\[([a-z0-9-]+)(?:\|[^\]]*)?\]\][^\r\n]*', re.M)   # a list item, without its line end
    found = [m for m in item.finditer(text) if m.group(1) in outline]
    if sorted(m.group(1) for m in found) != sorted(outline):
        raise Refused(f'{slug}: its list does not hold exactly the units of {course}')
    if [m.group(1) for m in found] == outline:
        return data, []
    first, last = found[0].start(), found[-1].end()
    if not all(text[a.end():b.start()].strip('\r\n') == '' for a, b in zip(found, found[1:])):
        raise Refused(f'{slug}: the units of {course} are not one list')
    eol = '\r\n' if '\r\n' in text[first:last] else '\n'
    by_slug = {m.group(1): m.group(0) for m in found}
    text = text[:first] + eol.join(by_slug[s] for s in outline) + text[last:]
    return text.encode('utf-8'), [f'units of {course} put in the outline\'s order']


def point_course_links(data):
    """Markdown links to /academics/<course> pointed at the collection the course became."""
    changes = []

    def sub(m):
        target = COURSE_COLLECTIONS.get(m.group(1).decode())
        if target is None:
            raise Refused(f'a link to /academics/{m.group(1).decode()} has no collection')
        changes.append(f'/academics/{m.group(1).decode()} -> /library/{target}')
        return b'](/library/' + target.encode() + b')'
    return re.sub(rb'\]\(/academics/([a-z0-9-]+)\)', sub, data), changes


def plan():
    """{path: (new bytes, [change])} for every file the migration writes."""
    out = {}
    for path in sorted(LIBRARY.glob('*.md')):
        slug, data = path.stem, path.read_bytes()
        new, changes = rewrite_frontmatter(slug, data)
        new, more = point_course_links(new)
        changes += more
        if slug == 'information-retrieval':
            new, more = reorder_course_list(slug, new, 'csc-790')
            changes += more
        if slug == 'statistics':
            new, more = reorder_course_list(slug, new, 'mth-645')
            changes += more
        if new != data:
            out[path] = (new, changes)
    for slug, text in NEW_PAGES.items():
        out[LIBRARY / f'{slug}.md'] = (text.encode('utf-8'), ['new collection page'])
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    ap.add_argument('--dry-run', action='store_true')
    ap.add_argument('--predecessors', nargs=2, metavar=('BEFORE', 'AFTER'),
                    help='only record the predecessors of the pages rewritten between two commits')
    ap.add_argument('--verify-predecessors', nargs='*', metavar='COMMIT',
                    help=f'check the map covers every page changed between BEFORE (default {MIGRATION_BASE[:8]}) and '
                         f'AFTER (default {MIGRATION_MAP_COMPLETE[:8]}, the last commit of the migration that edits pages)')
    args = ap.parse_args(argv)
    try:
        if args.predecessors:
            n = write_predecessors(predecessors_between(*args.predecessors))
            print(f'migrate_tree: {n} predecessors recorded in app/content/hash-predecessors.json')
            return
        if args.verify_predecessors is not None:
            missing, added = verify_predecessors(*args.verify_predecessors[:2])
            for s in missing[:20]:
                print(f'  no path back to its hash before the migration: {s}')
            print(f'migrate_tree: {len(missing)} pages without predecessors; {len(added)} new pages ({", ".join(added)})')
            if missing:
                sys.exit(1)
            return
    except Refused as e:
        sys.exit(f'migrate_tree: refused: {e}')
    try:
        refuse_first()
        changes = plan()
    except Refused as e:
        sys.exit(f'migrate_tree: refused: {e}')
    tally = {}
    for path, (_, what) in sorted(changes.items()):
        for w in what:
            kind = w.split(':')[0] if ':' in w.split(' ')[0] else w
            tally[kind] = tally.get(kind, 0) + 1
        if any(not w.startswith('topic:') for w in what):
            print(f'  {path.stem}: {"; ".join(what)}')
    print(f'migrate_tree: {len(changes)} files; ' + ', '.join(f'{k}: {n}' for k, n in sorted(tally.items())))
    if args.dry_run:
        return
    try:
        n = apply_changes(changes)
    except Refused as e:
        sys.exit(f'migrate_tree: refused: {e}')
    print(f'migrate_tree: {n} predecessors recorded in app/content/hash-predecessors.json')
    r = subprocess.run([sys.executable, str(ROOT / 'tools' / 'db' / 'update_page_lock.py')], cwd=ROOT)
    if r.returncode:
        sys.exit('migrate_tree: update_page_lock.py failed')
    from app import tree_rules
    problems = tree_rules.check_tree(ROOT, tree_rules.code_aliases())
    if problems:
        for p in problems[:40]:
            print(f'  tree: {p}')
        sys.exit(f'migrate_tree: the tree breaks {len(problems)} rules')
    print('migrate_tree: the tree passes app/tree_rules.py')


if __name__ == '__main__':
    if 'app' not in sys.modules:   # a bare package: app/__init__.py would build the whole site
        import types
        _pkg = types.ModuleType('app')
        _pkg.__path__ = [str(ROOT / 'app')]
        sys.modules['app'] = _pkg
    main()
