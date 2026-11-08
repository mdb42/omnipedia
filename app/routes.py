from app import app
from app.search import SearchIndex
from app.wiki import Wiki
import gzip
import hashlib
import json

from flask import Response, abort, render_template, request

wiki = Wiki()
search_index = SearchIndex(wiki.all())
_INDEX_JSON = json.dumps(search_index.export(), separators=(',', ':'), ensure_ascii=False).encode('utf-8')
_INDEX_GZ = gzip.compress(_INDEX_JSON, 9)
INDEX_VERSION = hashlib.sha256(_INDEX_JSON).hexdigest()[:12]

# Course pages: each entry needs a matching template at
# templates/academics/<slug>.html. Order here is display order.
COURSES = [
    {
        'slug':      'csc-790',
        'code':      'CSC 790',
        'title':     'Information Retrieval',
        'professor': 'Mohammed Belkouche',
        'summary':   'Indexing, search models, evaluation, classification, '
                     'clustering, web crawling, and topic modeling.',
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


@app.route('/search-index.json')
def search_index_json():
    """The browser's copy of the index. The URL carries the version, so it can
    be cached for a long time and changes whenever the content does."""
    etag = INDEX_VERSION
    if request.if_none_match.contains(etag):
        return Response(status=304)
    gz = 'gzip' in request.headers.get('Accept-Encoding', '')
    resp = Response(_INDEX_GZ if gz else _INDEX_JSON, mimetype='application/json')
    if gz:
        resp.headers['Content-Encoding'] = 'gzip'
    resp.headers['Vary'] = 'Accept-Encoding'
    resp.headers['Cache-Control'] = 'public, max-age=31536000, immutable' if request.args.get('v') == etag else 'no-cache'
    resp.set_etag(etag)
    return resp


@app.context_processor
def _search_version():
    return {'search_index_version': INDEX_VERSION}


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
