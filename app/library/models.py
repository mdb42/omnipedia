# app/library/models.py
# Simplified schema: Subject > Topic > Subtopic > Article
from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Text, Index, text
from sqlalchemy.orm import relationship
from app.extensions import db

class Subject(db.Model):
    __tablename__ = 'subject'
    
    subject_id = Column(Integer, primary_key=True)
    code = Column(String(50), unique=True, nullable=False, index=True)  # Subject code like 'MATH'
    name = Column(String(255), nullable=False)
    url_name = db.Column(db.String(100), nullable=False)  # URL-friendly name
    description = Column(Text, nullable=True)
    
    # Direct relationship to topics (no more areas/modules)
    topics = relationship('Topic', backref='subject', lazy='joined', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Subject {self.name} ({self.code})>'

class Topic(db.Model):
    __tablename__ = 'topic'
    
    topic_id = Column(Integer, primary_key=True)
    subject_id = Column(Integer, ForeignKey('subject.subject_id', ondelete="CASCADE"), nullable=False, index=True)
    code = Column(String(50), nullable=False, index=True)  # Topic code like '01'
    name = Column(String(255), nullable=False)
    url_name = db.Column(db.String(100), nullable=False)  # URL-friendly name
    description = Column(Text, nullable=True)
    
    # Relationship to subtopics
    subtopics = relationship('Subtopic', backref='topic', lazy='joined', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Topic {self.name} ({self.code})>'

class Subtopic(db.Model):
    __tablename__ = 'subtopic'
    
    subtopic_id = Column(Integer, primary_key=True)
    topic_id = Column(Integer, ForeignKey('topic.topic_id', ondelete="CASCADE"), nullable=False, index=True)
    code = Column(String(50), nullable=False, index=True)  # Subtopic code like '01'
    name = Column(String(255), nullable=False)
    url_name = db.Column(db.String(100), nullable=False)  # URL-friendly name
    description = Column(Text, nullable=True)
    
    # Relationship to articles
    articles = relationship('Article', backref='subtopic', lazy='joined', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Subtopic {self.name} ({self.code})>'

class Article(db.Model):
    __tablename__ = 'article'
    
    article_id = Column(Integer, primary_key=True)
    subtopic_id = Column(Integer, ForeignKey('subtopic.subtopic_id', ondelete="CASCADE"), nullable=False, index=True)
    title = Column(String(255), nullable=False)
    url_title = db.Column(db.String(100), nullable=False)  # URL-friendly title
    filename = Column(String(255), nullable=False)  # Original markdown filename
    creation_date = Column(DateTime, server_default=text('CURRENT_TIMESTAMP'), nullable=False, index=True)
    last_modified = Column(DateTime, server_default=text('CURRENT_TIMESTAMP'), onupdate=datetime.now, nullable=False, index=True)
    content_url = Column(Text, nullable=True)  # Azure blob storage URL or local path
    
    def __repr__(self):
        return f'<Article {self.title}>'

# Create indexes for frequently queried columns - simplified schema
Index('idx_subject_code', Subject.code)
Index('idx_topic_code', Topic.code)
Index('idx_subtopic_code', Subtopic.code)
Index('idx_article_creation_date', Article.creation_date)
Index('idx_article_last_modified', Article.last_modified)
Index('idx_article_filename', Article.filename)