from app import app
from app.search import SearchIndex
from app.wiki import Wiki
from flask import abort, render_template, request

wiki = Wiki()
search_index = SearchIndex(wiki.all())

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
    topics = {a['slug']: True for a in wiki.all() if a['type'] == 'topic'}
    return render_template(f'academics/{slug}.html', course=course, topics=topics)


@app.route('/search')
def search():
    q = request.args.get('q', '').strip()[:200]
    exact = request.args.get('exact') == '1'
    results = search_index.search(q, correct=not exact) if q else None
    return render_template('search.html', q=q, results=results, index=search_index)


@app.route('/wiki/')
def wiki_index():
    return render_template('wiki/index.html', articles=wiki.all())


@app.route('/wiki/<slug>')
def wiki_article(slug):
    article = wiki.get(slug)
    if article is None:
        abort(404)
    return render_template('wiki/article.html', article=article, trail=_trail(article))


def _trail(article):
    """Breadcrumb: Academics / course / topic, following the article's primary
    topic and that topic's course. Falls back to the wiki index."""
    trail = []
    topic = wiki.get(article['topic']) if article['topic'] else None
    if topic:
        trail.append((topic['title'], f"/wiki/{topic['slug']}"))
    course = COURSES_BY_SLUG.get((topic or article)['course'] or '')
    if course:
        trail.insert(0, (course['code'], f"/academics/{course['slug']}"))
        trail.insert(0, ('Academics', '/academics'))
    return trail or [('Wiki', '/wiki/')]
