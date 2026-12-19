"""Link graph: orphans, dead ends, planned links, topic-page consistency, hubs, components.

The graph is directed, page -> page, from the rendered [[links]] (see the
corpus model). Entry points are the pages a reader reaches without following
an article link: every topic page (a collection on /library, or a unit listed on
its collection) and every page the templates link by slug.

Groups for the cross-collection summary are the collection a page belongs to
(the root its `parent:` chain reaches), or '(no collection)'.
"""
from collections import Counter, defaultdict, deque


def _components(nodes, edges):
    """Weakly connected components of a directed graph, largest first."""
    adj = defaultdict(set)
    for a, b in edges:
        adj[a].add(b)
        adj[b].add(a)
    seen, comps = set(), []
    for n in sorted(nodes):
        if n in seen:
            continue
        comp, queue = [], deque([n])
        seen.add(n)
        while queue:
            x = queue.popleft()
            comp.append(x)
            for y in sorted(adj[x]):
                if y not in seen and y in nodes:
                    seen.add(y)
                    queue.append(y)
        comps.append(sorted(comp))
    return sorted(comps, key=lambda c: (-len(c), c[0]))


def analyze(corpus):
    pages = corpus.pages
    edges = [(p['slug'], t) for p in pages.values() for t in p['links'] if t in pages]
    entry = sorted({s for s, p in pages.items() if p['type'] == 'topic'} | set(corpus.entry_points))

    # Reachability from the entry points along article links.
    reached, queue = set(entry), deque(entry)
    while queue:
        for t in pages[queue.popleft()]['links']:
            if t in pages and t not in reached:
                reached.add(t)
                queue.append(t)

    orphans = sorted(s for s, p in pages.items() if not p['links_in'] and s not in entry)
    unreachable = sorted(set(pages) - reached)
    dead_ends = sorted(s for s, p in pages.items() if not p['links'])

    planned = defaultdict(list)
    for p in pages.values():
        for slug in p['planned_links']:
            planned[slug].append(p['slug'])
    planned_list = sorted(({'slug': s, 'linked_from': sorted(v)} for s, v in planned.items()),
                          key=lambda x: (-len(x['linked_from']), x['slug']))

    # Planned links: the Markdown count and the rendered placeholders should agree.
    render_mismatch = [{'page': s, 'markdown': len(p['planned_link_lines']), 'rendered': len(p['html_new_link_labels'])}
                       for s, p in pages.items() if len(p['planned_link_lines']) != len(p['html_new_link_labels'])]
    raw_only = [{'page': s, 'slugs': p['links_raw_only']} for s, p in pages.items() if p['links_raw_only']]

    # Topic pages against the articles that name them.
    topics = {s: p for s, p in pages.items() if p['type'] == 'topic'}
    members = defaultdict(list)
    bad_topic = []
    for s, p in pages.items():
        if p['type'] == 'topic' or not p['parent']:
            continue
        if p['parent'] not in topics:
            bad_topic.append({'page': s, 'topic': p['parent'],
                              'problem': 'no such page' if p['parent'] not in pages else 'not a topic page'})
        else:
            members[p['parent']].append(s)
    no_topic = sorted(s for s, p in pages.items() if p['type'] != 'topic' and not p['parent'])
    topic_report = []
    for t, tp in sorted(topics.items()):
        # "Listed" means in the page's curated list (first link of a list item), not a prose mention.
        listed = set(tp['list_links'])
        not_listed = sorted(set(members[t]) - listed)
        other = sorted((s, pages[s]['parent']) for s in listed
                       if s in pages and pages[s]['type'] != 'topic' and pages[s]['parent'] != t)
        topic_report.append({
            'topic': t, 'section': tp['section'], 'collection': tp['collection'],
            'articles': len(members[t]), 'listed': len(listed & set(members[t])),
            'planned': tp['planned_links'],
            'not_listed': not_listed,
            'not_listed_but_linked': sorted(set(not_listed) & set(tp['links'])),
            'listed_from_other_topics': [{'page': s, 'its_topic': o} for s, o in other],
        })

    # One-way links between articles of the same topic.
    one_way = []
    for t, ms in sorted(members.items()):
        ms = sorted(ms)
        for i, a in enumerate(ms):
            for b in ms[i + 1:]:
                ab, ba = b in pages[a]['links'], a in pages[b]['links']
                if ab != ba:
                    one_way.append({'topic': t, 'from': a if ab else b, 'to': b if ab else a})

    hubs = sorted(({'page': s, 'in': len(p['links_in']), 'out': len(p['links']), 'type': p['type']}
                   for s, p in pages.items()), key=lambda x: (-x['in'], x['page']))

    group = {s: corpus.group_of(p) for s, p in pages.items()}
    matrix = Counter((group[a], group[b]) for a, b in edges)
    groups = sorted(set(group.values()))
    comps = _components(set(pages), edges)
    comp_report = [{'size': len(c), 'groups': dict(Counter(group[s] for s in c).most_common()),
                    'pages': c if len(c) <= 20 else c[:20] + ['...']} for c in comps]
    islands = {}
    for g in groups:
        nodes = {s for s in pages if group[s] == g}
        sub = _components(nodes, [(a, b) for a, b in edges if a in nodes and b in nodes])
        islands[g] = {'pages': len(nodes), 'components': len(sub),
                      'small_components': [c for c in sub[1:]][:30]}

    return {
        'summary': {
            'pages': len(pages), 'links': len(edges), 'entry_points': len(entry),
            'orphans': len(orphans), 'unreachable': len(unreachable), 'dead_ends': len(dead_ends),
            'planned_targets': len(planned_list), 'planned_links': sum(len(x['linked_from']) for x in planned_list),
            'components': len(comps), 'one_way_pairs_in_topic': len(one_way),
            'articles_not_on_topic_page': sum(len(t['not_listed']) for t in topic_report),
        },
        'entry_points': entry,
        'orphans': orphans,
        'unreachable': unreachable,
        'dead_ends': dead_ends,
        'planned': planned_list,
        'planned_render_mismatch': render_mismatch,
        'links_in_code_or_math': raw_only,
        'bad_topic': bad_topic,
        'no_topic': no_topic,
        'topics': topic_report,
        'one_way_in_topic': one_way,
        'hubs': hubs[:50],
        'group_matrix': [{'from': a, 'to': b, 'links': n} for (a, b), n in sorted(matrix.items())],
        'components': comp_report,
        'group_islands': islands,
    }


def markdown_report(d):
    s = d['summary']
    L = ['# Link graph report', '',
         f"{s['pages']} pages, {s['links']} distinct page-to-page links, {s['entry_points']} entry points "
         '(topic pages and pages linked from templates).', '',
         f"- Orphans (no page links to them, not an entry point): {s['orphans']}",
         f"- Unreachable from the entry points by following links: {s['unreachable']}",
         f"- Dead ends (no outgoing links): {s['dead_ends']}",
         f"- Planned links: {s['planned_links']} links to {s['planned_targets']} unwritten pages",
         f"- Articles missing from their own topic page: {s['articles_not_on_topic_page']}",
         f"- One-way links between articles of the same topic: {s['one_way_pairs_in_topic']}",
         f"- Weakly connected components: {s['components']}", '']
    L += ['## Orphans', ''] + [f'- {x}' for x in d['orphans']] + ['']
    extra = sorted(set(d['unreachable']) - set(d['orphans']))
    L += ['## Unreachable but linked', '', 'Linked only from other unreachable pages.', '']
    L += [f'- {x}' for x in extra] or ['- none']
    L += ['', '## Dead ends', ''] + [f'- {x}' for x in d['dead_ends']] + ['']
    L += ['## Topic pages', '',
          '"Listed" counts articles naming this topic (`parent:`) that appear in the page\'s curated list '
          '(the first link of a list item); prose mentions do not count.', '',
          '| Topic | Collection | Articles | Listed | Planned | Not listed (* linked in prose) |',
          '|---|---|---:|---:|---:|---|']
    for t in d['topics']:
        nl = ', '.join(s + ('*' if s in t['not_listed_but_linked'] else '') for s in t['not_listed'])
        L.append(f"| {t['topic']} | {t['collection'] or ''} | {t['articles']} | {t['listed']} | "
                 f"{len(t['planned'])} | {nl} |")
    other = [(t['topic'], x) for t in d['topics'] for x in t['listed_from_other_topics']]
    L += ['', '### Articles in a topic page\'s list whose `parent:` is another page', '',
          'Sometimes deliberate (an article shared by two units); otherwise the article\'s topic or the list is wrong.', '']
    L += [f"- {t} lists {x['page']} (parent: {x['its_topic'] or 'none'})" for t, x in other] or ['- none']
    if d['bad_topic'] or d['no_topic']:
        L += ['', '### Topic problems', '']
        L += [f"- {x['page']}: topic {x['topic']} ({x['problem']})" for x in d['bad_topic']]
        L += [f'- {x}: no topic' for x in d['no_topic']]
    L += ['', '## Planned links (unwritten pages)', '']
    L += [f"- {x['slug']} ({len(x['linked_from'])}): {', '.join(x['linked_from'][:8])}{' ...' if len(x['linked_from']) > 8 else ''}"
          for x in d['planned']] or ['- none']
    if d['planned_render_mismatch'] or d['links_in_code_or_math']:
        L += ['', '## Raw versus rendered links', '',
              '`Wiki.links` reads [[...]] from the raw body; the rendered page does not link those inside code or math.', '']
        L += [f"- {x['page']}: {', '.join(x['slugs'])}" for x in d['links_in_code_or_math']]
        L += [f"- {x['page']}: {x['markdown']} planned links in Markdown, {x['rendered']} placeholders rendered"
              for x in d['planned_render_mismatch']]
    L += ['', '## One-way links within a topic', '',
          'A links to B but B does not link back; both are articles of the same topic.', '']
    by_topic = defaultdict(list)
    for x in d['one_way_in_topic']:
        by_topic[x['topic']].append(f"{x['from']} -> {x['to']}")
    for t, pairs in sorted(by_topic.items()):
        if len(pairs) > 40:  # large library collections: the full list is in links.json
            L.append(f"- **{t}** ({len(pairs)}; a large collection, listed in links.json)")
        else:
            L.append(f"- **{t}** ({len(pairs)}): " + '; '.join(pairs))
    L += ['', '## Most linked pages', '', '| Page | In | Out | Type |', '|---|---:|---:|---|']
    L += [f"| {h['page']} | {h['in']} | {h['out']} | {h['type']} |" for h in d['hubs'][:30]]
    L += ['', '## Links between groups', '', 'Directed links from the row group to the column group.', '']
    groups = sorted({m['from'] for m in d['group_matrix']} | {m['to'] for m in d['group_matrix']})
    cell = {(m['from'], m['to']): m['links'] for m in d['group_matrix']}
    L += ['| from \\ to | ' + ' | '.join(groups) + ' |', '|---|' + '---:|' * len(groups)]
    L += [f'| {a} | ' + ' | '.join(str(cell.get((a, b), '')) for b in groups) + ' |' for a in groups]
    L += ['', '## Components', '']
    for c in d['components'][:15]:
        L.append(f"- {c['size']} pages: " + ', '.join(f'{g} {n}' for g, n in c['groups'].items())
                 + ('' if c['size'] > 20 else f" ({', '.join(c['pages'])})"))
    L += ['', '### Islands within a group', '', 'Components of the subgraph of one group\'s pages (links inside the group only).', '']
    for g, x in d['group_islands'].items():
        smalls = '; '.join(', '.join(c) for c in x['small_components'][:8])
        L.append(f"- {g}: {x['pages']} pages in {x['components']} component(s)" + (f'. Smaller: {smalls}' if smalls else ''))
    return '\n'.join(L) + '\n'
