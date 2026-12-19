"""Per-page facts of a warehouse, for the tree migration's acceptance run: run it after loading the old tree and again
after loading the new one, then compare the two files with --compare.

    DB_URL=<local database> python tools/tree_migration/warehouse_facts.py --out FILE
    python tools/tree_migration/warehouse_facts.py --compare BEFORE AFTER

Per page uid: slug, section, type, title, status, parent (topic_page_id's slug), course, content and review hashes,
the revisions (commit, path, mechanical), the review state of review.page_review_status, and the counts of
sections, passages, outgoing links and citations. Never point DB_URL at Azure.
"""
import argparse
import json
import os
import sys
from collections import Counter

Q_PAGES = """
SELECT CONVERT(varchar(36), p.page_uid) AS uid, p.slug, p.section, p.type, p.title, p.publication_status AS status,
       t.slug AS parent, p.course, CONVERT(varchar(64), p.content_sha256, 2) AS content_sha256,
       CONVERT(varchar(64), p.review_sha256, 2) AS review_sha256, p.word_count,
       s.review_state, s.reviews, s.last_review_date
FROM content.page AS p
LEFT JOIN content.page AS t ON t.page_id = p.topic_page_id
LEFT JOIN review.page_review_status AS s ON s.page_id = p.page_id
"""
Q_REVISIONS = """
SELECT CONVERT(varchar(36), p.page_uid) AS uid, r.git_commit_sha, r.source_path, r.mechanical
FROM content.page_revision AS r JOIN content.page AS p ON p.page_id = r.page_id
ORDER BY r.committed_at, r.revision_id
"""
COUNTS = {
    'sections': 'SELECT CONVERT(varchar(36), p.page_uid), COUNT(*) FROM content.section AS x '
                'JOIN content.page AS p ON p.page_id = x.page_id GROUP BY p.page_uid',
    'passages': 'SELECT CONVERT(varchar(36), p.page_uid), COUNT(*) FROM content.passage AS x '
                'JOIN content.page AS p ON p.page_id = x.page_id GROUP BY p.page_uid',
    'links': 'SELECT CONVERT(varchar(36), p.page_uid), COUNT(*) FROM content.link AS x '
             'JOIN content.section AS s ON s.section_id = x.from_section_id '
             'JOIN content.page AS p ON p.page_id = s.page_id GROUP BY p.page_uid',
    'citations': 'SELECT CONVERT(varchar(36), p.page_uid), COUNT(*) FROM bib.citation AS x '
                 'JOIN content.page AS p ON p.page_id = x.page_id GROUP BY p.page_uid',
}


def dump(out):
    from sqlalchemy import create_engine, text
    url = os.environ.get('DB_URL', '')
    if 'localhost' not in url and '127.0.0.1' not in url:
        sys.exit('DB_URL must name a local database')
    eng = create_engine(url)
    with eng.connect() as c:
        pages = {r['uid'].lower(): {k: (str(v) if v is not None and k == 'last_review_date' else v)
                                    for k, v in r.items() if k != 'uid'}
                 for r in (dict(x._mapping) for x in c.execute(text(Q_PAGES)))}
        for p in pages.values():
            p['revisions'] = []
        for r in c.execute(text(Q_REVISIONS)):
            pages[r.uid.lower()]['revisions'].append([r.git_commit_sha, r.source_path, bool(r.mechanical)])
        for name, q in COUNTS.items():
            for uid, n in c.execute(text(q)):
                pages[uid.lower()][name] = n
        loads = [dict(x._mapping) for x in c.execute(text(
            'SELECT load_id, git_sha, parser_version, status FROM meta.[load] ORDER BY load_id'))]
    eng.dispose()
    with open(out, 'w', encoding='utf-8') as f:
        json.dump({'pages': pages, 'loads': loads}, f, indent=1, sort_keys=True, default=str)
    print(f'{len(pages)} pages, {len(loads)} loads to {out}')


def compare(before, after):
    B = json.load(open(before, encoding='utf-8'))['pages']
    A = json.load(open(after, encoding='utf-8'))['pages']
    common = sorted(set(B) & set(A), key=lambda u: B[u]['slug'])

    def show(label, items, limit=30):
        items = list(items)
        print(f'- {label}: {len(items)}')
        for x in items[:limit]:
            print(f'    - {x}')
        if len(items) > limit:
            print(f'    - ... {len(items) - limit} more')
    print(f'# Warehouse: {len(B)} pages before, {len(A)} after')
    show('uids lost', [B[u]['slug'] for u in set(B) - set(A)])
    show('uids added', sorted(A[u]['slug'] for u in set(A) - set(B)))
    for k in ('slug', 'type', 'title', 'status', 'word_count', 'sections', 'passages', 'links', 'citations'):
        show(f'{k} differs', [f'{B[u]["slug"]}: {B[u].get(k)!r} -> {A[u].get(k)!r}' for u in common
                              if B[u].get(k) != A[u].get(k)])
    show('section after not library', [A[u]['slug'] for u in A if A[u]['section'] != 'library'])
    show('course after not null', [A[u]['slug'] for u in A if A[u]['course'] is not None])
    print(f'- parent changed: {sum(1 for u in common if B[u]["parent"] != A[u]["parent"])} '
          f'(by change: {dict(Counter((B[u]["parent"] is None, A[u]["parent"]) for u in common if B[u]["parent"] != A[u]["parent"] and B[u]["parent"] is not None))})')
    show('parent changed from a page to another page',
         [f'{B[u]["slug"]}: {B[u]["parent"]} -> {A[u]["parent"]}' for u in common
          if B[u]['parent'] is not None and B[u]['parent'] != A[u]['parent']])
    show('REVIEW HASH CHANGED', [B[u]['slug'] for u in common if B[u]['review_sha256'] != A[u]['review_sha256']])
    show('review state changed', [f'{B[u]["slug"]}: {B[u]["review_state"]} -> {A[u]["review_state"]}' for u in common
                                  if B[u]['review_state'] != A[u]['review_state']])
    show('review count or last review date changed', [B[u]['slug'] for u in common
                                                      if (B[u]['reviews'], B[u]['last_review_date'])
                                                      != (A[u]['reviews'], A[u]['last_review_date'])])
    lost, extra, marks = [], Counter(), Counter()
    for u in common:
        rb = [r[0] for r in B[u]['revisions']]
        ra = [r[0] for r in A[u]['revisions']]
        if ra[:len(rb)] != rb:
            lost.append(f'{B[u]["slug"]}: {len(rb)} -> {len(ra)}')
        extra[len(ra) - len(rb)] += 1
        marks[sum(1 for r in A[u]['revisions'] if r[2])] += 1
    show('history not kept (the old revisions are not the first of the new)', lost)
    print(f'- revisions added per page: {dict(sorted(extra.items()))}')
    print(f'- revisions marked mechanical per page: {dict(sorted(marks.items()))}')
    paths = Counter(r[1].rsplit('/', 1)[0] for u in A for r in A[u]['revisions'][-1:])
    print(f'- latest revision path, by directory: {dict(paths)}')


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--out')
    ap.add_argument('--compare', nargs=2)
    args = ap.parse_args(argv)
    if args.compare:
        compare(*args.compare)
    else:
        dump(args.out)


if __name__ == '__main__':
    main()
