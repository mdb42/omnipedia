"""Last-modified dates of the site's source files, for <lastmod> in /sitemap.xml and the bulk export, and the
revision count of every content page, for its review status (app/review_status.py).

The live server has no .git, so both are computed where the repository is: the deploy job and the CI
build (.github/workflows/main_omniverse.yml) run

    python app/lastmod.py

which writes PATH (gitignored, never committed): {path relative to the repository: 'YYYY-MM-DD'}, the
committer date of the last commit changing each file under app/content/ and app/templates/. Startup reads
it with `load`. A file with no entry (the file missing, a new uncommitted page, or a shallow clone, where
the dates would be those of the clone's single commit) has no date, and the sitemap leaves its <lastmod>
out: dates are never invented.

The same run writes REVISIONS_PATH (gitignored too): {repo path of each content page,
app/content/<section>/<slug>.md: {'revisions': the number of commits that changed it, 'first': the committer
date of the earliest}}, read with `load_revisions`.

Both come from one pass over the log with git's rename detection: a page moved between directories (research to
library, library to wiki, and in the tree migration wiki to library) or renamed keeps its history and its date. A
merge commit changes no file of its own and is not counted.

**Mechanical commits.** MECHANICAL (app/content/.mechanical-commits, committed) lists commits that changed pages
without changing anything a reader sees: the tree migration's move and structure commits. They are skipped for the
dates and the counts (a rename in one is still followed), except where the commit created the page (a collection page
written in the migration keeps its creation date and counts that commit). One full commit id per line, then
optionally a note; `#` starts a comment. The warehouse marks the same commits' revisions `mechanical`
(tools/db/load.py), and "Recently updated" on /stats passes over them (app/home_stats.sql).
"""
import json
import subprocess
import sys
from pathlib import Path

APP_DIR = Path(__file__).parent
ROOT = APP_DIR.parent
PATH = APP_DIR / 'content' / '.lastmod.json'
REVISIONS_PATH = APP_DIR / 'content' / '.revisions.json'
MECHANICAL = 'app/content/.mechanical-commits'
TRACKED = ('app/content', 'app/templates')
PAGES = ('app/content',)


def _git(root):
    def git(*args):
        return subprocess.run(['git', *args], cwd=root, capture_output=True, text=True, encoding='utf-8',
                              check=True).stdout
    return git


def parse_mechanical(text):
    """The commit ids a .mechanical-commits file lists (the first word of each line; `#` comments, blank lines)."""
    out = set()
    for line in (text or '').splitlines():
        word = line.split('#', 1)[0].split()
        if word:
            sha = word[0].lower()
            if len(sha) != 40 or any(c not in '0123456789abcdef' for c in sha):
                raise ValueError(f'{MECHANICAL}: {word[0]!r} is not a full commit id')
            out.add(sha)
    return frozenset(out)


def mechanical_commits(root=ROOT):
    """The commits listed in the working tree's MECHANICAL file (none without the file)."""
    try:
        return parse_mechanical((Path(root) / MECHANICAL).read_text(encoding='utf-8'))
    except FileNotFoundError:
        return frozenset()


def parse_log(log, mechanical=frozenset()):
    """{path now: {'revisions': n, 'first': date, 'last': date}} from `git log --format=%x00%H %cs --name-status -M`,
    newest commit first. A rename line (R<score>, old, new) hands the older history of `old` to the page's path now.
    A commit in `mechanical` is skipped, except a line of it that adds a file; its renames are still followed."""
    now_name = {}               # a path as named earlier in history -> its name now
    commits, first, last = {}, {}, {}
    sha = date = None
    for line in log.splitlines():
        if line.startswith('\x00'):
            sha, _, date = line[1:].strip().partition(' ')
            continue
        parts = line.split('\t')
        if len(parts) < 2 or not sha:
            continue
        now = now_name.get(parts[-1], parts[-1])
        if parts[0].startswith('R') and len(parts) == 3:
            now_name[parts[1]] = now
        if sha in mechanical and not parts[0].startswith('A'):
            continue
        commits.setdefault(now, set()).add(sha)
        last.setdefault(now, date)   # the newest commit is seen first
        first[now] = date            # the oldest commit is seen last
    return {p: {'revisions': len(c), 'first': first[p], 'last': last[p]} for p, c in commits.items()}


def parse_revisions(log, mechanical=frozenset()):
    """{path now: {'revisions': n, 'first': date}} from the same log as parse_log."""
    return {p: {'revisions': v['revisions'], 'first': v['first']} for p, v in parse_log(log, mechanical).items()}


def _log(root, what):
    git = _git(root)
    try:
        if git('rev-parse', '--is-shallow-repository').strip() == 'true':
            print(f'lastmod: shallow clone; no {what} (fetch the full history)', file=sys.stderr)
            return None
        return git('-c', 'core.quotepath=off', '-c', 'diff.renameLimit=10000', 'log', '--format=%x00%H %cs',
                   '--name-status', '-M', 'HEAD', '--', *TRACKED)
    except (OSError, subprocess.CalledProcessError) as e:
        print(f'lastmod: git unavailable ({e}); no {what}', file=sys.stderr)
        return None


def _is_page(p):
    parts = p.split('/')
    return p.endswith('.md') and len(parts) == 4 and parts[:2] == ['app', 'content'] and parts[2] in ('wiki', 'library')


def compute(root=ROOT, log=None, mechanical=None):
    """{repo path: 'YYYY-MM-DD'} from git history, or None if the clone is shallow or git is unavailable."""
    log = _log(root, 'dates') if log is None else log
    if log is None:
        return None
    hist = parse_log(log, mechanical_commits(root) if mechanical is None else mechanical)
    return {p: v['last'] for p, v in hist.items() if (Path(root) / p).is_file()}


def compute_revisions(root=ROOT, log=None, mechanical=None):
    """{content page path: {'revisions': n, 'first': 'YYYY-MM-DD'}}, or None (shallow clone, no git)."""
    log = _log(root, 'revision counts') if log is None else log
    if log is None:
        return None
    hist = parse_revisions(log, mechanical_commits(root) if mechanical is None else mechanical)
    return {p: v for p, v in hist.items() if _is_page(p) and (Path(root) / p).is_file()}


def _write(path, data, what):
    path = Path(path)
    if data is None:
        path.unlink(missing_ok=True)
        return
    path.write_text(json.dumps(data, sort_keys=True, indent=0), encoding='utf-8')
    print(f'lastmod: {what} for {len(data)} files in {path}')


def build(path=PATH, root=ROOT, revisions_path=REVISIONS_PATH):
    log = _log(root, 'dates or revision counts')
    mechanical = mechanical_commits(root)
    dates = None if log is None else compute(root, log, mechanical)
    _write(path, dates, 'dates')
    if revisions_path:
        _write(revisions_path, None if log is None else compute_revisions(root, log, mechanical), 'revision counts')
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
