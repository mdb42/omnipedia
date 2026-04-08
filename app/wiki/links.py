"""
app/wiki/links.py
-----------------
Wiki-link processing and backlink tracking.

Syntax
------
[[slug]]              — links to /wiki/slug, displays article title
[[slug|Custom Text]]  — links to /wiki/slug, displays "Custom Text"

If the target slug does not exist in the database the link renders with
class="wikilink-new" so it can be styled distinctly (red-link convention).

The wiki_links table is the authoritative record of which articles link to
which. It is rebuilt whenever an article body is saved via the API.
"""

import re
from sqlalchemy import text
from app.extensions import db

WIKILINK_RE = re.compile(r'\[\[([^\]|]+?)(?:\|([^\]]+?))?\]\]')


def process_wikilinks(body):
    """
    Replace [[slug]] / [[slug|Text]] tokens with hyperlinks.
    Issues a single DB query for all slugs found in the body.
    """
    matches = list(WIKILINK_RE.finditer(body))
    if not matches:
        return body

    slugs = {m.group(1).strip() for m in matches}

    from .models import Article
    found = {
        a.slug: a.title
        for a in Article.query.filter(Article.slug.in_(slugs)).all()
    }

    def _replace(m):
        slug        = m.group(1).strip()
        custom_text = (m.group(2) or '').strip()
        display     = custom_text or found.get(slug, slug)

        if slug in found:
            return f'[{display}](/wiki/{slug})'
        else:
            # Red-link: article does not exist yet
            return (
                f'<a href="/wiki/{slug}" class="wikilink-new" '
                f'title="This article does not exist yet">{display}</a>'
            )

    return WIKILINK_RE.sub(_replace, body)


def update_article_links(source_id, body):
    """
    Rebuild outgoing wiki_links rows for one article.
    Uses the current db.session — caller must commit.
    """
    slugs = {m.group(1).strip() for m in WIKILINK_RE.finditer(body)}

    db.session.execute(
        text("DELETE FROM wiki_links WHERE source_id = :id"),
        {'id': source_id},
    )

    if slugs:
        from .models import Article
        targets = Article.query.filter(Article.slug.in_(slugs)).all()
        for target in targets:
            db.session.execute(
                text("INSERT INTO wiki_links (source_id, target_id) VALUES (:s, :t)"),
                {'s': source_id, 't': target.id},
            )


def get_backlinks(article_id):
    """
    Return [{slug, title}] for published articles that link to this one.
    """
    rows = db.session.execute(
        text("""
            SELECT a.slug, a.title
            FROM articles a
            JOIN wiki_links wl ON wl.source_id = a.id
            WHERE wl.target_id = :id AND a.is_published = 1
            ORDER BY a.title
        """),
        {'id': article_id},
    ).fetchall()
    return [{'slug': r.slug, 'title': r.title} for r in rows]


def extract_wikilink_slugs(body):
    """Return the set of slugs referenced by [[wikilinks]] in body."""
    return {m.group(1).strip() for m in WIKILINK_RE.finditer(body)}
