"""Last-modified dates of the site's source files, for <lastmod> in /sitemap.xml and the bulk export, and the
revision count of every content page, for its review status (app/review_status.py).

The live server has no .git, so both are computed where the repository is: the deploy job and the CI
build (.github/workflows/main_omniverse.yml) run

    python app/lastmod.py

which writes PATH (gitignored, never committed): {path relative to the repository: 'YYYY-MM-DD'}, the
committer date of the last commit touching each file under app/content/ and app/templates/. Startup reads
it with `load`. A file with no entry (the file missing, a new uncommitted page, or a shallow clone, where
the dates would be those of the clone's single commit) has no date, and the sitemap leaves its <lastmod>
out: dates are never invented.

The same run writes REVISIONS_PATH (gitignored too): {repo path of each content page,
app/content/<section>/<slug>.md: {'revisions': the number of commits that changed it, 'first': the committer
date of the earliest}}, read with `load_revisions`. Renames are followed with git's rename detection in one pass
over the log, so a page moved between sections (research to library, library to wiki) or renamed keeps its
history; a merge commit changes no file of its own and is not counted. The same rules hold: a shallow clone
or no git gives no file, and a page with no entry has no count.
"""
import json
import subprocess
import sys
from pathlib import Path

APP_DIR = Path(__file__).parent
ROOT = APP_DIR.parent
PATH = APP_DIR / 'content' / '.lastmod.json'
REVISIONS_PATH = APP_DIR / 'content' / '.revisions.json'
TRACKED = ('app/content', 'app/templates')
PAGES = ('app/content',)


def _git(root):
    def git(*args):
        return subprocess.run(['git', *args], cwd=root, capture_output=True, text=True, encoding='utf-8',
                              check=True).stdout
    return git


def compute(root=ROOT):
    """{repo path: 'YYYY-MM-DD'} from git history, or None if the clone is shallow or git is unavailable."""
    git = _git(root)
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


def parse_revisions(log):
    """{path now: {'revisions': n, 'first': date}} from `git log --format=%x00%H %cs --name-status -M`, newest
    commit first. A rename line (R<score>, old, new) hands the older history of `old` to the page's path now."""
    now_name = {}               # a path as named earlier in history -> its name now
    commits, first = {}, {}
    sha = date = None
    for line in log.splitlines():
        if line.startswith('\x00'):
            sha, _, date = line[1:].strip().partition(' ')
            continue
        parts = line.split('\t')
        if len(parts) < 2 or not sha:
            continue
        now = now_name.get(parts[-1], parts[-1])
        commits.setdefault(now, set()).add(sha)
        first[now] = date       # the oldest commit is seen last
        if parts[0].startswith('R') and len(parts) == 3:
            now_name[parts[1]] = now
    return {p: {'revisions': len(c), 'first': first[p]} for p, c in commits.items()}


def compute_revisions(root=ROOT):
    """{content page path: {'revisions': n, 'first': 'YYYY-MM-DD'}}, or None (shallow clone, no git)."""
    git = _git(root)
    try:
        if git('rev-parse', '--is-shallow-repository').strip() == 'true':
            print('lastmod: shallow clone; no revision counts', file=sys.stderr)
            return None
        log = git('-c', 'core.quotepath=off', '-c', 'diff.renameLimit=10000', 'log', '--format=%x00%H %cs',
                  '--name-status', '-M', 'HEAD', '--', *PAGES)
    except (OSError, subprocess.CalledProcessError) as e:
        print(f'lastmod: git unavailable ({e}); no revision counts', file=sys.stderr)
        return None
    return {p: v for p, v in parse_revisions(log).items()
            if p.endswith('.md') and len(p.split('/')) == 4 and p.split('/')[2] in ('wiki', 'library')
            and (Path(root) / p).is_file()}


def _write(path, data, what):
    path = Path(path)
    if data is None:
        path.unlink(missing_ok=True)
        return
    path.write_text(json.dumps(data, sort_keys=True, indent=0), encoding='utf-8')
    print(f'lastmod: {what} for {len(data)} files in {path}')


def build(path=PATH, root=ROOT, revisions_path=REVISIONS_PATH):
    dates = compute(root)
    _write(path, dates, 'dates')
    if revisions_path:
        _write(revisions_path, compute_revisions(root), 'revision counts')
    return dates


def load(path=PATH, what='dates'):
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
        return data if isinstance(data, dict) else {}
    except FileNotFoundError:
        return {}
    except Exception as e:
        print(f'lastmod: cannot read {path} ({type(e).__name__}: {e}); no {what}', file=sys.stderr)
        return {}


def load_revisions(path=REVISIONS_PATH):
    """{content page path: {'revisions', 'first'}}; {} when the file is missing (not built, shallow clone)."""
    return load(path, 'revision counts')


def source_path(article):
    """The repo path of a page's Markdown source."""
    return f"app/content/{article['section']}/{article['slug']}.md"


if __name__ == '__main__':
    build()
