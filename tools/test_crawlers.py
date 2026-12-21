"""Tests for /robots.txt, /sitemap.xml, /llms.txt (app/crawlers.py) and the bulk export (tools/storage/export_dump.py).

    python tools/test_crawlers.py

1. robots.txt: content pages allowed; search results, the API and bulk files disallowed (RFC 9309 matching).
2. sitemap.xml: valid XML in the sitemaps.org namespace, every library page, only indexable bibliography works,
   well-formed dates, within the size limits.
3. llms.txt: an H1, a blockquote summary, every listed collection at its /library URL (and no unlisted one), no
   old sections (Academics, Research, /wiki/), and the API links.
4. The export builds locally (never uploads) with counts and checksums matching the site.
"""
import gzip
import hashlib
import json
import os
import re
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('HOME_STATS_WAREHOUSE', '0')

from app import app, assistant, bibliography as bib  # noqa: E402
from app.routes import SITE, bibliography, wiki  # noqa: E402

client = app.test_client()


def _rules(text):
    """(allow, path pattern) rules of the `User-agent: *` group."""
    rules, group = [], False
    for line in text.splitlines():
        line = line.split('#', 1)[0].strip()
        if ':' not in line:
            continue
        key, value = (s.strip() for s in line.split(':', 1))
        key = key.lower()
        if key == 'user-agent':
            group = value == '*'
        elif group and key in ('allow', 'disallow') and value:
            rules.append((key == 'allow', value))
    return rules


def allowed(rules, path):
    """RFC 9309: the longest matching rule wins; on a tie, allow."""
    best = (-1, True)
    for allow, pattern in rules:
        rx = re.escape(pattern).replace(r'\*', '.*')
        rx = rx[:-2] + '$' if rx.endswith(r'\$') else rx
        if re.match(rx, path) and (len(pattern) > best[0] or (len(pattern) == best[0] and allow)):
            best = (len(pattern), allow)
    return best[1]


def test_robots():
    r = client.get('/robots.txt')
    assert r.status_code == 200 and r.mimetype == 'text/plain', r
    text = r.get_data(as_text=True)
    assert f'Sitemap: {SITE}/sitemap.xml' in text and '/llms.txt' in text and '/openapi.json' in text
    assert 'CC BY 4.0' in text
    rules = _rules(text)
    work = next(iter(bibliography.works))
    article = wiki.all()[0]['url']
    collection = next(a for a in assistant.collections(wiki) if a['listed'])['url']
    for path in ['/', article, '/library', collection, '/library/anthropic-research', '/library/search-engines',
                 '/bibliography', f'/bibliography/{work}', '/stats', '/privacy', '/contact', '/llms.txt',
                 '/openapi.json', '/sitemap.xml', '/static/css/style.css',
                 '/wiki/search-engines', '/academics/csc-790']:   # the last two: old URLs, now redirects
        assert allowed(rules, path), path
    for path in ['/search', '/search?q=bm25', '/search-index.json?v=abc', '/api/search?q=x', '/api/page/pagerank',
                 '/api/work/x', '/bibliography.bib', '/bibliography?q=manning', '/bibliography?page=2',
                 f'/bibliography/{work}.bib']:
        assert not allowed(rules, path), path
    print('robots.txt:', len(rules), 'rules; allowed and disallowed paths as intended')
    # Python's own parser (no wildcards, prefix matching) must not block the work pages either
    from urllib.robotparser import RobotFileParser
    rp = RobotFileParser()
    rp.parse(text.splitlines())
    for path in ['/', article, '/library', '/bibliography', f'/bibliography/{work}']:
        assert rp.can_fetch('test-agent', SITE + path), ('urllib.robotparser blocks', path)
    for path in ['/search?q=bm25', '/api/search?q=x', '/bibliography.bib', '/bibliography?q=manning',
                 '/bibliography?page=2', '/bibliography?type=book&sort=cited', '/bibliography?year=2008',
                 '/bibliography?sort=year&page=3']:
        assert not rp.can_fetch('test-agent', SITE + path), ('urllib.robotparser allows', path)


def test_sitemap():
    r = client.get('/sitemap.xml')
    assert r.status_code == 200 and r.mimetype == 'application/xml', r
    data = r.get_data()
    assert len(data) < 50 * 1024 * 1024
    ns = '{http://www.sitemaps.org/schemas/sitemap/0.9}'
    root = ET.fromstring(data)
    assert root.tag == ns + 'urlset'
    urls, dated = [], 0
    for u in root:
        assert u.tag == ns + 'url'
        urls.append(u.find(ns + 'loc').text)
        lm = u.find(ns + 'lastmod')
        if lm is not None:
            assert re.fullmatch(r'\d{4}-\d{2}-\d{2}', lm.text), lm.text
            dated += 1
    assert len(urls) == len(set(urls)) and len(urls) <= 50000
    expected = {SITE + p for p in ['/', '/library', '/bibliography', '/stats', '/privacy', '/contact']}
    expected |= {SITE + a['url'] for a in wiki.all()}
    indexable = {f"{SITE}/bibliography/{w['id']}" for w in bibliography.works.values() if bib.work_is_indexable(w)}
    assert set(urls) == expected | indexable, (set(urls) ^ (expected | indexable))
    for u in urls:  # every listed page is served
        assert client.get(u[len(SITE):]).status_code == 200, u
    print(f'sitemap.xml: {len(urls)} URLs ({len(wiki.articles)} pages, {len(indexable)} works), {dated} with lastmod, '
          f'{len(data) // 1024} KB')


def test_llms():
    r = client.get('/llms.txt')
    assert r.status_code == 200 and r.mimetype == 'text/plain', r
    lines = r.get_data(as_text=True).splitlines()
    assert lines[0] == '# omnipedia.tech' and any(x.startswith('> ') for x in lines[:4])
    text = '\n'.join(lines)
    for s in ('/api/search', '/api/page/', '/openapi.json', '## Bulk download', 'AI-generated', 'CC BY 4.0'):
        assert s in text, s
    for a in assistant.collections(wiki):   # the one Library: its collections, each at /library/<slug>
        assert a['url'] == f"/library/{a['slug']}", a['url']
        assert (f"]({SITE}{a['url']})" in text) == a['listed'], a['slug']
    for old in ('Academics', f'{SITE}/academics', f'{SITE}/wiki', f'{SITE}/research'):
        assert old not in text, old
    print('llms.txt:', len(lines), 'lines')


def test_export():
    from tools.storage import export_dump
    with tempfile.TemporaryDirectory() as tmp:
        m = export_dump.build(tmp)
        out = Path(tmp)
        with gzip.open(out / export_dump.PAGES, 'rt', encoding='utf-8') as f:
            records = [json.loads(line) for line in f]
        assert len(records) == m['counts']['pages'] == len(wiki.articles)
        assert {r['slug'] for r in records} == set(wiki.articles)
        assert all(set(r) == set(export_dump.FIELDS) for r in records)
        assert sum(r['section'] == 'library' for r in records) == m['counts']['library']
        csl = json.loads((out / export_dump.CSL).read_text(encoding='utf-8'))
        assert len(csl) == m['counts']['works'] == len(bibliography.works)
        bibtex = (out / export_dump.BIB).read_text(encoding='utf-8')
        assert len(re.findall(r'^@\w+\{', bibtex, re.M)) == len(bibliography.works)
        for name, f in m['files'].items():
            assert hashlib.sha256((out / name).read_bytes()).hexdigest() == f['sha256'], name
        assert json.loads((out / 'manifest.json').read_text(encoding='utf-8')) == m
        readme = (out / 'README.md').read_text(encoding='utf-8')
        assert m['license'] and m['license']['notice'] in readme
        sizes = ', '.join(f"{n} {f['bytes'] // 1024} KB" for n, f in m['files'].items())
        print('export:', m['counts'], '|', sizes)


def test_upload_needs_license():
    from tools.storage import export_dump
    saved = export_dump.LICENSE_FILE
    with tempfile.TemporaryDirectory() as tmp:
        export_dump.LICENSE_FILE = Path(tmp) / 'LICENSE-CHOICE'
        try:
            export_dump.main(['--upload', '--out', tmp])
        except SystemExit as e:
            assert 'no license' in str(e.code), e.code
        else:
            raise AssertionError('--upload ran without a license')
        finally:
            export_dump.LICENSE_FILE = saved
    print('--upload refuses without a license')


if __name__ == '__main__':
    test_robots()
    test_sitemap()
    test_llms()
    test_export()
    test_upload_needs_license()
    print('crawler tests passed')
