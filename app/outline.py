"""The linked outline of a page's sections ("Contents"), built from its rendered headings.

The outline replaces map paragraphs ("This article covers...") in the prose: the style guide says the site shows
it, so a page does not describe its own route (owner, 2026-12-20). Entries are the page's `##` headings with their
`###` headings nested under them; a page with fewer than MIN_SECTIONS `##` headings gets none. The heading text
keeps its markup (math, code) but loses links, since the entry is itself a link.
"""
import re

from markupsafe import Markup

MIN_SECTIONS = 3
_HEADING = re.compile(r'<h([23]) id="([^"]+)">(.*?)</h\1>', re.S)
_LINK = re.compile(r'</?a\b[^>]*>')


def page_outline(html):
    """[{'anchor', 'html', 'children': [{'anchor', 'html'}]}] for the h2/h3 headings of rendered HTML."""
    entries = []
    for m in _HEADING.finditer(str(html)):
        item = {'anchor': m.group(2), 'html': Markup(_LINK.sub('', m.group(3)).strip())}
        if m.group(1) == '2':
            entries.append(dict(item, children=[]))
        elif entries:                 # an h3 before any h2 has no parent to sit under
            entries[-1]['children'].append(item)
    return entries if len(entries) >= MIN_SECTIONS else []
