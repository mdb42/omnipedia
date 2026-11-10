from app import app
from app.search import SearchIndex
from app.wiki import Wiki
import gzip
import hashlib
import json

from flask import Response, abort, jsonify, redirect, render_template, request

wiki = Wiki()
search_index = SearchIndex(wiki.all())
_INDEX_JSON = json.dumps(search_index.export(), separators=(',', ':'), ensure_ascii=False).encode('utf-8')
_INDEX_GZ = gzip.compress(_INDEX_JSON, 9)
INDEX_VERSION = hashlib.sha256(_INDEX_JSON).hexdigest()[:12]

# Course pages: each entry needs a matching template at
# templates/academics/<slug>.html. Order here is display order.
# 'professor' is optional (None hides it).
COURSES = [
    {
        'slug':      'eng-684',
        'code':      'ENG 684',
        'title':     'AI in the Workplace',
        'professor': 'Leslie Seawright',
        'summary':   'AI tools in professional and technical communication: '
                     'writing, design, video, and multimodal content.',
    },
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
        'slug':      'mth-645',
        'code':      'MTH 645',
        'title':     'Applied Statistics',
        'professor': 'Yincai Su',
        'summary':   'Statistics for health and medicine: describing data, rates, '
                     'diagnostic tests, distributions, confidence intervals, '
                     'hypothesis tests, analysis of variance, and proportions.',
    },
    {
        'slug':      'mth-532',
        'code':      'MTH 532',
        'title':     'Abstract Algebra',
        'professor': 'Mark Rogers',
        'summary':   'Rings first: arithmetic in the integers, congruence, rings, '
                     'polynomials and fields, ideals, and groups, with full proofs.',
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


SECTIONS = ('wiki', 'library')
# Old names still accepted, so bookmarked searches and assistants keep working.
SECTION_ALIASES = {'research': 'library'}
# Slugs that were renamed: old slug -> current slug (served as 301 redirects).
SLUG_ALIASES = {'anthropic-research-library': 'anthropic-research'}
# Pages that became course pages: old slug -> course page URL (301s from
# /wiki/, /library/ and /research/; /api/page/ answers 404 naming the new URL).
MOVED_TO_COURSE = {'abstract-algebra': '/academics/mth-532',
                   'applied-statistics': '/academics/mth-645'}


def _section_arg():
    section = request.args.get('section', '').strip().lower()
    section = SECTION_ALIASES.get(section, section)
    return section if section in SECTIONS else None


def _get(slug):
    """The article for a slug, following renamed slugs."""
    return wiki.get(SLUG_ALIASES.get(slug, slug))


def _missing(slug):
    """Response for a slug with no article: a redirect if the page moved to
    a course page, otherwise 404."""
    if slug in MOVED_TO_COURSE:
        return redirect(MOVED_TO_COURSE[slug], 301)
    abort(404)


@app.route('/search')
def search():
    q = request.args.get('q', '').strip()[:200]
    exact = request.args.get('exact') == '1'
    section = _section_arg()
    results = search_index.search(q, correct=not exact, section=section) if q else None
    return render_template('search.html', q=q, results=results, index=search_index, section=section)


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
    return render_template('wiki/index.html', articles=wiki.all('wiki'))


@app.route('/wiki/<slug>')
def wiki_article(slug):
    article = _get(slug)
    if article is None:
        return _missing(slug)
    if article['section'] != 'wiki' or article['slug'] != slug:
        return redirect(article['url'], 301)
    return render_template('wiki/article.html', article=article, trail=_trail(article))


@app.route('/library')
def library():
    topics = sorted((a for a in wiki.all('library') if a['type'] == 'topic'),
                    key=lambda a: (a['order'], a['title'].lower()))
    return render_template('library/index.html', topics=topics)


@app.route('/library/<slug>')
def library_article(slug):
    article = _get(slug)
    if article is None:
        return _missing(slug)
    if article['section'] != 'library' or article['slug'] != slug:
        return redirect(article['url'], 301)
    return render_template('wiki/article.html', article=article, trail=_trail(article))


@app.route('/research')
@app.route('/research/')
def research_redirect():
    return redirect('/library', 301)


@app.route('/research/<slug>')
def research_article_redirect(slug):
    article = _get(slug)
    if article is None:
        return _missing(slug)
    return redirect(article['url'], 301)


@app.route('/contact')
def contact():
    return render_template('contact.html', email=CONTACT_EMAIL)


@app.route('/privacy')
def privacy():
    return render_template('privacy.html')


# ---- JSON API, for assistants and other tools (described at /openapi.json) ----

SITE = 'https://omnipedia.tech'
CONTACT_EMAIL = 'omniverse.web@proton.me'


def _int_arg(name, default, lo, hi):
    try:
        return max(lo, min(hi, int(request.args.get(name, default))))
    except ValueError:
        return default


def _link(article_url, anchor=''):
    return SITE + article_url + ('#' + anchor if anchor else '')


@app.route('/api/search')
def api_search():
    q = request.args.get('q', '').strip()[:200]
    if not q:
        return jsonify({'error': 'missing q'}), 400
    limit = _int_arg('limit', 5, 1, 20)
    r = search_index.search(q, limit=limit, section=_section_arg())
    results = [{
        'title': h['title'], 'url': SITE + h['url'], 'section': h['section'], 'type': h['type'],
        'summary': h['summary'], 'score': h['score'],
        'passages': [{'heading': p['heading'], 'url': _link(h['url'], p['anchor']), 'text': p['text']}
                     for p in search_index.passages(h['doc'], r['terms'])],
    } for h in r['hits']]
    return jsonify({'query': r['query'], 'corrected_from': r['corrected_from'], 'notes': r['notes'],
                    'total': r['total'], 'results': results})


@app.route('/api/page/<slug>')
def api_page(slug):
    a = _get(slug)
    if a is None:
        if slug in MOVED_TO_COURSE:
            url = SITE + MOVED_TO_COURSE[slug]
            return jsonify({'error': f'{slug} is now a course page, not readable here: {url}',
                            'moved_to': url}), 404
        return jsonify({'error': 'no page ' + slug}), 404
    offset = _int_arg('offset', 0, 0, 10 ** 6)
    max_chars = _int_arg('max_chars', 30000, 1000, 60000)
    parts, used, more = [], 0, False
    for i, p in enumerate(a['passages'][offset:], start=offset):
        size = len(p['text']) + len(p['heading'])
        if parts and used + size > max_chars:
            more = True
            break
        parts.append({'index': i, 'heading': p['heading'], 'url': _link(a['url'], p['anchor']), 'text': p['text']})
        used += size
    return jsonify({'title': a['title'], 'url': SITE + a['url'], 'section': a['section'],
                    'summary': a['summary'], 'tags': a['tags'],
                    'date': a['date'], 'authors': a['authors'], 'source': a['source'],
                    'sections': parts, 'total_sections': len(a['passages']),
                    'next_offset': parts[-1]['index'] + 1 if more else None})


@app.route('/openapi.json')
def openapi():
    return jsonify(OPENAPI)


_PASSAGE = {'type': 'object', 'properties': {
    'heading': {'type': 'string'}, 'url': {'type': 'string'}, 'text': {'type': 'string'}}}

OPENAPI = {
    'openapi': '3.1.0',
    'info': {
        'title': 'omnipedia.tech search',
        'version': '1.0.0',
        'description': ('Search and read omnipedia.tech: course notes on information retrieval, '
                        'evolutionary computing, applied statistics and abstract algebra (section "wiki") '
                        'and the library (section "library"), including reading '
                        'notes on published AI research. Every result links to its page; '
                        'cite those links.'),
    },
    'servers': [{'url': SITE}],
    'paths': {
        '/api/search': {'get': {
            'operationId': 'searchSite',
            'summary': 'Search the site; returns ranked pages with their best-matching passages.',
            'description': ('Keyword search ranked with BM25F. Use a few specific keywords rather than a whole '
                            'question, and search again with different words if the results miss. Supports '
                            '"exact phrases", -excluded words, title:word, prefix*, and AND, OR, NOT.'),
            'parameters': [
                {'name': 'q', 'in': 'query', 'required': True,
                 'schema': {'type': 'string', 'maxLength': 200}, 'description': 'The search query.'},
                {'name': 'section', 'in': 'query', 'required': False,
                 'schema': {'type': 'string', 'enum': ['wiki', 'library']},
                 'description': 'Search only the course wiki or only the library.'},
                {'name': 'limit', 'in': 'query', 'required': False,
                 'schema': {'type': 'integer', 'minimum': 1, 'maximum': 20, 'default': 5},
                 'description': 'Number of pages to return.'},
            ],
            'responses': {'200': {'description': 'Search results', 'content': {'application/json': {
                'schema': {'$ref': '#/components/schemas/SearchResults'}}}}},
        }},
        '/api/page/{slug}': {'get': {
            'operationId': 'readPage',
            'summary': 'Read a whole page, section by section. The slug is the last part of a result URL.',
            'parameters': [
                {'name': 'slug', 'in': 'path', 'required': True, 'schema': {'type': 'string'}},
                {'name': 'offset', 'in': 'query', 'required': False, 'schema': {'type': 'integer', 'default': 0},
                 'description': 'First section to return; pass next_offset from the previous response to continue.'},
                {'name': 'max_chars', 'in': 'query', 'required': False,
                 'schema': {'type': 'integer', 'minimum': 1000, 'maximum': 60000, 'default': 30000}},
            ],
            'responses': {
                '200': {'description': 'The page', 'content': {'application/json': {
                    'schema': {'$ref': '#/components/schemas/Page'}}}},
                '404': {'description': ('No page with that slug. If the page became a course page, '
                                         '"moved_to" gives its URL.'),
                        'content': {'application/json': {'schema': {'type': 'object', 'properties': {
                            'error': {'type': 'string'}, 'moved_to': {'type': 'string'}}}}}}},
        }},
    },
    'components': {'schemas': {
        'Passage': _PASSAGE,
        'SearchResults': {'type': 'object', 'properties': {
            'query': {'type': 'string'}, 'corrected_from': {'type': ['string', 'null']},
            'notes': {'type': 'array', 'items': {'type': 'string'}}, 'total': {'type': 'integer'},
            'results': {'type': 'array', 'items': {'type': 'object', 'properties': {
                'title': {'type': 'string'}, 'url': {'type': 'string'}, 'section': {'type': 'string'},
                'type': {'type': 'string'}, 'summary': {'type': 'string'}, 'score': {'type': 'number'},
                'passages': {'type': 'array', 'items': {'$ref': '#/components/schemas/Passage'}}}}}}},
        'Page': {'type': 'object', 'properties': {
            'title': {'type': 'string'}, 'url': {'type': 'string'}, 'section': {'type': 'string'},
            'summary': {'type': 'string'}, 'tags': {'type': 'array', 'items': {'type': 'string'}},
            'date': {'type': 'string'}, 'authors': {'type': 'string'}, 'source': {'type': 'string'},
            'sections': {'type': 'array', 'items': {'$ref': '#/components/schemas/Passage'}},
            'total_sections': {'type': 'integer'}, 'next_offset': {'type': ['integer', 'null']}}},
    }},
}


def _trail(article):
    """Breadcrumb: Academics / course / topic, following the article's primary
    topic and that topic's course. Falls back to the wiki index."""
    trail = []
    topic = wiki.get(article['topic']) if article['topic'] else None
    if topic:
        trail.append((topic['title'], topic['url']))
    course = COURSES_BY_SLUG.get((topic or article)['course'] or '')
    if course:
        trail.insert(0, (course['code'], f"/academics/{course['slug']}"))
        trail.insert(0, ('Academics', '/academics'))
    if article['section'] == 'library':
        trail.insert(0, ('Library', '/library'))
    return trail or [('Wiki', '/wiki/')]
