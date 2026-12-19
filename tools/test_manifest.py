"""Tests for the manifest and the three identities (app/manifest.py; content store step 3a).

    python tools/test_manifest.py

Builds manifests from small temporary trees laid out like the repository, and checks the site's own.
"""
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from app import app  # noqa: E402
from app import manifest as M  # noqa: E402
from app import site as S  # noqa: E402

PAGE = '---\ntitle: {t}\nsummary: s\ntags: x\n---\n\nBody of {t}.\n'


def tree(tmp, pages=None, extra=None):
    """A minimal repository: pages under app/content/<section>/, a page lock, review and bibliography files."""
    root = Path(tmp)
    pages = pages or {('wiki', 'alpha'): PAGE.format(t='Alpha'), ('library', 'beta'): PAGE.format(t='Beta')}
    for (section, slug), text in pages.items():
        p = root / 'app/content' / section / f'{slug}.md'
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(text.encode('utf-8'))
    lock = '{"pages": {' + ', '.join(f'"{slug}": {{"uid": "uid-{slug}"}}' for _, slug in pages) + '}}'
    (root / M.PAGE_LOCK).write_text(lock, encoding='utf-8')
    for rel in M.REVIEWS + M.BIBLIOGRAPHY:
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_text('x\n', encoding='utf-8')
    (root / M.ASSETS_DIR / 'alpha').mkdir(parents=True, exist_ok=True)
    (root / M.ASSETS_DIR / 'alpha' / 'fig.svg').write_text('<svg/>\n', encoding='utf-8')
    (root / 'app/site.py').write_text('code = 1\n', encoding='utf-8')
    (root / 'requirements.txt').write_text('flask==1\n', encoding='utf-8')
    for rel, text in (extra or {}).items():
        (root / rel).parent.mkdir(parents=True, exist_ok=True)
        (root / rel).write_bytes(text.encode('utf-8'))
    return root


def state(root, **kw):
    return M.content_state(M.build_manifest(root, **kw))


def ident(root):
    M.build_identity.cache_clear()
    return M.build_identity(root)


class Manifest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.root = tree(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp)

    def test_lists_pages_and_routes(self):
        m = M.build_manifest(self.root, aliases={'old-alpha': 'alpha'})
        self.assertEqual([(p['slug'], p['section'], p['page_uid']) for p in m['pages']],
                         [('alpha', 'wiki', 'uid-alpha'), ('beta', 'library', 'uid-beta')])
        self.assertEqual(m['routes'], {'/library/beta': 'uid-beta', '/library/alpha': 'uid-alpha',
                                       '/library/old-alpha': 'uid-alpha'})
        self.assertEqual(m['compatibility_version'], 1)

    def test_provider_metadata_is_not_content(self):
        self.assertEqual(state(self.root, git_commit='aaa'), state(self.root, git_commit='bbb'))

    def test_every_content_input_changes_the_state(self):
        base = state(self.root)
        for rel, text in [('app/content/wiki/alpha.md', PAGE.format(t='Alpha, edited')),
                          ('app/content/wiki/gamma.md', PAGE.format(t='Gamma')),
                          ('docs/review-ledger.tsv', 'y\n'),
                          ('app/content/bibliography/overrides.json', '{}\n'),
                          ('app/static/wiki/alpha/fig.svg', '<svg></svg>\n'),
                          ('app/content/COMPATIBILITY', '2\n'),
                          # the dates and revision counts leave these out (app/lastmod.py): a change to the list alone
                          # reaches the site through the store (docs/plan.md 6a; Codex, #376, finding 7)
                          ('app/content/.mechanical-commits', 'a' * 40 + ' the move\n')]:
            p = self.root / rel
            old = p.read_bytes() if p.exists() else None
            p.write_text(text, encoding='utf-8')
            self.assertNotEqual(state(self.root), base, rel)
            p.unlink() if old is None else p.write_bytes(old)
            self.assertEqual(state(self.root), base, rel + ' restored')

    def test_line_endings_do_not_matter(self):
        base = state(self.root)
        p = self.root / 'app/content/wiki/alpha.md'
        p.write_bytes(p.read_bytes().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n'))
        self.assertEqual(state(self.root), base)

    def test_a_materialized_tree_is_checked_for_its_mechanical_commits(self):
        """for_tree: the list of mechanical commits must match the published manifest's; a manifest published before
        the field existed is not held to it."""
        rel = self.root / M.MECHANICAL[0]
        rel.write_text('a' * 40 + '\n', encoding='utf-8')
        man = M.build_manifest(self.root)
        published = self.root / M.PUBLISHED
        published.write_text(json.dumps(man), encoding='utf-8')
        self.assertEqual(M.content_state(M.for_tree(self.root)), M.content_state(man))
        rel.write_text('b' * 40 + '\n', encoding='utf-8')
        with self.assertRaisesRegex(ValueError, 'mechanical_commits'):
            M.for_tree(self.root)
        older = {k: v for k, v in man.items() if k != 'mechanical_commits'}
        published.write_text(json.dumps(older), encoding='utf-8')
        self.assertEqual(M.for_tree(self.root), older)

    def test_a_rename_changes_the_state(self):
        base = state(self.root)
        (self.root / 'app/content/wiki/alpha.md').rename(self.root / 'app/content/wiki/alpha-renamed.md')
        self.assertNotEqual(state(self.root), base)


class BuildIdentity(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.root = tree(self.tmp)

    def tearDown(self):
        shutil.rmtree(self.tmp)
        M.build_identity.cache_clear()

    def test_code_changes_it_and_content_does_not(self):
        base = ident(self.root)
        (self.root / 'app/content/wiki/alpha.md').write_text(PAGE.format(t='Changed'), encoding='utf-8')
        (self.root / 'app/static/wiki/alpha/fig.svg').write_text('<svg>2</svg>', encoding='utf-8')
        self.assertEqual(ident(self.root), base)
        for rel in ('app/site.py', 'app/templates/base.html', 'requirements.txt', 'app/content/.dense/vocab.txt'):
            p = self.root / rel
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_text('changed\n', encoding='utf-8')
            self.assertNotEqual(ident(self.root), base, rel)
            base = ident(self.root)

    def test_line_endings_and_bytecode_do_not_matter(self):
        base = ident(self.root)
        p = self.root / 'app/site.py'
        p.write_bytes(p.read_bytes().replace(b'\r\n', b'\n').replace(b'\n', b'\r\n'))
        (self.root / 'app/__pycache__').mkdir()
        (self.root / 'app/__pycache__/site.cpython-311.pyc').write_bytes(b'\x00\x01')
        self.assertEqual(ident(self.root), base)


class TheSite(unittest.TestCase):
    def test_content_declares_no_more_than_the_code_supports(self):
        self.assertLessEqual(M.compatibility_version(), M.SUPPORTED_COMPATIBILITY)

    def test_every_page_in_the_manifest_has_a_uid(self):
        m = M.build_manifest()
        self.assertEqual([p['slug'] for p in m['pages'] if not p['page_uid']], [])

    def test_version_reports_the_three_identities(self):
        r = app.test_client().get('/api/version').get_json()
        s = S.current()
        self.assertEqual(r['content_state'], M.content_state(M.build_manifest(
            aliases=__import__('app.routes', fromlist=['SLUG_ALIASES']).SLUG_ALIASES)))
        self.assertEqual(r['build_identity'], M.build_identity())
        self.assertEqual(r['generation'], s.generation)

    def test_new_code_or_new_content_is_a_new_generation(self):
        s = S.current()
        for key in ('content_state', 'build_identity'):
            other = s.replace(identities=dict(s.identities, **{key: 'different'}))
            self.assertNotEqual(other.generation, s.generation, key)


if __name__ == '__main__':
    unittest.main(verbosity=1)
