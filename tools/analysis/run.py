"""Command line for the content analysis tools.

    python -m tools.analysis all                 # corpus, inventory, links, refs, lint, overlap, terms
    python -m tools.analysis inventory|links|refs|lint|overlap|terms|corpus
    python -m tools.analysis refs --check-urls --url-limit 20
    python -m tools.analysis ledger add --page okapi-bm25 --pass prose-1 --reviewer agent --verdict pass
    python -m tools.analysis ledger coverage [--pass prose-1]

Run from the repository root with the project venv. Outputs go to
tools/analysis/out/ (gitignored) unless --out says otherwise.
"""
import argparse
import json
import sys
import time
from pathlib import Path

from . import corpus as corpus_mod
from . import inventory, ledger, lint, links, overlap, refs, terms
from .corpus import write_json

OUT = Path(__file__).with_name('out')


def _write(out, name, text):
    path = Path(out) / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(text, encoding='utf-8', newline='\n')
    return path


def cmd_corpus(c, args):
    c.to_json(Path(args.out) / 'corpus.json', text=not args.no_text)
    return f'corpus: {len(c.pages)} pages -> corpus.json'


def cmd_inventory(c, args):
    rs = inventory.rows(c)
    write_json(Path(args.out) / 'inventory.json', rs)
    _write(args.out, 'inventory.csv', inventory.to_csv(rs))
    _write(args.out, 'inventory.md', inventory.markdown_report(rs))
    return f"inventory: {len(rs)} rows, {sum(r['words'] for r in rs):,} words -> inventory.csv/.json/.md"


def cmd_links(c, args):
    d = links.analyze(c)
    write_json(Path(args.out) / 'links.json', d)
    _write(args.out, 'links.md', links.markdown_report(d))
    s = d['summary']
    return (f"links: {s['links']} links, {s['orphans']} orphans, {s['dead_ends']} dead ends, "
            f"{s['planned_links']} planned -> links.json/.md")


def cmd_refs(c, args):
    d = refs.analyze(c)
    url_results = None
    if args.check_urls:
        urls = refs.all_urls(d)
        cache = refs.check_urls(urls, Path(args.out) / 'url-cache.json', delay=args.url_delay, limit=args.url_limit)
        url_results = {u: cache[u] for u in urls if u in cache}
        d['url_check'] = url_results
    md = refs.markdown_report(d, url_results)
    write_json(Path(args.out) / 'references.json', d)
    _write(args.out, 'references.md', md)
    s = d['summary']
    return (f"refs: {s['entries']} entries, {s['works']} works, {s['unparsed']} unparsed, "
            f"{s['near_matches']} possible duplicates -> references.json/.md")


def cmd_lint(c, args):
    d = lint.run(c)
    write_json(Path(args.out) / 'lint.json', d)
    _write(args.out, 'lint.md', lint.markdown_report(d))
    sev = d['summary']['by_severity']
    return f"lint: {d['summary']['findings']} findings {sev} -> lint.json/.md"


def cmd_overlap(c, args):
    d = overlap.analyze(c)
    write_json(Path(args.out) / 'overlap.json', d)
    _write(args.out, 'overlap.md', overlap.markdown_report(d))
    s = d['summary']
    return (f"overlap: {s['page_pairs']} page pairs ({s['near_duplicate']} near-duplicate, {s['parallel']} parallel, "
            f"{s['expected']} expected, {s['weak']} weak), {s['clusters']} clusters -> overlap.json/.md")


def cmd_terms(c, args):
    d = terms.analyze(c)
    write_json(Path(args.out) / 'terms.json', d)
    _write(args.out, 'terms.md', terms.markdown_report(d))
    _write(args.out, 'glossary-draft.txt', terms.glossary_draft(d))
    s = d['summary']
    return (f"terms: {s['terms']} terms, {s['glossary_candidates']} glossary candidates, "
            f"{s['candidate_links']} candidate links -> terms.json/.md, glossary-draft.txt")


COMMANDS = {'corpus': cmd_corpus, 'inventory': cmd_inventory, 'links': cmd_links, 'refs': cmd_refs, 'lint': cmd_lint,
            'overlap': cmd_overlap, 'terms': cmd_terms}


def main(argv=None):
    if hasattr(sys.stdout, 'reconfigure'):
        sys.stdout.reconfigure(encoding='utf-8')
    ap = argparse.ArgumentParser(prog='python -m tools.analysis', description=__doc__.split('\n')[0])
    ap.add_argument('--out', default=str(OUT), help='output directory (default tools/analysis/out)')
    sub = ap.add_subparsers(dest='command', required=True)
    for name in ('all', *COMMANDS):
        p = sub.add_parser(name)
        if name in ('corpus', 'all'):
            p.add_argument('--no-text', action='store_true', help='leave paragraph text out of corpus.json')
        if name in ('refs', 'all'):
            p.add_argument('--check-urls', action='store_true', help='resolve DOIs and URLs (network; off by default)')
            p.add_argument('--url-limit', type=int, default=None, help='check at most this many uncached URLs')
            p.add_argument('--url-delay', type=float, default=1.0, help='seconds between requests to one host')
    lp = sub.add_parser('ledger', help='review ledger (docs/review-ledger.tsv)')
    lsub = lp.add_subparsers(dest='action', required=True)
    a = lsub.add_parser('add')
    a.add_argument('--page', required=True)
    a.add_argument('--pass', dest='pass_name', required=True)
    a.add_argument('--reviewer', required=True, help="'agent' or 'human', optionally ':name'")
    a.add_argument('--verdict', required=True, choices=ledger.VERDICTS)
    a.add_argument('--checks', default='')
    a.add_argument('--notes', default='')
    a.add_argument('--date', default=None)
    cov = lsub.add_parser('coverage')
    cov.add_argument('--pass', dest='pass_name', default=None)
    cov.add_argument('--json', action='store_true')
    args = ap.parse_args(argv)

    if args.command == 'ledger':
        if args.action == 'add':
            try:
                row = ledger.add(args.page, args.pass_name, args.reviewer, args.verdict, args.checks, args.notes,
                                 args.date)
            except ValueError as e:
                print(f'ledger add: {e}', file=sys.stderr)
                return 2
            print('added:', '\t'.join(row.values()))
        else:
            report = ledger.coverage(args.pass_name)
            print(json.dumps(report, indent=1) if args.json else ledger.coverage_text(report), end='')
        return 0

    t0 = time.perf_counter()
    c = corpus_mod.load()
    print(f'loaded {len(c.pages)} pages in {time.perf_counter() - t0:.1f}s')
    names = list(COMMANDS) if args.command == 'all' else [args.command]
    for name in names:
        t = time.perf_counter()
        msg = COMMANDS[name](c, args)
        print(f'{msg} ({time.perf_counter() - t:.1f}s)')
    print(f'done in {time.perf_counter() - t0:.1f}s; outputs in {args.out}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
