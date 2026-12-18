"""Backfill the review ledger's review_sha256 column (docs/design/tree-migration.md, release 2).

    .venv/Scripts/python.exe -m tools.analysis.rehash_ledger [--ledger PATH] [--repo PATH] [--dry-run]

For each row of docs/review-ledger.tsv with a content_sha256, find the text it reviewed: the blob, in the page's
git history, whose whole-file hash (CRLF read as LF, as the column is written) equals it, and write that text's
review hash (app/review_status.py, review_sha256) into review_sha256. The page's history is every text of its
lineage: the files of every slug joined to the row's slug by a rename in git (`git log -M`, the detection
`--follow` uses) or by SLUG_ALIASES in app/routes.py, in any section and whether or not they still exist, read
from the whole history of app/content in one pass, plus the working tree's page files.

A row with no matching blob, or whose text has no review hash, keeps an empty review_sha256 and is printed. Rows
without a content_sha256 are left byte for byte. The header gains the column (tools/analysis/ledger.py, ensure);
the file's line endings are kept. Idempotent: a second run writes the same file.
"""
import argparse
import hashlib
import re
import subprocess
import sys
from pathlib import Path

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    __package__ = 'tools.analysis'

from . import ledger  # noqa: E402
from .corpus import REPO, load_app_module  # noqa: E402

_RAW = re.compile(r'^:+((?:\d{6} )+)((?:[0-9a-f]{40} )+)[A-Z0-9 ]+\t(.+)$')   # a raw diff line (merges: several)
_NULL = '0' * 40
_PAGE = re.compile(r'^app/content/[^/]+/([^/]+)\.md$')


def _git(repo, *args, input=None):
    return subprocess.run(['git', '-c', 'core.quotepath=off', *args], cwd=repo, input=input, capture_output=True,
                          check=True).stdout


def slug_aliases(repo):
    """SLUG_ALIASES from app/routes.py, read without importing the site (as tools/db/update_page_lock.py does)."""
    import ast
    path = Path(repo) / 'app' / 'routes.py'
    if not path.exists():
        return {}
    for node in ast.parse(path.read_text(encoding='utf-8')).body:
        if isinstance(node, ast.Assign) and any(getattr(t, 'id', None) == 'SLUG_ALIASES' for t in node.targets):
            return ast.literal_eval(node.value)
    return {}


def _blobs(repo, shas):
    """{sha: bytes} through one `git cat-file --batch`."""
    shas = sorted(shas)
    if not shas:
        return {}
    out = _git(repo, 'cat-file', '--batch', input=''.join(s + '\n' for s in shas).encode())
    result, pos = {}, 0
    for sha in shas:
        end = out.index(b'\n', pos)
        header = out[pos:end].split()
        if len(header) == 3 and header[1] == b'blob':
            size = int(header[2])
            result[sha] = out[end + 1:end + 1 + size]
            pos = end + 1 + size + 1
        else:
            pos = end + 1
    return result


class History:
    """Every text any page file has had, in one pass over the history of app/content (`git log -m -M --raw` from
    HEAD, merges against each parent): its blobs, grouped into lineages of slugs joined by renames (git's rename
    detection, as `git log --follow` uses it) and by SLUG_ALIASES; plus the working tree's page files."""

    def __init__(self, repo):
        repo = Path(repo)
        out = _git(repo, 'log', '--raw', '--no-abbrev', '-m', '-M', '--format=', 'HEAD', '--', 'app/content')
        parent = {}

        def find(x):
            parent.setdefault(x, x)
            while parent[x] != x:
                parent[x] = parent[parent[x]]
                x = parent[x]
            return x

        def union(a, b):
            parent[find(a)] = find(b)

        blobs_of = {}
        for line in out.decode('utf-8', 'replace').splitlines():
            m = _RAW.match(line)
            if not m:
                continue
            slugs = [g.group(1) for g in map(_PAGE.match, m.group(3).split('\t')) if g]
            if not slugs:
                continue
            for other in slugs[1:]:
                union(slugs[0], other)                 # a rename joins the old and the new slug
            for sha in m.group(2).split():
                if sha != _NULL:
                    blobs_of.setdefault(sha, set()).update(slugs)
        for old, new in slug_aliases(repo).items():
            union(old, new)
        self.find = find
        texts = _blobs(repo, blobs_of)
        files = [(p.stem, p.read_bytes()) for s in ('wiki', 'library') for p in (repo / 'app' / 'content' / s).glob('*.md')]
        self.texts = {}                                # (lineage, whole-file hash) -> bytes
        for sha, data in texts.items():
            for slug in blobs_of[sha]:
                self._add(slug, data)
        for slug, data in files:
            self._add(slug, data)

    def _add(self, slug, data):
        self.texts.setdefault((self.find(slug), hashlib.sha256(data.replace(b'\r\n', b'\n')).hexdigest()), data)

    def text(self, slug, digest):
        """The bytes of the text with that whole-file hash in the slug's lineage, or None."""
        return self.texts.get((self.find(slug), digest))


def rehash(path=ledger.LEDGER, repo=REPO, write=True):
    """Fill review_sha256 in the ledger at `path`. Returns {'rows', 'hashed', 'matched', 'unmatched': [(line, slug,
    reason)]}; rows counts every row, hashed those with a content_sha256."""
    RS = load_app_module('review_status')
    path, repo = Path(path), Path(repo)
    history = History(repo)
    data = path.read_bytes()
    lines = data.split(b'\n')
    end = b''
    if lines and lines[-1] == b'':
        lines.pop()
        end = b'\n'
    header = lines[0].rstrip(b'\r').decode('utf-8').split('\t')
    if header not in [ledger.FIELDS, *ledger.OLD_HEADERS]:
        raise SystemExit(f'{path}: unexpected header {header!r}')
    cr = b'\r' if lines[0].endswith(b'\r') else b''
    out = ['\t'.join(ledger.FIELDS).encode('utf-8') + cr]
    report = {'rows': 0, 'hashed': 0, 'matched': 0, 'unmatched': []}
    for number, raw in enumerate(lines[1:], start=2):
        report['rows'] += 1
        row_cr = b'\r' if raw.endswith(b'\r') else b''
        fields = raw.rstrip(b'\r').decode('utf-8').split('\t')
        digest = fields[7].strip() if len(fields) > 7 else ''
        if not digest:
            out.append(raw)
            continue
        report['hashed'] += 1
        slug = fields[1]
        text = history.text(slug, digest)
        review = RS.review_sha256(text) if text is not None else None
        if review:
            report['matched'] += 1
        else:
            report['unmatched'].append((number, slug, 'no blob with this content_sha256' if text is None
                                        else 'the text has no review hash'))
        fields = fields[:8]
        if review:
            fields.append(review)
        out.append('\t'.join(fields).encode('utf-8') + row_cr)
    new = b'\n'.join(out) + end
    if write and new != data:
        path.write_bytes(new)
    report['changed'] = new != data
    return report


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    ap.add_argument('--ledger', default=str(ledger.LEDGER))
    ap.add_argument('--repo', default=str(REPO))
    ap.add_argument('--dry-run', action='store_true', help='report only; write nothing')
    args = ap.parse_args(argv)
    r = rehash(args.ledger, args.repo, write=not args.dry_run)
    print(f'{r["rows"]} rows, {r["hashed"]} with a content_sha256: {r["matched"]} matched, '
          f'{len(r["unmatched"])} unmatched; {"changed" if r["changed"] else "unchanged"}'
          + (' (dry run)' if args.dry_run else ''))
    for number, slug, reason in r['unmatched']:
        print(f'  line {number}: {slug}: {reason}')
    return 0


if __name__ == '__main__':
    sys.exit(main())
