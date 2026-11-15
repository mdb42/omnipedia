"""Build the bulk export of omnipedia.tech: every page and the bibliography, for agents and datasets.

    .venv\\Scripts\\python.exe tools\\storage\\export_dump.py               # build into tools/storage/out/
    .venv\\Scripts\\python.exe tools\\storage\\export_dump.py --out DIR     # build into DIR
    .venv\\Scripts\\python.exe tools\\storage\\export_dump.py --upload      # build, then upload (needs a license)

Files written (see README_TEXT below, which is shipped as README.md):

    omnipedia-pages.jsonl.gz   every wiki and library page, one JSON object per line
    omnipedia.bib              the bibliography as BibLaTeX
    omnipedia.csl.json         the bibliography as CSL-JSON
    README.md                  the files and their fields
    manifest.json              counts, SHA-256 checksums, git commit, build date, license

`--upload` puts the files in the public `datasets` blob container under `omnipedia/<build date>/` and a copy
under `omnipedia/latest/`, through APPSETTING_STORAGE_SAS_URL (tools/db/common.py). It refuses to run
unless a license is chosen: its SPDX id, the only line of tools/storage/LICENSE-CHOICE, which must be a key
of LICENSES below (URL and notice). The owner chose CC-BY-4.0 on 2026-11-15. After a first upload, set
BULK_DOWNLOAD_URL in app/crawlers.py so robots.txt and llms.txt point to it.
"""
import argparse
import gzip
import hashlib
import json
import os
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))
os.environ.setdefault('HOME_STATS_WAREHOUSE', '0')  # importing the app must not start the warehouse thread

OUT = Path(__file__).parent / 'out'
LICENSE_FILE = Path(__file__).parent / 'LICENSE-CHOICE'
CONTAINER = 'datasets'
PREFIX = 'omnipedia'
SITE = 'https://omnipedia.tech'
PAGES = 'omnipedia-pages.jsonl.gz'
BIB = 'omnipedia.bib'
CSL = 'omnipedia.csl.json'
CONTENT_TYPES = {PAGES: 'application/gzip', BIB: 'application/x-bibtex; charset=utf-8',
                 CSL: 'application/json', 'README.md': 'text/markdown; charset=utf-8',
                 'manifest.json': 'application/json'}
FIELDS = ('slug', 'section', 'url', 'title', 'summary', 'tags', 'type', 'topic', 'course',
          'date', 'authors', 'source', 'last_modified', 'body')


# What each license covers here, for the README and manifest. The owner chose CC BY 4.0 (2026-11-15).
LICENSES = {
    'CC-BY-4.0': {
        'url': 'https://creativecommons.org/licenses/by/4.0/',
        'notice': ("Text: CC BY 4.0, credit omnipedia.tech; quotations and figures from cited works remain their "
                   "authors' and are included under fair use; bibliography metadata is factual."),
    },
}


def license_choice():
    """The chosen license's SPDX id, or None while none is chosen."""
    try:
        text = LICENSE_FILE.read_text(encoding='utf-8').strip()
    except FileNotFoundError:
        return None
    name = text.splitlines()[0].strip() if text else None
    if name and name not in LICENSES:
        sys.exit(f'{LICENSE_FILE.name} names {name!r}; add its URL and notice to LICENSES in {Path(__file__).name}')
    return name


def git_commit():
    try:
        sha = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True,
                             check=True).stdout.strip()
        dirty = subprocess.run(['git', 'status', '--porcelain', '--', 'app/content'], cwd=ROOT,
                               capture_output=True, text=True, check=True).stdout.strip()
        return sha, bool(dirty)
    except (OSError, subprocess.CalledProcessError):
        return None, None


def page_records(wiki, dates):
    from app.lastmod import source_path
    for a in sorted(wiki.articles.values(), key=lambda a: (a['section'], a['slug'])):
        yield {'slug': a['slug'], 'section': a['section'], 'url': SITE + a['url'], 'title': a['title'],
               'summary': a['summary'], 'tags': a['tags'], 'type': a['type'], 'topic': a['topic'],
               'course': a['course'], 'date': a['date'] or None, 'authors': a['authors'] or None,
               'source': a['source'] or None, 'last_modified': dates.get(source_path(a)),
               'body': a['body']}


def readme_text(license_name, counts, built, commit):
    lic = (f"License ({LICENSES[license_name]['url']}): {LICENSES[license_name]['notice']}" if license_name else
           'License: none chosen yet. These files are not published until one is.')
    return f"""# omnipedia.tech bulk export

Every page of [omnipedia.tech]({SITE}) and its bibliography, built {built} from commit
`{commit or 'unknown'}`. {lic}

The site is a personal research site: course wiki articles on information retrieval, evolutionary
computing, applied statistics and abstract algebra (section `wiki`), a library of reading notes on
machine learning research, mostly papers from Anthropic (section `library`), and a bibliography of
every work the pages cite. Some content is AI-generated; review coverage is at {SITE}/stats.

## Files

- `{PAGES}`: {counts['pages']} pages ({counts['wiki']} wiki, {counts['library']} library), gzipped
  JSON Lines, one page per line.
- `{BIB}`: {counts['works']} works as BibLaTeX; citation keys are the work ids of
  {SITE}/bibliography/<id>.
- `{CSL}`: the same {counts['works']} works as a CSL-JSON array (Zotero, Pandoc, citeproc).
- `manifest.json`: counts, SHA-256 of each file, the git commit, the build date and the license.

## Page fields

- `slug`: the page's id, unique across both sections; `[[slug]]` links in bodies refer to it.
- `section`: `wiki` or `library`.
- `url`: the page on the site.
- `title`, `summary`: as shown on the site.
- `tags`: soft labels, no hierarchy.
- `type`: `article`, or `topic` for a landing page that lists articles.
- `topic`: the slug of the page's primary topic page, or null.
- `course`: on a topic page, the course slug (e.g. `csc-790`, shown at {SITE}/academics/<course>), or null.
- `date`, `authors`, `source`: on a reading note, the paper's date, authors and URL; otherwise null.
- `last_modified`: date (YYYY-MM-DD) of the last commit changing the page, or null if unknown.
- `body`: the page's Markdown. Math is `$...$` and `$$...$$` (KaTeX). `[[slug]]` and `[[slug|text]]` link
  to other pages. Lines `{{{{figure: name.svg | Caption}}}}` (an image at
  {SITE}/static/wiki/<slug>/<name>.svg), `{{{{video: <YouTube id> | Caption}}}}` and
  `{{{{demo: name | Caption}}}}` (an interactive demo on the site) are visuals.

## Bibliography

Records are derived from the References sections of the pages and checked against open indexes
(OpenAlex, Crossref, arXiv). {counts['works_verified']} of {counts['works']} works were verified; the rest
are as the pages give them. Each work's page and {SITE}/api/work/<id> give its verification status.

## Live access

The JSON API ({SITE}/openapi.json) searches the site and reads pages section by section; {SITE}/llms.txt
summarizes the site for language models.
"""


def sha256(path):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        for chunk in iter(lambda: f.read(1 << 20), b''):
            h.update(chunk)
    return h.hexdigest()


def build(out=OUT):
    """Write the export into `out`; returns the manifest."""
    from app import bibliography as bib
    from app import lastmod
    from app.routes import bibliography, wiki
    if bibliography is None:
        sys.exit('the bibliography failed to build; not exporting')
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    dates = lastmod.compute() or lastmod.load()
    built = datetime.now(timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
    commit, dirty = git_commit()

    records = list(page_records(wiki, dates))
    # mtime=0: the same pages give the same bytes, so the checksum changes only with the content.
    with open(out / PAGES, 'wb') as raw, gzip.GzipFile(fileobj=raw, mode='wb', mtime=0, filename='') as gz:
        for r in records:
            gz.write((json.dumps(r, ensure_ascii=False) + '\n').encode('utf-8'))
    works = sorted(bibliography.works.values(), key=lambda w: w['id'])
    head = (f'% omnipedia.tech bibliography ({len(works)} works), built {built}.\n'
            f'% Citation keys are the work ids of {SITE}/bibliography/<id>.\n\n')
    (out / BIB).write_text(head + '\n'.join(bib.biblatex(w) for w in works), encoding='utf-8', newline='\n')
    (out / CSL).write_text(json.dumps([bib.csl_json(w) for w in works], ensure_ascii=False, indent=1),
                           encoding='utf-8', newline='\n')

    counts = {'pages': len(records),
              'wiki': sum(r['section'] == 'wiki' for r in records),
              'library': sum(r['section'] == 'library' for r in records),
              'works': len(works),
              'works_verified': sum(map(bib.work_is_indexable, works))}
    license_name = license_choice()
    (out / 'README.md').write_text(readme_text(license_name, counts, built, commit), encoding='utf-8', newline='\n')
    files = [PAGES, BIB, CSL, 'README.md']
    manifest = {'name': 'omnipedia.tech bulk export', 'site': SITE, 'built': built,
                'git_commit': commit, 'uncommitted_content_changes': dirty,
                'license': {'id': license_name, **LICENSES[license_name]} if license_name else None,
                'counts': counts,
                'files': {f: {'bytes': (out / f).stat().st_size, 'sha256': sha256(out / f)} for f in files}}
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2) + '\n', encoding='utf-8', newline='\n')
    return manifest


def upload(out, manifest):
    """Upload the built files to datasets/omnipedia/<date>/ and omnipedia/latest/."""
    from azure.storage.blob import ContentSettings
    from tools.db.common import container
    if manifest['uncommitted_content_changes']:
        sys.exit('app/content has uncommitted changes; commit them before uploading')
    client = container(CONTAINER)
    date = manifest['built'][:10]
    for folder, cache in ((f'{PREFIX}/{date}', 'public, max-age=86400'), (f'{PREFIX}/latest', 'no-cache')):
        for name in [*manifest['files'], 'manifest.json']:
            with open(Path(out) / name, 'rb') as f:
                client.upload_blob(f'{folder}/{name}', f, overwrite=True, content_settings=ContentSettings(
                    content_type=CONTENT_TYPES[name], cache_control=cache))
            print(f'uploaded {CONTAINER}/{folder}/{name}')


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    p.add_argument('--out', default=str(OUT), help='folder to write into (default tools/storage/out/)')
    p.add_argument('--upload', action='store_true', help='upload to the datasets container (needs a license)')
    args = p.parse_args(argv)
    if args.upload and not license_choice():
        sys.exit(f'no license chosen: write one (e.g. CC-BY-4.0) in {LICENSE_FILE} before uploading')
    manifest = build(args.out)
    for name, f in manifest['files'].items():
        print(f"{name}: {f['bytes'] / 1024:,.0f} KB")
    print('counts:', manifest['counts'], '| license:', manifest['license'])
    if args.upload:
        upload(args.out, manifest)


if __name__ == '__main__':
    main()
