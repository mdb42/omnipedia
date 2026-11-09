/* Edit distance by dynamic programming, filled one cell at a time, for /wiki/spelling-correction.
   Levenshtein, or restricted Damerau-Levenshtein (optimal string alignment) when transpositions
   are allowed. The tables match tools/experiments/indexing/spelling.py (kitten/sitting = 3,
   retreival/retrieval = 2, or 1 with transpositions). */
(function () {
  'use strict';

  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', surface: '#16161e', surface2: '#1e1e2a',
              accent: '#7c8cf8', cur: '#d95926', nb: '#3987e5', path: '#2b3a66' };
  var PRESETS = [['kitten', 'sitting'], ['retreival', 'retrieval'], ['bord', 'board'], ['exprot', 'export'],
                 ['ca', 'abc']];
  var MAXLEN = 12;

  /* ---- computation ---- */

  function table(a, b, transpose) {
    var D = [], i, j;
    for (i = 0; i <= a.length; i++) { D.push([]); for (j = 0; j <= b.length; j++) D[i].push(null); }
    return D;
  }

  // Value of cell (i, j) given the cells above and to the left, with the reasons.
  function cell(D, a, b, i, j, transpose) {
    if (i === 0) return { v: j, why: 'first row: ' + j + ' insertion' + (j === 1 ? '' : 's') };
    if (j === 0) return { v: i, why: 'first column: ' + i + ' deletion' + (i === 1 ? '' : 's') };
    var cost = a[i - 1] === b[j - 1] ? 0 : 1;
    var del = D[i - 1][j] + 1, ins = D[i][j - 1] + 1, sub = D[i - 1][j - 1] + cost;
    var v = Math.min(del, ins, sub);
    var why = 'min(above ' + D[i - 1][j] + '+1, left ' + D[i][j - 1] + '+1, diagonal ' + D[i - 1][j - 1] +
              '+' + cost + (cost ? ' (' + a[i - 1] + '≠' + b[j - 1] + ')' : ' (' + a[i - 1] + '=' + b[j - 1] + ')') + ')';
    var swap = transpose && i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1];
    if (swap) {
      var t = D[i - 2][j - 2] + 1;
      why += ', swap ' + a[i - 2] + a[i - 1] + '→' + b[j - 2] + b[j - 1] + ' ' + D[i - 2][j - 2] + '+1';
      v = Math.min(v, t);
    }
    return { v: v, why: why + ' = ' + v, swap: swap };
  }

  function fillAll(a, b, transpose) {
    var D = table(a, b);
    for (var i = 0; i <= a.length; i++) for (var j = 0; j <= b.length; j++) D[i][j] = cell(D, a, b, i, j, transpose).v;
    return D;
  }

  // Cells of one optimal path from the bottom-right corner back to (0, 0).
  function backtrace(D, a, b, transpose) {
    var i = a.length, j = b.length, cells = [[i, j]];
    while (i > 0 || j > 0) {
      if (transpose && i > 1 && j > 1 && a[i - 1] === b[j - 2] && a[i - 2] === b[j - 1] && D[i][j] === D[i - 2][j - 2] + 1) {
        i -= 2; j -= 2;
      } else if (i > 0 && j > 0 && D[i][j] === D[i - 1][j - 1] + (a[i - 1] === b[j - 1] ? 0 : 1)) {
        i--; j--;
      } else if (i > 0 && D[i][j] === D[i - 1][j] + 1) {
        i--;
      } else {
        j--;
      }
      cells.push([i, j]);
    }
    return cells;
  }

  if (typeof module !== 'undefined' && module.exports) { module.exports = { fillAll: fillAll, backtrace: backtrace }; }
  if (typeof document === 'undefined') return;

  /* ---- drawing ---- */

  var NS = 'http://www.w3.org/2000/svg';
  function el(tag, attrs, text) {
    var e = document.createElement(tag);
    if (attrs) for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text !== undefined) e.textContent = text;
    return e;
  }
  function sv(tag, attrs, text) {
    var e = document.createElementNS(NS, tag);
    if (attrs) for (var k in attrs) if (attrs[k] !== null) e.setAttribute(k, attrs[k]);
    if (text !== undefined) e.textContent = text;
    return e;
  }
  function clean(s) { return s.toLowerCase().replace(/[^a-z]/g, '').slice(0, MAXLEN); }

  function mount(root) {
    while (root.firstChild) root.removeChild(root.firstChild);
    var st = { a: 'kitten', b: 'sitting', transpose: false, D: null, k: 0 };

    var controls = el('div', { 'class': 'demo-controls' });
    var preset = el('select', { 'aria-label': 'Example pair' });
    PRESETS.forEach(function (p, idx) { preset.appendChild(el('option', { value: idx }, p[0] + ' → ' + p[1])); });
    var inA = el('input', { type: 'text', value: st.a, size: 10, maxlength: MAXLEN, 'aria-label': 'Typed string (rows)' });
    var inB = el('input', { type: 'text', value: st.b, size: 10, maxlength: MAXLEN, 'aria-label': 'Dictionary word (columns)' });
    var mode = el('select', { 'aria-label': 'Distance' });
    mode.appendChild(el('option', { value: '0' }, 'Levenshtein'));
    mode.appendChild(el('option', { value: '1' }, 'with transpositions'));
    var bStep = el('button', { type: 'button' }, 'Step');
    var bRow = el('button', { type: 'button' }, 'Fill row');
    var bAll = el('button', { type: 'button' }, 'Fill all');
    var bReset = el('button', { type: 'button' }, 'Reset');
    [preset, inA, inB, mode, bStep, bRow, bAll, bReset].forEach(function (c) { controls.appendChild(c); });
    var svgHolder = el('div');
    var readout = el('div', { 'class': 'demo-readout', 'aria-live': 'polite' });
    root.appendChild(controls);
    root.appendChild(svgHolder);
    root.appendChild(readout);

    function total() { return (st.a.length + 1) * (st.b.length + 1); }
    function pos(k) { var m = st.b.length + 1; return [Math.floor(k / m), k % m]; }

    function reset() {
      st.a = clean(inA.value) || 'a';
      st.b = clean(inB.value) || 'a';
      inA.value = st.a; inB.value = st.b;
      st.transpose = mode.value === '1';
      st.D = table(st.a, st.b);
      st.k = 0;
      st.last = null;
      render();
    }

    function step() {
      if (st.k >= total()) return;
      var p = pos(st.k), r = cell(st.D, st.a, st.b, p[0], p[1], st.transpose);
      st.D[p[0]][p[1]] = r.v;
      st.last = { i: p[0], j: p[1], why: r.why, swap: r.swap };
      st.k++;
    }

    function render() {
      var a = st.a, b = st.b, n = a.length + 1, m = b.length + 1, cs = 30, ox = 30, oy = 30;
      var W = ox + m * cs + 4, H = oy + n * cs + 4;
      var svg = sv('svg', { viewBox: '0 0 ' + W + ' ' + H, width: W, role: 'img',
                            'aria-label': 'Edit distance table for ' + a + ' and ' + b });
      svg.style.width = Math.min(W * 1.25, 560) + 'px';
      var done = st.k >= total();
      var path = {};
      if (done) backtrace(st.D, a, b, st.transpose).forEach(function (c) { path[c[0] + ',' + c[1]] = true; });
      var L = st.last, nb = {};
      if (L && !done && L.i > 0 && L.j > 0) {
        nb[(L.i - 1) + ',' + L.j] = 1; nb[L.i + ',' + (L.j - 1)] = 1; nb[(L.i - 1) + ',' + (L.j - 1)] = 1;
        if (L.swap) nb[(L.i - 2) + ',' + (L.j - 2)] = 1;
      }
      for (var j = 0; j < m; j++) {
        svg.appendChild(sv('text', { x: ox + j * cs + cs / 2, y: oy - 10, 'text-anchor': 'middle', fill: COL.text,
                                     'font-size': 14, 'font-family': 'monospace' }, j ? b[j - 1] : '∅'));
      }
      for (var i = 0; i < n; i++) {
        svg.appendChild(sv('text', { x: ox - 12, y: oy + i * cs + cs / 2 + 5, 'text-anchor': 'middle', fill: COL.text,
                                     'font-size': 14, 'font-family': 'monospace' }, i ? a[i - 1] : '∅'));
        for (j = 0; j < m; j++) {
          var key = i + ',' + j, v = st.D[i][j];
          var isCur = L && !done && L.i === i && L.j === j;
          var fill = path[key] ? COL.path : COL.surface2;
          var stroke = isCur ? COL.cur : (nb[key] ? COL.nb : COL.grid);
          svg.appendChild(sv('rect', { x: ox + j * cs + 1, y: oy + i * cs + 1, width: cs - 2, height: cs - 2,
                                       fill: fill, stroke: stroke, 'stroke-width': (isCur || nb[key]) ? 2.5 : 1,
                                       'stroke-dasharray': nb[key] && L.swap && i === L.i - 2 ? '4 3' : null }));
          if (v !== null) {
            svg.appendChild(sv('text', { x: ox + j * cs + cs / 2, y: oy + i * cs + cs / 2 + 5, 'text-anchor': 'middle',
                                         fill: path[key] || isCur ? COL.text : COL.muted, 'font-size': 13,
                                         'font-weight': path[key] || isCur ? 'bold' : 'normal' }, String(v)));
          }
        }
      }
      while (svgHolder.firstChild) svgHolder.removeChild(svgHolder.firstChild);
      svgHolder.appendChild(svg);
      var msg;
      if (done) {
        msg = 'Distance(' + a + ', ' + b + ') = ' + st.D[n - 1][m - 1] + '. Shaded: one optimal path (backtrace).';
      } else if (L) {
        msg = 'Cell (' + L.i + ', ' + L.j + '): ' + L.why + '.  ' + st.k + ' of ' + total() + ' cells filled.';
      } else {
        msg = 'Press Step to fill the table one cell at a time, row by row. Rows: ' + a + '; columns: ' + b + '.';
      }
      readout.textContent = msg;
    }

    preset.addEventListener('change', function () {
      var p = PRESETS[+preset.value];
      inA.value = p[0]; inB.value = p[1];
      reset();
    });
    inA.addEventListener('change', reset);
    inB.addEventListener('change', reset);
    mode.addEventListener('change', reset);
    bStep.addEventListener('click', function () { step(); render(); });
    bRow.addEventListener('click', function () {
      if (st.k >= total()) return;
      var row = pos(st.k)[0];
      while (st.k < total() && pos(st.k)[0] === row) step();
      render();
    });
    bAll.addEventListener('click', function () { while (st.k < total()) step(); render(); });
    bReset.addEventListener('click', reset);
    reset();

    if (/demotest/.test(location.search)) {
      preset.value = '1';
      preset.dispatchEvent(new Event('change'));
      mode.value = '1';
      mode.dispatchEvent(new Event('change'));
      for (var s = 0; s < 66; s++) bStep.click();   // stops at row 6, column 5, just before the swap cell
      bRow.click();
      var shown = readout.textContent;
      bAll.click();
      if (st.D[st.a.length][st.b.length] !== 1) throw new Error('edit-distance demo: expected 1, got ' + st.D[st.a.length][st.b.length]);
      if (fillAll('kitten', 'sitting', false)[6][7] !== 3) throw new Error('edit-distance demo: kitten/sitting should be 3');
      if (!/= 1/.test(readout.textContent)) throw new Error('edit-distance demo: readout ' + readout.textContent + ' / ' + shown);
    }
  }

  function init() {
    var roots = document.querySelectorAll('.demo[data-demo="edit-distance"]');
    for (var r = 0; r < roots.length; r++) mount(roots[r]);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
