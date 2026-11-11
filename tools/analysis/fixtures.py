"""Small in-memory corpora for the overlap and terms tests.

fake_page(slug, html, ...) builds a page dict with the fields those tools read,
from rendered-style HTML, through the same walker the corpus model uses.
FakeCorpus holds pages and their raw HTML and answers group_of like corpus.Corpus.
"""
from . import textnorm, textstats
from .corpus import REPO, REFERENCES_TITLES


def fake_page(slug, html, title=None, section='wiki', type='article', topic=None, course=None, tags=(),
              links=(), authors=None, source=None, date=None):
    w = textnorm._StrongWalker()
    w.feed(html)
    w.close()
    sections, in_refs = [], False
    for s in w.sections:
        if s['level'] == 2:
            in_refs = (s['text'] or '').strip().lower() in REFERENCES_TITLES
        sections.append({'level': s['level'], 'heading': s['text'], 'anchor': s['anchor'],
                         'references': in_refs and s['level'] >= 2, 'words': 0, 'blocks': 0})
    paragraphs = []
    for b in textnorm.strong_blocks(html):
        kind = 'reference' if sections[b['section']]['references'] else b['kind']
        paragraphs.append({'kind': kind, 'section': b['section'], 'text': b['text'],
                           'words': textstats.word_count(b['text'])})
    return {
        'slug': slug, 'section': section, 'title': title or slug.replace('-', ' ').title(), 'summary': '',
        'tags': list(tags), 'type': type, 'topic': topic, 'course': course, 'course_resolved': course,
        'order': None, 'date': date, 'authors': authors, 'source': source, 'links': sorted(links),
        'list_links': [], 'sections': sections, 'paragraphs': paragraphs, '_html': html,
    }


class FakeCorpus:
    def __init__(self, *pages):
        self.repo = REPO
        self.pages = {p['slug']: p for p in pages}
        self.raw = {p['slug']: {'html': p['_html']} for p in pages}

    def group_of(self, page):
        return 'library' if page['section'] == 'library' else page['course_resolved'] or 'wiki (no course)'
