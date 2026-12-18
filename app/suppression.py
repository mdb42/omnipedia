"""Suppression with provenance (content store step 3d; docs/design/content-store.md, section 10).

A **redaction** suppresses access to an exact text, keyed by its source hash (the manifest's `source_sha256`: SHA-256
of the page file with CRLF as LF). The **suppression record** lists the redacted hashes (no text, no reasons) with a
version that only increases. Until the blob provider (step 4) its one home is `app/content/suppressed.json`:

    {"format": 1, "version": 3, "hashes": ["<sha256>", ...]}

No file means version 0 and nothing suppressed. A record that cannot be read raises: the builder fails (the deploy
gate) and a startup refuses the generation, so an unreadable record never serves what it may name (fail closed).

**Provenance.** What a page shows draws on its own source and on the source of every page whose title, slug or
summary it shows: the pages it links to (link text, in the body, the search index and the passages), the pages that
link to it (its backlinks), its ancestors (the breadcrumb, the API's `parent`) and its members (the pages naming
it as their parent, listed on unit and collection pages and in the API). A page is **redacted** when its own hash is
suppressed (answered 410) and **withheld** when its provenance includes a suppressed hash: answered 503 until a clean
generation is active.

**Conservative mode.** While any page of the active generation is redacted or withheld, everything assembled from many
pages (search, the search index, bibliography, browse, listings, course and home pages, the sitemap, llms.txt and
/mcp) answers 503 too; only unaffected pages, static files and the fixed pages in ALWAYS_SERVED are served. The fix
commit that removes the text ends it. Suppression takes precedence over availability.
"""
import json
from pathlib import Path

FORMAT = 1
RECORD = Path(__file__).resolve().parent / 'content' / 'suppressed.json'
ALWAYS_SERVED = ('/api/version', '/robots933456.txt', '/robots.txt', '/contact', '/privacy', '/openapi.json')
PAGE_PREFIXES = ('/wiki/', '/library/', '/research/', '/api/page/')


class Suppression:
    """What the active generation may not serve. Immutable."""
    __slots__ = ('version', 'hashes', 'redacted', 'withheld', 'sources')

    def __init__(self, version=0, hashes=frozenset(), redacted=frozenset(), withheld=frozenset(), sources=None):
        for name, value in (('version', version), ('hashes', frozenset(hashes)), ('redacted', frozenset(redacted)),
                            ('withheld', frozenset(withheld))):
            object.__setattr__(self, name, value)
        # slug -> source hash of every page of the generation, so a newer record can be applied without a rebuild
        # (reapply); None for a test build.
        object.__setattr__(self, 'sources', None if sources is None else dict(sources))

    def __setattr__(self, name, value):
        raise AttributeError('Suppression is immutable')

    @property
    def active(self):
        return bool(self.redacted or self.withheld)

    def state(self):
        """For the generation digest."""
        return [self.version, sorted(self.redacted), sorted(self.withheld)]


NONE = Suppression()


def record_path(root=None):
    """The record of a working tree (this one by default: RECORD, which tests may point elsewhere)."""
    return RECORD if root is None else Path(root) / 'app' / 'content' / 'suppressed.json'


def load(path=None):
    """The record as (version, frozenset of hashes); (0, empty) without the file. Raises ValueError if unreadable
    (including a link to a missing file: only a plain absence means nothing is suppressed)."""
    path = Path(path) if path is not None else RECORD
    try:
        data = path.read_bytes()
    except FileNotFoundError:
        if path.is_symlink():
            raise ValueError(f'suppression record {path} is a link to a missing file') from None
        return 0, frozenset()
    except OSError as e:
        raise ValueError(f'suppression record {path} cannot be read: {e}') from e
    return parse(data, path)


def parse(data, label='the suppression record'):
    """(version, frozenset of hashes) from a record's bytes; raises ValueError if malformed."""
    path = label
    try:
        rec = json.loads(data.decode('utf-8'))
    except (UnicodeDecodeError, ValueError) as e:
        raise ValueError(f'suppression record {path} cannot be read: {e}') from e
    ok = (isinstance(rec, dict) and type(rec.get('format')) is int and rec['format'] == FORMAT
          and type(rec.get('version')) is int
          and rec['version'] >= 0 and isinstance(rec.get('hashes'), list)
          and all(isinstance(h, str) and len(h) == 64 and all(c in '0123456789abcdef' for c in h)
                  for h in rec['hashes']))
    if not ok:
        raise ValueError(f'suppression record {path} is malformed (format 1: version, hashes as lowercase SHA-256)')
    if rec['hashes'] and rec['version'] == 0:
        raise ValueError(f'suppression record {path} lists hashes at version 0')
    return rec['version'], frozenset(rec['hashes'])


def to_bytes(record):
    """A record's file (sorted hashes, so equal records are equal bytes)."""
    version, hashes = record
    return (json.dumps({'format': FORMAT, 'version': version, 'hashes': sorted(hashes)}, indent=1) + '\n').encode()


def union(a, b):
    """The union of two records, with a version that only increases: the newer record if it already holds every hash
    of the other, else every hash of both at a version above either. Either copy can restore the other."""
    newer, older = (a, b) if (a[0], len(a[1])) >= (b[0], len(b[1])) else (b, a)
    if newer[1] >= older[1]:
        return (max(newer[0], 1) if newer[1] else newer[0]), frozenset(newer[1])   # never hashes at version 0
    return max(a[0], b[0]) + 1, frozenset(a[1] | b[1])


def cover(a, b):
    """What a process must serve under when it has read both records: every hash of both, at the higher version. Not
    a record to write (a writer uses union, whose version rises when hashes are added); it invents no version."""
    return max(a[0], b[0]), frozenset(a[1] | b[1])


def covers(sup, record):
    """Whether a Suppression already applies everything a record says."""
    return sup is not None and record[1] <= sup.hashes and record[0] <= sup.version


def reapply(sup, record, articles):
    """The Suppression of the same generation under a newer record (None if it cannot be applied: a test build)."""
    if sup is None or sup.sources is None:
        return None
    return apply(record, articles, sup.sources)


def neighbours(articles):
    """slug -> the other pages whose title, slug or summary it shows (see Provenance above)."""
    out = {s: set() for s in articles}
    for s, a in articles.items():
        for t in a['links']:
            if t in articles and t != s:
                out[s].add(t)        # its link text
                out[t].add(s)        # the target's backlinks
        parent, seen = a.get('parent'), {s}
        if parent in articles and parent != s:
            out[parent].add(s)       # the parent lists its members
        while parent in articles and parent not in seen:
            out[s].add(parent)       # the breadcrumb and the API's parent
            seen.add(parent)
            parent = articles[parent].get('parent')
    return out


def provenance(articles, hashes):
    """slug -> the source hashes it draws on: its own and its neighbours'. hashes: slug -> sha256 for every page
    (a page without one would escape suppression, so it raises)."""
    missing = set(articles) - set(hashes)
    if missing:
        raise ValueError(f'suppression: no source hash for {sorted(missing)[:5]}')
    near = neighbours(articles)
    return {s: frozenset({hashes[s]} | {hashes[t] for t in near[s]}) for s in articles}


def apply(record, articles, hashes):
    """The Suppression of a generation: record = (version, hashes) from load()."""
    version, suppressed = record
    prov = provenance(articles, hashes)   # raises on a page without a hash, also with an empty record
    sources = {s: hashes[s] for s in articles}
    if not suppressed:
        return Suppression(version, sources=sources)
    redacted = {s for s in articles if hashes[s] in suppressed}
    withheld = {s for s, drawn in prov.items() if drawn & suppressed}
    return Suppression(version, suppressed, redacted, withheld - redacted, sources=sources)


def page_slug(path):
    """The slug a page path names (/wiki/x, /library/x, /research/x, /api/page/x), or None."""
    for prefix in PAGE_PREFIXES:
        if path.startswith(prefix):
            rest = path[len(prefix):]
            return rest if rest and '/' not in rest else None
    return None


def decide(sup, path, endpoint, aliases, articles):
    """None to serve the request; else (status, kind) with kind 'gone' or 'withheld' or 'limited'.
    A generation without a Suppression (None) is served only its static files and fixed pages (fail closed)."""
    if endpoint == 'static' or path in ALWAYS_SERVED:
        return None
    if sup is None:
        return 503, 'limited'
    if not sup.active:
        return None
    slug = page_slug(path)
    if slug is not None:
        slug = aliases.get(slug, slug)
        if slug in sup.redacted:
            return 410, 'gone'
        if slug in sup.withheld:
            return 503, 'withheld'
        if slug in articles:
            return None
    return 503, 'limited'
