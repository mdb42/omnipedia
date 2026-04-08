"""
REST API consumed by Claude (and any other tooling).

Authentication: include the header  X-API-Key: <APPSETTING_WIKI_API_KEY>
on all write operations (POST, PUT, DELETE).

Endpoints
---------
GET  /wiki/api/articles                     list all published articles (no body)
GET  /wiki/api/articles/<slug>              fetch one article with body
GET  /wiki/api/articles/<slug>/backlinks    articles that link to this one
GET  /wiki/api/search?q=&tag=&cat=          full-text + tag + category filter
GET  /wiki/api/tags                         list all tags
GET  /wiki/api/categories                   list all categories
POST /wiki/api/articles                     create article          [auth]
PUT  /wiki/api/articles/<slug>              replace article         [auth]
DELETE /wiki/api/articles/<slug>            delete article          [auth]
"""

import os
import re
from datetime import datetime, timezone

from flask import jsonify, request, abort
from sqlalchemy import or_, text

from . import wiki
from .models import Article, Tag
from .links import update_article_links, get_backlinks
from app.extensions import db


# ── Helpers ──────────────────────────────────────────────────────────────────

def _require_key():
    expected = os.environ.get('APPSETTING_WIKI_API_KEY', '')
    if not expected or request.headers.get('X-API-Key') != expected:
        abort(401)


def _slugify(text):
    text = text.lower().strip()
    text = re.sub(r'[^\w\s-]', '', text)
    text = re.sub(r'[\s_-]+', '-', text)
    return re.sub(r'^-+|-+$', '', text)


def _get_or_create_tags(names):
    tags = []
    for name in names:
        name = name.strip().lower()
        if not name:
            continue
        tag = Tag.query.filter_by(name=name).first()
        if not tag:
            tag = Tag(name=name)
            db.session.add(tag)
        tags.append(tag)
    return tags


# ── Read endpoints ───────────────────────────────────────────────────────────

@wiki.route('/api/articles')
def api_list():
    articles = (Article.query
                .filter_by(is_published=True)
                .order_by(Article.updated_at.desc())
                .all())
    return jsonify([a.to_dict() for a in articles])


@wiki.route('/api/articles/<slug>')
def api_get(slug):
    a = Article.query.filter_by(slug=slug, is_published=True).first_or_404()
    return jsonify(a.to_dict(include_body=True))


@wiki.route('/api/articles/<slug>/backlinks')
def api_backlinks(slug):
    a = Article.query.filter_by(slug=slug, is_published=True).first_or_404()
    return jsonify(get_backlinks(a.id))


@wiki.route('/api/search')
def api_search():
    q   = request.args.get('q',   '').strip()
    tag = request.args.get('tag', '').strip().lower()
    cat = request.args.get('cat', '').strip()

    query = Article.query.filter_by(is_published=True)

    if q:
        like = f'%{q}%'
        query = query.filter(
            or_(Article.title.ilike(like), Article.body.ilike(like))
        )
    if tag:
        query = query.join(Article.tags).filter(Tag.name == tag)
    if cat:
        query = query.filter(Article.category.ilike(f'%{cat}%'))

    results = query.order_by(Article.updated_at.desc()).all()
    return jsonify([a.to_dict() for a in results])


@wiki.route('/api/tags')
def api_tags():
    tags = Tag.query.order_by(Tag.name).all()
    return jsonify([t.name for t in tags])


@wiki.route('/api/categories')
def api_categories():
    rows = (db.session.query(Article.category)
            .filter(Article.is_published == True, Article.category != None)  # noqa: E711
            .distinct()
            .order_by(Article.category)
            .all())
    return jsonify([r[0] for r in rows])


# ── Write endpoints ──────────────────────────────────────────────────────────

@wiki.route('/api/articles', methods=['POST'])
def api_create():
    _require_key()
    data = request.get_json(force=True)

    title = (data.get('title') or '').strip()
    if not title:
        return jsonify({'error': 'title is required'}), 400

    slug = (data.get('slug') or _slugify(title))
    if Article.query.filter_by(slug=slug).first():
        return jsonify({'error': f'slug "{slug}" already exists'}), 409

    a = Article(
        slug         = slug,
        title        = title,
        body         = data.get('body', ''),
        category     = data.get('category'),
        is_published = data.get('is_published', True),
    )
    a.tags = _get_or_create_tags(data.get('tags', []))
    db.session.add(a)
    db.session.commit()

    update_article_links(a.id, a.body)
    db.session.commit()

    return jsonify(a.to_dict()), 201


@wiki.route('/api/articles/<slug>', methods=['PUT'])
def api_update(slug):
    _require_key()
    a    = Article.query.filter_by(slug=slug).first_or_404()
    data = request.get_json(force=True)

    if 'title'        in data: a.title        = data['title'].strip()
    if 'body'         in data: a.body         = data['body']
    if 'category'     in data: a.category     = data['category']
    if 'is_published' in data: a.is_published = data['is_published']
    if 'tags'         in data: a.tags         = _get_or_create_tags(data['tags'])

    a.updated_at = datetime.now(timezone.utc)
    db.session.commit()

    update_article_links(a.id, a.body)
    db.session.commit()

    return jsonify(a.to_dict())


@wiki.route('/api/articles/<slug>', methods=['DELETE'])
def api_delete(slug):
    _require_key()
    a = Article.query.filter_by(slug=slug).first_or_404()

    # Remove link records manually (no CASCADE defined on the FK)
    db.session.execute(
        text("DELETE FROM wiki_links WHERE source_id = :id OR target_id = :id"),
        {'id': a.id},
    )
    db.session.delete(a)
    db.session.commit()
    return '', 204
