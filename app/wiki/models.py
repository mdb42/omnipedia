from datetime import datetime, timezone
from app.extensions import db

article_tags = db.Table(
    'article_tags',
    db.Column('article_id', db.Integer, db.ForeignKey('articles.id'), primary_key=True),
    db.Column('tag_id',     db.Integer, db.ForeignKey('tags.id'),     primary_key=True),
)

class Article(db.Model):
    __tablename__ = 'articles'

    id           = db.Column(db.Integer,     primary_key=True)
    slug         = db.Column(db.String(200), unique=True, nullable=False, index=True)
    title        = db.Column(db.String(500), nullable=False)
    body         = db.Column(db.Text,        nullable=False, default='')
    category     = db.Column(db.String(200), nullable=True,  index=True)
    is_published = db.Column(db.Boolean,     nullable=False, default=True)
    created_at   = db.Column(db.DateTime,    nullable=False, default=lambda: datetime.now(timezone.utc))
    updated_at   = db.Column(db.DateTime,    nullable=False, default=lambda: datetime.now(timezone.utc),
                                                             onupdate=lambda: datetime.now(timezone.utc))

    tags = db.relationship('Tag', secondary=article_tags, back_populates='articles', lazy='joined')

    def to_dict(self, include_body=False):
        d = {
            'id':         self.id,
            'slug':       self.slug,
            'title':      self.title,
            'category':   self.category,
            'tags':       [t.name for t in self.tags],
            'updated_at': self.updated_at.isoformat(),
            'created_at': self.created_at.isoformat(),
        }
        if include_body:
            d['body'] = self.body
        return d


class Tag(db.Model):
    __tablename__ = 'tags'

    id   = db.Column(db.Integer,     primary_key=True)
    name = db.Column(db.String(100), unique=True, nullable=False, index=True)

    articles = db.relationship('Article', secondary=article_tags, back_populates='tags')
