"""Per-page facts of a warehouse, for the tree migration's acceptance run: run it after loading the old tree and again
after loading the new one, then compare the two files with --compare.

    DB_URL=<local database> python tools/tree_migration/warehouse_facts.py --out FILE
    python tools/tree_migration/warehouse_facts.py --compare BEFORE AFTER

Per page uid: slug, section, type, title, status, parent (topic_page_id's slug), course, content and review hashes,
the revisions (commit, path, mechanical), the review state of review.page_review_status, and the counts of
sections, passages, outgoing links and citations. Per ledger row (review.ledger, keyed by its line in the ledger and
checked against its text): the page uid it resolves to, the reviewed revision as a stable identity (the revision's
page uid and commit, never its id), how it was matched, and the reviewed content and review hashes (Codex review of
#376, finding 8). Never point DB_URL at Azure.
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
Q_LEDGER = """
SELECT l.source_line, CONVERT(varchar(64), HASHBYTES('SHA2_256', l.row_text), 2) AS row_sha256, l.page_slug,
       l.pass_name, CONVERT(varchar(10), l.review_date, 23) AS review_date, CONVERT(varchar(36), p.page_uid) AS uid,
       CONVERT(varchar(36), rp.page_uid) AS revision_uid, r.git_commit_sha AS revision_commit,
       r.mechanical AS revision_mechanical, l.revision_match,
       CONVERT(varchar(64), l.reviewed_content_sha256, 2) AS reviewed_content_sha256,
       CONVERT(varchar(64), l.reviewed_review_sha256, 2) AS reviewed_review_sha256,
       CONVERT(varchar(64), r.review_sha256, 2) AS revision_review_sha256
FROM review.ledger AS l
LEFT JOIN content.page AS p ON p.page_id = l.page_id
LEFT JOIN content.page_revision AS r ON r.revision_id = l.reviewed_revision_id
LEFT JOIN content.page AS rp ON rp.page_id = r.page_id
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
        ledger = {str(r['source_line']): {k: (v.lower() if isinstance(v, str) and k.endswith(('uid', 'sha256')) else
                                              bool(v) if k == 'revision_mechanical' and v is not None else v)
                                          for k, v in r.items() if k != 'source_line'}
                  for r in (dict(x._mapping) for x in c.execute(text(Q_LEDGER)))}
        loads = [dict(x._mapping) for x in c.execute(text(
            'SELECT load_id, git_sha, parser_version, status FROM meta.[load] ORDER BY load_id'))]
    eng.dispose()
    with open(out, 'w', encoding='utf-8') as f:
        json.dump({'pages': pages, 'ledger': ledger, 'loads': loads}, f, indent=1, sort_keys=True, default=str)
    print(f'{len(pages)} pages, {len(ledger)} ledger rows, {len(loads)} loads to {out}')


LEDGER_FIELDS = ('uid', 'revision_match', 'reviewed_content_sha256', 'reviewed_review_sha256')


def compare_ledger(B, A, mechanical, show):
    """Per ledger row: the same page, the same reviewed revision (page uid and commit), the same match and reviewed
    hashes. A row whose reviewed revision moved to a revision of a mechanical commit (the migration's) is listed
    apart, allowed only when that revision has the same review hash as the row's reviewed review hash."""
    print(f'## Ledger rows: {len(B)} before, {len(A)} after')
    common = sorted(set(B) & set(A), key=int)
    show('rows lost', sorted(set(B) - set(A), key=int))
    show('rows added', sorted(set(A) - set(B), key=int))
    show('row text changed', [k for k in common if B[k]['row_sha256'] != A[k]['row_sha256']])
    for f in LEDGER_FIELDS:
        show(f'{f} differs', [f'line {k} ({B[k]["page_slug"]}, {B[k]["pass_name"]}): {B[k][f]} -> {A[k][f]}'
                              for k in common if B[k][f] != A[k][f]])
    moved_ok, moved_bad = [], []
    for k in common:
        b, a = (B[k]['revision_uid'], B[k]['revision_commit']), (A[k]['revision_uid'], A[k]['revision_commit'])
        if b == a:
            continue
        line = f'line {k} ({B[k]["page_slug"]}, {B[k]["pass_name"]}): {b[1] and b[1][:7]} -> {a[1] and a[1][:7]}'
        same_review = (A[k]['revision_review_sha256'] is not None
                       and A[k]['revision_review_sha256'] == A[k]['reviewed_review_sha256'])
        (moved_ok if a[1] in mechanical and b[0] == a[0] and same_review else moved_bad).append(line)
    show('REVIEWED REVISION CHANGED', moved_bad)
    show('reviewed revision moved to an equivalent mechanical revision (same page, same review hash)', moved_ok)
    print(f'- rows resolving to a revision, before and after: {sum(1 for k in B if B[k]["revision_commit"])}, '
          f'{sum(1 for k in A if A[k]["revision_commit"])}')
    print(f'- revision_match after: {dict(Counter(A[k]["revision_match"] for k in A))}')


def compare(before, after, mechanical=()):
    both = [json.load(open(x, encoding='utf-8')) for x in (before, after)]
    B, A = both[0]['pages'], both[1]['pages']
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
    if 'ledger' in both[0] and 'ledger' in both[1]:
        compare_ledger(both[0]['ledger'], both[1]['ledger'], set(mechanical), show)
    else:
        print('## Ledger rows: not in both files (dumped before the ledger was added)')


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument('--out')
    ap.add_argument('--compare', nargs=2)
    ap.add_argument('--mechanical', nargs='*', default=(),
                    help='full ids of the commits whose revisions may take a review over unchanged (the migration)')
    args = ap.parse_args(argv)
    if args.compare:
        compare(*args.compare, mechanical=args.mechanical)
    else:
        dump(args.out)


if __name__ == '__main__':
    main()
