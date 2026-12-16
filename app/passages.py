"""The site's passages for dense retrieval (app/dense.py), cut exactly as the evaluated ranker 'hybrid-rrf' cuts
them (tools/experiments/neural-ranking/sitedense.py, which calls this): each page split by the warehouse's chunker
(app/chunker.py: runs of whole Markdown blocks inside one h2/h3 section) and encoded as
'page title. section heading. ' + plain text. Here so the builder can cut passages on the server, where tools/ is not
deployed (content store step 4, part 2b)."""
import hashlib

from app import chunker
from app import search as S
from app import wiki as W


def passages_of(pages):
    """[{'pid', 'slug', 'section', 'title', 'ordinal', 'section_ordinal', 'heading', 'words', 'text'}], by slug."""
    titles = {a['slug']: a['title'] for a in pages}
    out = []
    for a in sorted(pages, key=lambda a: a['slug']):
        html = str(a['html'])
        headings = [None] + [W.htmllib.unescape(W._TAG.sub('', m.group(3))).strip()
                             for m in W._HEADING.finditer(html)]
        cuts = chunker.chunk(a['body'], len(headings))
        for i, c in enumerate(cuts, start=1):
            md = a['body'][c['start']:c['end']]
            heads, paragraphs = S.plain_text(md, titles)
            plain = ' '.join(heads + paragraphs).replace('…', ' ')
            plain = ' '.join(plain.split())
            if not any(ch.isalpha() for ch in plain):
                continue
            heading = headings[c['section_ordinal']]
            prefix = a['title'] + '. ' + (heading + '. ' if heading else '')
            out.append({'pid': f"{a['slug']}#{i}", 'slug': a['slug'], 'section': a['section'],
                        'title': a['title'], 'ordinal': i, 'section_ordinal': c['section_ordinal'],
                        'heading': heading, 'words': c['word_count'], 'text': prefix + plain})
    return out


def text_key(text):
    """A passage's cache key: the SHA-256 of its encoded text (tools/search/dense_build.py, the builder)."""
    return hashlib.sha256(text.encode('utf-8')).hexdigest()
