"""The site's structure and pages as assistants read them: shared by the JSON API (app/routes.py) and the MCP
server (app/mcp.py). Everything is computed from the loaded pages at startup; nothing here touches the request.

- browse(): courses and library collections, then a course's topics, a collection's units and a unit's or
  topic's articles, in the order the site presents them (planned articles included, marked unwritten).
- outline(), section(): a page's headings, then one section at a time (long sections in slices).
- text(): a whole page as plain text for a single fetch, cut at a section boundary when it is too long.
"""
import re
from pathlib import Path

SITE = 'https://omnipedia.tech'
_WIKILINK = re.compile(r'\[\[([^\]|]+)(?:\|([^\]]+))?\]\]')
_OUTLINE = re.compile(r"\{%\s*set outline = \[(.*?)\]\s*%\}", re.S)
_OUTLINE_ITEM = re.compile(r"""\(\s*'([a-z0-9-]+)'\s*,\s*(['"])(.*?)\2\s*,\s*(['"])(.*?)\4\s*,?\s*\)""", re.S)
TEMPLATES = Path(__file__).parent / 'templates' / 'academics'


def course_outline(slug, templates=TEMPLATES):
    """[(topic slug, name, description)] from a course template's `{% set outline = [...] %}`, in course
    order; [] if the template has no outline."""
    path = templates / f'{slug}.html'
    if not path.is_file():
        return []
    m = _OUTLINE.search(path.read_text(encoding='utf-8'))
    return [(s, name, desc) for s, _, name, _, desc in _OUTLINE_ITEM.findall(m.group(1))] if m else []


def link(a, anchor=''):
    return SITE + a['url'] + ('#' + anchor if anchor else '')


def brief(a):
    return {'slug': a['slug'], 'title': a['title'], 'url': link(a), 'summary': a['summary']}


class Guide:
    def __init__(self, wiki, courses):
        self.wiki = wiki
        self.courses = {c['slug']: c for c in courses}
        self.outlines = {c['slug']: course_outline(c['slug']) for c in courses}

    # Structure

    def _linked(self, a):
        """Slugs a page links to, in order of first appearance."""
        return list(dict.fromkeys(m.group(1).strip() for m in _WIKILINK.finditer(a['body'])))

    def _members(self, topic):
        """The pages filed under a topic page (`topic:` names it), in the order the topic page links them,
        then any it does not link, by title; and the slugs it links that are not written yet."""
        order = self._linked(topic)
        rank = {s: i for i, s in enumerate(order)}
        members = [a for a in self.wiki.articles.values() if a['topic'] == topic['slug']]
        members.sort(key=lambda a: (rank.get(a['slug'], len(rank)), a['title'].lower()))
        planned = [s for s in order if s not in self.wiki.articles]
        return members, planned

    def parent(self, a):
        """The course or page a page sits under, as {'kind', 'slug', 'title', 'url'}, or None."""
        if a['topic'] and self.wiki.get(a['topic']):
            p = self.wiki.get(a['topic'])
            return {'kind': 'page', 'slug': p['slug'], 'title': p['title'], 'url': link(p)}
        c = self.courses.get(a['course'] or '')
        if c:
            return {'kind': 'course', 'slug': c['slug'], 'title': f"{c['code']} {c['title']}",
                    'url': f"{SITE}/academics/{c['slug']}"}
        return None

    def root(self):
        courses = []
        for c in self.courses.values():
            written = [s for s, _, _ in self.outlines[c['slug']] if self.wiki.get(s)]
            courses.append({'slug': c['slug'], 'code': c['code'], 'title': c['title'], 'summary': c['summary'],
                            'url': f"{SITE}/academics/{c['slug']}", 'topics': len(written)})
        collections = sorted((a for a in self.wiki.all('library') if a['type'] == 'topic' and not a['topic']),
                             key=lambda a: (a['order'], a['title'].lower()))
        return {'kind': 'site', 'title': 'omnipedia.tech',
                'courses': courses,
                'collections': [{**brief(a), 'pages': len(self._members(a)[0])} for a in collections],
                'note': ('Courses hold topic pages (section "wiki"); library collections hold units or articles '
                         '(section "library"). Browse any slug for what it contains.')}

    def browse(self, slug=None):
        """The site's structure at a slug: None for the top level, a course slug (e.g. mth-645), or any page
        slug. None if the slug is unknown."""
        if not slug or slug == 'site':
            return self.root()
        if slug in self.courses:
            c = self.courses[slug]
            topics = []
            for s, name, desc in self.outlines[slug]:
                t = self.wiki.get(s)
                topics.append({**brief(t), 'written': True} if t else
                              {'slug': s, 'title': name, 'url': None, 'summary': desc, 'written': False})
            listed = {t['slug'] for t in topics}
            topics += [{**brief(a), 'written': True} for a in self.wiki.all()
                       if a['type'] == 'topic' and a['course'] == slug and a['slug'] not in listed]
            return {'kind': 'course', 'slug': slug, 'code': c['code'], 'title': c['title'], 'summary': c['summary'],
                    'url': f"{SITE}/academics/{slug}", 'topics': topics,
                    'note': 'Topics in the order the course covered them; browse a topic for its articles.'}
        a = self.wiki.get(slug)
        if a is None:
            return None
        out = {**brief(a), 'section': a['section'], 'parent': self.parent(a)}
        if a['type'] == 'topic':
            members, planned = self._members(a)
            out['kind'] = ('collection' if a['section'] == 'library' and not a['topic'] else
                           'unit' if a['section'] == 'library' else 'topic')
            out['pages'] = [{**brief(m), 'type': m['type']} for m in members]
            out['planned'] = planned
            out['note'] = ('Pages in the order the topic page lists them; "planned" are linked but not written. '
                           'Pages of type "topic" hold pages of their own.')
        else:
            out['kind'] = 'article'
            out.update(self.links(a))
        return out

    def links(self, a):
        written = [s for s in self._linked(a) if s in self.wiki.articles and s != a['slug']]
        return {'links_out': [{'slug': s, 'title': self.wiki.get(s)['title']} for s in written],
                'links_in': [{'slug': b['slug'], 'title': b['title']} for b in a['backlinks']]}

    # Reading

    def outline(self, a):
        return [{'index': i, 'heading': p['heading'], 'url': link(a, p['anchor']), 'chars': len(p['text'])}
                for i, p in enumerate(a['passages'])]

    def find_section(self, a, key):
        """A section index from an index ("3") or an anchor ("the-proof"); None if neither matches."""
        key = str(key).strip().lstrip('#')
        if key.isdigit():
            i = int(key)
            return i if i < len(a['passages']) else None
        for i, p in enumerate(a['passages']):
            if p['anchor'] == key:
                return i
        return None

    def section(self, a, i, offset=0, max_chars=20000):
        p = a['passages'][i]
        text = p['text']
        end = min(len(text), offset + max_chars)
        if end < len(text):   # cut at a line break when one is near, so a formula is not split
            cut = text.rfind('\n', offset + max_chars // 2, end)
            end = cut if cut > 0 else end
        return {'slug': a['slug'], 'title': a['title'], 'index': i, 'heading': p['heading'],
                'url': link(a, p['anchor']), 'text': text[offset:end], 'chars': len(text),
                'next_offset': end if end < len(text) else None,
                'next_section': i + 1 if i + 1 < len(a['passages']) else None,
                'total_sections': len(a['passages'])}

    def text(self, a, max_chars=40000):
        """The page as plain text, '## heading' before each section, stopping before the section that would
        pass max_chars (the first section is always included, cut if it must be). Returns (text, sections
        included)."""
        parts, used = [], 0
        for i, p in enumerate(a['passages']):
            block = (f"## {p['heading']}\n" if i or p['heading'] != a['title'] else '') + p['text']
            if parts and used + len(block) > max_chars:
                return '\n\n'.join(parts), i
            parts.append(block[:max_chars])
            used += len(block) + 2
        return '\n\n'.join(parts), len(a['passages'])
