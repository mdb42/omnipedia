from app import app
from app.wiki import Wiki
from flask import abort, render_template

wiki = Wiki()

# Course pages: each entry needs a matching template at
# templates/academics/<slug>.html. Order here is display order.
COURSES = [
    {
        'slug':      'csc-790',
        'code':      'CSC 790',
        'title':     'Information Retrieval',
        'professor': 'Mohammed Belkouche',
        'summary':   'Indexing, search models, evaluation, classification, '
                     'clustering, and web crawling.',
    },
    {
        'slug':      'csc-742',
        'code':      'CSC 742',
        'title':     'Evolutionary Computing',
        'professor': 'Rahul Dubey',
        'summary':   'Genetic algorithms and biologically inspired methods for '
                     'search, optimization, artificial life, and robotics.',
    },
    {
        'slug':      'eng-684',
        'code':      'ENG 684',
        'title':     'AI in the Workplace',
        'professor': 'Leslie Seawright',
        'summary':   'AI tools in professional and technical communication: '
                     'writing, design, video, and multimodal content.',
    },
]
COURSES_BY_SLUG = {c['slug']: c for c in COURSES}


@app.route('/')
def index():
    return render_template('index.html')


@app.route('/academics')
def academics():
    return render_template('academics/index.html', courses=COURSES)


@app.route('/academics/<slug>')
def course(slug):
    course = COURSES_BY_SLUG.get(slug)
    if course is None:
        abort(404)
    return render_template(f'academics/{slug}.html', course=course)


@app.route('/wiki/')
def wiki_index():
    return render_template('wiki/index.html', articles=wiki.all())


@app.route('/wiki/<slug>')
def wiki_article(slug):
    article = wiki.get(slug)
    if article is None:
        abort(404)
    return render_template('wiki/article.html', article=article)
