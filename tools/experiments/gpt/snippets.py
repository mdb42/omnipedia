"""Code shown in the language-models-from-scratch articles, generated from the repository files.

The articles show each step of github.com/mdb42/ml-demos/gpt_text_model as a unified diff
between consecutive step files, or as a verbatim excerpt. This script prints those diffs, and
checks that every ```diff and ```python block in the articles still matches the files.

    python snippets.py ROOT diff train_gpt_3_1.py train_gpt_3_2.py [CONTEXT]
    python snippets.py ROOT show train_gpt.py FIRST_LINE LAST_LINE
    python snippets.py ROOT check ARTICLE.md [ARTICLE.md ...]

ROOT is a clone's gpt_text_model directory. Lines are compared with trailing whitespace
removed (the files have CRLF endings and some trailing spaces), so whitespace-only changes do
not appear in the diffs. A ```diff block may show a subset of the hunks of the full diff, for
any context size from 0 to 3; a ```python block must occur verbatim in some file.
"""
import difflib
import re
import sys
from pathlib import Path


def find(root, name):
    hits = [p for p in Path(root).rglob(name) if p.is_file()]
    if len(hits) != 1:
        raise SystemExit(f'{name}: {len(hits)} matches')
    return hits[0]


def lines(root, name):
    return [ln.rstrip() for ln in find(root, name).read_text(encoding='utf-8').splitlines()]


def diff(root, a, b, n=2):
    return list(difflib.unified_diff(lines(root, a), lines(root, b), a, b, n=n, lineterm=''))


def hunks(dl):
    """Split a unified diff (list of lines) into its hunks (strings), dropping the ---/+++ header."""
    out, cur = [], []
    for ln in dl[2:]:
        if ln.startswith('@@') and cur:
            out.append('\n'.join(cur))
            cur = []
        cur.append(ln)
    if cur:
        out.append('\n'.join(cur))
    return out


BLOCK = re.compile(r'^```(diff|python)\n(.*?)^```', re.S | re.M)


def check(root, paths):
    sources = {p.name: '\n'.join(ln.rstrip() for ln in p.read_text(encoding='utf-8').splitlines())
               for p in Path(root).rglob('*.py')}
    bad = 0
    count = 0
    for path in paths:
        text = Path(path).read_text(encoding='utf-8')
        for m in BLOCK.finditer(text):
            kind, body = m.group(1), m.group(2).rstrip('\n')
            count += 1
            where = f'{Path(path).name}:{text[:m.start()].count(chr(10)) + 1}'
            if kind == 'python':
                body = '\n'.join(ln.rstrip() for ln in body.splitlines())
                if not any(body in s for s in sources.values()):
                    print('NOT FOUND', where, body.splitlines()[0][:60])
                    bad += 1
                continue
            bl = body.splitlines()
            a, b = bl[0][4:].strip(), bl[1][4:].strip()
            shown = hunks(bl)
            ok = any(all(h in hunks(diff(root, a, b, n)) for h in shown) for n in range(4))
            if not ok:
                print('DIFF MISMATCH', where, a, b)
                bad += 1
    print(f'{count} code blocks checked, {bad} problems')
    return bad


PLACEHOLDER = re.compile(r'^@@(diff|show) (.+)$', re.M)


def expand(root, paths):
    """Replace placeholder lines, used while drafting, with code blocks:
        @@diff A B CONTEXT [HUNK,HUNK,...]   (hunks numbered from 1; default all)
        @@show FILE FIRST LAST"""
    for path in paths:
        text = Path(path).read_text(encoding='utf-8')

        def sub(m):
            args = m.group(2).split()
            if m.group(1) == 'show':
                body = '\n'.join(lines(root, args[0])[int(args[1]) - 1:int(args[2])]).strip('\n')
                return f'```python\n{body}\n```'
            dl = diff(root, args[0], args[1], int(args[2]))
            hs = hunks(dl)
            if len(args) > 3:
                hs = [hs[int(k) - 1] for k in args[3].split(',')]
            return '```diff\n' + '\n'.join(dl[:2] + hs) + '\n```'

        new = PLACEHOLDER.sub(sub, text)
        Path(path).write_text(new, encoding='utf-8', newline='\n')
        print(path, len(PLACEHOLDER.findall(text)), 'placeholders expanded')


if __name__ == '__main__':
    root, cmd = sys.argv[1], sys.argv[2]
    if cmd == 'expand':
        expand(root, sys.argv[3:])
        sys.exit(0)
    if cmd == 'diff':
        n = int(sys.argv[5]) if len(sys.argv) > 5 else 2
        print('\n'.join(diff(root, sys.argv[3], sys.argv[4], n)))
    elif cmd == 'show':
        ls = lines(root, sys.argv[3])
        print('\n'.join(ls[int(sys.argv[4]) - 1:int(sys.argv[5])]))
    elif cmd == 'check':
        sys.exit(1 if check(root, sys.argv[3:]) else 0)
