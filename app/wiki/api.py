"""
REST API consumed by Claude (and any other tooling).

Authentication: include the header  X-API-Key: <APPSETTING_WIKI_API_KEY>
on all write operations (POST, PUT, DELETE).

Endpoints
---------
GET  /api/wiki/articles              list all published articles (no body)
GET  /api/wiki/articles/<slug>       fetch one article with body
GET  /api/wiki/search?q=&tag=        full-text + tag filter
POST /api/wiki/articles              create article          [auth]
PUT  /api/wiki/articles/<slug>       replace article         [auth]
DELETE /api/wiki/articles/<slug>     delete article          [auth]
"""

import os
import re
from datetime import datetime, timezone

from flask import jsonify, request, abort
from sqlalchemy import or_

from . import wiki
from .models import Article, Tag
from app.extensions import db


# ── helpers ────────────────────────────────────────────────────────────────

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


# ── routes ─────────────────────────────────────────────────────────────────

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


@wiki.route('/api/search')
def api_search():
    q   = request.args.get('q', '').strip()
    tag = request.args.get('tag', '').strip().lower()

    query = Article.query.filter_by(is_published=True)

    if q:
        like = f'%{q}%'
        query = query.filter(
            or_(Article.title.ilike(like), Article.body.ilike(like))
        )
    if tag:
        query = query.join(Article.tags).filter(Tag.name == tag)

    results = query.order_by(Article.updated_at.desc()).all()
    return jsonify([a.to_dict() for a in results])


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
        is_published = data.get('is_published', True),
    )
    a.tags = _get_or_create_tags(data.get('tags', []))
    db.session.add(a)
    db.session.commit()
    return jsonify(a.to_dict()), 201


@wiki.route('/api/articles/<slug>', methods=['PUT'])
def api_update(slug):
    _require_key()
    a    = Article.query.filter_by(slug=slug).first_or_404()
    data = request.get_json(force=True)

    if 'title'        in data: a.title        = data['title'].strip()
    if 'body'         in data: a.body         = data['body']
    if 'is_published' in data: a.is_published = data['is_published']
    if 'tags'         in data: a.tags         = _get_or_create_tags(data['tags'])

    a.updated_at = datetime.now(timezone.utc)
    db.session.commit()
    return jsonify(a.to_dict())


@wiki.route('/api/articles/<slug>', methods=['DELETE'])
def api_delete(slug):
    _require_key()
    a = Article.query.filter_by(slug=slug).first_or_404()
    db.session.delete(a)
    db.session.commit()
    return '', 204
