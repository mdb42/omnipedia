"""Where a build reads content from (content store step 4).

A **tree** is a directory laid out like this repository's content: `app/content/{wiki,library}/*.md`, the page lock,
the bibliography's lock, overrides and enrichment, the suppression record, `COMPATIBILITY`, the git dates and revision
counts with the list of mechanical commits they leave out, and `docs/review-ledger.tsv` and `docs/review-passes.tsv`. The repository's own working tree is one
(REPO: the file provider). With the blob provider, an instance materializes each published manifest into a tree of
its own (app/blob_provider.py) and builds from that, so a new content state never changes the files the serving
generation was built from.

Code (templates, course outlines, the shortcode registry) is never read from a tree: it is the deployed code's.
"""
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
ROOT = APP_DIR.parent


class Tree:
    __slots__ = ('root',)

    def __init__(self, root=ROOT):
        object.__setattr__(self, 'root', Path(root))

    def __setattr__(self, name, value):
        raise AttributeError('Tree is immutable')

    def __eq__(self, other):
        return isinstance(other, Tree) and self.root == other.root

    def __hash__(self):
        return hash(self.root)

    def __repr__(self):
        return f'Tree({str(self.root)!r})'

    @property
    def content(self):
        return self.root / 'app' / 'content'

    @property
    def sections(self):
        return {'wiki': self.content / 'wiki', 'library': self.content / 'library'}

    @property
    def overrides(self):
        return self.content / 'bibliography' / 'overrides.json'

    @property
    def ids_lock(self):
        return self.content / 'bibliography' / 'ids.lock.json'

    @property
    def enrichment(self):
        return self.content / 'bibliography' / 'enrichment.json'

    @property
    def page_lock(self):
        return self.content / 'pages.lock.json'

    @property
    def suppression(self):
        if self.root == ROOT:   # this working tree's record: suppression.RECORD (the same file; tests may move it)
            from app import suppression
            return suppression.RECORD
        return self.content / 'suppressed.json'

    @property
    def predecessors(self):
        """The rewritten pages' previous source hashes (app/suppression.py, Predecessors)."""
        return self.content / 'hash-predecessors.json'

    @property
    def compatibility(self):
        return self.content / 'COMPATIBILITY'

    @property
    def lastmod(self):
        return self.content / '.lastmod.json'

    @property
    def revisions(self):
        return self.content / '.revisions.json'

    @property
    def mechanical(self):
        """The commits the dates and revision counts leave out (app/lastmod.py, MECHANICAL)."""
        return self.content / '.mechanical-commits'

    @property
    def blob_manifest(self):
        """Which figures and demos blob storage holds (app/static_media.py); committed, and published with the tree."""
        return self.root / 'app' / 'static' / 'wiki' / 'blob-manifest.json'

    @property
    def asset_hashes(self):
        """The hashes of the files under app/static/wiki/ at the published commit, written by the publisher (none in
        a working tree, whose files are read instead; app/static_media.py, use_tree)."""
        return self.content / '.asset-hashes.json'

    @property
    def ledger(self):
        return self.root / 'docs' / 'review-ledger.tsv'

    @property
    def registry(self):
        return self.root / 'docs' / 'review-passes.tsv'


REPO = Tree(ROOT)
