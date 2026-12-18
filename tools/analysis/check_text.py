"""CI check of the page sources (a byte scan; no site build). It fails on a tab, a lone CR or any other
control character in a page, the mark of a LaTeX escape such as \\to, \\rvert or \\beta mangled by a
shell (lint.py's `control-characters`), and on a line whose single $ delimiters do not pair, as when
\\neq became a newline and split a formula (`split-inline-math`). A literal $ that is not a price
belongs in backticks. It also runs the tree validator (app/tree_rules.py: one parent per page, every page reaching
a root), where any problem fails the build too.

    python tools/analysis/check_text.py
"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))

from tools.analysis import corpus, lint  # noqa: E402


def main():
    sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    w = corpus.load_wiki_module(ROOT)
    pages = sorted((ROOT / 'app' / 'content').glob('*/*.md'))
    control, split = [], []
    for path in pages:
        name = path.relative_to(ROOT).as_posix()
        data = path.read_bytes()
        control += [(name, line, lint.describe_control(code)) for line, code in lint.control_characters(data)]
        text = data.decode('utf-8').replace('\r\n', '\n')
        fm = w._FRONTMATTER.match(text)
        off = text[:fm.end()].count('\n') if fm else 0
        body = text[fm.end():] if fm else text
        _, masked, _ = corpus.mask(body, w)
        lines = body.split('\n')
        split += [(name, i + 1 + off, f'{n} unpaired $: {lines[i].strip()[:80]!r}')
                  for i, n in lint.split_inline_math(masked)]
    for name, line, what in control:
        print(f'{name}:{line}: control character: {what}')
    for name, line, what in split:
        print(f'{name}:{line}: split inline math: {what}')
    rules = corpus.load_app_module('tree_rules', ROOT)
    tree = rules.check_tree(ROOT, rules.code_aliases(), courses=rules.code_courses())
    for what in tree:
        print(f'tree: {what}')
    print(f'{len(pages)} pages: {len(control)} control characters, {len(split)} split formulas, '
          f'{len(tree)} tree problems')
    return 1 if control or split or tree else 0


if __name__ == '__main__':
    sys.exit(main())
