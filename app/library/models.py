from sqlalchemy import Column, Integer, String, ForeignKey
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class Discipline(Base):
    __tablename__ = 'discipline'
    id = Column(Integer, primary_key=True)
    name = Column(String(100), unique=True, nullable=False)
    modules = relationship("Module", order_by="Module.id", back_populates="discipline")

class Module(Base):
    __tablename__ = 'module'
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    discipline_id = Column(Integer, ForeignKey('discipline.id'))
    discipline = relationship("Discipline", back_populates="modules")
    topics = relationship("Topic", order_by="Topic.id", back_populates="module")

class Topic(Base):
    __tablename__ = 'topic'
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    module_id = Column(Integer, ForeignKey('module.id'))
    module = relationship("Module", back_populates="topics")
    subtopics = relationship("Subtopic", order_by="Subtopic.id", back_populates="topic")

class Subtopic(Base):
    __tablename__ = 'subtopic'
    id = Column(Integer, primary_key=True)
    name = Column(String(100), nullable=False)
    topic_id = Column(Integer, ForeignKey('topic.id'))
    topic = relationship("Topic", back_populates="subtopics")
    articles = relationship("Article", order_by="Article.id", back_populates="subtopic")

class Article(Base):
    __tablename__ = 'article'
    id = Column(Integer, primary_key=True)
    content = Column(String, nullable=False)
    subtopic_id = Column(Integer, ForeignKey('subtopic.id'))
    subtopic = relationship("Subtopic", back_populates="articles")
