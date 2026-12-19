"""The site's structure and pages as assistants read them: shared by the JSON API (app/routes.py) and the MCP
server (app/mcp.py). Everything is computed from the loaded pages at startup; nothing here touches the request.

- browse(): the collections, then a collection's units or pages and a unit's pages, in the order the site presents
  them (planned pages included, marked unwritten).
- outline(), section(): a page's headings, then one section at a time (long sections in slices).
- text(): a whole page as plain text for a single fetch, cut at a section boundary when it is too long.
"""
import re

SITE = 'https://omnipedia.tech'
_WIKILINK = re.compile(r'\[\[([^\]|]+)(?:\|([^\]]+))?\]\]')


def link(a, anchor=''):
    return SITE + a['url'] + ('#' + anchor if anchor else '')


def brief(a):
    return {'slug': a['slug'], 'title': a['title'], 'url': link(a), 'summary': a['summary']}


def collections(wiki):
    """Every collection (a topic page without a parent), in the order of /library (`order:`, then title); unlisted
    ones included (their `listed` is False)."""
    return sorted((a for a in wiki.articles.values() if a['type'] == 'topic' and not a['parent']),
                  key=lambda a: (a['order'], a['title'].lower()))


class Guide:
    def __init__(self, wiki):
        self.wiki = wiki

    # Structure

    def _linked(self, a):
        """Slugs a page links to, in order of first appearance."""
        return list(dict.fromkeys(m.group(1).strip() for m in _WIKILINK.finditer(a['body'])))

    def _members(self, topic):
        """The pages filed under a topic page (`parent:` names it), in the order the topic page links them,
        then any it does not link, by title; and the slugs it links that are not written yet."""
        order = self._linked(topic)
        rank = {s: i for i, s in enumerate(order)}
        members = [a for a in self.wiki.articles.values() if a['parent'] == topic['slug']]
        members.sort(key=lambda a: (rank.get(a['slug'], len(rank)), a['title'].lower()))
        planned = [s for s in order if s not in self.wiki.articles]
        return members, planned

    def parent(self, a):
        """The page a page sits under, as {'kind', 'slug', 'title', 'url'}, or None (a collection)."""
        p = self.wiki.get(a['parent']) if a['parent'] else None
        if p:
            return {'kind': 'page', 'slug': p['slug'], 'title': p['title'], 'url': link(p)}
        return None

    def root(self):
        return {'kind': 'site', 'title': 'omnipedia.tech',
                'collections': [{**brief(a), 'pages': len(self._members(a)[0]), 'listed': a['listed']}
                                for a in collections(self.wiki)],
                'note': ('Collections hold units (topic pages) or pages; a unit holds pages. Collections with '
                         '"listed": false are kept off the Library page (they describe the site itself) and are '
                         'otherwise like any other. Browse any slug for what it contains.')}

    def browse(self, slug=None):
        """The site's structure at a slug: None (or "site") for the top level, or any page slug. None if the slug is
        unknown."""
        if not slug or slug == 'site':
            return self.root()
        a = self.wiki.get(slug)
        if a is None:
            return None
        out = {**brief(a), 'section': a['section'], 'parent': self.parent(a)}
        if a['type'] == 'topic':
            members, planned = self._members(a)
            out['kind'] = 'collection' if not a['parent'] else 'unit'
            if not a['parent']:
                out['listed'] = a['listed']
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
