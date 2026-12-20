"""Fact diff: what a revision of a page dropped or changed (the style guide's `fact-diff` check).

    python -m tools.analysis.fact_diff OLD.md NEW.md

Lists, for a reviewer, every item of the old text that the new text no longer contains: numbers (with a few words
of context), citations ("Author (Year)", "(Author, Year)"), [[links]], figure and demo shortcodes, quotations, and
References entries; and the same items new in the revision, which a reviewer checks against a source. It compares
items, not prose: a number kept in a new sentence passes, so the reviewer still reads the sentences around each
changed claim. Exit status 0 always; it reports, it does not judge.
"""
import re
import sys
from collections import Counter
from pathlib import Path

_FRONT = re.compile(r'\A---\n.*?\n---\n', re.S)
_NUMBER = re.compile(r'(?<![\w.])[-−]?\d[\d,]*(?:\.\d+)?%?(?![\w])')
_CITE = re.compile(r'\b([A-Z][A-Za-z\'’-]+(?: (?:and|&) [A-Z][A-Za-z\'’-]+| et al\.)?),? \(?(\d{4}[a-z]?)\)?')
_LINK = re.compile(r'\[\[([^\]|]+)(?:\|[^\]]*)?\]\]')
_SHORT = re.compile(r'\{\{(figure|demo|video):\s*([^|}]+)')
_QUOTE = re.compile(r'"([^"\n]{12,})"|“([^”\n]{12,})”')


def _body(text):
    return _FRONT.sub('', text.replace('\r\n', '\n'), count=1)


def _references(body):
    m = re.search(r'^## References\s*$(.*)', body, re.M | re.S)
    return [ln.strip('- ').strip() for ln in (m.group(1) if m else '').splitlines() if ln.strip().startswith('-')]


def _numbers(body):
    """Each number with the three words before it, so a reviewer can find it; counted, so a duplicate that
    disappears still shows."""
    out = Counter()
    for m in _NUMBER.finditer(body):
        n = m.group(0).replace('−', '-').rstrip(',')
        if re.fullmatch(r'(19|20)\d\d', n):          # years are covered by citations and dates
            continue
        out[n] += 1
    return out


def items(text):
    body = _body(text)
    refs = _references(body)
    main = body.split('\n## References', 1)[0]
    return {
        'numbers': _numbers(main),
        'citations': Counter(f'{a} ({y})' for a, y in _CITE.findall(main)),
        'links': Counter(_LINK.findall(main)),
        'figures and demos': Counter(f'{k}: {v.strip()}' for k, v in _SHORT.findall(main)),
        'quotations': Counter(a or b for a, b in _QUOTE.findall(main)),
        'references': Counter(refs),
    }


def _context(text, number, width=60):
    body = _body(text)
    i = body.find(number)
    return body[max(0, i - width):i + len(number) + 10].replace('\n', ' ') if i >= 0 else ''


def report(old_text, new_text):
    old, new = items(old_text), items(new_text)
    lines = []
    for kind in old:
        gone = old[kind] - new[kind]
        added = new[kind] - old[kind]
        if not gone and not added:
            continue
        lines.append(f'## {kind}')
        for item, n in sorted(gone.items()):
            ctx = f'   ...{_context(old_text, item)}...' if kind == 'numbers' else ''
            lines.append(f'- DROPPED {item}' + (f' (x{n})' if n > 1 else '') + ctx)
        for item, n in sorted(added.items()):
            ctx = f'   ...{_context(new_text, item)}...' if kind == 'numbers' else ''
            lines.append(f'- NEW {item}' + (f' (x{n})' if n > 1 else '') + ctx)
        lines.append('')
    return '\n'.join(lines) or 'No item dropped or added.'


if __name__ == '__main__':
    sys.stdout.reconfigure(encoding="utf-8")
    a, b = sys.argv[1:3]
    print(report(Path(a).read_text(encoding='utf-8'), Path(b).read_text(encoding='utf-8')))
