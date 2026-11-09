/* Porter stemmer, step by step: the reader types a word and sees its consonant-vowel
   pattern, its measure m, and which rule each step of Porter (1980) considers and fires.
   The algorithm is a line-for-line port of tools/experiments/textproc/porter_trace.py,
   checked against app/porter.py on 251,369 words (tools/experiments/textproc/porter_js_check.js). */
(function () {
  'use strict';

  // ------------------------------------------------------------------ algorithm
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

  // For the Node check in tools/experiments/textproc/porter_js_check.js.
  if (typeof module !== 'undefined' && module.exports) {
    module.exports = { stem: stem, trace: trace, measure: measure, cv: cv };
  }
  if (typeof document === 'undefined') return;

  // ------------------------------------------------------------------ drawing
  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', surface: '#16161e', surface2: '#1e1e2a',
    accent: '#7c8cf8', cons: '#3987e5', vowel: '#d95926', fire: '#199e70', no: '#e66767' };
  var SVGNS = 'http://www.w3.org/2000/svg';
  var EXAMPLES = ['generalizations', 'hopefulness', 'relational', 'conditional', 'hopping', 'filing',
    'replacement', 'cement', 'agreed', 'feed', 'university', 'univers', 'troubles', 'happy', 'sky', 'news'];

  function el(tag, attrs, text) {
    var e = document.createElement(tag);
    if (attrs) for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text !== undefined) e.textContent = text;
    return e;
  }
  function svgEl(tag, attrs, text) {
    var e = document.createElementNS(SVGNS, tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text !== undefined) e.textContent = text;
    return e;
  }

  // The word as letter boxes over its C/V pattern, with each VC pair bracketed.
  function drawPattern(svg, w) {
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    var p = cv(w), n = Math.max(w.length, 1), box = 26, gap = 3, left = 4;
    var width = Math.max(left * 2 + n * (box + gap), 200), height = 92;
    svg.setAttribute('viewBox', '0 0 ' + width + ' ' + height);
    svg.setAttribute('width', String(Math.round(width * 1.4)));
    svg.setAttribute('role', 'img');
    svg.setAttribute('aria-label', 'Letters of ' + w + ' marked C or V, pattern ' + p + ', measure ' + measure(w));
    for (var i = 0; i < w.length; i++) {
      var x = left + i * (box + gap), isC = p.charAt(i) === 'C';
      svg.appendChild(svgEl('rect', { x: x, y: 4, width: box, height: box, rx: 3,
        fill: COL.surface2, stroke: isC ? COL.cons : COL.vowel, 'stroke-width': 1.5 }));
      svg.appendChild(svgEl('text', { x: x + box / 2, y: 22, 'text-anchor': 'middle', 'font-size': 15,
        'font-family': 'monospace', fill: COL.text }, w.charAt(i)));
      svg.appendChild(svgEl('text', { x: x + box / 2, y: 48, 'text-anchor': 'middle', 'font-size': 13,
        'font-family': 'monospace', 'font-weight': 'bold', fill: isC ? COL.cons : COL.vowel }, p.charAt(i)));
    }
    // bracket each VC: from the start of a vowel run to the end of the following consonant run
    var i2 = 0, k = 0;
    while (i2 < p.length && p.charAt(i2) === 'C') i2++;
    while (i2 < p.length) {
      var vs = i2;
      while (i2 < p.length && p.charAt(i2) === 'V') i2++;
      if (i2 >= p.length) break;
      while (i2 < p.length && p.charAt(i2) === 'C') i2++;
      k++;
      var x0 = left + vs * (box + gap) + 2, x1 = left + i2 * (box + gap) - gap - 2;
      svg.appendChild(svgEl('path', { d: 'M' + x0 + ' 56 V62 H' + x1 + ' V56', fill: 'none',
        stroke: COL.accent, 'stroke-width': 1.5 }));
      svg.appendChild(svgEl('text', { x: (x0 + x1) / 2, y: 78, 'text-anchor': 'middle', 'font-size': 12,
        fill: COL.accent }, 'VC ' + k));
    }
  }

  function upper(s) { return s === null ? '' : s.toUpperCase(); }

  function ruleText(r) {
    if (r.suffix === null) return 'no rule matches';
    if (r.step === '5b') return '(' + r.cond + ') LL → L';
    return '(' + r.cond + ') ' + upper(r.suffix) + ' → ' + (r.repl ? upper(r.repl) : '∅');
  }

  function render(state) {
    var w = state.input.value.toLowerCase().replace(/[^a-z]/g, '');
    var t = trace(w);
    drawPattern(state.svg, w || ' ');
    state.readout.textContent = (w || '(empty)') + '   pattern ' + (cv(w) || '-') + '   m = ' + measure(w) +
      '   stem: ' + t.stem;
    var tb = state.tbody;
    while (tb.firstChild) tb.removeChild(tb.firstChild);
    t.steps.forEach(function (r) {
      var tr = el('tr');
      tr.appendChild(el('td', null, r.step));
      tr.appendChild(el('td', { style: 'font-family:monospace;overflow-wrap:anywhere' }, ruleText(r)));
      var stemCell = r.suffix === null ? '' : r.stem + '  (m = ' + r.m + ')';
      tr.appendChild(el('td', { style: 'font-family:monospace;overflow-wrap:anywhere' }, stemCell));
      var res = el('td', { style: 'font-family:monospace;overflow-wrap:anywhere' });
      if (r.suffix === null) {
        res.textContent = r.out;
        res.style.color = COL.muted;
      } else {
        var mark = el('span', { style: 'color:' + (r.fired ? COL.fire : COL.no) }, r.fired ? '✓ ' : '✗ ');
        res.appendChild(mark);
        res.appendChild(document.createTextNode(r.out + (r.note ? '  ' + r.note : '') +
          (r.fired && r.out === r.input ? '  (unchanged)' : '')));
      }
      tr.appendChild(res);
      if (r.suffix === null) tr.style.color = COL.muted;
      tb.appendChild(tr);
    });
  }

  function mount(root) {
    while (root.firstChild) root.removeChild(root.firstChild);
    var controls = el('div', { class: 'demo-controls' });
    var label = el('label', null, 'Word ');
    var input = el('input', { type: 'text', value: 'generalizations', size: '16', maxlength: '30',
      autocomplete: 'off', spellcheck: 'false', 'aria-label': 'Word to stem' });
    label.appendChild(input);
    var select = el('select', { 'aria-label': 'Example words' });
    select.appendChild(el('option', { value: '' }, 'Examples…'));
    EXAMPLES.forEach(function (x) { select.appendChild(el('option', { value: x }, x)); });
    var again = el('button', { type: 'button' }, 'Stem the stem');
    controls.appendChild(label);
    controls.appendChild(select);
    controls.appendChild(again);
    var svg = svgEl('svg', {});
    var readout = el('div', { class: 'demo-readout', 'aria-live': 'polite' });
    var table = el('table', { style: 'width:100%;font-size:0.85rem;margin-top:0.5rem' });
    var thead = el('thead');
    var hr = el('tr');
    ['Step', 'Rule with the longest matching suffix', 'Stem left (m)', 'Result'].forEach(function (h) {
      hr.appendChild(el('th', { style: 'text-align:left' }, h));
    });
    thead.appendChild(hr);
    var tbody = el('tbody');
    table.appendChild(thead);
    table.appendChild(tbody);
    root.appendChild(controls);
    root.appendChild(svg);
    root.appendChild(readout);
    root.appendChild(table);
    var state = { input: input, svg: svg, readout: readout, tbody: tbody };
    input.addEventListener('input', function () { select.value = ''; render(state); });
    select.addEventListener('change', function () {
      if (select.value) { input.value = select.value; render(state); }
    });
    again.addEventListener('click', function () {
      input.value = trace(input.value.toLowerCase().replace(/[^a-z]/g, '')).stem;
      select.value = '';
      render(state);
    });
    render(state);
    if (location.search.indexOf('demotest') >= 0) {
      ['hopping', 'cement', 'relational'].forEach(function (x) {
        select.value = x;
        select.dispatchEvent(new Event('change'));
      });
      input.value = 'university';
      input.dispatchEvent(new Event('input'));
      again.click();
    }
  }

  function init() {
    var roots = document.querySelectorAll('.demo[data-demo="porter-stemmer"]');
    for (var i = 0; i < roots.length; i++) mount(roots[i]);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
