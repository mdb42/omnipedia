"""Split a page's Markdown into passages for content.passage (migration 0003; decision 10).

A passage is a run of whole Markdown blocks inside one section of the page, about MIN_WORDS to MAX_WORDS
words long. Sections are the ones content.section holds: the page split at its h2 and h3 headings, with
the text before the first heading as section 0. A passage never crosses a section boundary and never splits
an atomic block:

  - fenced code (``` ... ```), even when it holds blank lines or lines that look like headings;
  - display math ($$ ... $$), even across blank lines;
  - a table (a block of `|` lines);
  - a list item, which is how reference entries and footnote definitions are written. A list longer than
    MAX_WORDS may be split between items, never inside one.

A single block longer than MAX_WORDS becomes a passage on its own, over the limit, rather than be cut.

Offsets are into the page's file as committed (the git blob decoded as UTF-8, frontmatter included), in
Unicode code points (Python string indices), with the end exclusive: the passage's text is exactly
file_text[source_start_offset:source_end_offset]. A passage covers body text only; the heading line that
opens a section belongs to content.section, not to its first passage. Word counts are whitespace-separated
tokens of the Markdown, so they run a little higher than content.section.word_count, which counts words of
the rendered text.

CHUNKER_VERSION names these rules; change it whenever the rules or limits change, so stored passages (and
anything later computed from them, such as embeddings) say which chunking produced them.
"""
import re

CHUNKER_VERSION = 'md-blocks-1 150-400'
MIN_WORDS, MAX_WORDS = 150, 400
FILL = '\x02'

# The same patterns as app/wiki.py (_FENCE, _INLINE_CODE, _DISPLAY_MATH, _INLINE_MATH), applied in the same
# order as its _protect(), but blanking each match to the same length so every offset is kept.
_FENCE = re.compile(r'^```.*?^```[^\n]*$', re.S | re.M)
_INLINE_CODE = re.compile(r'(?<!`)(`+)(?!`)[^\n]+?(?<!`)\1(?!`)')
_DISPLAY_MATH = re.compile(r'\$\$(.+?)\$\$', re.S)
_INLINE_MATH = re.compile(r'(?<![\\$])\$(?!\s)([^$\n]+?)(?<!\s)\$(?!\d)')
_MD_HEADING = re.compile(r'^(#{2,3})(?!#)[ \t]', re.M)          # as in load.py
# A top-level list item or footnote definition. re.M because the pattern is matched from a line's offset,
# and without it ^ matches only at the start of the whole string.
_ITEM = re.compile(r'^(?:[-*+]|\d+[.)])[ \t]|^\[\^[^\]]+\]:', re.M)


class ChunkError(ValueError):
    pass


def _blank(m):
    return re.sub(r'[^\n]', FILL, m.group(0))


def mask(body):
    """(masked body, atomic spans): code and math blanked out, same length and lines as the body, and the
    (start, end) spans of fenced code and display math, inside which a blank line does not end a block."""
    spans = [m.span() for m in _FENCE.finditer(body)]
    body = _FENCE.sub(_blank, body)
    body = _INLINE_CODE.sub(_blank, body)
    spans += [m.span() for m in _DISPLAY_MATH.finditer(body)]
    body = _DISPLAY_MATH.sub(_blank, body)
    body = _INLINE_MATH.sub(_blank, body)
    return body, sorted(spans)


def _inside(pos, spans):
    return any(a <= pos < b for a, b in spans)


def heading_starts(body):
    """Offsets of the h2/h3 heading lines the site splits sections at (outside code and math)."""
    masked, _ = mask(body)
    return [m.start() for m in _MD_HEADING.finditer(masked)]


def _blocks(body, start, end, spans):
    """[(start, end)] of the blocks in body[start:end]: runs of non-blank lines, where a blank line inside
    fenced code or display math does not count. Ends exclude the trailing newline."""
    blocks, cur, pos = [], None, start
    while pos < end:
        nl = body.find('\n', pos, end)
        line_end = end if nl < 0 else nl
        if body[pos:line_end].strip() or _inside(pos, spans):
            if cur is None:
                cur = pos
            last = line_end
        elif cur is not None:
            blocks.append((cur, last))
            cur = None
        pos = line_end + 1
    if cur is not None:
        blocks.append((cur, last))
    return blocks


def _words(text):
    return len(text.split())


def _split_list(body, block, masked, spans):
    """A long list block split before each top-level item; any other block unchanged."""
    a, b = block
    starts = []
    pos = a
    while pos < b:
        nl = body.find('\n', pos, b)
        line_end = b if nl < 0 else nl
        if _ITEM.match(masked, pos, line_end) and not _inside(pos, spans):
            starts.append(pos)
        pos = line_end + 1
    if not starts or starts[0] != a:
        return [block]                     # not a list (or text before the first item): keep whole
    bounds = starts + [b]
    return [(s, _trim_end(body, s, e)) for s, e in zip(bounds, bounds[1:])]


def _trim_end(body, start, end):
    while end > start and body[end - 1] in '\n \t':
        end -= 1
    return end


def chunk(body, n_sections):
    """Passages of a page body: [{'section_ordinal', 'start', 'end', 'word_count'}], offsets into body.
    n_sections is the number of sections the site renders (content.section rows); the Markdown headings
    found here must agree with it, or the passages could not be placed in sections."""
    masked, spans = mask(body)
    starts = [m.start() for m in _MD_HEADING.finditer(masked)]
    if len(starts) != n_sections - 1:
        raise ChunkError(f'{len(starts)} Markdown headings but {n_sections - 1} rendered h2/h3 headings')
    bounds = []
    prev = 0
    for s in starts:
        bounds.append((prev, s))
        nl = body.find('\n', s)
        prev = len(body) if nl < 0 else nl + 1          # the heading line belongs to the section row
    bounds.append((prev, len(body)))
    out = []
    for ordinal, (a, b) in enumerate(bounds):
        blocks = []
        for blk in _blocks(body, a, b, spans):
            if _words(body[blk[0]:blk[1]]) > MAX_WORDS:
                blocks += _split_list(body, blk, masked, spans)
            else:
                blocks.append(blk)
        groups, cur, cur_words = [], [], 0
        for blk in blocks:
            w = _words(body[blk[0]:blk[1]])
            if cur and cur_words + w > MAX_WORDS and cur_words >= MIN_WORDS:
                groups.append(cur)
                cur, cur_words = [], 0
            cur.append(blk)
            cur_words += w
        if cur:
            # A short tail joins the passage before it when the two fit together.
            if groups and cur_words < MIN_WORDS and _words(body[groups[-1][0][0]:cur[-1][1]]) <= MAX_WORDS:
                groups[-1] += cur
            else:
                groups.append(cur)
        for g in groups:
            s, e = g[0][0], g[-1][1]
            out.append({'section_ordinal': ordinal, 'start': s, 'end': e, 'word_count': _words(body[s:e])})
    return out
