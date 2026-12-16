from app import app
from app import assistant
from app import bibliography as bib
from app import home_stats
from app import hybrid
from app import lastmod
from app import manifest
from app import render_cache
from app import review_status
from app import suppression
from app import warehouse_load
from app.search import SearchIndex
from app.site import Site, activate, input_digests, site
from app.wiki import Wiki
import gzip
from pathlib import Path
import hashlib
import json
import re

import markdown
from flask import Response, abort, jsonify, redirect, render_template, request, url_for
from markupsafe import Markup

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

warehouse = home_stats.start_from_settings(expect_sha=warehouse_load.shipped_sha())


@app.template_filter('shortdate')
def _shortdate(value):
    """A date as 'Nov 5, 2026' (strftime's day without a leading zero differs between platforms)."""
    return f'{value:%b} {value.day}, {value.year}'


@app.route('/')
def index():
    return render_template('index.html', counts=site().counts)


@app.route('/stats')
def stats():
    gen = site()   # one generation for the whole call
    warehouse.start()   # no-op unless this process has no refresh thread yet (a worker forked after startup)
    return render_template('stats.html', counts=gen.counts, warehouse=warehouse.get(),
                           live_slugs=gen.wiki.articles)


@app.route('/academics')
def academics():
    return render_template('academics/index.html', courses=COURSES)


@app.route('/academics/<slug>')
def course(slug):
    course = COURSES_BY_SLUG.get(slug)
    if course is None:
        abort(404)
    topics = {a['slug']: True for a in site().wiki.all() if a['type'] == 'topic'}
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


class GenerationRefused(RuntimeError):
    """build_site(generation=..., strict=True) found a generation it would have to rebuild in this process."""


def build_site(content_dir=None, cache=render_cache.DEFAULT, search_cache=render_cache.SEARCH_CACHE_PATH,
               environ=None, generation=None, strict=False, root=None):
    """Everything the site serves from its content, as one immutable generation (app/site.py).
    content_dir/cache: as app.wiki.Wiki (tests pass a directory and no cache).
    root: the tree to read content from (app/tree.py; the repository's working tree by default).
    generation: a generation directory written by the builder (app/builder.py): pages, the search index and the
    bibliography's parsed entries come from its caches, so loading it renders and indexes nothing that matches.
    Its caches are used only if its generation.json is readable and it was built by this code (build identity);
    otherwise it is ignored. Built from other content, its caches are used (each page's key decides what still
    matches) and the rest is built here. strict: raise GenerationRefused instead of building anything here (a
    worker must not run a full build: docs/design/content-store.md, section 9)."""
    import os
    import sys
    from app import builder
    from app.tree import REPO, Tree
    test = content_dir is not None
    tree = REPO if root is None else Tree(root)
    parse_cache = bib.PARSE_CACHE
    # The content state, hashed before the pages are read (a test directory has none).
    # The manifest, taken before the pages are read: the content state, and each page's source hash for suppression.
    # The suppression record is read once, for the manifest and for what is withheld (app/suppression.py).
    record = None if test else suppression.load(tree.suppression)
    man = None if test else manifest.for_tree(tree.root, aliases=SLUG_ALIASES, suppression_record=record)
    content_state = None if test else manifest.content_state(man)
    loaded = False   # whether the generation's caches are used
    if generation is not None:
        gen = Path(generation)
        meta = builder.read_meta(gen)
        problem = ('is not a readable generation' if meta is None else
                   'was built by other code' if meta['build_identity'] != manifest.build_identity() else
                   'was built from other content' if meta['content_state'] != content_state else None)
        if problem and strict:
            raise GenerationRefused(f'{gen} {problem}')
        if meta is None or meta['build_identity'] != manifest.build_identity():
            print(f'site: {gen} {problem}; ignored, building from the working tree', file=sys.stderr)
        else:
            if problem:
                print(f'site: {gen} {problem} ({meta["content_state"][:12]}); pages that changed are built here',
                      file=sys.stderr)
            cache, search_cache, parse_cache = gen / builder.RENDER, gen / builder.SEARCH, gen / builder.BIBPARSE
            loaded = True
    # The other content files, hashed before they are read (none for a test directory, which reads none of them).
    inputs = {} if test else input_digests({
        'overrides': tree.overrides, 'ids_lock': tree.ids_lock, 'enrichment': tree.enrichment,
        'ledger': tree.ledger, 'registry': tree.registry, 'revisions': tree.revisions,
        'lastmod': tree.lastmod, **{f'outline:{c["slug"]}': assistant.TEMPLATES / f'{c["slug"]}.html'
                                    for c in COURSES}})
    if tree != REPO and not loaded:
        # another tree's pages: only a generation's caches may lend rendered pages, the index and parsed entries
        cache = None if cache is render_cache.DEFAULT else cache
        search_cache = None if search_cache == render_cache.SEARCH_CACHE_PATH else search_cache
        parse_cache = None
    wiki = Wiki(content_dir, cache=cache, sections=None if test or tree == REPO else tree.sections)
    search_index = SearchIndex(wiki.all(), cache=search_cache if content_dir is None else None)
    index_json = search_index.export_json()
    # The full results (/search, /api/search): BM25F fused with a dense ranking (app/hybrid.py), or BM25F
    # alone when SEARCH_HYBRID is off or the dense index is missing. The instant results stay BM25F.
    # A generation built for a published content state carries its own passage vectors (app/builder.py).
    vectors = Path(generation) / 'vectors.npz' if loaded and (Path(generation) / 'vectors.npz').exists() else None
    searcher = hybrid.build(search_index, wiki.all(), environ=os.environ if environ is None else environ,
                            vectors=vectors)
    # Built after the search index, so the links it adds to References sections
    # never reach search. None if the build failed: pages are then served unlinked.
    # A test directory gets none of the site's own corrections, lock or enrichment (they name its works).
    bibliography = (bib.build(wiki.articles, parse_cache=parse_cache, overrides_path=tree.overrides,
                              lock_path=tree.ids_lock, enrichment_path=tree.enrichment) if content_dir is None else
                    bib.build(wiki.articles, overrides_path=None, lock_path=None, enrichment_path=None,
                              parse_cache=None))
    # Site statistics (app/home_stats.py): counts of the loaded pages and the bibliography, fixed for the
    # generation; warehouse figures come from a background thread, and requests never query the database.
    counts = home_stats.content_counts(wiki.articles, COURSES)
    counts['works_cited'] = len(bibliography.works) if bibliography else None
    counts['works_verified'] = (sum(map(bib.work_is_indexable, bibliography.works.values()))
                                if bibliography else None)
    if loaded:
        if wiki.cache_hits < len(wiki.articles) or not search_index.from_cache:
            print(f'site: generation {generation} supplied {wiki.cache_hits} of {len(wiki.articles)} pages'
                  f'{"" if search_index.from_cache else " and not the search index"}', file=sys.stderr)
    return Site(
        wiki=wiki, search_index=search_index, index_json=index_json, index_gz=search_index.export_gz(),
        index_version=hashlib.sha256(index_json).hexdigest()[:12], searcher=searcher,
        bibliography=bibliography,
        guide=assistant.Guide(wiki, COURSES),   # structure and reading for /api/browse, /api/page and /mcp
        # Each page's review status (app/review_status.py): the ledger, the pass registry and the revision counts.
        # None if it could not be built: pages are then served with review null and no footer line.
        # (none for a test directory: the ledger describes the site's own pages)
        reviews=None if test else review_status.build(
            wiki.articles, aliases=SLUG_ALIASES, ledger=tree.ledger, registry=tree.registry,
            revisions=lastmod.load_revisions(tree.revisions), content=tree.content),
        counts=counts,
        # git dates of the source files, for the sitemap (app/lastmod.py; empty without the file)
        dates={} if test else lastmod.load(tree.lastmod),
        # The content state and build identity it was built from (app/manifest.py; a test directory has no state).
        identities={'content_state': content_state,
                    'build_identity': manifest.build_identity(),
                    'compatibility_version': None if test else manifest.compatibility_version(tree.root)},
        # What may not be served (app/suppression.py): pages whose provenance includes a redacted text.
        # (a test directory has no record: nothing suppressed, stated explicitly; None would serve nothing)
        suppression=suppression.NONE if test else suppression.apply(
            record, wiki.articles,
            {p['slug']: p['source_sha256'] for p in man['pages']}),
        inputs=inputs)


# Startup loads the shipped generation and never builds on App Service; until one is active, pages answer 503
# (app/startup.py). The hook runs after app/site.py's capture, which create_app() registers first.
from app import startup  # noqa: E402
app.before_request(startup.unavailable_response)


@app.before_request
def _suppressed():
    """Suppression before availability (app/suppression.py): 410 for a redacted page, 503 for a withheld one, and
    503 for everything assembled from many pages while any page of this generation is affected."""
    s = site()
    if s is None:
        return None
    decision = suppression.decide(s.suppression, request.path, request.endpoint, SLUG_ALIASES, s.wiki.articles)
    if decision is None:
        return None
    status, kind = decision
    headers = {'Retry-After': '300'} if status == 503 else {}
    if request.path.startswith('/api/') or request.path == '/mcp' or request.path.startswith('/mcp/'):
        return jsonify({'error': {'gone': 'removed', 'withheld': 'temporarily withheld',
                                  'limited': 'temporarily limited'}[kind]}), status, headers
    title, message = {
        'gone': ('Page removed', 'This page has been removed.'),
        'withheld': ('Temporarily unavailable', 'This page is unavailable while it is revised.'),
        'limited': ('Temporarily limited', 'This part of the site is unavailable while some pages are revised. '
                                           'Other articles can still be read.'),
    }[kind]
    return render_template('error.html', code=status, title=title, message=message, q=''), status, headers


# The blob provider (app/reconcile.py): when a store is configured, poll it and build each published content state
# in the background. Without one (local runs, tests, until the container exists) the deploy's tree is the content.
from app import blob_provider as _bp  # noqa: E402
from app import reconcile  # noqa: E402
from app.site import current as _current_site  # noqa: E402
try:
    _store = _bp.store_from_environ()
except ValueError as e:   # a malformed store setting: serve the deployed generation (the message never shows a URL)
    reconcile.log(f'store not configured: {e}')
    _store = None
if _store is not None:
    # The suppression record before the first activation (design section 10, startup): the shipped generation is
    # served under it. Unreadable: the deploy's mirror serves until the record poll reads it (30 s).
    try:
        reconcile.read_record(_store)
    except Exception as e:   # noqa: BLE001
        reconcile.log(f'suppression record not read at startup ({type(e).__name__}); the mirror applies until it is')

startup.initial(build_site, GenerationRefused, activate)

# The warehouse load (app/warehouse_load.py): on App Service, one worker applies a snapshot once per commit and
# suppression version, in the background, then refreshes its figures at once (the others on their six-hour schedule).
# Without a store, the one the deploy shipped, at startup; with one, reconciliation hands it the newer of that and the
# published one (app/reconcile.py, _warehouse). The suppression floor is read when a load runs, and with a store a
# load waits while the blob record is unknown: the text of redacted pages never enters the warehouse.
from app.site import floor as _suppression_floor  # noqa: E402


def _warehouse_suppression():
    if _store is not None and not reconcile.record_known():
        raise warehouse_load.SuppressionUnknown('the blob suppression record has not been read')
    return _suppression_floor()


warehouse_load.start_from_settings(on_success=warehouse.refresh if warehouse.fetcher else None,
                                   suppression=_warehouse_suppression, defer=_store is not None)

if _store is not None:
    reconcile.start(_store, build_site, GenerationRefused, activate, _current_site)


@app.after_request
def _generation_header(resp):
    s = site()
    if s is not None:
        resp.headers['X-Content-Generation'] = s.generation
    return resp


# Old names for the current generation's parts, for tools and tests (python: routes.wiki and so on). The app's
# own code calls site() so that a request uses one generation throughout.
_LEGACY = {'wiki': 'wiki', 'search_index': 'search_index', 'searcher': 'searcher', 'bibliography': 'bibliography',
           'guide': 'guide', 'reviews': 'reviews', 'SITE_COUNTS': 'counts', 'INDEX_VERSION': 'index_version',
           '_INDEX_JSON': 'index_json', '_INDEX_GZ': 'index_gz'}


def __getattr__(name):
    if name in _LEGACY:
        return getattr(site(), _LEGACY[name])
    raise AttributeError(f'module {__name__!r} has no attribute {name!r}')


def review_of(slug):
    """The page's review status as the API serves it, or None."""
    gen = site()   # one generation for the whole call
    return gen.reviews.public(slug) if gen.reviews else None


def _review_line(article):
    gen = site()   # one generation for the whole call
    st = gen.reviews.get(article['slug']) if gen.reviews else None
    return st and st['line'], st and st['summary']


def _section_arg():
    section = request.args.get('section', '').strip().lower()
    section = SECTION_ALIASES.get(section, section)
    return section if section in SECTIONS else None


def _get(slug):
    """The article for a slug, following renamed slugs."""
    return site().wiki.get(SLUG_ALIASES.get(slug, slug))


def _missing(slug):
    """Response for a slug with no article: a redirect if the page moved to
    a course page, otherwise 404."""
    if slug in MOVED_TO_COURSE:
        return redirect(MOVED_TO_COURSE[slug], 301)
    abort(404)


SEARCH_PER_PAGE = 20


@app.route('/search')
def search():
    gen = site()   # one generation for the whole call
    q = request.args.get('q', '').strip()[:200]
    exact = request.args.get('exact') == '1'
    section = _section_arg()
    page, pages, results = _int_arg('page', 1, 1, 10 ** 4), 1, None
    if q:
        find = lambda p: gen.searcher.search(q, limit=SEARCH_PER_PAGE, correct=not exact, section=section,  # noqa: E731
                                         offset=(p - 1) * SEARCH_PER_PAGE)
        results = find(page)
        pages = max(1, -(-results['total'] // SEARCH_PER_PAGE))
        if page > pages:   # past the end: show the last page
            page = pages
            results = find(page)
    # Display only: a landing page whose listed pages are also here is shown under them.
    groups = gen.search_index.group(results) if results else []
    return render_template('search.html', q=q, results=results, groups=groups, index=gen.search_index,
                           hybrid=gen.searcher.hybrid, section=section, exact=exact, page=page, pages=pages)


@app.route('/search-index.json')
def search_index_json():
    """The browser's copy of the index. The URL carries the version, so it can
    be cached for a long time and changes whenever the content does."""
    gen = site()   # one generation for the whole call
    etag = gen.index_version
    if request.if_none_match.contains(etag):
        return Response(status=304)
    gz = request.accept_encodings['gzip'] > 0
    resp = Response(gen.index_gz if gz else gen.index_json, mimetype='application/json')
    if gz:
        resp.headers['Content-Encoding'] = 'gzip'
    resp.headers['Vary'] = 'Accept-Encoding'
    # Long-lived only in the browser's own cache (private): a shared cache must not keep an index past a redaction.
    resp.headers['Cache-Control'] = 'private, max-age=31536000, immutable' if request.args.get('v') == etag else 'no-cache'
    resp.set_etag(etag)
    return resp


@app.context_processor
def _search_version():
    s = site()
    # No version (no instant search) while suppression is active: the index holds every page's terms and titles.
    return {'search_index_version': s.index_version if s is not None and s.suppression is not None
            and not s.suppression.active else ''}


@app.route('/wiki/')
def wiki_index():
    return render_template('wiki/index.html', articles=site().wiki.all('wiki'))


@app.route('/wiki/<slug>')
def wiki_article(slug):
    article = _get(slug)
    if article is None:
        return _missing(slug)
    if article['section'] != 'wiki' or article['slug'] != slug:
        return redirect(article['url'], 301)
    line, summary = _review_line(article)
    return render_template('wiki/article.html', article=article, trail=_trail(article),
                           review_line=line, review_summary=summary)


@app.route('/library')
def library():
    # Top-level collections only: a unit inside a collection is a topic page that names the
    # collection as its own `topic:` and is listed on the collection's page.
    topics = sorted((a for a in site().wiki.all('library') if a['type'] == 'topic' and not a['topic']),
                    key=lambda a: (a['order'], a['title'].lower()))
    return render_template('library/index.html', topics=topics)


@app.route('/library/<slug>')
def library_article(slug):
    article = _get(slug)
    if article is None:
        return _missing(slug)
    if article['section'] != 'library' or article['slug'] != slug:
        return redirect(article['url'], 301)
    line, summary = _review_line(article)
    return render_template('wiki/article.html', article=article, trail=_trail(article),
                           review_line=line, review_summary=summary)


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


# ---- Bibliography: every work cited by the site's pages (app/bibliography.py) ----

BIB_SORTS = {'title': 'Title', 'year': 'Year (newest first)', 'cited': 'Most cited'}
BIB_PER_PAGE = 100


def _bib_query(args):
    """Filter and sort works from request args: q (authors and titles), type,
    year (a year or 'nd'), sort (title, year, cited)."""
    gen = site()   # one generation for the whole call
    q = args.get('q', '').strip()[:200]
    wtype = args.get('type', '').strip()
    year = args.get('year', '').strip()
    sort = args.get('sort', 'title')
    sort = sort if sort in BIB_SORTS else 'title'
    words = re.findall(r'\w+', bib.fold(q))
    works = [w for w in gen.bibliography.works.values()
             if (not wtype or w['container_type'] == wtype)
             and (not year or (str(w['year']) == year if year != 'nd' else not w['year']))
             and all(x in gen.bibliography.search_text[w['id']] for x in words)]
    title_key = lambda w: bib.norm_title(w['title']) or '~'  # noqa: E731
    if sort == 'year':
        works.sort(key=lambda w: (-(w['year'] or 0), title_key(w)))
    elif sort == 'cited':
        works.sort(key=lambda w: (-len(w['citing_pages']), title_key(w)))
    else:
        works.sort(key=title_key)
    return {'q': q, 'type': wtype, 'year': year, 'sort': sort}, works


def _bib_unavailable(api=False):
    msg = 'The bibliography is unavailable right now; every page still lists its own references.'
    if api:
        return jsonify({'error': msg}), 503
    return render_template('bibliography/unavailable.html', message=msg), 503


@app.route('/bibliography')
def bibliography_index():
    gen = site()   # one generation for the whole call
    if gen.bibliography is None:
        return _bib_unavailable()
    params, works = _bib_query(request.args)
    page = _int_arg('page', 1, 1, 10 ** 4)
    pages = max(1, -(-len(works) // BIB_PER_PAGE))
    page = min(page, pages)
    shown = works[(page - 1) * BIB_PER_PAGE: page * BIB_PER_PAGE]
    all_works = gen.bibliography.works.values()
    types = sorted({w['container_type'] for w in all_works if w['container_type']},
                   key=lambda t: bib.TYPE_LABELS.get(t, t))
    years = sorted({w['year'] for w in all_works if w['year']}, reverse=True)
    return render_template('bibliography/index.html', works=shown, total=len(works), all_total=len(gen.bibliography.works),
                           params=params, page=page, pages=pages, types=types, years=years,
                           type_labels=bib.TYPE_LABELS, sorts=BIB_SORTS, bib=gen.bibliography,
                           verified_total=sum(map(bib.work_is_indexable, all_works)))


def _rendering_html(raw):
    """One References entry as written, rendered inline (Markdown, [[links]] as text)."""
    text = re.sub(r'\[\[([^\]|]+)(?:\|([^\]]+))?\]\]', lambda m: m.group(2) or m.group(1), raw)
    html = markdown.markdown(text).strip()
    return Markup(re.sub(r'\A<p>(.*)</p>\Z', r'\1', html, flags=re.S))


@app.route('/bibliography/<wid>')
def bibliography_work(wid):
    gen = site()   # one generation for the whole call
    if gen.bibliography is None:
        return _bib_unavailable()
    work, moved = gen.bibliography.resolve(wid)
    if moved:
        return redirect(url_for('bibliography_work', wid=moved), 301)
    if work is None:
        abort(404)
    citations = [dict(c, article=gen.wiki.get(c['page'])) for c in work['citations']]
    variants = [dict(v, html=_rendering_html(v['raw']), articles=[gen.wiki.get(p) for p in v['pages']])
                for v in work['variants']]
    notes = [gen.wiki.get(s) for s in work['notes'] if gen.wiki.get(s)]
    return render_template('bibliography/work.html', work=work, citations=citations, variants=variants,
                           notes=notes, type_label=bib.TYPE_LABELS.get(work['container_type'], 'Other'),
                           indexable=bib.work_is_indexable(work), bibtex=bib.biblatex(work),
                           lookup_label=bib.LOOKUP_LABELS.get('reviewed' if bib.reviewed_by_hand(work) else work['verification'], ''),
                           url=bib.primary_url(work))


def _bibtex_response(text, filename):
    resp = Response(text, mimetype='application/x-bibtex')
    resp.headers['Content-Type'] = 'application/x-bibtex; charset=utf-8'
    resp.headers['Content-Disposition'] = f'inline; filename="{filename}"'
    return resp


@app.route('/bibliography/<wid>.bib')
def bibliography_work_bib(wid):
    gen = site()   # one generation for the whole call
    if gen.bibliography is None:
        return _bib_unavailable()
    work, moved = gen.bibliography.resolve(wid)
    if moved:
        return redirect(url_for('bibliography_work_bib', wid=moved), 301)
    if work is None:
        abort(404)
    return _bibtex_response(bib.biblatex(work), f'{wid}.bib')


@app.route('/bibliography.bib')
def bibliography_bib():
    gen = site()   # one generation for the whole call
    if gen.bibliography is None:
        return _bib_unavailable()
    head = (f'% omnipedia.tech bibliography: every work cited on the site ({len(gen.bibliography.works)} works).\n'
            f'% BibLaTeX; citation keys are the work ids of {SITE}/bibliography/<id>. Records are\n'
            '% derived from the pages\' References sections; each work page says whether it was verified.\n\n')
    return _bibtex_response(head + gen.bibliography.biblatex_all(), 'omnipedia.bib')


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
    return jsonify(search_results(q, limit, _section_arg()))


def search_results(q, limit, section=None):
    """Ranked pages with their best passages (the JSON API and the MCP server's search tool)."""
    gen = site()   # one generation for the whole call
    r = gen.searcher.search(q, limit=limit, section=section)
    results = [{
        'slug': h['slug'], 'title': h['title'], 'url': SITE + h['url'], 'section': h['section'], 'type': h['type'],
        'summary': h['summary'], 'score': h['score'],
        'passages': [{'heading': p['heading'], 'section_index': p['index'], 'url': _link(h['url'], p['anchor']),
                      'text': p['text']}
                     for p in gen.search_index.passages(h['doc'], r['terms'])],
    } for h in r['hits']]
    return {'query': r['query'], 'corrected_from': r['corrected_from'], 'notes': r['notes'],
            'total': r['total'], 'results': results}


def _no_page(slug):
    if slug in MOVED_TO_COURSE:
        url = SITE + MOVED_TO_COURSE[slug]
        return {'error': f'{slug} is now a course page, not readable here: {url}. Browse "{url.rsplit("/", 1)[-1]}" '
                         'for its topics.', 'moved_to': url}
    return {'error': f'no page {slug}', 'hint': 'Search for it, or browse to find its slug.'}


@app.route('/api/browse')
@app.route('/api/browse/<slug>')
def api_browse(slug=None):
    out = site().guide.browse(SLUG_ALIASES.get(slug, slug))
    if out is None:
        return jsonify(_no_page(slug)), 404
    return jsonify(out)


@app.route('/api/page/<slug>')
def api_page(slug):
    gen = site()   # one generation for the whole call
    a = _get(slug)
    if a is None:
        return jsonify(_no_page(slug)), 404
    if request.args.get('outline') in ('1', 'true'):
        return jsonify({**assistant.brief(a), 'section': a['section'], 'parent': gen.guide.parent(a),
                        'sections': gen.guide.outline(a), **gen.guide.links(a), 'review': review_of(a['slug'])})
    if request.args.get('section'):
        i = gen.guide.find_section(a, request.args['section'])
        if i is None:
            return jsonify({'error': f"no section {request.args['section']!r} in {a['slug']}; "
                                     f"it has {len(a['passages'])} (0 to {len(a['passages']) - 1})"}), 404
        return jsonify(gen.guide.section(a, i, _int_arg('offset', 0, 0, 10 ** 7), _int_arg('max_chars', 20000, 1000, 60000)))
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
                    'next_offset': parts[-1]['index'] + 1 if more else None, 'review': review_of(a['slug'])})


def _work_summary(w):
    return {'id': w['id'], 'url': f"{SITE}/bibliography/{w['id']}", 'title': w['title'], 'authors': w['authors'],
            'et_al': w['et_al'], 'year': w['year'], 'type': w['container_type'], 'container': w['container'],
            'doi': w['doi'], 'arxiv': w['arxiv'], 'cited_by': len(w['citing_pages']),
            'our_notes': [SITE + site().wiki.get(s)['url'] for s in w['notes']], 'verification': w['verification'],
            'verified': bib.work_is_indexable(w)}


@app.route('/api/bibliography')
def api_bibliography():
    if site().bibliography is None:
        return _bib_unavailable(api=True)
    params, works = _bib_query(request.args)
    limit = _int_arg('limit', 50, 1, 200)
    offset = _int_arg('offset', 0, 0, 10 ** 6)
    page = works[offset:offset + limit]
    return jsonify({**params, 'total': len(works), 'offset': offset,
                    'next_offset': offset + limit if offset + limit < len(works) else None,
                    'works': [_work_summary(w) for w in page]})


@app.route('/api/work/<wid>')
def api_work(wid):
    gen = site()   # one generation for the whole call
    if gen.bibliography is None:
        return _bib_unavailable(api=True)
    w, moved = gen.bibliography.resolve(wid)
    if moved:
        return redirect(url_for('api_work', wid=moved), 301)
    if w is None:
        return jsonify({'error': 'no work ' + wid}), 404
    return jsonify(work_detail(w))


def work_detail(w):
    gen = site()   # one generation for the whole call
    out = _work_summary(w)
    out.update({
        'volume': w['volume'], 'issue': w['issue'], 'pages': w['pages'], 'edition': w['edition'],
        'urls': w['urls'],
        'citations': [{'page': SITE + gen.wiki.get(c['page'])['url'], 'title': gen.wiki.get(c['page'])['title'],
                       'locators': c['locators'], 'read_status': c['read_status'] or ['not stated']}
                      for c in w['citations']],
        'renderings': [{'text': v['raw'], 'pages': [SITE + gen.wiki.get(p)['url'] for p in v['pages']]}
                       for v in w['variants']],
        'disagreements': w['field_values'],
        'overrides': w.get('overrides', []),
        'lookup': w.get('lookup'),
        'from_lookup': w.get('enriched', {}),
        'csl': bib.csl_json(w),
        'biblatex': bib.biblatex(w),
    })
    return out


@app.route('/openapi.json')
def openapi():
    return jsonify(OPENAPI)


_WORK_SUMMARY = {'type': 'object', 'properties': {
    'id': {'type': 'string'}, 'url': {'type': 'string'}, 'title': {'type': 'string'},
    'authors': {'type': 'array', 'items': {'type': 'string'}}, 'et_al': {'type': 'boolean'},
    'year': {'type': ['integer', 'null']}, 'type': {'type': ['string', 'null']},
    'container': {'type': ['string', 'null']}, 'doi': {'type': ['string', 'null']},
    'arxiv': {'type': ['string', 'null']}, 'cited_by': {'type': 'integer', 'description': 'Number of citing pages.'},
    'our_notes': {'type': 'array', 'items': {'type': 'string'}, 'description': 'Our reading notes on the work.'},
    'verification': {'type': 'string', 'enum': ['unverified', *bib.LOOKUP_STATUSES],
                     'description': 'Lookup status: verified (identifier resolves and matches), matched-by-title, '
                                    'mismatch, needs-review, not-found, or for web pages url-ok, url-dead, url-unknown.'},
    'verified': {'type': 'boolean', 'description': 'Whether the work was found in an open index with a matching '
                                                   'title, year and first author.'}}}
_PASSAGE = {'type': 'object', 'properties': {
    'heading': {'type': 'string'}, 'url': {'type': 'string'}, 'text': {'type': 'string'},
    'section_index': {'type': 'integer', 'description': 'Pass as readPage section= to read the whole section.'}}}
_REVIEW = {
    'type': ['object', 'null'],
    'description': ('How the page has been reviewed, from the review ledger of the site; null if the record could not be '
                    'loaded. A review lowers the chance of errors; it does not certify the page. Kinds: '
                    + '; '.join(f'{k}: {v}' for k, v in review_status.KIND_DEFINITIONS.items()) + '.'),
    'properties': {
        'reviews': {'type': ['array', 'null'], 'description': 'One entry per kind of review, strongest first.',
                    'items': {'type': 'object', 'properties': {
                        'kind': {'type': 'string', 'enum': list(review_status.KINDS)},
                        'label': {'type': 'string'}, 'date': {'type': 'string', 'description': 'Latest review of this kind.'},
                        'passes': {'type': 'array', 'items': {'type': 'string'}, 'description': 'Review passes of this kind.'},
                        'verdict': {'type': 'string', 'enum': ['pass', 'revise', 'fail', 'skip'],
                                    'description': 'Verdict of the latest row ("revise": the reviewer changed the text).'},
                        'checks': {'type': 'string', 'description': 'What the latest pass of this kind checked.'}}}},
        'last_reviewed': {'type': ['string', 'null']},
        'changed_since_review': {'type': ['boolean', 'null'],
                                 'description': 'Whether the text changed after the latest review; null when unknown.'},
        'revisions': {'type': ['integer', 'null'], 'description': 'Commits that changed the page.'},
        'first_published': {'type': ['string', 'null'], 'description': 'Date of the first commit of the page.'},
        'summary': {'type': 'string', 'description': 'One sentence to quote.'}}}
_BRIEF = {'type': 'object', 'properties': {
    'slug': {'type': 'string'}, 'title': {'type': 'string'}, 'url': {'type': ['string', 'null']},
    'summary': {'type': 'string'}}}

OPENAPI = {
    'openapi': '3.1.0',
    'info': {
        'title': 'omnipedia.tech search',
        'version': '1.0.0',
        'description': ('Search and read omnipedia.tech: course notes on information retrieval, '
                        'evolutionary computing, applied statistics and abstract algebra (section "wiki") '
                        'and the library (section "library"), including reading '
                        'notes on published AI research. Every result links to its page; '
                        'cite those links. The bibliography lists every work the pages cite, with the '
                        'pages citing each one.'),
    },
    'servers': [{'url': SITE}],
    'paths': {
        '/api/search': {'get': {
            'operationId': 'searchSite',
            'summary': 'Search the site; returns ranked pages with their best-matching passages.',
            'description': ('Search ranked with BM25F fused with a dense (embedding) ranking; queries with operators '
                            'are ranked with BM25F alone. Use a few specific keywords rather than a whole '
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
            'summary': 'Read a page: its outline, one section, or the whole page section by section.',
            'description': ('Long pages run to tens of thousands of characters. Ask for outline=true first, then '
                            'read the sections you need with section=<index>. Without either, returns sections '
                            'from offset up to max_chars. The outline and the whole-page response include "review": '
                            'how the page has been reviewed and whether it changed since.'),
            'parameters': [
                {'name': 'slug', 'in': 'path', 'required': True, 'schema': {'type': 'string'},
                 'description': 'The slug from a search result (or the last part of a page URL).'},
                {'name': 'outline', 'in': 'query', 'required': False, 'schema': {'type': 'boolean'},
                 'description': 'Return the section headings with their indexes and sizes, the page this one '
                                'sits under, the pages it links to and from, and its review status, instead of text.'},
                {'name': 'section', 'in': 'query', 'required': False, 'schema': {'type': 'string'},
                 'description': ('One section, by index (from the outline or a search passage) or anchor. With '
                                 'section, offset and max_chars are characters within it (next_offset continues).')},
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
        '/api/browse/{slug}': {'get': {
            'operationId': 'browseSite',
            'summary': ('The site\'s structure: courses and library collections; a course\'s topics in course '
                        'order; a topic\'s, collection\'s or unit\'s pages in reading order.'),
            'description': ('Use "site" for the top level, a course slug such as mth-645, or any page slug. For an '
                            'article, gives the page it sits under and the pages it links to and from. Use it for '
                            '"what should I read first" and "what does this cover" questions.'),
            'parameters': [{'name': 'slug', 'in': 'path', 'required': True, 'schema': {'type': 'string'},
                            'description': '"site", a course slug, or a page slug.'}],
            'responses': {
                '200': {'description': 'The structure at that slug', 'content': {'application/json': {
                    'schema': {'$ref': '#/components/schemas/Browse'}}}},
                '404': {'description': 'No course or page with that slug.'}},
        }},
        '/api/bibliography': {'get': {
            'operationId': 'listWorks',
            'summary': 'List the works (papers, books, web pages) cited by the site, filtered and sorted.',
            'description': ('Every work cited in the References sections of the site\'s pages, one record per '
                            'work. Records are derived from those sections and checked against open indexes '
                            '(OpenAlex, Crossref, arXiv); "verification" gives the result.'),
            'parameters': [
                {'name': 'q', 'in': 'query', 'required': False, 'schema': {'type': 'string', 'maxLength': 200},
                 'description': 'Words that must all appear in the authors, title or venue.'},
                {'name': 'type', 'in': 'query', 'required': False, 'schema': {'type': 'string', 'enum': list(
                    bib.TYPE_LABELS)}},
                {'name': 'year', 'in': 'query', 'required': False, 'schema': {'type': 'string'},
                 'description': 'A year such as 2022, or "nd" for undated works.'},
                {'name': 'sort', 'in': 'query', 'required': False,
                 'schema': {'type': 'string', 'enum': list(BIB_SORTS), 'default': 'title'}},
                {'name': 'limit', 'in': 'query', 'required': False,
                 'schema': {'type': 'integer', 'minimum': 1, 'maximum': 200, 'default': 50}},
                {'name': 'offset', 'in': 'query', 'required': False, 'schema': {'type': 'integer', 'default': 0},
                 'description': 'Pass next_offset from the previous response to continue.'},
            ],
            'responses': {'200': {'description': 'Works', 'content': {'application/json': {
                'schema': {'$ref': '#/components/schemas/WorkList'}}}}},
        }},
        '/api/work/{id}': {'get': {
            'operationId': 'readWork',
            'summary': ('One work: its record, every page citing it with the parts cited and the read status '
                        'each page states, the renderings as written, CSL-JSON and BibLaTeX.'),
            'parameters': [{'name': 'id', 'in': 'path', 'required': True, 'schema': {'type': 'string'},
                            'description': 'The work id, e.g. manning-2008-introduction-information-retrieval.'}],
            'responses': {
                '200': {'description': 'The work', 'content': {'application/json': {
                    'schema': {'$ref': '#/components/schemas/Work'}}}},
                '301': {'description': 'The id was renamed; follow the Location header.'},
                '404': {'description': 'No work with that id.'}},
        }},
    },
    'components': {'schemas': {
        'Passage': _PASSAGE,
        'SearchResults': {'type': 'object', 'properties': {
            'query': {'type': 'string'}, 'corrected_from': {'type': ['string', 'null']},
            'notes': {'type': 'array', 'items': {'type': 'string'}}, 'total': {'type': 'integer'},
            'results': {'type': 'array', 'items': {'type': 'object', 'properties': {
                'slug': {'type': 'string'}, 'title': {'type': 'string'}, 'url': {'type': 'string'},
                'section': {'type': 'string'},
                'type': {'type': 'string'}, 'summary': {'type': 'string'}, 'score': {'type': 'number'},
                'passages': {'type': 'array', 'items': {'$ref': '#/components/schemas/Passage'}}}}}}},
        'Brief': _BRIEF,
        'Browse': {'type': 'object', 'properties': {
            'kind': {'type': 'string', 'enum': ['site', 'course', 'collection', 'unit', 'topic', 'article']},
            'slug': {'type': 'string'}, 'title': {'type': 'string'}, 'url': {'type': 'string'},
            'summary': {'type': 'string'},
            'parent': {'type': ['object', 'null'], 'description': 'The course or page this one sits under.'},
            'courses': {'type': 'array', 'items': {'type': 'object'}},
            'collections': {'type': 'array', 'items': {'type': 'object'}},
            'topics': {'type': 'array', 'items': {'$ref': '#/components/schemas/Brief'},
                       'description': 'A course\'s topics; "written": false marks one not written yet.'},
            'pages': {'type': 'array', 'items': {'$ref': '#/components/schemas/Brief'}},
            'planned': {'type': 'array', 'items': {'type': 'string'}, 'description': 'Linked but unwritten slugs.'},
            'links_out': {'type': 'array', 'items': {'type': 'object'}},
            'links_in': {'type': 'array', 'items': {'type': 'object'}},
            'note': {'type': 'string'}}},
        'Page': {'type': 'object', 'properties': {
            'title': {'type': 'string'}, 'url': {'type': 'string'}, 'section': {'type': 'string'},
            'summary': {'type': 'string'}, 'tags': {'type': 'array', 'items': {'type': 'string'}},
            'date': {'type': 'string'}, 'authors': {'type': 'string'}, 'source': {'type': 'string'},
            'sections': {'type': 'array', 'items': {'$ref': '#/components/schemas/Passage'}},
            'total_sections': {'type': 'integer'}, 'next_offset': {'type': ['integer', 'null']},
            'review': {'$ref': '#/components/schemas/Review'}}},
        'Review': _REVIEW,
        'WorkSummary': _WORK_SUMMARY,
        'WorkList': {'type': 'object', 'properties': {
            'q': {'type': 'string'}, 'type': {'type': 'string'}, 'year': {'type': 'string'},
            'sort': {'type': 'string'}, 'total': {'type': 'integer'}, 'offset': {'type': 'integer'},
            'next_offset': {'type': ['integer', 'null']},
            'works': {'type': 'array', 'items': {'$ref': '#/components/schemas/WorkSummary'}}}},
        'Work': {'type': 'object', 'properties': {
            **_WORK_SUMMARY['properties'],
            'volume': {'type': ['string', 'null']}, 'issue': {'type': ['string', 'null']},
            'pages': {'type': ['string', 'null']}, 'edition': {'type': ['string', 'null']},
            'urls': {'type': 'array', 'items': {'type': 'string'}},
            'citations': {'type': 'array', 'items': {'type': 'object', 'properties': {
                'page': {'type': 'string'}, 'title': {'type': 'string'},
                'locators': {'type': 'array', 'items': {'type': 'string'},
                             'description': 'Parts cited, e.g. "chapter 4", "§7.1".'},
                'read_status': {'type': 'array', 'items': {'type': 'string'},
                                'description': 'As the citing page states it: "not read", "abstract only", '
                                               '"secondary", or "not stated".'}}}},
            'renderings': {'type': 'array', 'items': {'type': 'object', 'properties': {
                'text': {'type': 'string'}, 'pages': {'type': 'array', 'items': {'type': 'string'}}}}},
            'disagreements': {'type': 'object', 'description': 'Fields on which the renderings differ.'},
            'overrides': {'type': 'array', 'items': {'type': 'object'},
                          'description': 'Reviewed corrections applied to the record, with source and reason.'},
            'csl': {'type': 'object', 'description': 'The record as CSL-JSON.'},
            'biblatex': {'type': 'string'}}},
    }},
}


def _trail(article):
    """Breadcrumb: Academics / course / topic, following the article's primary
    topic and that topic's course. A topic page may itself name a `topic:` (a unit
    inside a library collection), giving Library / collection / unit. Falls back to
    the wiki index."""
    gen = site()   # one generation for the whole call
    trail = []
    topic = gen.wiki.get(article['topic']) if article['topic'] else None
    first, seen = topic, {article['slug']}
    while topic and topic['slug'] not in seen:
        seen.add(topic['slug'])
        trail.insert(0, (topic['title'], topic['url']))
        topic = gen.wiki.get(topic['topic']) if topic['topic'] else None
    course = COURSES_BY_SLUG.get((first or article)['course'] or '')
    if course:
        trail.insert(0, (course['code'], f"/academics/{course['slug']}"))
        trail.insert(0, ('Academics', '/academics'))
    if article['section'] == 'library':
        trail.insert(0, ('Library', '/library'))
    return trail or [('Wiki', '/wiki/')]
