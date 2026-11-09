/* Ranking measures: mark each result's relevance grade and watch precision and recall at k,
   average precision, R-precision, reciprocal rank, nDCG and the precision-recall curve change.
   Definitions as in Manning, Raghavan, and Schuetze (2008, ch. 8) and the wiki articles; the
   numbers match tools/experiments/eval_measures/worked_examples.py for the same inputs. */
(function () {
  'use strict';
  var NS = 'http://www.w3.org/2000/svg';
  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', s1: '#16161e', s2: '#1e1e2a',
    accent: '#7c8cf8', blue: '#3987e5', orange: '#d95926', aqua: '#199e70', yellow: '#c98500' };
  var GRADE_FILL = ['#16161e', '#1c4f86', '#2a78d6', '#86b6ef'];
  var GRADE_TEXT = ['#8b949e', '#c9d1d9', '#ffffff', '#0f0f13'];

  function pad(a, n) { a = a.slice(0, n); while (a.length < n) a.push(0); return a; }
  var PRESETS = {
    q1: { name: 'Query 1 (ranked-results article)', grades: [1, 0, 1, 0, 0, 1, 0, 0, 1, 0], missing: 1, missingGrade: 1, k: 5 },
    q2: { name: 'Query 2 (MAP article)', grades: [0, 1, 0, 0, 1, 0, 0, 1, 0, 0], missing: 0, missingGrade: 1, k: 5 },
    graded: { name: 'Graded example (nDCG article)', grades: [3, 2, 3, 0, 1, 2, 0, 0, 0, 0], missing: 0, missingGrade: 1, k: 6 },
    blank: { name: 'All nonrelevant', grades: [0, 0, 0, 0, 0, 0, 0, 0, 0, 0], missing: 3, missingGrade: 1, k: 10 }
  };

  /* ---- pure computation ---- */
  function compute(grades, missing, missingGrade, k, exponential) {
    var n = grades.length, hits = 0, pts = [], apSum = 0, rr = 0;
    var Rtot = missing;
    grades.forEach(function (g) { if (g > 0) Rtot++; });
    for (var i = 0; i < n; i++) {
      var rel = grades[i] > 0;
      if (rel) { hits++; apSum += hits / (i + 1); if (!rr) rr = 1 / (i + 1); }
      pts.push({ k: i + 1, rel: rel, p: hits / (i + 1), r: Rtot ? hits / Rtot : 0 });
    }
    var gain = exponential ? function (g) { return Math.pow(2, g) - 1; } : function (g) { return g; };
    function dcg(list, cut) {
      var s = 0;
      for (var j = 0; j < Math.min(cut, list.length); j++) s += gain(list[j]) / (Math.log(j + 2) / Math.LN2);
      return s;
    }
    var pool = grades.slice();
    for (var m = 0; m < missing; m++) pool.push(missingGrade);
    pool.sort(function (a, b) { return b - a; });
    var idcg = dcg(pool, k);
    var hk = 0;
    for (var q = 0; q < k; q++) if (grades[q] > 0) hk++;
    var rprecHits = 0;
    for (var t = 0; t < Math.min(Rtot, n); t++) if (grades[t] > 0) rprecHits++;
    function interp(level) {
      var best = 0;
      pts.forEach(function (pt) { if (pt.r >= level - 1e-12 && pt.p > best) best = pt.p; });
      return best;
    }
    var eleven = [];
    for (var L = 0; L <= 10; L++) eleven.push(interp(L / 10));
    return {
      R: Rtot, pts: pts, interp: interp, eleven: eleven,
      pk: hk / k, rk: Rtot ? hk / Rtot : 0,
      ap: Rtot ? apSum / Rtot : 0,
      rprec: Rtot ? rprecHits / Rtot : 0,
      rr: rr,
      ndcg: idcg > 0 ? dcg(grades, k) / idcg : 0,
      dcg: dcg(grades, k), idcg: idcg,
      elevenMean: eleven.reduce(function (a, b) { return a + b; }, 0) / 11
    };
  }

  function el(tag, attrs, text) {
    var e = document.createElementNS(NS, tag);
    for (var a in attrs) e.setAttribute(a, attrs[a]);
    if (text !== undefined) e.textContent = text;
    return e;
  }
  function h(tag, attrs, text) {
    var e = document.createElement(tag);
    for (var a in attrs) e.setAttribute(a, attrs[a]);
    if (text !== undefined) e.textContent = text;
    return e;
  }
  function f3(x) { return x.toFixed(3); }

  function mount(root) {
    while (root.firstChild) root.removeChild(root.firstChild);
    var st = { grades: PRESETS.q1.grades.slice(), missing: 1, missingGrade: 1, k: 5, exp: false };

    var ctl = h('div', { class: 'demo-controls' });
    var preSel = h('select', { 'aria-label': 'Preset ranking' });
    Object.keys(PRESETS).forEach(function (key) { preSel.appendChild(h('option', { value: key }, PRESETS[key].name)); });
    var lenSel = h('select', { 'aria-label': 'Number of results' });
    [10, 20].forEach(function (n) { lenSel.appendChild(h('option', { value: n }, n + ' results')); });
    var gainSel = h('select', { 'aria-label': 'nDCG gain' });
    gainSel.appendChild(h('option', { value: 'lin' }, 'gain = grade'));
    gainSel.appendChild(h('option', { value: 'exp' }, 'gain = 2^grade − 1'));
    ctl.appendChild(preSel); ctl.appendChild(lenSel); ctl.appendChild(gainSel);
    var ctl2 = h('div', { class: 'demo-controls' });
    var kLab = h('label', {}, 'cutoff k ');
    var kIn = h('input', { type: 'range', min: 1, max: 10, step: 1, value: 5, 'aria-label': 'Cutoff k' });
    var kOut = h('span', {}, '5');
    kLab.appendChild(kIn); kLab.appendChild(kOut);
    var mLab = h('label', {}, 'relevant documents not retrieved ');
    var mIn = h('input', { type: 'range', min: 0, max: 10, step: 1, value: 1, 'aria-label': 'Relevant documents not retrieved' });
    var mOut = h('span', {}, '1');
    mLab.appendChild(mIn); mLab.appendChild(mOut);
    var mgSel = h('select', { 'aria-label': 'Grade of the documents not retrieved' });
    [1, 2, 3].forEach(function (g) { mgSel.appendChild(h('option', { value: g }, 'their grade ' + g)); });
    ctl2.appendChild(kLab); ctl2.appendChild(mLab); ctl2.appendChild(mgSel);
    root.appendChild(ctl); root.appendChild(ctl2);

    var hint = h('div', { class: 'demo-readout' }, 'Click a result to cycle its grade 0 → 1 → 2 → 3 → 0. Grades above 0 count as relevant for precision, recall, AP and RR.');
    root.appendChild(hint);
    var row = h('div', { style: 'display:flex;flex-wrap:wrap;gap:4px;margin:0.6rem 0;' });
    root.appendChild(row);

    var svg = el('svg', { viewBox: '0 0 520 300', role: 'img', 'aria-label': 'Precision-recall curve' });
    root.appendChild(svg);
    var readout = h('div', { class: 'demo-readout' });
    var readout2 = h('div', { class: 'demo-readout' });
    root.appendChild(readout); root.appendChild(readout2);

    function drawRow(res) {
      while (row.firstChild) row.removeChild(row.firstChild);
      st.grades.forEach(function (g, i) {
        var b = h('button', { type: 'button', 'aria-label': 'Rank ' + (i + 1) + ', grade ' + g + '. Change grade.',
          style: 'width:2.6rem;padding:0.2rem 0;text-align:center;line-height:1.15;background:' + GRADE_FILL[g] +
            ';color:' + GRADE_TEXT[g] + ';' + (i < st.k ? 'outline:2px solid ' + COL.accent + ';outline-offset:-2px;' : '') });
        b.appendChild(h('div', { style: 'font-size:0.7rem;opacity:0.85' }, '#' + (i + 1)));
        b.appendChild(h('div', { style: 'font-size:1rem;font-weight:600' }, String(g)));
        b.addEventListener('click', function () { st.grades[i] = (st.grades[i] + 1) % 4; render(); });
        row.appendChild(b);
      });
    }

    function drawPlot(res) {
      while (svg.firstChild) svg.removeChild(svg.firstChild);
      // a narrower drawing on phones, so the 12-13 px labels are not scaled down to unreadable size
      var VW = root.clientWidth && root.clientWidth < 480 ? 300 : 520;
      svg.setAttribute('viewBox', '0 0 ' + VW + ' 300');
      var x0 = 52, y0 = 20, w = VW - 80, ht = 230;
      function X(r) { return x0 + r * w; }
      function Y(p) { return y0 + (1 - p) * ht; }
      for (var t = 0; t <= 10; t += 2) {
        var v = t / 10;
        svg.appendChild(el('line', { x1: X(v), y1: Y(0), x2: X(v), y2: Y(1), stroke: COL.grid }));
        svg.appendChild(el('line', { x1: X(0), y1: Y(v), x2: X(1), y2: Y(v), stroke: COL.grid }));
        svg.appendChild(el('text', { x: X(v), y: Y(0) + 16, fill: COL.text, 'font-size': 12, 'text-anchor': 'middle' }, v.toFixed(1)));
        svg.appendChild(el('text', { x: X(0) - 6, y: Y(v) + 4, fill: COL.text, 'font-size': 12, 'text-anchor': 'end' }, v.toFixed(1)));
      }
      svg.appendChild(el('text', { x: X(0.5), y: Y(0) + 36, fill: COL.text, 'font-size': 13, 'text-anchor': 'middle' }, 'recall'));
      var yl = el('text', { x: 14, y: Y(0.5), fill: COL.text, 'font-size': 13, 'text-anchor': 'middle', transform: 'rotate(-90 14 ' + Y(0.5) + ')' }, 'precision');
      svg.appendChild(yl);
      if (!res.R) {
        svg.appendChild(el('text', { x: X(0.5), y: Y(0.5), fill: COL.muted, 'font-size': 13, 'text-anchor': 'middle' }, 'no relevant documents: recall undefined'));
        return;
      }
      // interpolated step function
      var d = '', N = 400;
      for (var s = 0; s <= N; s++) {
        var r = s / N, p = res.interp(r);
        d += (s ? 'L' : 'M') + X(r).toFixed(1) + ' ' + Y(p).toFixed(1);
      }
      svg.appendChild(el('path', { d: d, fill: 'none', stroke: COL.orange, 'stroke-width': 2.2, 'stroke-dasharray': '6 4' }));
      res.eleven.forEach(function (p, i) {
        svg.appendChild(el('rect', { x: X(i / 10) - 4, y: Y(p) - 4, width: 8, height: 8, fill: '#0f0f13', stroke: COL.orange, 'stroke-width': 1.6 }));
      });
      // raw points in rank order
      var pd = '';
      res.pts.forEach(function (pt, i) { pd += (i ? 'L' : 'M') + X(pt.r).toFixed(1) + ' ' + Y(pt.p).toFixed(1); });
      svg.appendChild(el('path', { d: pd, fill: 'none', stroke: COL.blue, 'stroke-width': 1.4 }));
      res.pts.forEach(function (pt) {
        var c = el('circle', { cx: X(pt.r), cy: Y(pt.p), r: pt.k === st.k ? 6 : 3.5,
          fill: pt.k === st.k ? COL.yellow : COL.blue, stroke: '#0f0f13', 'stroke-width': 1 });
        svg.appendChild(c);
      });
      svg.appendChild(el('text', { x: X(1), y: Y(1) - 6, fill: COL.orange, 'font-size': 12, 'text-anchor': 'end' }, 'dashed: interpolated; squares: 11 levels'));
      svg.appendChild(el('text', { x: X(1), y: Y(0.9) + 2, fill: COL.yellow, 'font-size': 12, 'text-anchor': 'end' }, 'large dot: rank k = ' + st.k));
    }

    function render() {
      kIn.max = st.grades.length;
      if (st.k > st.grades.length) st.k = st.grades.length;
      kIn.value = st.k; kOut.textContent = st.k;
      mIn.value = st.missing; mOut.textContent = st.missing;
      mgSel.value = String(st.missingGrade);
      gainSel.value = st.exp ? 'exp' : 'lin';
      lenSel.value = String(st.grades.length);
      var res = compute(st.grades, st.missing, st.missingGrade, st.k, st.exp);
      drawRow(res); drawPlot(res);
      readout.textContent = 'R = ' + res.R + ' relevant · P@' + st.k + ' ' + f3(res.pk) + ' · R@' + st.k + ' ' + f3(res.rk) +
        ' · AP ' + f3(res.ap) + ' · R-precision ' + f3(res.rprec) + ' · RR ' + f3(res.rr);
      readout2.textContent = 'nDCG@' + st.k + ' ' + f3(res.ndcg) + ' (DCG ' + res.dcg.toFixed(3) + ' / IDCG ' + res.idcg.toFixed(3) +
        ') · 11-point average ' + f3(res.elevenMean);
      root._last = res;
    }

    preSel.addEventListener('change', function () {
      var p = PRESETS[preSel.value];
      st.grades = pad(p.grades, st.grades.length); st.missing = p.missing; st.missingGrade = p.missingGrade; st.k = p.k;
      render();
    });
    lenSel.addEventListener('change', function () { st.grades = pad(st.grades, +lenSel.value); render(); });
    gainSel.addEventListener('change', function () { st.exp = gainSel.value === 'exp'; render(); });
    kIn.addEventListener('input', function () { st.k = +kIn.value; render(); });
    mIn.addEventListener('input', function () { st.missing = +mIn.value; render(); });
    mgSel.addEventListener('change', function () { st.missingGrade = +mgSel.value; render(); });
    render();
    var lastW = root.clientWidth;
    window.addEventListener('resize', function () {
      if (root.clientWidth !== lastW) { lastW = root.clientWidth; render(); }
    });

    if (/demotest/.test(location.search)) {
      // the articles' numbers for the same inputs
      var checks = [
        ['q1', 5, false, { pk: 0.4, rk: 0.4, ap: 0.522, rprec: 0.4, rr: 1, ndcg: 0.509, elevenMean: 0.566 }],
        ['q2', 5, false, { ap: 0.425, rr: 0.5, ndcg: 0.478, rk: 0.667 }],
        ['graded', 6, false, { ndcg: 0.961 }],
        ['graded', 6, true, { ndcg: 0.949 }]
      ];
      checks.forEach(function (c) {
        var p = PRESETS[c[0]], res = compute(p.grades, p.missing, p.missingGrade, c[1], c[2]);
        Object.keys(c[3]).forEach(function (key) {
          if (Math.abs(res[key] - c[3][key]) > 5e-4) console.error('ranking-measures mismatch', c[0], key, res[key], c[3][key]);
        });
      });
      lenSel.value = '20'; lenSel.dispatchEvent(new Event('change'));
      preSel.value = 'graded'; preSel.dispatchEvent(new Event('change'));
      gainSel.value = 'exp'; gainSel.dispatchEvent(new Event('change'));
      row.children[3].click(); row.children[12].click();
      mIn.value = 2; mIn.dispatchEvent(new Event('input'));
      kIn.value = 8; kIn.dispatchEvent(new Event('input'));
    }
  }

  function init() {
    var roots = document.querySelectorAll('.demo[data-demo="ranking-measures"]');
    for (var k = 0; k < roots.length; k++) mount(roots[k]);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
