from datetime import datetime, timezone
from sqlalchemy import Column, Integer, String, Text, DateTime, Boolean, ForeignKey, JSON
from sqlalchemy.orm import relationship
from app.extensions import db

article_author = db.Table('article_author',
    Column('article_id', Integer, ForeignKey('article.article_id'), primary_key=True),
    Column('author_id', Integer, ForeignKey('account.id'), primary_key=True)
)

# Models for all articles
class Article(db.Model):
    __tablename__ = 'article'
    
    # Base article fields
    article_id = Column(Integer, primary_key=True)
    title = Column(String(255), nullable=False)
    subtitle = Column(String(255), nullable=True)
    creation_date = Column(DateTime, default=datetime.now(timezone.utc), nullable=False)
    last_modified = Column(DateTime, default=datetime.now(timezone.utc), nullable=False)
    version = Column(Integer, nullable=False, default=1)
    published = Column(Boolean, default=True, nullable=False)
    original_id = Column(Integer, ForeignKey('article.article_id'), nullable=True, index=True)
    revision_summary = Column(Text, nullable=True)  # Summary of changes in this version

    # Fields for use in content generation
    description = Column(Text, nullable=True)
    purpose = Column(Text, nullable=True)
    background = Column(Text, nullable=True)
    outline = Column(Text, nullable=True)
    keywords = Column(JSON, nullable=True)
    sources = Column(JSON, nullable=True)

    # Content fields
    content = Column(Text, nullable=False)
    image_urls = Column(JSON, nullable=True)

    # Simple feedback fields
    like_count = Column(Integer, default=0)
    dislike_count = Column(Integer, default=0)
    view_count = Column(Integer, default=0)

    authors = relationship('Account', secondary=article_author, backref=db.backref('articles', lazy=True))

    __table_args__ = (db.Index('idx_article_type_version', 'article_type', 'version'),)
    
    def __repr__(self):
        return f'<Article {self.title} v{self.version}>'

class Subject(db.Model):
    __tablename__ = 'subject'
    
    subject_id = Column(Integer, primary_key=True)
    name = Column(String(255), unique=True, nullable=False)
    description = Column(Text, nullable=True)
    
    def __repr__(self):
        return f'<Subject {self.name}>'

class ArticleSubject(db.Model):
    __tablename__ = 'article_subject'
    
    article_subject_id = Column(Integer, primary_key=True)
    article_id = Column(Integer, ForeignKey('article.article_id'), nullable=False, index=True)
    subject_id = Column(Integer, ForeignKey('subject.subject_id'), nullable=False, index=True)
    
    article = relationship('Article', backref=db.backref('article_subjects', lazy=True))
    subject = relationship('Subject', backref=db.backref('article_subjects', lazy=True))
    
    def __repr__(self):
        return f'<ArticleSubject article_id={self.article_id} subject_id={self.subject_id}>'

# Articles are only presented if they belong to a collection.

########################################################################################
# Models for curriculum collection articles
########################################################################################

class Course(db.Model):
    __tablename__ = 'course'
    
    course_id = Column(Integer, primary_key=True)
    code = Column(String(50), unique=True, nullable=False, index=True)  # Course code like 'ML'
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    
    def __repr__(self):
        return f'<Course {self.name} ({self.code})>'

class Module(db.Model):
    __tablename__ = 'module'
    
    module_id = Column(Integer, primary_key=True)
    course_id = Column(Integer, ForeignKey('course.course_id'), nullable=False, index=True)
    code = Column(String(50), nullable=False, index=True)  # Module code like 'ML-1'
    name = Column(String(255), nullable=False)
    sequence_number = Column(Integer, nullable=False)
    
    course = relationship('Course', backref=db.backref('modules', lazy=True))
    
    def __repr__(self):
        return f'<Module {self.name} ({self.code})>'

class Topic(db.Model):
    __tablename__ = 'topic'
    
    topic_id = Column(Integer, primary_key=True)
    module_id = Column(Integer, ForeignKey('module.module_id'), nullable=False, index=True)
    code = Column(String(50), nullable=False, index=True)  # Topic code like 'ML-1.1'
    name = Column(String(255), nullable=False)
    sequence_number = Column(Integer, nullable=False)
    
    module = relationship('Module', backref=db.backref('topics', lazy=True))
    
    def __repr__(self):
        return f'<Topic {self.name} ({self.code})>'

class Subtopic(db.Model):
    __tablename__ = 'subtopic'
    
    subtopic_id = Column(Integer, primary_key=True)
    topic_id = Column(Integer, ForeignKey('topic.topic_id'), nullable=False, index=True)
    code = Column(String(50), nullable=False, index=True)  # Subtopic code like 'ML-1.1.1'
    name = Column(String(255), nullable=False)
    sequence_number = Column(Integer, nullable=False)
    
    topic = relationship('Topic', backref=db.backref('subtopics', lazy=True))
    
    def __repr__(self):
        return f'<Subtopic {self.name} ({self.code})>'

class CourseArticle(db.Model):
    __tablename__ = 'course_article'
    
    course_article_id = Column(Integer, primary_key=True)
    subtopic_id = Column(Integer, ForeignKey('subtopic.subtopic_id'), nullable=False, index=True)
    article_id = Column(Integer, ForeignKey('article.article_id'), nullable=False, index=True)
    sequence_number = Column(Integer, nullable=False)
    version_number = Column(Integer, nullable=False)
    code = Column(String(50), nullable=False, index=True)  # Article code like 'ML-1.1.1.1'
    
    subtopic = relationship('Subtopic', backref=db.backref('course_articles', lazy=True))
    article = relationship('Article', backref=db.backref('course_details', lazy=True))
    
    def __repr__(self):
        return f'<CourseArticle {self.code}>'

    __tablename__ = 'course_article'
    
    course_article_id = Column(Integer, primary_key=True)
    subtopic_id = Column(Integer, ForeignKey('subtopic.subtopic_id'), nullable=False)
    article_id = Column(Integer, ForeignKey('article.article_id'), nullable=False)
    sequence_number = Column(Integer, nullable=False)
    version_number = Column(Integer, nullable=False)
    code = Column(String(50), nullable=False)  # Article code like 'ML-1.1.1.1'
    
    subtopic = relationship('Subtopic', backref=db.backref('course_articles', lazy=True))
    article = relationship('Article', backref=db.backref('course_details', lazy=True))
    
    def __repr__(self):
        return f'<CourseArticle {self.code}>'

########################################################################################
# Models for research archive collection articles
########################################################################################

class Archive(db.Model):
    __tablename__ = 'archive'
    
    archive_id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    
    def __repr__(self):
        return f'<Archive {self.name}>'

class ArchiveArticle(db.Model):
    __tablename__ = 'archive_article'
    
    archive_article_id = Column(Integer, primary_key=True)
    article_id = Column(Integer, ForeignKey('article.article_id'), nullable=False)
    archive_id = Column(Integer, ForeignKey('archive.archive_id'), nullable=False)
    version_number = Column(Integer, nullable=False)
    citation = Column(Text, nullable=True)
    abstract = Column(Text, nullable=True)
    
    article = relationship('Article', backref=db.backref('archive_details', lazy=True))
    archive = relationship('Archive', backref=db.backref('archive_articles', lazy=True))
    
    def __repr__(self):
        return f'<ArchiveArticle {self.article_id} in Archive {self.archive_id}>'

########################################################################################
# Models for blog collection articles
########################################################################################
class Blog(db.Model):
    __tablename__ = 'blog'
    
    blog_id = Column(Integer, primary_key=True)
    name = Column(String(255), nullable=False)
    description = Column(Text, nullable=True)
    
    def __repr__(self):
        return f'<Blog {self.name}>'

class BlogArticle(db.Model):
    __tablename__ = 'blog_article'
    
    blog_article_id = Column(Integer, primary_key=True)
    article_id = Column(Integer, ForeignKey('article.article_id'), nullable=False)
    blog_id = Column(Integer, ForeignKey('blog.blog_id'), nullable=False)
    publication_date = Column(DateTime, default=datetime.now(timezone.utc), nullable=False)
    
    article = relationship('Article', backref=db.backref('blog_details', lazy=True))
    blog = relationship('Blog', backref=db.backref('blog_articles', lazy=True))
    
    def __repr__(self):
        return f'<BlogArticle {self.article_id} in Blog {self.blog_id}>'

