"""Tests for the MCP server (app/mcp.py), the structure and reading helpers it shares with the JSON API
(app/assistant.py, /api/browse, /api/page?outline=&section=) and the request limit (app/ratelimit.py).

    python tools/test_mcp.py
"""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..'))

from app import app, mcp, ratelimit  # noqa: E402
from app import assistant  # noqa: E402
from app.routes import COURSE_COLLECTIONS, guide, wiki  # noqa: E402

client = app.test_client()
_ids = iter(range(1, 10 ** 9))


def rpc(method, params=None, mid=True):
    msg = {'jsonrpc': '2.0', 'method': method}
    if params is not None:
        msg['params'] = params
    if mid:
        msg['id'] = next(_ids)
    return client.post('/mcp', data=json.dumps(msg), content_type='application/json',
                       headers={'Accept': 'application/json, text/event-stream'})


def call(name, **args):
    r = rpc('tools/call', {'name': name, 'arguments': args})
    assert r.status_code == 200, r.status_code
    return r.get_json()['result']


def ok(name, **args):
    res = call(name, **args)
    assert not res['isError'], res['content'][0]['text']
    assert json.loads(res['content'][0]['text']) == res['structuredContent']
    return res['structuredContent']


def conforms(value, schema):
    """A small check of a value against the parts of JSON Schema the tools use (type, properties, required,
    items)."""
    types = schema.get('type')
    if types:
        types = types if isinstance(types, list) else [types]
        py = {'object': dict, 'array': list, 'string': str, 'integer': int, 'number': (int, float),
              'boolean': bool, 'null': type(None)}
        assert any(isinstance(value, py[t]) for t in types), (value, types)
    if isinstance(value, dict):
        for k in schema.get('required', []):
            assert k in value, (k, list(value))
        for k, sub in schema.get('properties', {}).items():
            if k in value:
                conforms(value[k], sub)
    if isinstance(value, list) and 'items' in schema:
        for v in value:
            conforms(v, schema['items'])


class Protocol(unittest.TestCase):
    def setUp(self):
        ratelimit._hits.clear()

    def test_initialize(self):
        r = rpc('initialize', {'protocolVersion': '2025-06-18', 'capabilities': {},
                               'clientInfo': {'name': 'test', 'version': '0'}})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.mimetype, 'application/json')
        self.assertNotIn('Mcp-Session-Id', r.headers)
        res = r.get_json()['result']
        self.assertEqual(res['protocolVersion'], '2025-06-18')
        self.assertIn('tools', res['capabilities'])
        self.assertIn('search', res['instructions'])
        unknown = rpc('initialize', {'protocolVersion': '1999-01-01'}).get_json()['result']
        self.assertEqual(unknown['protocolVersion'], mcp.PROTOCOL_VERSIONS[0])

    def test_notifications_and_responses_get_202(self):
        self.assertEqual(rpc('notifications/initialized', mid=False).status_code, 202)
        r = client.post('/mcp', data=json.dumps({'jsonrpc': '2.0', 'id': 1, 'result': {}}),
                        content_type='application/json')
        self.assertEqual(r.status_code, 202)

    def test_errors(self):
        self.assertEqual(rpc('ping').get_json()['result'], {})
        self.assertEqual(rpc('no/such').get_json()['error']['code'], -32601)
        self.assertEqual(call_raw('nope').get_json()['error']['code'], -32602)
        bad = client.post('/mcp', data='{not json', content_type='application/json')
        self.assertEqual((bad.status_code, bad.get_json()['error']['code']), (400, -32700))
        self.assertEqual(client.post('/mcp', data='{"id": 1}', content_type='application/json')
                         .get_json()['error']['code'], -32600)
        for method in ('get', 'delete'):
            r = getattr(client, method)('/mcp')
            self.assertEqual((r.status_code, r.headers['Allow']), (405, 'POST'))
        self.assertEqual(rpc('prompts/list').get_json()['result'], {'prompts': []})
        self.assertEqual(rpc('resources/list').get_json()['result'], {'resources': []})

    def test_batch(self):
        body = [{'jsonrpc': '2.0', 'id': 1, 'method': 'ping'}, {'jsonrpc': '2.0', 'method': 'notifications/x'},
                {'jsonrpc': '2.0', 'id': 2, 'method': 'tools/list'}]
        out = client.post('/mcp', data=json.dumps(body), content_type='application/json').get_json()
        self.assertEqual([m['id'] for m in out], [1, 2])

    def test_tool_list(self):
        tools = rpc('tools/list').get_json()['result']['tools']
        self.assertEqual({t['name'] for t in tools}, set(mcp.HANDLERS))
        for t in tools:
            self.assertTrue(t['description'] and t['annotations']['readOnlyHint'], t['name'])
            self.assertEqual(t['inputSchema']['type'], 'object')
            self.assertLessEqual(set(t['inputSchema']['required']), set(t['inputSchema']['properties']))


def call_raw(name, **args):
    return rpc('tools/call', {'name': name, 'arguments': args})


class Tools(unittest.TestCase):
    def setUp(self):
        ratelimit._hits.clear()
        self.schemas = {t['name']: t['outputSchema'] for t in mcp.TOOLS}

    def test_search_and_fetch(self):
        out = ok('search', query='pagerank random surfer')
        conforms(out, self.schemas['search'])
        top = out['results'][0]
        self.assertEqual(top['id'], 'pagerank')
        self.assertTrue(top['url'].startswith('https://omnipedia.tech/'))
        passage = top['passages'][0]
        self.assertEqual(passage['id'], f"pagerank#{passage['section_index']}")

        page = ok('fetch', id='pagerank')
        conforms(page, self.schemas['fetch'])
        self.assertEqual((page['id'], page['title']), ('pagerank', wiki.get('pagerank')['title']))
        self.assertIn('## ', page['text'])
        sec = ok('fetch', id=passage['id'])
        self.assertTrue(sec['url'].startswith(top['url'] + '#') or passage['section_index'] == 0)
        self.assertIn(wiki.get('pagerank')['passages'][passage['section_index']]['text'][:200], sec['text'])
        self.assertEqual(ok('search', query='constitutional', section='library')['results'][0]['section'], 'library')
        self.assertTrue(ok('search', query='zzzzqxv')['notes'])

    def test_long_page_is_cut_at_a_section(self):
        a = max(wiki.all(), key=lambda a: sum(len(p['text']) for p in a['passages']))
        page = ok('fetch', id=a['slug'])
        self.assertLessEqual(len(page['text']), mcp.FETCH_MAX_CHARS + 500)
        self.assertIn('read_section', page['text'])
        self.assertLess(page['metadata']['sections_included'], len(a['passages']))
        longest = max(range(len(a['passages'])), key=lambda i: len(a['passages'][i]['text']))
        text, offset, seen = '', 0, 0
        while offset is not None:   # a long section reads back whole in slices
            s = ok('read_section', slug=a['slug'], section=longest, offset=offset)
            text, offset, seen = text + s['text'], s['next_offset'], seen + 1
        self.assertEqual(text, a['passages'][longest]['text'])

    def test_outline_and_sections(self):
        out = ok('page_outline', slug='kaplan-meier-estimator')
        self.assertEqual(len(out['sections']), len(wiki.get('kaplan-meier-estimator')['passages']))
        self.assertEqual(out['parent']['slug'], 'survival-analysis')
        self.assertTrue(out['links_out'] and out['links_in'])
        s = out['sections'][2]
        anchor = s['url'].split('#', 1)[1]
        self.assertEqual(ok('read_section', slug='kaplan-meier-estimator', section=anchor)['index'], 2)
        self.assertEqual(ok('read_section', slug='kaplan-meier-estimator', section='2')['heading'], s['heading'])
        self.assertEqual(ok('page_outline', slug='https://omnipedia.tech/library/kaplan-meier-estimator')['slug'],
                         'kaplan-meier-estimator')

    def test_review_status_in_outline_and_fetch(self):
        out = ok('page_outline', slug='pagerank')
        self.assertIn('review', out)
        page = ok('fetch', id='pagerank')
        self.assertEqual(page['metadata']['review'], out['review'])
        r = out['review']
        if r is not None:   # null only when the status could not be built
            self.assertTrue(r['summary'].endswith('.'))
            self.assertIn(r['changed_since_review'], (True, False, None))
            self.assertTrue(all(x['kind'] in ('verified', 'source-checked', 'second-opinion', 'citations',
                                              'editorial') for x in r['reviews'] or []))
        self.assertIn('does not certify', mcp.INSTRUCTIONS)

    def test_tool_errors_are_results(self):
        for name, args in [('fetch', {'id': 'no-such-page'}), ('page_outline', {'slug': 'nope'}),
                           ('read_section', {'slug': 'pagerank', 'section': 999}), ('search', {'query': ' '}),
                           ('read_work', {'id': 'no-such-work'}), ('browse', {'slug': 'nope'})]:
            res = call(name, **args)
            self.assertTrue(res['isError'], name)
            self.assertNotIn('structuredContent', res)
        renamed = call('fetch', id='applied-statistics')   # an old slug reads its page
        self.assertFalse(renamed.get('isError'))
        self.assertIn('/library/statistics', renamed['content'][0]['text'])

    def test_bibliography(self):
        works = ok('find_works', query='manning information retrieval')
        self.assertTrue(works['works'])
        w = ok('read_work', id=works['works'][0]['id'])
        self.assertTrue(w['citations'] and w['biblatex'])


class Browse(unittest.TestCase):
    def setUp(self):
        ratelimit._hits.clear()

    def test_top_level(self):
        out = ok('browse')
        self.assertNotIn('courses', out)
        slugs = [c['slug'] for c in out['collections']]
        self.assertEqual(slugs, [c['slug'] for c in assistant.collections(wiki)])
        self.assertIn('statistics', slugs)
        hidden = [c for c in out['collections'] if not c['listed']]
        self.assertEqual([c['slug'] for c in hidden], ['about-this-site'])
        self.assertEqual(ok('browse', slug='site'), out)

    def test_old_course_slugs_browse_their_collection(self):
        for course, collection in COURSE_COLLECTIONS.items():
            out = ok('browse', slug=course)
            if collection is None:
                self.assertEqual(out['kind'], 'site')
            else:
                self.assertEqual((out['kind'], out['slug']), ('collection', collection), course)
        self.assertEqual(ok('browse', slug='applied-statistics')['slug'], 'statistics')

    def test_collection_lists_its_units_in_order(self):
        for c in assistant.collections(wiki):
            out = ok('browse', slug=c['slug'])
            self.assertEqual({p['slug'] for p in out['pages']},
                             {a['slug'] for a in wiki.all() if a['parent'] == c['slug']}, c['slug'])
            self.assertTrue(all(s not in wiki.articles for s in out['planned']))
        ir = [p['slug'] for p in ok('browse', slug='information-retrieval')['pages'] if p['type'] == 'topic']
        self.assertLess(ir.index('text-processing-and-indexing'), ir.index('boolean-retrieval'))   # the outline's order
        stats = ok('browse', slug='statistics')
        self.assertGreaterEqual(len([p for p in stats['pages'] if p['type'] == 'topic']), 10)

    def test_every_page_is_reachable(self):
        """Every page is listed by its parent: browsing from the top reaches the whole site."""
        seen, todo = set(), ['site']
        while todo:
            out = guide.browse(todo.pop())
            for item in out.get('collections', []) + out.get('pages', []):
                if item.get('url') and item['slug'] not in seen:
                    seen.add(item['slug'])
                    if wiki.get(item['slug'])['type'] == 'topic':
                        todo.append(item['slug'])
        missed = [a['slug'] for a in wiki.all() if a['slug'] not in seen]
        self.assertEqual(missed, [])

    def test_unit_order_follows_the_topic_page(self):
        out = ok('browse', slug='survival-analysis')
        self.assertEqual(out['kind'], 'unit')
        self.assertEqual(out['parent']['slug'], 'statistics')
        slugs = [p['slug'] for p in out['pages']]
        self.assertLess(slugs.index('kaplan-meier-estimator'), slugs.index('cox-proportional-hazards-model'))
        self.assertEqual(ok('browse', slug='statistics')['kind'], 'collection')
        art = ok('browse', slug='kaplan-meier-estimator')
        self.assertEqual((art['kind'], art['parent']['slug']), ('article', 'survival-analysis'))


class Api(unittest.TestCase):
    def setUp(self):
        ratelimit._hits.clear()

    def test_rest_additions(self):
        hit = client.get('/api/search?q=pagerank').get_json()['results'][0]
        self.assertEqual(hit['slug'], 'pagerank')
        self.assertIn('section_index', hit['passages'][0])
        outline = client.get('/api/page/pagerank?outline=1').get_json()
        self.assertEqual(len(outline['sections']), len(wiki.get('pagerank')['passages']))
        sec = client.get('/api/page/pagerank?section=1').get_json()
        self.assertEqual(sec['heading'], wiki.get('pagerank')['passages'][1]['heading'])
        self.assertEqual(client.get('/api/page/pagerank?section=999').status_code, 404)
        self.assertEqual(client.get('/api/browse').get_json()['kind'], 'site')
        self.assertEqual(client.get('/api/browse/csc-790').get_json()['kind'], 'collection')
        self.assertEqual(client.get('/api/browse/nope').status_code, 404)
        # The twelve applied units come first on statistics, in the course text's order (owner, 2026-12-18).
        self.assertEqual([p['slug'] for p in client.get('/api/browse/statistics').get_json()['pages'][:12]],
                         ['describing-data', 'rates-and-standardization', 'probability',
                          'screening-and-diagnostic-tests', 'theoretical-probability-distributions',
                          'sampling-distributions', 'confidence-intervals', 'hypothesis-testing',
                          'comparison-of-two-means', 'analysis-of-variance', 'nonparametric-methods',
                          'inference-on-proportions'])
        paths = client.get('/openapi.json').get_json()['paths']
        self.assertIn('/api/browse/{slug}', paths)
        full = client.get('/api/page/pagerank?max_chars=2000').get_json()
        self.assertEqual(full['review'], outline['review'])
        if full['review'] is not None:
            self.assertEqual(set(full['review']), {'reviews', 'last_reviewed', 'changed_since_review', 'revisions',
                                                   'first_published', 'summary'})
        schemas = client.get('/openapi.json').get_json()['components']['schemas']
        self.assertEqual(schemas['Page']['properties']['review'], {'$ref': '#/components/schemas/Review'})
        self.assertEqual(set(schemas['Review']['properties']), set(full['review'] or schemas['Review']['properties']))
        html = client.get('/library/pagerank').get_data(as_text=True)
        self.assertEqual(html.count('class="review-status"'), 1 if full['review'] else 0)


class RateLimit(unittest.TestCase):
    def setUp(self):
        ratelimit._hits.clear()

    def tearDown(self):
        ratelimit._hits.clear()

    def test_window(self):
        for i in range(ratelimit.LIMIT):
            self.assertIsNone(ratelimit.check('a', now=100.0 + i * 0.1))
        wait = ratelimit.check('a', now=112.0)
        self.assertTrue(wait and wait <= ratelimit.WINDOW)
        self.assertIsNone(ratelimit.check('b', now=112.0))
        self.assertIsNone(ratelimit.check('a', now=100.0 + ratelimit.WINDOW + 0.05))

    def test_requests(self):
        headers = {'X-Forwarded-For': '203.0.113.9:51234'}
        for _ in range(ratelimit.LIMIT):
            self.assertEqual(client.get('/api/browse', headers=headers).status_code, 200)
        r = client.get('/api/browse', headers=headers)
        self.assertEqual(r.status_code, 429)
        self.assertTrue(int(r.headers['Retry-After']) >= 1)
        r = client.post('/mcp', data='{}', headers=headers, content_type='application/json')
        self.assertEqual(r.status_code, 429)
        self.assertEqual(client.get('/api/browse', headers={'X-Forwarded-For': '198.51.100.7'}).status_code, 200)
        self.assertEqual(client.get('/api/version', headers=headers).status_code, 200)   # the deploy check
        self.assertEqual(client.get('/library/pagerank', headers=headers).status_code, 200)  # pages are not limited

    def test_client_address(self):
        with app.test_request_context(headers={'X-Forwarded-For': '[2001:db8::1]:443, 10.0.0.1'}):
            self.assertEqual(ratelimit.client(), '2001:db8::1')
        with app.test_request_context(headers={'X-Forwarded-For': '2001:db8::2'}):
            self.assertEqual(ratelimit.client(), '2001:db8::2')
        with app.test_request_context(headers={'X-Forwarded-For': '203.0.113.9:8080'}):
            self.assertEqual(ratelimit.client(), '203.0.113.9')


if __name__ == '__main__':
    unittest.main(verbosity=2)
