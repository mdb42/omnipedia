"""Last-modified dates of the site's source files, for <lastmod> in /sitemap.xml and the bulk export.

The live server has no .git, so the dates are computed where the repository is: the deploy job and the CI
build (.github/workflows/main_omniverse.yml) run

    python app/lastmod.py

which writes PATH (gitignored, never committed): {path relative to the repository: 'YYYY-MM-DD'}, the
committer date of the last commit touching each file under app/content/ and app/templates/. Startup reads
it with `load`. A file with no entry (the file missing, a new uncommitted page, or a shallow clone, where
the dates would be those of the clone's single commit) has no date, and the sitemap leaves its <lastmod>
out: dates are never invented.
"""
import json
import subprocess
import sys
from pathlib import Path

APP_DIR = Path(__file__).parent
ROOT = APP_DIR.parent
PATH = APP_DIR / 'content' / '.lastmod.json'
TRACKED = ('app/content', 'app/templates')


def compute(root=ROOT):
    """{repo path: 'YYYY-MM-DD'} from git history, or None if the clone is shallow or git is unavailable."""
    def git(*args):
        return subprocess.run(['git', *args], cwd=root, capture_output=True, text=True, encoding='utf-8',
                              check=True).stdout
    try:
        if git('rev-parse', '--is-shallow-repository').strip() == 'true':
            print('lastmod: shallow clone; no dates (fetch the full history)', file=sys.stderr)
            return None
        # Newest commit first: the first date seen for a path is its last change.
        log = git('-c', 'core.quotepath=off', 'log', '--format=%x00%cs', '--name-only', '--no-renames',
                  'HEAD', '--', *TRACKED)
    except (OSError, subprocess.CalledProcessError) as e:
        print(f'lastmod: git unavailable ({e}); no dates', file=sys.stderr)
        return None
    dates, date = {}, None
    for line in log.splitlines():
        if line.startswith('\x00'):
            date = line[1:].strip()
        elif line.strip() and date:
            dates.setdefault(line.strip(), date)
    return {p: d for p, d in dates.items() if (root / p).is_file()}


def build(path=PATH, root=ROOT):
    dates = compute(root)
    path = Path(path)
    if dates is None:
        path.unlink(missing_ok=True)
        return None
    path.write_text(json.dumps(dates, sort_keys=True, indent=0), encoding='utf-8')
    print(f'lastmod: {len(dates)} files in {path}')
    return dates


def load(path=PATH):
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
        return data if isinstance(data, dict) else {}
    except FileNotFoundError:
        return {}
    except Exception as e:
        print(f'lastmod: cannot read {path} ({type(e).__name__}: {e}); no dates', file=sys.stderr)
        return {}


def source_path(article):
    """The repo path of a page's Markdown source."""
    return f"app/content/{article['section']}/{article['slug']}.md"


if __name__ == '__main__':
    build()
