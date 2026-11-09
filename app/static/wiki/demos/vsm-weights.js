/* Vector space model weights and scores on the running example of the Vector Space Model topic.
   Edit the four documents or the query, pick SMART weighting schemes for documents and query,
   and the weight table and scores update. For the default inputs the numbers match
   tools/experiments/vsm/running_example.py (for example ntc.ntc: d1 0.686, d3 0.516). */
(function () {
  'use strict';

  var DEFAULT_DOCS = [
    'car insurance rate',
    'car car car car car best best auto',
    'auto auto auto insurance insurance best',
    'car car car loan loan loan loan rate rate rate best best'
  ];
  var DEFAULT_QUERY = 'best car insurance';
  var DOC_SCHEMES = ['nnn', 'ntn', 'ntc', 'lnc', 'ltc', 'anc', 'bnc'];
  var QUERY_SCHEMES = ['bnn', 'nnn', 'ntn', 'ntc', 'ltc', 'atc', 'btc'];
  var STOP = ['a', 'an', 'and', 'are', 'as', 'at', 'be', 'but', 'by', 'for', 'if', 'in', 'into', 'is', 'it',
              'no', 'not', 'of', 'on', 'or', 'such', 'that', 'the', 'their', 'then', 'there', 'these',
              'they', 'this', 'to', 'was', 'will', 'with'];
  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', surface: '#16161e', surface2: '#1e1e2a',
              accent: '#7c8cf8', bar: '#3987e5' };
  var SVGNS = 'http://www.w3.org/2000/svg';

  /* ---- computation (pure functions) ---- */

  function analyze(text) {
    var words = (text.toLowerCase().match(/[a-z0-9]+/g) || []), out = [];
    words.forEach(function (w) {
      if (STOP.indexOf(w) >= 0) return;
      if (w.length > 3 && w.charAt(w.length - 1) === 's' && w.charAt(w.length - 2) !== 's') w = w.slice(0, -1);
      out.push(w);
    });
    return out;
  }

  function counts(tokens) {
    var c = {};
    tokens.forEach(function (t) { c[t] = (c[t] || 0) + 1; });
    return c;
  }

  function docFreq(term, docs) {
    var n = 0;
    docs.forEach(function (d) { if (d[term] > 0) n++; });
    return n;
  }

  function tfWeight(letter, tf, tfmax) {
    if (tf <= 0) return 0;
    if (letter === 'n') return tf;
    if (letter === 'l') return 1 + Math.log10(tf);
    if (letter === 'a') return 0.5 + 0.5 * tf / tfmax;
    return 1; // 'b'
  }

  function dfWeight(letter, term, docs) {
    if (letter === 'n') return 1;
    var n = docFreq(term, docs), N = docs.length;
    if (n === 0) return 0;
    if (letter === 't') return Math.log10(N / n);
    return n >= N ? 0 : Math.max(0, Math.log10((N - n) / n)); // 'p'
  }

  // Weight vector {term: w} of a bag of counts under a three-letter SMART scheme.
  function weigh(c, scheme, docs) {
    var tfmax = 1, v = {}, t, len = 0;
    for (t in c) tfmax = Math.max(tfmax, c[t]);
    for (t in c) v[t] = tfWeight(scheme[0], c[t], tfmax) * dfWeight(scheme[1], t, docs);
    if (scheme[2] === 'c') {
      for (t in v) len += v[t] * v[t];
      len = Math.sqrt(len);
      if (len > 0) for (t in v) v[t] /= len;
    }
    return v;
  }

  function dot(a, b) {
    var s = 0;
    for (var t in a) if (b[t]) s += a[t] * b[t];
    return s;
  }

  function compute(docTexts, queryText, dScheme, qScheme) {
    var docs = docTexts.map(function (x) { return counts(analyze(x)); });
    var query = counts(analyze(queryText));
    var dv = docs.map(function (d) { return weigh(d, dScheme, docs); });
    var qv = weigh(query, qScheme, docs);
    var terms = {};
    docs.concat([query]).forEach(function (d) { for (var t in d) terms[t] = true; });
    return {
      terms: Object.keys(terms).sort(),
      docVectors: dv,
      queryVector: qv,
      scores: dv.map(function (v) { return dot(v, qv); }),
      df: Object.keys(terms).sort().map(function (t) { return docFreq(t, docs); })
    };
  }

  if (typeof module === 'object' && module.exports) {
    module.exports = { analyze: analyze, weigh: weigh, compute: compute };
  }
  if (typeof document === 'undefined') return;

  /* ---- drawing ---- */

  function el(tag, attrs, text) {
    var e = document.createElement(tag);
    for (var k in (attrs || {})) e.setAttribute(k, attrs[k]);
    if (text !== undefined) e.textContent = text;
    return e;
  }

  function svgEl(tag, attrs, text) {
    var e = document.createElementNS(SVGNS, tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text !== undefined) e.textContent = text;
    return e;
  }

  function fmt(x) {
    if (Math.abs(x) < 5e-13) return '0';
    return x.toFixed(3);
  }

  function mount(root) {
    while (root.firstChild) root.removeChild(root.firstChild);
    var names = ['d1', 'd2', 'd3', 'd4'];
    var inputs = [];

    var texts = el('div', { 'class': 'demo-controls', style: 'display:grid;grid-template-columns:auto 1fr;gap:4px 8px;align-items:center' });
    names.concat(['query']).forEach(function (n, i) {
      var id = 'vsmw-' + Math.random().toString(36).slice(2) + '-' + n;
      texts.appendChild(el('label', { 'for': id }, n));
      var inp = el('input', { type: 'text', id: id, spellcheck: 'false', style: 'width:100%;min-width:0;box-sizing:border-box' });
      inp.value = i < 4 ? DEFAULT_DOCS[i] : DEFAULT_QUERY;
      texts.appendChild(inp);
      inputs.push(inp);
    });
    root.appendChild(texts);

    var ctl = el('div', { 'class': 'demo-controls' });
    function select(label, opts, value) {
      var id = 'vsmw-' + Math.random().toString(36).slice(2);
      var lab = el('label', { 'for': id }, label + ' ');
      var s = el('select', { id: id });
      opts.forEach(function (o) {
        var op = el('option', { value: o }, o);
        if (o === value) op.selected = true;
        s.appendChild(op);
      });
      lab.appendChild(s);
      ctl.appendChild(lab);
      return s;
    }
    var dSel = select('documents', DOC_SCHEMES, 'ntc');
    var qSel = select('query', QUERY_SCHEMES, 'ntc');
    var reset = el('button', { type: 'button' }, 'Reset example');
    ctl.appendChild(reset);
    root.appendChild(ctl);

    var svg = svgEl('svg', { viewBox: '0 0 300 130', width: '100%', role: 'img',
                             'aria-label': 'Documents ranked by score', style: 'max-width:420px;display:block' });
    root.appendChild(svg);
    var readout = el('div', { 'class': 'demo-readout', 'aria-live': 'polite' });
    root.appendChild(readout);
    var tableWrap = el('div', { style: 'overflow-x:auto' });
    root.appendChild(tableWrap);

    function render() {
      var r = compute(inputs.slice(0, 4).map(function (x) { return x.value; }), inputs[4].value, dSel.value, qSel.value);
      var order = [0, 1, 2, 3].sort(function (a, b) { return (r.scores[b] - r.scores[a]) || (a - b); });
      var max = Math.max.apply(null, r.scores.concat([1e-9]));
      if (dSel.value[2] === 'c' && qSel.value[2] === 'c') max = Math.max(max, 1);
      while (svg.firstChild) svg.removeChild(svg.firstChild);
      order.forEach(function (i, row) {
        var y = 8 + row * 30, w = 200 * r.scores[i] / max;
        svg.appendChild(svgEl('text', { x: 2, y: y + 17, fill: COL.text, 'font-size': 16 }, (row + 1) + '. ' + names[i]));
        svg.appendChild(svgEl('rect', { x: 50, y: y, width: 200, height: 24, fill: COL.surface2, stroke: COL.grid }));
        svg.appendChild(svgEl('rect', { x: 50, y: y, width: Math.max(0, w), height: 24, fill: COL.bar }));
        svg.appendChild(svgEl('text', { x: 256, y: y + 17, fill: COL.text, 'font-size': 16 }, fmt(r.scores[i])));
      });
      readout.textContent = 'Scheme ' + dSel.value + '.' + qSel.value + (dSel.value[2] === 'c' && qSel.value[2] === 'c'
        ? ' (scores are cosines). ' : ' (scores are dot products; with c on both sides they would be cosines). ') +
        'Ranking: ' + order.map(function (i) { return names[i] + ' ' + fmt(r.scores[i]); }).join(', ') + '.';

      while (tableWrap.firstChild) tableWrap.removeChild(tableWrap.firstChild);
      var tb = el('table', { style: 'border-collapse:collapse;font-size:13px;margin-top:6px' });
      var head = el('tr');
      ['term', 'df', 'd1', 'd2', 'd3', 'd4', 'q'].forEach(function (h) {
        head.appendChild(el('th', { style: 'text-align:right;padding:2px 8px;border-bottom:1px solid ' + COL.grid }, h));
      });
      tb.appendChild(head);
      r.terms.forEach(function (t, k) {
        var tr = el('tr');
        tr.appendChild(el('td', { style: 'text-align:right;padding:2px 8px' }, t));
        tr.appendChild(el('td', { style: 'text-align:right;padding:2px 8px;color:' + COL.muted }, String(r.df[k])));
        r.docVectors.concat([r.queryVector]).forEach(function (v) {
          var x = v[t] || 0;
          tr.appendChild(el('td', { style: 'text-align:right;padding:2px 8px;font-variant-numeric:tabular-nums;color:' +
            (x ? COL.text : COL.muted) }, fmt(x)));
        });
        tb.appendChild(tr);
      });
      tableWrap.appendChild(tb);
    }

    inputs.forEach(function (x) { x.addEventListener('input', render); });
    dSel.addEventListener('change', render);
    qSel.addEventListener('change', render);
    reset.addEventListener('click', function () {
      inputs.forEach(function (x, i) { x.value = i < 4 ? DEFAULT_DOCS[i] : DEFAULT_QUERY; });
      dSel.value = 'ntc';
      qSel.value = 'ntc';
      render();
    });
    render();

    if (location.search.indexOf('demotest') >= 0) {
      dSel.value = 'lnc'; dSel.dispatchEvent(new Event('change'));
      qSel.value = 'ltc'; qSel.dispatchEvent(new Event('change'));
      reset.click();
      inputs[4].value = 'auto insurance rates';
      inputs[4].dispatchEvent(new Event('input'));
      dSel.value = 'lnc'; dSel.dispatchEvent(new Event('change'));
      qSel.value = 'ltc'; qSel.dispatchEvent(new Event('change'));
    }
  }

  function init() {
    var nodes = document.querySelectorAll('.demo[data-demo="vsm-weights"]');
    for (var i = 0; i < nodes.length; i++) mount(nodes[i]);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
