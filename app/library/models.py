from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, DateTime, Boolean, ForeignKey, Text, Index, text
from sqlalchemy.orm import relationship
from app.extensions import db

class Subject(db.Model):
    __tablename__ = 'subject'
    
    subject_id = Column(Integer, primary_key=True)
    code = Column(String(50), unique=True, nullable=False, index=True)  # Subject code like 'MTH'
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    
    areas = relationship('Area', backref='subject', lazy='joined', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Subject {self.name} ({self.code})>'

class Area(db.Model):
    __tablename__ = 'area'
    
    area_id = Column(Integer, primary_key=True)
    subject_id = Column(Integer, ForeignKey('subject.subject_id', ondelete="CASCADE"), nullable=False, index=True)
    code = Column(String(50), nullable=False, index=True)  # Area code like 'MTH-A'
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    
    modules = relationship('Module', backref='area', lazy='joined', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Area {self.name} ({self.code})>'

class Module(db.Model):
    __tablename__ = 'module'
    
    module_id = Column(Integer, primary_key=True)
    area_id = Column(Integer, ForeignKey('area.area_id', ondelete="CASCADE"), nullable=False, index=True)
    code = Column(String(50), nullable=False, index=True)
    name = Column(String(255), nullable=False)
    sequence_number = Column(Integer, nullable=False)
    description = Column(Text, nullable=True)
    
    topics = relationship('Topic', backref='module', lazy='joined', cascade='all, delete-orphan')

class Topic(db.Model):
    __tablename__ = 'topic'
    
    topic_id = Column(Integer, primary_key=True)
    module_id = Column(Integer, ForeignKey('module.module_id', ondelete="CASCADE"), nullable=False, index=True)
    code = Column(String(50), nullable=False, index=True)  # Topic code like 'MTH-1_1'
    name = Column(String(255), nullable=False)
    sequence_number = Column(Integer, nullable=False)
    description = Column(Text, nullable=True)    
    subtopics = relationship('Subtopic', backref='topic', lazy='joined', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Topic {self.name} ({self.code})>'

class Subtopic(db.Model):
    __tablename__ = 'subtopic'
    
    subtopic_id = Column(Integer, primary_key=True)
    topic_id = Column(Integer, ForeignKey('topic.topic_id', ondelete="CASCADE"), nullable=False, index=True)
    code = Column(String(50), nullable=False, index=True)  # Subtopic code like 'MTH-1_1_1'
    name = Column(String(255), nullable=False)
    sequence_number = Column(Integer, nullable=False)
    description = Column(Text, nullable=True)
    
    articles = relationship('Article', backref='subtopic', lazy='joined', cascade='all, delete-orphan')
    
    def __repr__(self):
        return f'<Subtopic {self.name} ({self.code})>'

class Article(db.Model):
    __tablename__ = 'article'
    
    article_id = Column(Integer, primary_key=True)
    subtopic_id = Column(Integer, ForeignKey('subtopic.subtopic_id', ondelete="CASCADE"), nullable=False, index=True)
    code = Column(String(50), nullable=False, index=True)  # Article code like 'MTH-1_1_1_1'
    sequence_number = Column(Integer, nullable=False)
    title = Column(String(255), nullable=False)
    creation_date = Column(DateTime, server_default=text('CURRENT_TIMESTAMP'), nullable=False, index=True)
    last_modified = Column(DateTime, server_default=text('CURRENT_TIMESTAMP'), onupdate=datetime.now, nullable=False, index=True)
    content_url = Column(Text, nullable=True)

    def __repr__(self):
        return f'<Article {self.title} ({self.code})>'

class Keyword(db.Model):
    __tablename__ = 'keyword'
    
    keyword_id = Column(Integer, primary_key=True)
    keyword = Column(String(255), unique=True, nullable=False, index=True)
    
    def __repr__(self):
        return f'<Keyword {self.keyword}>'

class ArticleKeyword(db.Model):
    __tablename__ = 'article_keyword'
    
    article_keyword_id = Column(Integer, primary_key=True)
    article_id = Column(Integer, ForeignKey('article.article_id', ondelete="CASCADE"), nullable=False, index=True)
    keyword_id = Column(Integer, ForeignKey('keyword.keyword_id', ondelete="CASCADE"), nullable=False, index=True)
    
    article = relationship('Article', backref=db.backref('article_keywords', lazy=True, cascade='all, delete-orphan'))
    keyword = relationship('Keyword', backref=db.backref('article_keywords', lazy=True, cascade='all, delete-orphan'))
    
    def __repr__(self):
        return f'<ArticleKeyword article_id={self.article_id} keyword_id={self.keyword_id}>'

# Create indexes for frequently queried columns
Index('idx_subject_code', Subject.code)
Index('idx_area_code', Area.code)
Index('idx_module_code', Module.code)
Index('idx_topic_code', Topic.code)
Index('idx_subtopic_code', Subtopic.code)
Index('idx_article_code', Article.code)
Index('idx_article_creation_date', Article.creation_date)
Index('idx_article_last_modified', Article.last_modified)
Index('idx_keyword_keyword', Keyword.keyword)
Index('idx_article_keyword_article_id', ArticleKeyword.article_id)
Index('idx_article_keyword_keyword_id', ArticleKeyword.keyword_id)