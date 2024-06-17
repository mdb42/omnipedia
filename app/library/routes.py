from . import library
from flask import render_template, request, redirect, url_for
from flask_login import login_required

@library.route('/library')
@login_required
def library_index():
    # Query the database for categories and articles
    collections = query_categories()
    articles = query_articles()
    return render_template('/library/library.html', collection=collections, articles=articles)

@library.route('/library/content_manager')
@login_required
def content_manager():
    return render_template('/library/content_manager.html')

@library.route('/library/search')
@login_required
def search():
    return render_template('/library/search.html')

@library.route('/library/collection/')
@login_required
def collection():
    # Query the database for categories and articles
    return render_template('/library/collection.html')

@library.route('/library/article/')
@login_required
def article():
    # Query the database for categories and articles
    categories = query_categories()
    articles = query_articles()
    return render_template('/library/article.html')


@login_required
def query_categories():

    # Implement database query to fetch categories
    return []


@login_required
def query_articles():
    # Implement database query to fetch articles
    return []
