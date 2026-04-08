import mistune
from flask import render_template, abort
from . import wiki
from .models import Article, Tag

# Markdown renderer — escape=False preserves math delimiters ($, <, >)
# Content is trusted (written by site owner / Claude API)
_md = mistune.create_markdown(escape=False, plugins=['table', 'strikethrough'])


def render_md(text):
    return _md(text)


@wiki.route('/')
def index():
    articles = (Article.query
                .filter_by(is_published=True)
                .order_by(Article.updated_at.desc())
                .all())
    return render_template('wiki/index.html', articles=articles)


@wiki.route('/<slug>')
def article(slug):
    a = Article.query.filter_by(slug=slug, is_published=True).first_or_404()
    return render_template('wiki/article.html', article=a, body_html=render_md(a.body))
