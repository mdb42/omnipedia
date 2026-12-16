"""The serving state as one immutable object: a generation (content store, step 1).

Everything the site serves that is derived from its content (the pages, the search index and its export, the
hybrid searcher, the bibliography, the assistants' guide, the review status, the counts) belongs to one `Site`.
The process holds one current `Site`; publishing a new generation builds a complete new `Site` and replaces the
reference in one assignment (`activate`). Each request captures the current `Site` once, at its start
(`site()`), so a request never mixes two generations (docs/design/content-store.md, section 7.5).

Rules:
- A published `Site` is never changed: its attributes cannot be rebound, and nothing reachable from it is
  mutated after `activate`. Derived artifacts computed on first use (the sitemap, say) go through `memo`, which
  computes each one at most once from the site's own content.
- `generation` is a digest of what the site serves from: each page's source fields, the other content files it
  read (hashed when the build read them), the search index export, and which parts built (a site whose
  bibliography failed differs from one whose bibliography built), and the content state and build identity
  (app/manifest.py) it was built from, so new code or new content is a new generation. Two sites built from the
  same inputs by the same code have the same digest. Responses carry it as `X-Content-Generation`; `/api/version`
  reports it with the other two identities.
- The captured generation is stored on the request itself (its WSGI environ), set once by `capture`, the first
  `before_request` hook, so nothing later in the request can replace it.
- Pages link to each other (backlinks), so an old generation's pages form reference cycles: they are freed by the
  cyclic garbage collector, not at once. Step 3 runs `gc.collect()` after an old generation drains.
"""
import hashlib
import json
import threading
import types
from pathlib import Path

from flask import has_request_context, request

# The page fields read from source files (app/wiki.py); the digest covers exactly these.
SOURCE_FIELDS = ('slug', 'section', 'title', 'summary', 'tags', 'type', 'topic', 'course', 'order', 'date',
                 'authors', 'source', 'body')

PARTS = ('wiki', 'search_index', 'index_json', 'index_gz', 'index_version', 'searcher', 'bibliography', 'guide',
         'reviews', 'counts', 'dates', 'identities', 'suppression')

ENVIRON_KEY = 'omnipedia.site'


def file_digest(path):
    """sha256 of a file's bytes; None if there is no such file (or no path)."""
    if path is None:
        return None
    try:
        return hashlib.sha256(Path(path).read_bytes()).hexdigest()
    except OSError:
        return None


def input_digests(files):
    """{name: sha256 or None} for {name: path}: taken before the build reads the files, and kept."""
    return {name: file_digest(path) for name, path in files.items()}


def parts_state(parts):
    """What built and how, for the digest: a failed part, or hybrid search switched off, changes what is served."""
    bib, reviews, searcher, guide = parts['bibliography'], parts['reviews'], parts['searcher'], parts['guide']
    return {
        'bibliography': None if bib is None else len(bib.works),
        'reviews': reviews is not None,
        'hybrid': bool(getattr(searcher, 'hybrid', False)),
        'outlines': getattr(guide, 'outlines', None),
        'dates': None if parts['dates'] is None else sorted(parts['dates'].items()),
        'identities': parts['identities'],   # content state and build identity (app/manifest.py)
        # what may not be served (app/suppression.py); None for a test build
        'suppression': None if parts['suppression'] is None else parts['suppression'].state(),
    }


def generation_digest(articles, inputs, index_version, state=None):
    """sha256 over each page's source fields (by slug), the input files' digests, the search export and the
    parts' state."""
    h = hashlib.sha256()
    for slug in sorted(articles):
        a = articles[slug]
        h.update(json.dumps([a.get(f) for f in SOURCE_FIELDS], sort_keys=True, ensure_ascii=False,
                            default=sorted).encode('utf-8'))
        h.update(b'\n')
    for name in sorted(inputs):
        h.update(f'{name}={inputs[name]}\n'.encode('utf-8'))
    h.update(f'index={index_version}\n'.encode('utf-8'))
    h.update(json.dumps(state, sort_keys=True, default=str).encode('utf-8'))
    return h.hexdigest()


class Site:
    """One generation of serving state. Attributes are the PARTS, `generation`, and `inputs` ({file name: sha256},
    taken when the build read them)."""

    __slots__ = PARTS + ('generation', 'inputs', '_memo', '_memo_lock', '__weakref__')

    def __init__(self, inputs=None, **parts):
        missing, extra = set(PARTS) - set(parts), set(parts) - set(PARTS)
        if missing or extra:
            raise TypeError(f'Site parts: missing {sorted(missing)}, unknown {sorted(extra)}')
        for name in PARTS:
            object.__setattr__(self, name, parts[name])
        object.__setattr__(self, 'inputs', types.MappingProxyType(dict(inputs or {})))
        object.__setattr__(self, 'generation', generation_digest(parts['wiki'].articles, self.inputs,
                                                                 parts['index_version'], parts_state(parts)))
        object.__setattr__(self, '_memo', {})
        object.__setattr__(self, '_memo_lock', threading.RLock())

    def __setattr__(self, name, value):
        raise AttributeError(f'a published Site is immutable (tried to set {name!r})')

    def __delattr__(self, name):
        raise AttributeError(f'a published Site is immutable (tried to delete {name!r})')

    def replace(self, **changes):
        """A new Site with some parts replaced. Shallow: parts refer to each other (the guide and the bibliography
        hold the wiki's pages, the searcher holds the index), so replacing one alone is for tests (a part that
        failed, say), not for publishing new content: that is always a full build_site()."""
        inputs = changes.pop('inputs', self.inputs)
        parts = {name: getattr(self, name) for name in PARTS}
        unknown = set(changes) - set(PARTS)
        if unknown:
            raise TypeError(f'Site.replace: unknown parts {sorted(unknown)}')
        parts.update(changes)
        return Site(inputs=inputs, **parts)

    def memo(self, key, compute):
        """compute(self), once per site and key: derived artifacts built on first use."""
        with self._memo_lock:
            if key not in self._memo:
                self._memo[key] = compute(self)
            return self._memo[key]

    def __repr__(self):
        return f'<Site {self.generation[:12]} {len(self.wiki.articles)} pages>'


_current = None
_activate_lock = threading.Lock()
# The suppression floor (content store step 4; app/suppression.py): the union of every suppression record this
# process has read or served. No generation is activated under less, whatever path activates it (startup, its
# recovery, reconciliation): a newer generation built from an older record is served under the floor instead.
_floor = {'record': (0, frozenset())}


def raise_floor(record):
    """Merge a record (version, hashes) into the floor; returns the floor."""
    from app import suppression
    with _activate_lock:
        _floor['record'] = suppression.cover(_floor['record'], record)
        return _floor['record']


def floor():
    return _floor['record']


def _under_floor(new):
    """`new` under the floor: unchanged if its suppression covers it, else re-applied, else (a generation that
    cannot re-apply: no page hashes) with no suppression at all, which serves nothing but fixed pages (fail closed)."""
    from app import suppression
    sup = new.suppression
    version, hashes = _floor['record']
    if sup is None or suppression.covers(sup, (version, hashes)):
        return new
    if not hashes and sup.sources is None:   # a test build: nothing recorded, nothing to apply
        return new
    record = suppression.cover((version, hashes), (sup.version, sup.hashes))
    again = suppression.reapply(sup, record, new.wiki.articles)
    return new.replace(suppression=again)


def activate(new):
    """Make `new` the current generation: one reference assignment. Requests already running keep theirs.
    It is served under the suppression floor (above), which it also raises to its own record."""
    global _current
    if not isinstance(new, Site):
        raise TypeError('activate() takes a Site')
    from app import suppression
    with _activate_lock:
        if new.suppression is not None:
            _floor['record'] = suppression.cover(_floor['record'],
                                                 (new.suppression.version, new.suppression.hashes))
            new = _under_floor(new)
        _current = new
    return new


def current():
    return _current


def site():
    """The Site this request captured at its start (the current one outside a request). Outside a request every
    call reads the current one afresh: a function that reads several parts should call site() once."""
    if has_request_context():
        env = request.environ
        s = env.get(ENVIRON_KEY)
        if s is None:
            s = env[ENVIRON_KEY] = _current
        return s
    return _current


def capture():
    """The first before_request hook (app/__init__.py): pin the request to the current generation, once."""
    request.environ.setdefault(ENVIRON_KEY, _current)
