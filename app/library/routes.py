# app/library/routes.py
from . import library
import os
from flask import render_template, request, redirect, url_for, abort
from flask_login import login_required
from bs4 import BeautifulSoup
import requests
from app.extensions import db
from .models import Subject, Topic, Subtopic, Article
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


############################################################################################################

@library.route('/library/<subject_url_name>')
@login_required
def subject(subject_url_name):
    # Query the database for the subject and its topics using the URL-friendly name
    subject = Subject.query.filter_by(url_name=subject_url_name).first_or_404()
    topics = Topic.query.filter_by(subject_id=subject.subject_id).all()
    
    return render_template('/library/subject.html', 
                           subject=subject,
                           topics=topics)

@library.route('/library/<subject_url_name>/<topic_url_name>')
@login_required
def topic(subject_url_name, topic_url_name):
    # Query the database for the topic and its subtopics using the URL-friendly names
    subject = Subject.query.filter_by(url_name=subject_url_name).first_or_404()
    topic = Topic.query.filter_by(url_name=topic_url_name, subject_id=subject.subject_id).first_or_404()
    subtopics = Subtopic.query.filter_by(topic_id=topic.topic_id).all()
    
    return render_template('/library/topic.html', 
                           subject=subject,
                           topic=topic,
                           subtopics=subtopics)
@library.route('/library/<subject_url_name>/<topic_url_name>/<subtopic_url_name>')
@login_required
def subtopic(subject_url_name, topic_url_name, subtopic_url_name):
    # Query the database for the subtopic and its articles using the URL-friendly names
    subject = Subject.query.filter_by(url_name=subject_url_name).first_or_404()
    topic = Topic.query.filter_by(url_name=topic_url_name, subject_id=subject.subject_id).first_or_404()
    subtopic = Subtopic.query.filter_by(url_name=subtopic_url_name, topic_id=topic.topic_id).first_or_404()
    articles = Article.query.filter_by(subtopic_id=subtopic.subtopic_id).all()
    
    return render_template('/library/subtopic.html', 
                           subject=subject,
                           topic=topic,
                           subtopic=subtopic,
                           articles=articles)

@library.route('/library/<subject_url_name>/<topic_url_name>/<subtopic_url_name>/<article_url_title>')
@login_required
def article(subject_url_name, topic_url_name, subtopic_url_name, article_url_title):
    # Query the database for the specific article using the URL-friendly names
    subject = Subject.query.filter_by(url_name=subject_url_name).first_or_404()
    topic = Topic.query.filter_by(url_name=topic_url_name, subject_id=subject.subject_id).first_or_404()
    subtopic = Subtopic.query.filter_by(url_name=subtopic_url_name, topic_id=topic.topic_id).first_or_404()
    article = Article.query.filter_by(url_title=article_url_title, subtopic_id=subtopic.subtopic_id).first_or_404()
    
    return render_template('/library/article.html', 
                           subject=subject,
                           topic=topic,
                           subtopic=subtopic,
                           article=article)







# Helper functions for the simplified schema
def query_subjects():
    subjects = Subject.query.all()
    return subjects

def query_topics(subject_id):
    topics = Topic.query.filter_by(subject_id=subject_id).all()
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


