import re
from collections import defaultdict

import mistune
from mistune.plugins.table import table as plugin_table
from mistune.plugins.formatting import strikethrough as plugin_strikethrough
from flask import render_template
from . import wiki
from .models import Article, Tag

# ── Markdown renderer ───────────────────────────────────────────────────────

def _heading_id(text):
    """Derive an anchor ID from heading text (strips inline HTML first)."""
    clean = re.sub(r'<[^>]+>', '', text)
    clean = re.sub(r'[^\w\s-]', '', clean.lower()).strip()
    return re.sub(r'[\s_-]+', '-', clean)


class _AnchorRenderer(mistune.HTMLRenderer):
    """Adds id= attributes to headings for TOC anchor links."""
    def heading(self, text, level, **attrs):
        hid = _heading_id(text)
        return f'<h{level} id="{hid}">{text}</h{level}>\n'


_md = mistune.Markdown(
    renderer=_AnchorRenderer(escape=False),
    plugins=[plugin_table, plugin_strikethrough],
)


def render_md(text):
    return _md(text)


def extract_toc(body):
    """Return a list of {level, title, id} dicts from markdown headings."""
    toc = []
    for line in body.splitlines():
        m = re.match(r'^(#{1,3})\s+(.+)$', line)
        if m:
            title = m.group(2).strip()
            toc.append({
                'level': len(m.group(1)),
                'title': title,
                'id':    _heading_id(title),
            })
    return toc


# ── Category ordering ───────────────────────────────────────────────────────

CATEGORY_ORDER = [
    'Data Science',
    'Mathematics',
    'Machine Learning',
    'Language Models',
    'Alignment',
    'Technical Writing',
]


def _sort_categories(cat_dict):
    """Return items ordered by CATEGORY_ORDER, unknowns appended alphabetically."""
    ordered = {c: cat_dict[c] for c in CATEGORY_ORDER if c in cat_dict}
    extras  = {c: cat_dict[c] for c in sorted(cat_dict) if c not in ordered}
    return {**ordered, **extras}


# ── Routes ──────────────────────────────────────────────────────────────────

@wiki.route('/')
def index():
    articles = (Article.query
                .filter_by(is_published=True)
                .order_by(Article.updated_at.desc())
                .all())

    categorized   = defaultdict(list)
    uncategorized = []
    all_tags      = sorted({tag.name for a in articles for tag in a.tags})

    for a in articles:
        if a.category:
            categorized[a.category].append(a)
        else:
            uncategorized.append(a)

    if uncategorized:
        categorized['Uncategorised'] = uncategorized

    return render_template(
        'wiki/index.html',
        categories=_sort_categories(categorized),
        all_tags=all_tags,
    )


@wiki.route('/<slug>')
def article(slug):
    a = Article.query.filter_by(slug=slug, is_published=True).first_or_404()
    return render_template(
        'wiki/article.html',
        article=a,
        body_html=render_md(a.body),
        toc=extract_toc(a.body),
    )
