/* Search pipeline, stage by stage, on the four-document collection of /wiki/search-engine-architecture.
   The reader types a query and sees it tokenized, stripped of stop words, stemmed, looked up in the
   inverted index, intersected (Boolean AND) and ranked, by the article's TF-IDF score and by this
   site's own BM25F (app/search.py, body field only: k1 = 1.2, b = 0.5).
   Tokenizing and the stop list follow app/search.py; the stemmer is the Porter (1980) port from
   porter-stemmer.js (it gives the same stems as app/porter.py). tools/experiments/foundations/pipeline_trace_check.py compares every number
   with the Python engine. */
(function () {
  'use strict';

  // ------------------------------------------------------------------ Porter stemmer
  var VOWELS = 'aeiou';

  function isCons(w, i) {
    var ch = w.charAt(i);
    if (VOWELS.indexOf(ch) >= 0) return false;
    if (ch === 'y') return i === 0 || !isCons(w, i - 1);
    return true;
  }
  function cv(w) {
    var p = '';
    for (var i = 0; i < w.length; i++) p += isCons(w, i) ? 'C' : 'V';
    return p;
  }
  function measure(w) {
    var p = cv(w), m = 0;
    for (var i = 1; i < p.length; i++) if (p.charAt(i - 1) === 'V' && p.charAt(i) === 'C') m++;
    return m;
  }
  function hasVowel(w) { return cv(w).indexOf('V') >= 0; }
  function endsWith(w, s) { return w.length >= s.length && w.slice(w.length - s.length) === s; }
  function endsDouble(w) {
    return w.length >= 2 && w.charAt(w.length - 1) === w.charAt(w.length - 2) && isCons(w, w.length - 1);
  }
  function endsCvc(w) {
    var n = w.length;
    return n >= 3 && isCons(w, n - 3) && !isCons(w, n - 2) && isCons(w, n - 1) && 'wxy'.indexOf(w.charAt(n - 1)) < 0;
  }

  var STEP2 = [['ational', 'ate'], ['tional', 'tion'], ['enci', 'ence'], ['anci', 'ance'], ['izer', 'ize'],
    ['abli', 'able'], ['alli', 'al'], ['entli', 'ent'], ['eli', 'e'], ['ousli', 'ous'],
    ['ization', 'ize'], ['ation', 'ate'], ['ator', 'ate'], ['alism', 'al'], ['iveness', 'ive'],
    ['fulness', 'ful'], ['ousness', 'ous'], ['aliti', 'al'], ['iviti', 'ive'], ['biliti', 'ble']];
  var STEP3 = [['icate', 'ic'], ['ative', ''], ['alize', 'al'], ['iciti', 'ic'], ['ical', 'ic'], ['ful', ''], ['ness', '']];
  var STEP4 = ['al', 'ance', 'ence', 'er', 'ic', 'able', 'ible', 'ant', 'ement', 'ment', 'ent', 'ion', 'ou',
    'ism', 'ate', 'iti', 'ous', 'ive', 'ize'];

  function longest(w, suffixes) {
    var best = null;
    for (var i = 0; i < suffixes.length; i++) {
      var s = suffixes[i];
      if (endsWith(w, s) && (best === null || s.length > best.length)) best = s;
    }
    return best;
  }
  function rec(step, w, suffix, repl, cond, ok, out, note) {
    var stem = suffix === null ? w : w.slice(0, w.length - suffix.length);
    return { step: step, input: w, suffix: suffix, repl: repl, stem: stem, m: measure(stem),
      cond: cond, fired: ok, out: out, note: note || '' };
  }
  function step1a(w) {
    var s = longest(w, ['sses', 'ies', 'ss', 's']);
    if (s === null) return [w, rec('1a', w, null, null, '', false, w)];
    var repl = { sses: 'ss', ies: 'i', ss: 'ss', s: '' }[s];
    var out = w.slice(0, w.length - s.length) + repl;
    return [out, rec('1a', w, s, repl, 'none', true, out)];
  }
  function step1b(w) {
    var s = longest(w, ['eed', 'ed', 'ing']);
    if (s === null) return [w, rec('1b', w, null, null, '', false, w)];
    var stem = w.slice(0, w.length - s.length), out, ok;
    if (s === 'eed') {
      ok = measure(stem) > 0;
      out = ok ? stem + 'ee' : w;
      return [out, rec('1b', w, s, 'ee', 'm > 0', ok, out)];
    }
    if (!hasVowel(stem)) return [w, rec('1b', w, s, '', '*v*', false, w)];
    var note = '';
    out = stem;
    if (endsWith(out, 'at') || endsWith(out, 'bl') || endsWith(out, 'iz')) {
      out += 'e';
      note = 'then ' + stem.slice(-2).toUpperCase() + ' → ' + stem.slice(-2).toUpperCase() + 'E';
    } else if (endsDouble(out) && 'lsz'.indexOf(out.charAt(out.length - 1)) < 0) {
      out = out.slice(0, -1);
      note = 'then double consonant → single';
    } else if (measure(out) === 1 && endsCvc(out)) {
      out += 'e';
      note = 'then +E (m = 1 and *o)';
    }
    return [out, rec('1b', w, s, '', '*v*', true, out, note)];
  }
  function step1c(w) {
    if (endsWith(w, 'y')) {
      var stem = w.slice(0, -1), ok = hasVowel(stem), out = ok ? stem + 'i' : w;
      return [out, rec('1c', w, 'y', 'i', '*v*', ok, out)];
    }
    return [w, rec('1c', w, null, null, '', false, w)];
  }
  function tableStep(name, w, rules, mMin) {
    var s = longest(w, rules.map(function (r) { return r[0]; }));
    if (s === null) return [w, rec(name, w, null, null, '', false, w)];
    var repl = '';
    for (var i = 0; i < rules.length; i++) if (rules[i][0] === s) repl = rules[i][1];
    var stem = w.slice(0, w.length - s.length), ok = measure(stem) > mMin, out = ok ? stem + repl : w;
    return [out, rec(name, w, s, repl, 'm > ' + mMin, ok, out)];
  }
  function step4(w) {
    var s = longest(w, STEP4);
    if (s === null) return [w, rec('4', w, null, null, '', false, w)];
    var stem = w.slice(0, w.length - s.length), ok, cond;
    if (s === 'ion') {
      ok = measure(stem) > 1 && (endsWith(stem, 's') || endsWith(stem, 't'));
      cond = 'm > 1 and (*S or *T)';
    } else {
      ok = measure(stem) > 1;
      cond = 'm > 1';
    }
    var out = ok ? stem : w;
    return [out, rec('4', w, s, '', cond, ok, out)];
  }
  function step5a(w) {
    if (!endsWith(w, 'e')) return [w, rec('5a', w, null, null, '', false, w)];
    var stem = w.slice(0, -1), m = measure(stem), ok = m > 1 || (m === 1 && !endsCvc(stem));
    var out = ok ? stem : w;
    return [out, rec('5a', w, 'e', '', 'm > 1, or m = 1 and not *o', ok, out)];
  }
  function step5b(w) {
    if (!endsWith(w, 'll')) return [w, rec('5b', w, null, null, '', false, w)];
    var ok = measure(w) > 1, out = ok ? w.slice(0, -1) : w;
    var r = rec('5b', w, '', '', 'm > 1 and *d and *L', ok, out);
    r.stem = w; r.m = measure(w);
    return [out, r];
  }
  function trace(word) {
    var w = word.toLowerCase(), steps = [];
    var fns = [step1a, step1b, step1c,
      function (x) { return tableStep('2', x, STEP2, 0); },
      function (x) { return tableStep('3', x, STEP3, 0); },
      step4, step5a, step5b];
    for (var i = 0; i < fns.length; i++) {
      var res = fns[i](w);
      w = res[0];
      steps.push(res[1]);
    }
    return { stem: w, steps: steps };
  }
  function stem(word) { return trace(word).stem; }

  // ------------------------------------------------------------------ the engine
  var STOP = ('a an and are as at be but by for if in into is it no not of on or such that the their ' +
    'then there these they this to was will with').split(' ');
  var DOCS = [
    ['d1', 'Arctic sea ice is declining as the climate warms.'],
    ['d2', 'A warming climate threatens Arctic seabirds and their food.'],
    ['d3', 'Climate models predict warmer winters in Europe.'],
    ['d4', 'Seabirds of the Arctic: a field guide.']
  ];
  var K1 = 1.2, B = 0.5;

  function fold(text) {
    return text.normalize('NFKD').replace(/[̀-ͯ]/g, '').toLowerCase();
  }
  function tokens(text) { return fold(text).match(/[a-z0-9]+/g) || []; }
  function isStop(t) { return STOP.indexOf(t) >= 0; }

  function buildIndex() {
    var postings = {}, lengths = [], terms = [];
    DOCS.forEach(function (d, i) {
      var toks = tokens(d[1]), mine = [];
      toks.forEach(function (t) {
        if (isStop(t)) return;
        var s = stem(t);
        mine.push(s);
        if (!postings[s]) postings[s] = {};
        postings[s][i] = (postings[s][i] || 0) + 1;
      });
      lengths.push(toks.length);   // positions are counted with stop words, as in app/search.py
      terms.push(mine);
    });
    var avg = lengths.reduce(function (a, b) { return a + b; }, 0) / DOCS.length;
    return { postings: postings, lengths: lengths, avg: avg, terms: terms, N: DOCS.length };
  }
  var INDEX = buildIndex();

  function df(t) { return INDEX.postings[t] ? Object.keys(INDEX.postings[t]).length : 0; }
  function idfLog10(t) { return Math.log10(INDEX.N / df(t)); }
  function idfBM25(t) { var n = df(t); return Math.log(1 + (INDEX.N - n + 0.5) / (n + 0.5)); }

  function run(query) {
    var toks = tokens(query);
    var kept = toks.filter(function (t) { return !isStop(t); });
    var stems = kept.map(stem);
    var terms = [];
    stems.forEach(function (s) { if (terms.indexOf(s) < 0) terms.push(s); });
    var lookup = terms.map(function (t) {
      var p = INDEX.postings[t] || {};
      return { term: t, df: df(t), docs: Object.keys(p).map(Number).sort() };
    });
    var and = null;
    lookup.forEach(function (l) {
      and = and === null ? l.docs.slice() : and.filter(function (d) { return l.docs.indexOf(d) >= 0; });
    });
    if (and === null) and = [];
    var scores = [];
    for (var d = 0; d < INDEX.N; d++) {
      var tfidf = 0, bm = 0, any = false;
      terms.forEach(function (t) {
        var tf = (INDEX.postings[t] || {})[d];
        if (!tf) return;
        any = true;
        tfidf += tf * idfLog10(t);
        var pseudo = tf / (1 - B + B * INDEX.lengths[d] / INDEX.avg);
        bm += idfBM25(t) * pseudo / (K1 + pseudo);
      });
      if (any) scores.push({ doc: d, tfidf: tfidf, bm25f: bm });
    }
    scores.sort(function (a, b) { return b.tfidf - a.tfidf || b.bm25f - a.bm25f || a.doc - b.doc; });
    return { tokens: toks, kept: kept, stems: stems, terms: terms, lookup: lookup, and: and, scores: scores };
  }

  if (typeof module !== 'undefined' && module.exports) {
    module.exports = { run: run, stem: stem, INDEX: INDEX, DOCS: DOCS };
  }
  if (typeof document === 'undefined') return;

  // ------------------------------------------------------------------ drawing
  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', surface: '#16161e', surface2: '#1e1e2a',
    accent: '#7c8cf8', blue: '#3987e5', orange: '#d95926', aqua: '#199e70', yellow: '#c98500' };
  var EXAMPLES = ['arctic climate warming', 'warmer winters', 'the seabirds of europe', 'warm climates',
    'ice is declining', 'arctic'];

  function el(tag, attrs, text) {
    var e = document.createElement(tag);
    if (attrs) for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text !== undefined) e.textContent = text;
    return e;
  }
  function chip(text, color, strike) {
    var s = el('span', { style: 'display:inline-block;margin:0.15rem 0.3rem 0.15rem 0;padding:0.05rem 0.45rem;' +
      'border:1px solid ' + color + ';border-radius:4px;font-family:var(--font-mono);font-size:0.85rem;color:' +
      (strike ? COL.muted : COL.text) + (strike ? ';text-decoration:line-through' : '') }, text);
    return s;
  }
  function stage(root, n, title) {
    var box = el('div', { style: 'border-left:3px solid ' + COL.accent + ';padding:0.2rem 0 0.35rem 0.7rem;margin:0.6rem 0' });
    box.appendChild(el('div', { style: 'font-size:0.85rem;color:' + COL.muted + ';margin-bottom:0.2rem' },
      n + '. ' + title));
    root.appendChild(box);
    return box;
  }
  function table(head, rows) {
    var t = el('table', { style: 'font-size:0.85rem;border-collapse:collapse;margin-top:0.2rem' });
    var tr = el('tr');
    head.forEach(function (h) { tr.appendChild(el('th', { style: 'text-align:left;padding:0.1rem 0.8rem 0.1rem 0;color:' + COL.muted + ';font-weight:normal' }, h)); });
    t.appendChild(tr);
    rows.forEach(function (r) {
      var row = el('tr');
      r.forEach(function (c) { row.appendChild(el('td', { style: 'padding:0.1rem 0.8rem 0.1rem 0;font-family:var(--font-mono)' }, c)); });
      t.appendChild(row);
    });
    return t;
  }
  function name(d) { return DOCS[d][0]; }

  function render(state) {
    var out = state.out;
    while (out.firstChild) out.removeChild(out.firstChild);
    var r = run(state.input.value);
    var s1 = stage(out, 1, 'Tokenize: lowercase, split on anything not a letter or digit, drop stop words');
    if (!r.tokens.length) s1.appendChild(el('span', { style: 'color:' + COL.muted }, '(no tokens)'));
    r.tokens.forEach(function (t) { s1.appendChild(chip(t, isStop(t) ? COL.grid : COL.blue, isStop(t))); });
    var s2 = stage(out, 2, 'Stem each remaining token (Porter)');
    if (!r.kept.length) s2.appendChild(el('span', { style: 'color:' + COL.muted }, '(nothing left to stem)'));
    r.kept.forEach(function (t, i) {
      s2.appendChild(chip(t === r.stems[i] ? t : t + ' → ' + r.stems[i], COL.blue));
    });
    var s3 = stage(out, 3, 'Look up each term in the inverted index');
    s3.appendChild(table(['term', 'df', 'postings'], r.lookup.map(function (l) {
      return [l.term, String(l.df), l.docs.length ? l.docs.map(name).join(', ') : 'not in the index'];
    })));
    var s4 = stage(out, 4, 'Boolean AND: intersect the postings lists');
    s4.appendChild(el('div', { style: 'font-family:var(--font-mono);font-size:0.85rem' },
      r.terms.length ? (r.and.length ? '{' + r.and.map(name).join(', ') + '}' : '{ } (no document has every term)') : '-'));
    var s5 = stage(out, 5, 'Rank every document with at least one term');
    s5.appendChild(table(['doc', 'TF-IDF', 'BM25F (this site)'], r.scores.map(function (x) {
      return [name(x.doc), x.tfidf.toFixed(3), x.bm25f.toFixed(4)];
    })));
    if (!r.scores.length) s5.appendChild(el('div', { style: 'color:' + COL.muted + ';font-size:0.85rem' }, 'no document matches any term'));
    state.readout.textContent = 'query "' + state.input.value + '": ' + r.terms.length + ' index term' +
      (r.terms.length === 1 ? '' : 's') + ', ' + r.and.length + ' in the AND set, ' + r.scores.length + ' ranked';
  }

  function mount(root) {
    while (root.firstChild) root.removeChild(root.firstChild);
    var controls = el('div', { class: 'demo-controls' });
    var lab = el('label', null, 'Query ');
    var input = el('input', { type: 'text', value: 'arctic climate warming', size: '24', maxlength: '60',
      autocomplete: 'off', spellcheck: 'false', 'aria-label': 'Query' });
    lab.appendChild(input);
    var select = el('select', { 'aria-label': 'Example queries' });
    select.appendChild(el('option', { value: '' }, 'Examples…'));
    EXAMPLES.forEach(function (x) { select.appendChild(el('option', { value: x }, x)); });
    controls.appendChild(lab);
    controls.appendChild(select);
    var docs = el('div', { style: 'font-size:0.85rem' });
    docs.appendChild(el('div', { style: 'color:' + COL.muted }, 'The collection and its index terms:'));
    docs.appendChild(table(['doc', 'index terms'], DOCS.map(function (d, i) {
      return [d[0], INDEX.terms[i].join(' ')];
    })));
    var out = el('div');
    var readout = el('div', { class: 'demo-readout', 'aria-live': 'polite' });
    root.appendChild(controls);
    root.appendChild(docs);
    root.appendChild(out);
    root.appendChild(readout);
    var state = { input: input, out: out, readout: readout };
    input.addEventListener('input', function () { select.value = ''; render(state); });
    select.addEventListener('change', function () {
      if (select.value) { input.value = select.value; render(state); }
    });
    render(state);
    if (location.search.indexOf('demotest') >= 0) {
      EXAMPLES.forEach(function (x) { select.value = x; select.dispatchEvent(new Event('change')); });
      input.value = 'warmer winters';
      input.dispatchEvent(new Event('input'));
    }
  }

  function init() {
    var roots = document.querySelectorAll('.demo[data-demo="pipeline-trace"]');
    for (var i = 0; i < roots.length; i++) mount(roots[i]);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
