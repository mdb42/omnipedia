"""Compare two snapshots of tools/tree_migration/snapshot.py item by item (the tree migration's acceptance run,
docs/design/tree-migration.md). Every page is matched by uid; every difference is listed by page, never only counted.

    python tools/tree_migration/compare.py BEFORE.json AFTER.json [--courses csc-790=information-retrieval,...]

What is expected to change, and is therefore checked against its expectation rather than for equality:
- url: /wiki/<slug> or /library/<slug> before, /library/<slug> after;
- source hash: the frontmatter changed (topic: to parent:), so the review hash must not;
- the breadcrumb: Academics / course becomes Library / collection; every other step the same page;
- a course's topic list becomes the first units of its collection, in the same order;
- rendered HTML: identical once links are reduced to their target page, except on the pages whose prose links to
  /academics/... were pointed at collections (listed);
- dates and revision counts: listed per page (they show the migration until .mechanical-commits lands).
Exit status 0 always; the report is the result.
"""
import argparse
import json
import sys
from collections import Counter

COURSES = {'csc-790': 'information-retrieval', 'mth-645': 'statistics', 'mth-532': 'abstract-algebra',
           'csc-742': 'evolutionary-computation', 'eng-684': None}


def load(path):
    with open(path, encoding='utf-8') as f:
        return json.load(f)


def section(title):
    print()
    print('## ' + title)


def show(label, items, limit=40):
    items = list(items)
    print(f'- {label}: {len(items)}')
    for x in items[:limit]:
        print(f'    - {x}')
    if len(items) > limit:
        print(f'    - ... {len(items) - limit} more')


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('before')
    ap.add_argument('after')
    args = ap.parse_args(argv)
    B, A = load(args.before), load(args.after)
    bp, ap_ = B['pages'], A['pages']
    slug_b = {u: p['slug'] for u, p in bp.items()}
    slug_a = {u: p['slug'] for u, p in ap_.items()}
    uid_a = {p['slug']: u for u, p in ap_.items()}
    common = sorted(set(bp) & set(ap_), key=lambda u: slug_b[u])
    print(f'# Tree migration: before {B["generation"][:12]} ({len(bp)} pages), after {A["generation"][:12]} '
          f'({len(ap_)} pages)')

    # ---- identity
    section('Identity')
    show('pages lost (uid before, not after)', [slug_b[u] for u in set(bp) - set(ap_)])
    show('pages added (uid after, not before)', sorted(slug_a[u] for u in set(ap_) - set(bp)))
    for field in ('slug', 'type', 'title', 'summary', 'tags'):
        show(f'{field} changed', [f'{slug_b[u]}: {bp[u][field]!r} -> {ap_[u][field]!r}' for u in common
                                  if bp[u][field] != ap_[u][field]])
    show('url not /library/<slug> after', [f'{slug_a[u]}: {p["url"]}' for u, p in ap_.items()
                                           if p['url'] != '/library/' + p['slug']])
    show('section not library after', [slug_a[u] for u, p in ap_.items() if p['section'] != 'library'])
    show('source unchanged', [slug_b[u] for u in common if bp[u]['source_sha256'] == ap_[u]['source_sha256']], 5)
    show('source changed', [slug_b[u] for u in common if bp[u]['source_sha256'] != ap_[u]['source_sha256']], 0)
    show('REVIEW HASH CHANGED', [slug_b[u] for u in common if bp[u]['review_sha256'] != ap_[u]['review_sha256']])

    # ---- navigation
    section('Navigation')
    collection_of_course = {c: v for c, v in COURSES.items()}

    def chain(trail, before):
        """A breadcrumb (the page's ancestors) as page slugs, Academics/Library dropped and a course step mapped to the
        collection the course became."""
        out = []
        for label, target in trail:
            if target in ('/academics', '/library', '/wiki/', '/research'):
                continue
            if target.startswith('/academics/'):
                c = collection_of_course.get(target.split('/')[2])
                out.append(c or '(eng-684)')
            elif target.startswith('page:'):
                out.append(target[5:].split('#')[0])
            else:
                out.append(target)
        return out

    show('breadcrumb root step not Library after',
         [slug_a[u] for u, p in ap_.items() if p['trail'][0] != ['Library', '/library']])
    diffs = []
    for u in common:
        b, a = chain(bp[u]['trail'], True), chain(ap_[u]['trail'], False)
        if b != a:
            diffs.append(f'{slug_b[u]}: {" / ".join(b) or "-"}  ->  {" / ".join(a) or "-"}')
    show('breadcrumb chain differs (course mapped to its collection)', diffs)
    show('breadcrumb step whose label is not its page\'s title after',
         [f'{slug_a[u]}: {label!r}' for u, p in ap_.items() for label, t in p['trail'][1:]
          if not t.startswith('page:') or ap_[uid_a[t[5:]]]['title'] != label])

    # The parent: before, the topic page or, for a course's topic page, the collection the course became.
    expected_parent = {}
    for c, topics in B.get('courses', {}).items():
        for t in topics:
            if t in uid_a:
                expected_parent[t] = COURSES.get(c)
    diffs = []
    for u in common:
        s = slug_b[u]
        want = expected_parent.get(s, bp[u].get('parent'))
        got = ap_[u].get('parent')
        if want != got:
            diffs.append(f'{s}: {want} -> {got}')
    show('parent differs from the old topic (or the course\'s collection)', diffs)

    diffs = []
    for u in common:
        if 'children' in bp[u] or 'children' in ap_[u]:
            b, a = bp[u].get('children', []), ap_[u].get('children', [])
            if b != a:
                diffs.append(f'{slug_b[u]}: {b} -> {a}')
            if bp[u].get('planned') != ap_[u].get('planned'):
                diffs.append(f'{slug_b[u]} planned: {bp[u].get("planned")} -> {ap_[u].get("planned")}')
    show('child list or planned list differs', diffs, 60)
    for c, topics in sorted(B.get('courses', {}).items()):
        coll = COURSES.get(c)
        if coll is None:
            print(f'- course {c}: retired ({len(topics)} topics before)')
            continue
        kids = ap_.get(uid_a.get(coll), {}).get('children', [])
        units = [k for k in kids if k in topics]
        ok = units == topics and kids[:len(topics)] == topics
        print(f'- course {c} -> {coll}: {len(topics)} topics; units in the same order: {units == topics}; '
              f'first in the collection: {kids[:len(topics)] == topics}' + ('' if ok else f'\n    - before {topics}'
                                                                             f'\n    - after  {kids}'))
    print(f'- browse site, collections before: {[c["slug"] for c in B["browse_site"].get("collections", [])]}')
    print(f'- browse site, collections after:  {[(c["slug"], c.get("listed")) for c in A["browse_site"]["collections"]]}')

    # ---- rendering
    section('Rendering')
    show('rendered HTML differs (links reduced to their target page)',
         [slug_b[u] for u in common if bp[u]['html_sha256'] != ap_[u]['html_sha256']])
    show('passages differ (heading, anchor, text)', [slug_b[u] for u in common if bp[u]['passages'] != ap_[u]['passages']])
    show('link targets differ', [f'{slug_b[u]}: -{sorted(set(bp[u]["links"]) - set(ap_[u]["links"]))} '
                                 f'+{sorted(set(ap_[u]["links"]) - set(bp[u]["links"]))}'
                                 for u in common if sorted(bp[u]['links']) != sorted(ap_[u]['links'])])
    show('backlinks differ', [f'{slug_b[u]}: -{sorted(set(bp[u]["backlinks"]) - set(ap_[u]["backlinks"]))} '
                              f'+{sorted(set(ap_[u]["backlinks"]) - set(bp[u]["backlinks"]))}'
                              for u in common if sorted(bp[u]['backlinks']) != sorted(ap_[u]['backlinks'])])
    show('media differ', [slug_b[u] for u in common if bp[u]['assets'] != ap_[u]['assets']])

    # ---- reviews and history
    section('Reviews and history')
    keys = Counter()
    diffs = []
    for u in common:
        rb, ra = bp[u]['review'], ap_[u]['review']
        if (rb is None) != (ra is None):
            diffs.append(f'{slug_b[u]}: {rb} -> {ra}')
            continue
        if rb is None:
            continue
        for k in sorted(set(rb) | set(ra)):
            if rb.get(k) != ra.get(k):
                keys[k] += 1
                if k not in ('revisions', 'first_published', 'summary'):
                    diffs.append(f'{slug_b[u]} {k}: {rb.get(k)!r} -> {ra.get(k)!r}')
    show('review status differs (beyond revision counts, first date and the summary line)', diffs)
    print(f'- review fields that differ, by field: {dict(keys)}')
    rev = [f'{slug_b[u]}: {bp[u]["review"]["revisions"]} -> {ap_[u]["review"]["revisions"]}' for u in common
           if bp[u]['review'] and ap_[u]['review'] and bp[u]['review'].get('revisions') != ap_[u]['review'].get('revisions')]
    show('revision count differs', rev, 10)
    first = [f'{slug_b[u]}: {bp[u]["review"]["first_published"]} -> {ap_[u]["review"]["first_published"]}' for u in common
             if bp[u]['review'] and ap_[u]['review']
             and bp[u]['review'].get('first_published') != ap_[u]['review'].get('first_published')]
    show('first published differs', first, 10)
    show('sitemap date differs', [f'{slug_b[u]}: {bp[u]["date"]} -> {ap_[u]["date"]}' for u in common
                                  if bp[u]['date'] != ap_[u]['date']], 10)

    # ---- search
    if 'search' in B and 'search' in A:
        section('Search')
        print(f'- hybrid before {B["hybrid"]}, after {A["hybrid"]}')
        for kind in ('lexical', 'full'):
            moved, lost, same = [], [], 0
            for key in sorted(B['search']):
                b, a = B['search'][key], A['search'].get(key)
                if a is None:
                    lost.append(key)
                    continue
                t = b['target']
                rb = b[kind].index(t) + 1 if t in b[kind] else None
                ra = a[kind].index(t) + 1 if t in a[kind] else None
                if rb == ra:
                    same += 1
                else:
                    moved.append(f'{key} {b["query"]!r} target {slug_b.get(t, t)}: rank {rb} -> {ra}')
            print(f'- {kind}: target rank the same on {same} of {len(B["search"])} queries')
            show(f'{kind}: target rank differs', moved)
            order, members = [], []
            for key in sorted(B['search']):
                if key not in A['search']:
                    continue
                a = [u for u in A['search'][key][kind] if u in bp]   # the new collection pages left out
                b = B['search'][key][kind][:len(a)]
                if b == a:
                    continue
                first = next(i for i, (x, y) in enumerate(zip(b, a)) if x != y) + 1
                line = (f'{key} {B["search"][key]["query"]!r}: from rank {first}; '
                        f'out {[slug_b[x] for x in b if x not in a]}, in {[slug_a[x] for x in a if x not in b]}')
                (order if set(a) == set(b) else members).append(line)
            new_in = Counter(slug_a[u] for key in A['search'] for u in A['search'][key][kind] if u not in bp)
            print(f'- {kind}: new collection pages in the top 20, by page: {dict(new_in)}')
            show(f'{kind}: top-20 list (new pages left out, cut to the same length) differs in order only', order, 10)
            show(f'{kind}: top-20 list (new pages left out, cut to the same length) differs in membership', members, 30)
        diffs, shown = [], 0
        for u, g in sorted(B.get('grouping', {}).items(), key=lambda x: slug_b.get(x[0], x[0])):
            ga = A.get('grouping', {}).get(u) or []
            if ga != g:
                shown += 1
            folds_b = {(x, y) for x, ys in g for y in ys}
            folds_a = {(x, y) for x, ys in ga for y in ys if x in bp and y in bp}
            # A fold can only change with the result list: compare the folds of the results both lists show.
            shown_b = {x for x, ys in g for x in [x, *ys]}
            shown_a = {x for x, ys in ga for x in [x, *ys]}
            both = shown_b & shown_a   # pages on both result pages (as a result or folded under one)
            fb = {f for f in folds_b if f[0] in both and f[1] in both}
            fa = {f for f in folds_a if f[0] in both and f[1] in both}
            if fb != fa:
                diffs.append(f'{slug_b[u]}: -{sorted((slug_b[x], slug_b[y]) for x, y in fb - fa)} '
                             f'+{sorted((slug_a[x], slug_a[y]) for x, y in fa - fb)}')
        print(f'- grouping of a landing page\'s title query: {shown} of {len(B.get("grouping", {}))} result pages differ '
              f'at all (new collection pages entering, near-ties)')
        show('a result shown by both folds a different landing page under it', diffs)

    # ---- sitemap
    section('Sitemap')
    before_urls, after_urls = set(B['sitemap']), set(A['sitemap'])
    print(f'- before {len(before_urls)} URLs, after {len(after_urls)}')
    page_urls_after = {'https://omnipedia.tech' + p['url'] for p in ap_.values()}
    show('pages missing from the sitemap after', sorted(page_urls_after - after_urls))
    old_page_urls = {'https://omnipedia.tech' + p['url'] for p in bp.values()}
    show('URLs only before (not a page URL)', sorted(before_urls - after_urls - old_page_urls))
    show('page URLs only before (each must redirect; see http_check.py)', sorted((before_urls & old_page_urls) - after_urls), 5)
    show('URLs only after', sorted(after_urls - before_urls), 300)
    return 0


if __name__ == '__main__':
    sys.exit(main())
