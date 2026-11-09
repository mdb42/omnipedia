/* Steepest-descent hill climbing on 8-queens, as in /wiki/hill-climbing-8-queens-8-puzzle and
   tools/experiments/evolution/hill_climbing_puzzles.py. A state has one queen per column;
   h counts attacking pairs (C(k, 2) for k queens on a row or diagonal). Every empty square
   shows the h the board would have if the queen of that column moved there; the best squares
   are boxed. Step moves to a best neighbor (random among ties); with sideways moves on, a
   best neighbor of equal h is also allowed, up to 100 times in a row. Click or tap a square
   (or focus the board and use the arrow keys and Enter) to move a queen by hand. */
(function () {
  'use strict';

  var N = 8, SIDEWAYS = 100;
  var EXAMPLE = [6, 0, 4, 3, 2, 1, 0, 2];        // the h = 17 board of the article
  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', surface: '#16161e', surface2: '#1e1e2a',
              accent: '#7c8cf8', s: ['#3987e5', '#d95926', '#199e70', '#c98500'] };
  var SVGNS = 'http://www.w3.org/2000/svg';

  /* ---- computation (pure functions) ---- */

  function rng(seed) {             // mulberry32
    var a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      var t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function h(state) {
    var rows = {}, d1 = {}, d2 = {}, total = 0;
    state.forEach(function (r, c) {
      total += (rows[r] || 0) + (d1[r - c] || 0) + (d2[r + c] || 0);   // pairs with earlier queens
      rows[r] = (rows[r] || 0) + 1;
      d1[r - c] = (d1[r - c] || 0) + 1;
      d2[r + c] = (d2[r + c] || 0) + 1;
    });
    return total;
  }

  // grid[r][c] = h after moving the queen of column c to row r; null where it already is.
  function neighborH(state) {
    var grid = [], r, c;
    for (r = 0; r < N; r++) {
      grid.push([]);
      for (c = 0; c < N; c++) {
        if (state[c] === r) { grid[r].push(null); continue; }
        var s = state.slice(); s[c] = r;
        grid[r].push(h(s));
      }
    }
    return grid;
  }

  function bestMoves(state) {
    var g = neighborH(state), best = Infinity, ties = [], r, c;
    for (c = 0; c < N; c++) for (r = 0; r < N; r++) {
      var v = g[r][c];
      if (v === null) continue;
      if (v < best) { best = v; ties = [[c, r]]; } else if (v === best) ties.push([c, r]);
    }
    return { grid: g, best: best, ties: ties };
  }

  // Attacking lines with two or more queens: [{kind, cols}]
  function lines(state) {
    var groups = {};
    state.forEach(function (r, c) {
      [['row', r], ['diag1', r - c], ['diag2', r + c]].forEach(function (k) {
        var key = k[0] + ':' + k[1];
        (groups[key] = groups[key] || { kind: k[0], cols: [] }).cols.push(c);
      });
    });
    return Object.keys(groups).map(function (k) { return groups[k]; })
      .filter(function (g) { return g.cols.length > 1; });
  }

  /* ---- drawing ---- */

  function el(tag, attrs, parent) {
    var e = document.createElementNS(SVGNS, tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function html(tag, attrs, parent, text) {
    var e = document.createElement(tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text) e.textContent = text;
    if (parent) parent.appendChild(e);
    return e;
  }

  function mount(root) {
    while (root.firstChild) root.removeChild(root.firstChild);
    var st = { state: EXAMPLE.slice(), steps: 0, run: 0, sideways: false, status: '', r: rng(42),
               cursor: [0, EXAMPLE[0]], last: null };

    var c1 = html('div', { 'class': 'demo-controls' }, root);
    var bStep = html('button', { type: 'button' }, c1, 'Step');
    var bRun = html('button', { type: 'button' }, c1, 'Run until it stops');
    var bRand = html('button', { type: 'button' }, c1, 'Random board');
    var bEx = html('button', { type: 'button' }, c1, 'Example board');
    var swLab = html('label', {}, c1);
    var sw = html('input', { type: 'checkbox', 'aria-label': 'allow up to 100 sideways moves' }, swLab);
    swLab.appendChild(document.createTextNode(' allow 100 sideways moves'));

    var S = 44, M = 18, W = M + N * S + 4, H = N * S + M + 4;
    var svg = el('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img', tabindex: '0',
                          style: 'max-width: 420px; margin: 0 auto; touch-action: manipulation',
                          'aria-label': 'Chessboard with eight queens; each empty square shows h after moving that column’s queen there' },
                 root);
    var readout = html('div', { 'class': 'demo-readout' }, root);
    readout.setAttribute('aria-live', 'polite');

    function X(c) { return M + c * S; }
    function Y(r) { return (N - 1 - r) * S + 2; }

    function draw() {
      while (svg.firstChild) svg.removeChild(svg.firstChild);
      var bm = bestMoves(st.state), r, c;
      for (r = 0; r < N; r++) for (c = 0; c < N; c++) {
        el('rect', { x: X(c), y: Y(r), width: S, height: S, fill: (r + c) % 2 ? COL.surface2 : COL.surface }, svg);
      }
      el('rect', { x: X(0), y: Y(N - 1), width: N * S, height: N * S, fill: 'none', stroke: COL.muted }, svg);
      for (c = 0; c < N; c++) {
        el('text', { x: X(c) + S / 2, y: H - 3, 'text-anchor': 'middle', fill: COL.muted, 'font-size': 11 }, svg).textContent = c;
        el('text', { x: M - 6, y: Y(c) + S / 2 + 4, 'text-anchor': 'end', fill: COL.muted, 'font-size': 11 }, svg).textContent = c;
      }
      // attack lines
      lines(st.state).forEach(function (g) {
        var col = g.kind === 'row' ? COL.s[1] : g.kind === 'diag1' ? COL.s[0] : COL.s[3];
        var dash = g.kind === 'row' ? '' : g.kind === 'diag1' ? '6 3' : '8 3 2 3';
        var a = g.cols[0], b = g.cols[g.cols.length - 1];
        el('line', { x1: X(a) + S / 2, y1: Y(st.state[a]) + S / 2, x2: X(b) + S / 2, y2: Y(st.state[b]) + S / 2,
                     stroke: col, 'stroke-width': 2.5, 'stroke-dasharray': dash, opacity: 0.8 }, svg);
      });
      for (c = 0; c < N; c++) for (r = 0; r < N; r++) {
        var v = bm.grid[r][c];
        if (v === null) {
          el('text', { x: X(c) + S / 2, y: Y(r) + S / 2 + 9, 'text-anchor': 'middle', fill: COL.text,
                       'font-size': 27 }, svg).textContent = '♛';
        } else {
          var isBest = v === bm.best;
          if (isBest) el('rect', { x: X(c) + 4, y: Y(r) + 4, width: S - 8, height: S - 8, fill: 'none',
                                   stroke: COL.s[2], 'stroke-width': 2 }, svg);
          el('text', { x: X(c) + S / 2, y: Y(r) + S / 2 + 5, 'text-anchor': 'middle',
                       fill: isBest ? COL.s[2] : COL.muted, 'font-size': 14,
                       'font-weight': isBest ? 'bold' : 'normal',
                       // a dark outline keeps the number legible where an attack line crosses it
                       stroke: COL.surface, 'stroke-width': 3, 'paint-order': 'stroke' }, svg).textContent = v;
        }
        var hit = el('rect', { x: X(c), y: Y(r), width: S, height: S, fill: 'transparent', style: 'cursor: pointer' }, svg);
        hit.addEventListener('click', (function (cc, rr) { return function () { place(cc, rr); }; })(c, r));
      }
      if (document.activeElement === svg) {
        el('rect', { x: X(st.cursor[0]) + 1, y: Y(st.cursor[1]) + 1, width: S - 2, height: S - 2, fill: 'none',
                     stroke: COL.accent, 'stroke-width': 2, 'stroke-dasharray': '3 2' }, svg);
      }
      var hv = h(st.state);
      readout.textContent = 'h = ' + hv + '   steps = ' + st.steps + '   best neighbor h = ' + bm.best +
        ' (' + bm.ties.length + ' move' + (bm.ties.length > 1 ? 's' : '') + ')' +
        (st.sideways ? '   consecutive sideways moves = ' + st.run : '') + (st.status ? '   ' + st.status : '');
    }

    // One step of steepest descent. Returns false when the search stops.
    function step() {
      var hv = h(st.state);
      if (hv === 0) { st.status = 'solved'; return false; }
      var bm = bestMoves(st.state);
      if (bm.best > hv) { st.status = 'stuck: strict local minimum'; return false; }
      if (bm.best === hv) {
        if (!st.sideways) { st.status = 'stuck: no strictly better neighbor (plateau)'; return false; }
        if (st.run >= SIDEWAYS) { st.status = 'stopped: sideways budget used'; return false; }
        st.run++;
      } else st.run = 0;
      var m = bm.ties[Math.floor(st.r() * bm.ties.length)];
      st.state[m[0]] = m[1];
      st.steps++;
      st.status = h(st.state) === 0 ? 'solved' : '';
      return true;
    }

    function place(c, r) {
      st.cursor = [c, r];
      if (st.state[c] === r) return;
      st.state[c] = r; st.steps = 0; st.run = 0; st.status = 'moved by hand';
      draw();
    }
    function load(s) { st.state = s.slice(); st.steps = 0; st.run = 0; st.status = ''; st.cursor = [0, s[0]]; draw(); }

    bStep.addEventListener('click', function () { step(); draw(); });
    bRun.addEventListener('click', function () { var k = 0; while (k++ < 1000 && step()) { /* climb */ } draw(); });
    bRand.addEventListener('click', function () {
      var s = []; for (var c = 0; c < N; c++) s.push(Math.floor(st.r() * N));
      load(s);
    });
    bEx.addEventListener('click', function () { load(EXAMPLE); });
    sw.addEventListener('change', function () { st.sideways = sw.checked; st.run = 0; draw(); });
    svg.addEventListener('focus', draw);
    svg.addEventListener('blur', draw);
    svg.addEventListener('keydown', function (e) {
      var c = st.cursor[0], r = st.cursor[1];
      if (e.key === 'ArrowLeft') c = Math.max(0, c - 1);
      else if (e.key === 'ArrowRight') c = Math.min(N - 1, c + 1);
      else if (e.key === 'ArrowUp') r = Math.min(N - 1, r + 1);
      else if (e.key === 'ArrowDown') r = Math.max(0, r - 1);
      else if (e.key === 'Enter' || e.key === ' ') { place(c, r); e.preventDefault(); return; }
      else return;
      e.preventDefault();
      st.cursor = [c, r];
      draw();
    });

    draw();

    if (location.search.indexOf('demotest') >= 0) {
      for (var i = 0; i < 5; i++) step();          // the example: 17, 11, 7, 4, 1, then stuck
      bRand.click();
      sw.checked = true; st.sideways = true;
      bRun.click();
      place(0, 7);
      step();
      draw();
    }
  }

  function init() {
    var roots = document.querySelectorAll('.demo[data-demo="queens-climb"]');
    for (var i = 0; i < roots.length; i++) mount(roots[i]);
  }

  if (typeof document !== 'undefined') {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
    else init();
  }

  if (typeof module !== 'undefined') module.exports = { h: h, neighborH: neighborH, bestMoves: bestMoves, EXAMPLE: EXAMPLE };
})();
