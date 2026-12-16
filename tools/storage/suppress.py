"""Add redacted hashes to the blob suppression record (content store step 4; docs/design/content-store.md, section 10).

    python tools/storage/suppress.py HASH [HASH ...]     # add; prints the record
    HASHES="h1 h2" python tools/storage/suppress.py --from-env HASHES   # the same (the redact workflow)
    python tools/storage/suppress.py --show              # the record

Writes `visibility/suppressed.json` in the store with a conditional write (a union, retried on a conflict), so two
redactions in quick succession can never overwrite each other and the version only increases. The store is
STORE_SAS_URL (never printed) or --store-dir. Run by tools/redact.py, locally or through the `redact` workflow
(.github/workflows/redact.yml), which holds the SAS. Prints hashes and versions only, never page text.
"""
import argparse
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
if 'app' not in sys.modules:   # a bare package: app/__init__.py would build the whole site
    import types
    _pkg = types.ModuleType('app')
    _pkg.__path__ = [str(ROOT / 'app')]
    sys.modules['app'] = _pkg


def store_from(args):
    from app import blob_provider as BP
    if args.store_dir:
        return BP.DirStore(args.store_dir)
    url = os.environ.get('STORE_SAS_URL')
    if not url:
        raise SystemExit('suppress: no store (STORE_SAS_URL or --store-dir)')
    try:
        return BP.HttpStore(sas_url=url)
    except ValueError as e:   # the message never contains the URL
        raise SystemExit(f'suppress: {e}') from None


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    p.add_argument('hashes', nargs='*', help='source hashes (sha256, 64 lowercase hex characters)')
    p.add_argument('--from-env', metavar='NAME', help='read the hashes from this environment variable (any whitespace)')
    p.add_argument('--show', action='store_true', help='print the record and write nothing')
    p.add_argument('--store-dir', help='a local store (tests, trials)')
    args = p.parse_args(argv)
    from app import blob_provider as BP
    hashes = list(args.hashes) + (os.environ.get(args.from_env, '').split() if args.from_env else [])
    if not args.show and not hashes:
        print('suppress: no hashes given (use --show to print the record)', file=sys.stderr)
        return 2
    store = store_from(args)
    if args.show:
        rec, _ = BP.read_record(store)
        report(rec or (0, frozenset()))
        return 0
    hashes = [h.strip().lower() for h in hashes]
    try:
        version, held = BP.add_to_record(store, hashes)
    except ValueError as e:
        print(f'suppress: {e}', file=sys.stderr)
        return 2
    missing = set(hashes) - set(held)
    if missing:
        print(f'suppress: not recorded: {sorted(missing)}', file=sys.stderr)
        return 1
    report((version, held))
    return 0


def report(record):
    """The record, as tools/redact.py reads it from the workflow's log (hashes are public: git mirrors them)."""
    version, hashes = record
    print(f'record: version {version}, {len(hashes)} hashes')
    print('record hashes: ' + ' '.join(sorted(hashes)))


if __name__ == '__main__':
    sys.exit(main())
