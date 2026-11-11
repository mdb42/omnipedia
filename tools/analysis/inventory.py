"""Inventory: one row per page with its counts and triage signals.

Words exclude code blocks, mathematics and the References section. Reading
statistics are over paragraphs and list items only. `fk_grade_rough` is a
Flesch-Kincaid grade with a heuristic syllable counter, useful only to
compare pages with each other.
"""
import csv
import io
from collections import defaultdict

from .textstats import median, quartiles

COLUMNS = ['slug', 'section', 'group', 'type', 'topic', 'title', 'words', 'sections', 'paragraphs', 'list_items',
           'figures', 'videos', 'demos', 'artifacts', 'visuals', 'words_per_visual', 'missing_assets',
           'code_blocks', 'code_lines', 'code_share', 'math_inline', 'math_display', 'tables', 'references',
           'links_out', 'links_in', 'planned_out', 'sentences', 'mean_sentence_words', 'long_sentence_share',
           'fk_grade_rough', 'summary_chars', 'tags', 'last_commit', 'path']
STYLE_MIN, STYLE_MAX = 2000, 6000  # article length band in the style guide


def rows(corpus):
    out = []
    for slug, p in corpus.pages.items():
        c, r = p['counts'], p['reading']
        visuals = c['figures'] + c['videos'] + c['demos'] + c['artifacts']
        out.append({
            'slug': slug, 'section': p['section'], 'group': corpus.group_of(p), 'type': p['type'],
            'topic': p['topic'] or '', 'title': p['title'],
            'words': c['words'], 'sections': c['sections'], 'paragraphs': c['paragraphs'],
            'list_items': c['list_items'], 'figures': c['figures'], 'videos': c['videos'], 'demos': c['demos'],
            'artifacts': c['artifacts'], 'visuals': visuals,
            'words_per_visual': round(c['words'] / visuals) if visuals else None,
            'missing_assets': c['missing_assets'], 'code_blocks': c['code_blocks'], 'code_lines': c['code_lines'],
            'code_share': c['code_share'], 'math_inline': c['math_inline'], 'math_display': c['math_display'],
            'tables': c['tables'], 'references': c['references'], 'links_out': c['links_out'],
            'links_in': c['links_in'], 'planned_out': c['planned_out'],
            'sentences': r['sentences'], 'mean_sentence_words': r['mean_sentence_words'],
            'long_sentence_share': r['long_sentence_share'], 'fk_grade_rough': r['fk_grade_rough'],
            'summary_chars': len(p['summary']), 'tags': len(p['tags']),
            'last_commit': p.get('last_commit') or '', 'path': p['path'],
        })
    return out


def to_csv(rs):
    buf = io.StringIO()
    w = csv.DictWriter(buf, fieldnames=COLUMNS, lineterminator='\n')
    w.writeheader()
    for r in rs:
        w.writerow({k: '' if r[k] is None else r[k] for k in COLUMNS})
    return buf.getvalue()


def _table(header, lines):
    return ['| ' + ' | '.join(header) + ' |', '|' + '|'.join('---' if i == 0 else '---:' for i in range(len(header))) + '|'] + \
           ['| ' + ' | '.join(str(x) for x in line) + ' |' for line in lines]


def _group_line(name, rs):
    arts = [r for r in rs if r['type'] != 'topic']
    w = [r['words'] for r in arts]
    return [name, len(rs), len(arts), sum(r['words'] for r in rs), round(median(w)) if w else 0,
            sum(r['visuals'] for r in rs), sum(r['code_blocks'] for r in rs), sum(r['references'] for r in rs),
            round(median([r['long_sentence_share'] for r in arts]) * 100) if arts else 0]


def markdown_report(rs):
    L = ['# Inventory', '',
         'Words exclude code, math and References. "Long sentences" are over 30 words. Medians are over '
         'articles (topic pages excluded). The reading grade is a rough Flesch-Kincaid estimate for comparing pages, '
         'not a measured reading level.', '']
    header = ['Group', 'Pages', 'Articles', 'Words', 'Median words', 'Visuals', 'Code blocks', 'References',
              'Median % long sentences']
    by_section, by_group, by_topic = defaultdict(list), defaultdict(list), defaultdict(list)
    for r in rs:
        by_section[r['section']].append(r)
        by_group[r['group']].append(r)
        by_topic[r['topic'] or r['slug'] if r['type'] != 'topic' else r['slug']].append(r)
    L += ['## By section', ''] + _table(['Section'] + header[1:], [_group_line(k, v) for k, v in sorted(by_section.items())]
                                        + [_group_line('all', rs)])
    L += ['', '## By course (wiki) and library', ''] + _table(header, [_group_line(k, v) for k, v in sorted(by_group.items())])
    L += ['', '## By topic', '', 'Each topic page counted with its articles.', '']
    L += _table(['Topic'] + header[1:], [_group_line(k, v) for k, v in sorted(by_topic.items(), key=lambda kv: (kv[1][0]['group'], kv[0]))])

    arts = [r for r in rs if r['type'] != 'topic']
    wiki_arts = [r for r in arts if r['section'] == 'wiki']
    q1, med, q3 = quartiles([r['words'] for r in arts])
    L += ['', '## Outliers', '',
          f'Article words: lower quartile {q1}, median {med}, upper quartile {q3}.', '',
          f'### Wiki articles outside the style guide\'s {STYLE_MIN}-{STYLE_MAX} word band', '']
    short = sorted((r for r in wiki_arts if r['words'] < STYLE_MIN), key=lambda r: r['words'])
    long = sorted((r for r in wiki_arts if r['words'] > STYLE_MAX), key=lambda r: -r['words'])
    L.append(f'{len(short)} under {STYLE_MIN}: ' + ', '.join(f"{r['slug']} ({r['words']})" for r in short[:40])
             + (' ...' if len(short) > 40 else ''))
    L += ['', f'{len(long)} over {STYLE_MAX}: ' + ', '.join(f"{r['slug']} ({r['words']})" for r in long)]
    novis = sorted((r for r in arts if not r['visuals'] and r['words'] >= 1500), key=lambda r: -r['words'])
    for section in ('wiki', 'library'):
        sub = [r for r in novis if r['section'] == section]
        note = (' Reading notes do not reproduce the papers\' figures, so many have none by design.'
                if section == 'library' else '')
        L += ['', f'### {section.title()} articles of 1,500+ words with no figure, video or demo ({len(sub)})', '',
              (note.strip() + '\n\n' if note else '') + (', '.join(f"{r['slug']} ({r['words']})" for r in sub) or 'none')]
    sparse = sorted((r for r in arts if r['visuals']), key=lambda r: -r['words_per_visual'])[:15]
    L += ['', '### Most words per visual', ''] + _table(['Page', 'Words', 'Visuals', 'Words per visual'],
                                                         [[r['slug'], r['words'], r['visuals'], r['words_per_visual']] for r in sparse])
    longs = sorted((r for r in arts if r['sentences'] >= 30), key=lambda r: -r['long_sentence_share'])[:15]
    L += ['', '### Highest share of long sentences', ''] + _table(
        ['Page', 'Sentences', 'Mean words', '% over 30 words', 'Grade (rough)'],
        [[r['slug'], r['sentences'], r['mean_sentence_words'], round(r['long_sentence_share'] * 100), r['fk_grade_rough']] for r in longs])
    code = sorted((r for r in arts if r['code_share'] >= 0.25), key=lambda r: -r['code_share'])
    L += ['', f'### Code-heavy pages (25%+ of text in code blocks, {len(code)})', '',
          ', '.join(f"{r['slug']} ({round(r['code_share'] * 100)}%)" for r in code) or 'none']
    norefs = [r['slug'] for r in rs if not r['references']]
    L += ['', f'### Pages with no reference entries ({len(norefs)})', '', ', '.join(norefs) or 'none']
    oldest = sorted((r for r in rs if r['last_commit']), key=lambda r: (r['last_commit'], r['slug']))[:15]
    L += ['', '### Least recently changed', '', ', '.join(f"{r['slug']} ({r['last_commit']})" for r in oldest)]
    return '\n'.join(L) + '\n'
