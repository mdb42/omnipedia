from . import library
import os
from flask import render_template, request, redirect, url_for, abort
from flask_login import login_required
from bs4 import BeautifulSoup
import requests
from app.extensions import db
from .models import Subject, Module, Topic, Subtopic, Article
from sqlalchemy.orm import joinedload


ARTICLES_BLOB_SAS_URL = os.getenv('APPSETTING_ARTICLES_BLOB_SAS_URL')

@library.route('/library')
@login_required
def library_index():
    subjects = Subject.query.all()
    featured_articles = [
        {
            'title': 'Vision Statement',
            'description': 'Explore the vision and mission of Omnipedia, a collaborative platform for academic content creation and sharing.',
            'file': 'vision_statement.html'
        },
        {
            'title': 'Design Document',
            'description': 'Discover the design principles and features of the Omnipedia platform, including the library, gallery, and simulation tools.',
            'file': 'design_document.html'
        },
        {
            'title': 'Style Guide',
            'description': 'Learn about the design elements, typography, and color schemes used in the Omnipedia platform for a cohesive user experience.',
            'file': 'style_guide.html'
        }
    ]
    return render_template('/library/library.html', 
                           subjects=subjects,
                           featured_articles=featured_articles)

@library.route('/library/publisher')
@login_required
def publisher():
    return render_template('/library/publisher.html')

@library.route('/library/search')
def search():
    return render_template('/library/search.html')
@library.route('/library/subject/<subject>')
@login_required
def subject(subject):
    # Query the database for the subject and its modules
    subject = Subject.query.filter_by(code=subject).first_or_404()
    modules = Module.query.filter_by(subject_id=subject.subject_id).all()
    
    # You might want to implement a way to get featured articles for this subject
    featured_articles = []  # This could be populated based on your logic
    
    return render_template('/library/subject.html', 
                           subject=subject,
                           modules=modules,
                           featured_articles=featured_articles)

@library.route('/library/module/<module>')
@login_required
def module(module):
    # Query the database for the module and its complete hierarchy
    module = Module.query.options(
        joinedload(Module.topics).joinedload(Topic.subtopics).joinedload(Subtopic.articles)
    ).filter_by(code=module).first_or_404()
    
    subject = Subject.query.get(module.subject_id)
    
    return render_template('/library/module.html', 
                           module=module,
                           subject=subject,
                           topics=module.topics)
@library.route('/library/topic/<topic>')
def topic(topic):
    # Query the database for the topic and its subtopics
    topic = Topic.query.filter_by(code=topic).first_or_404()
    module = topic.module
    subject = module.subject
    subtopics = Subtopic.query.filter_by(topic_id=topic.topic_id).all()

    return render_template('/library/topic.html', topic=topic, subtopics=subtopics, module=module, subject=subject)

@library.route('/library/subtopic/<subtopic>')
def subtopic(subtopic):
    # Query the database for the subtopic and its articles
    subtopic = Subtopic.query.filter_by(code=subtopic).first_or_404()
    topic = subtopic.topic
    module = topic.module
    subject = module.subject
    articles = Article.query.filter_by(subtopic_id=subtopic.subtopic_id).all()

    return render_template('/library/subtopic.html', subtopic=subtopic, articles=articles, topic=topic, module=module, subject=subject)

@library.route('/library/article/<filename>')
def article(filename):
    try:
        # Construct the full URL for the article
        blob_url = f"{ARTICLES_BLOB_SAS_URL.split('?')[0]}/{filename}?{ARTICLES_BLOB_SAS_URL.split('?')[1]}"
        
        # Fetch the article from Azure Blob Storage
        response = requests.get(blob_url)
        if response.status_code != 200:
            return abort(response.status_code)
        
        # Parse the HTML content
        soup = BeautifulSoup(response.text, 'html.parser')
        
        # Extract the title and body
        title = soup.find('title').string if soup.find('title') else 'Untitled Article'
        body = str(soup.find('body'))
        
        # Render the article template
        return render_template('/library/article.html', title=title, content=body, filename=filename)
    except Exception as ex:
        print(f"Exception: {ex}")
        return abort(500)


def query_subjects():
    subjects = Subject.query.all()
    return subjects

def query_modules(subject_id):
    modules = Module.query.filter_by(subject_id=subject_id).all()
    return modules

def query_topics(module_id):
    topics = Topic.query.filter_by(module_id=module_id).all()
    return topics

def query_subtopics(topic_id):
    subtopics = Subtopic.query.filter_by(topic_id=topic_id).all()
    return subtopics

def query_articles(subtopic_id):
    articles = Article.query.filter_by(subtopic_id=subtopic_id).all()
    return articles

def query_article(article_id):
    article = Article.query.get(article_id)
    return article


