/* K-means stepped one half-iteration at a time: assignment, then update. Points can be dragged,
   and a click on empty space adds a point. Same algorithm and tie rule as
   tools/experiments/clustering/lloyd_worked.py: with the article's six points A-F, K = 2 and
   seeds A and B, RSS goes 74.50, 20.70, 11.19, 7.875, and K-means stops at {A, B}, {C, D, E, F}.
   With seeds D and E it stops instead at {A, B, C}, {D, E, F} with RSS 10.67. */
(function () {
  'use strict';
  var NS = 'http://www.w3.org/2000/svg';
  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', s1: '#16161e', s2: '#1e1e2a', accent: '#7c8cf8' };
  var SERIES = ['#3987e5', '#d95926', '#199e70', '#c98500', '#d55181'];
  var SIX = [['A', 1, 1], ['B', 1.5, 2], ['C', 3, 4], ['D', 5, 7], ['E', 3.5, 5], ['F', 4.5, 5]];
  var XMAX = 10, YMAX = 8;

  /* ---- pure computation ---- */
  function rng(seed) {            // mulberry32
    var a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      var t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function d2(p, q) { var dx = p[0] - q[0], dy = p[1] - q[1]; return dx * dx + dy * dy; }
  function presetPoints(name) {
    if (name === 'six') return SIX.map(function (r) { return { id: r[0], v: [r[1], r[2]] }; });
    if (name === 'rect') return [['P1', 1, 3], ['P2', 1, 5], ['P3', 7, 3], ['P4', 7, 5]]
      .map(function (r) { return { id: r[0], v: [r[1], r[2]] }; });
    // three blobs of different sizes, fixed seed
    var r = rng(7), pts = [], centers = [[2.2, 2], [7.5, 2.5], [5, 6.3]], counts = [12, 8, 10], k = 0;
    centers.forEach(function (c, ci) {
      for (var i = 0; i < counts[ci]; i++) {
        var u = Math.max(r(), 1e-9), w = r();
        var rad = Math.sqrt(-2 * Math.log(u)) * 0.75;
        pts.push({ id: String(++k), v: [clamp(c[0] + rad * Math.cos(2 * Math.PI * w), 0.2, XMAX - 0.2),
          clamp(c[1] + rad * Math.sin(2 * Math.PI * w), 0.2, YMAX - 0.2)] });
      }
    });
    return pts;
  }
  function clamp(x, lo, hi) { return Math.max(lo, Math.min(hi, x)); }
  // seeding: returns K starting centroids
  function seedCentroids(pts, K, method, seed, chosen) {
    var r = rng(seed), C = [], i;
    if (method === 'chosen') {
      chosen.forEach(function (j) { if (C.length < K && pts[j]) C.push(pts[j].v.slice()); });
      for (i = 0; C.length < K && i < pts.length; i++) {
        if (chosen.indexOf(i) < 0) C.push(pts[i].v.slice());
      }
      return C;
    }
    if (method === 'random') {
      var idx = pts.map(function (_, j) { return j; });
      for (i = 0; i < K; i++) {
        var j = i + Math.floor(r() * (idx.length - i)), t = idx[i]; idx[i] = idx[j]; idx[j] = t;
        C.push(pts[idx[i]].v.slice());
      }
      return C;
    }
    // k-means++: first uniformly, each later one with probability proportional to D(x)^2
    C.push(pts[Math.floor(r() * pts.length)].v.slice());
    while (C.length < K) {
      var w = pts.map(function (p) { return Math.min.apply(null, C.map(function (c) { return d2(p.v, c); })); });
      var tot = w.reduce(function (s, x) { return s + x; }, 0);
      if (tot === 0) { C.push(pts[0].v.slice()); continue; }
      var u = r() * tot, acc = 0, pick = pts.length - 1;
      for (i = 0; i < pts.length; i++) { acc += w[i]; if (u < acc) { pick = i; break; } }
      C.push(pts[pick].v.slice());
    }
    return C;
  }
  // assignment step: nearest centroid; a tie keeps the current cluster, else the lower index
  function assign(pts, C, prev) {
    var changed = false;
    var a = pts.map(function (p, i) {
      var best = 0, bd = Infinity;
      C.forEach(function (c, k) { var d = d2(p.v, c); if (d < bd - 1e-12) { bd = d; best = k; } });
      if (prev && prev[i] !== undefined && prev[i] >= 0 && Math.abs(d2(p.v, C[prev[i]]) - bd) <= 1e-12) best = prev[i];
      if (!prev || prev[i] !== best) changed = true;
      return best;
    });
    return { a: a, changed: changed };
  }
  function update(pts, C, a) {
    return C.map(function (c, k) {
      var sx = 0, sy = 0, n = 0;
      pts.forEach(function (p, i) { if (a[i] === k) { sx += p.v[0]; sy += p.v[1]; n++; } });
      return n ? [sx / n, sy / n] : c.slice();   // an empty cluster keeps its centroid
    });
  }
  function rss(pts, C, a) {
    return pts.reduce(function (s, p, i) { return s + d2(p.v, C[a[i]]); }, 0);
  }

  /* ---- drawing helpers ---- */
  function el(name, attrs, parent) {
    var e = document.createElementNS(NS, name);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function h(tag, attrs, parent, text) {
    var e = document.createElement(tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text !== undefined) e.textContent = text;
    if (parent) parent.appendChild(e);
    return e;
  }
  function marker(g, k, x, y, size, fill, stroke) {
    // a different shape per cluster, so membership does not depend on colour alone
    var s = size;
    if (k === 0) return el('circle', { cx: x, cy: y, r: s, fill: fill, stroke: stroke, 'stroke-width': 1.5 }, g);
    if (k === 1) return el('rect', { x: x - s, y: y - s, width: 2 * s, height: 2 * s, fill: fill, stroke: stroke, 'stroke-width': 1.5 }, g);
    if (k === 2) return el('path', { d: 'M' + x + ',' + (y - 1.25 * s) + 'L' + (x + 1.2 * s) + ',' + (y + s) + 'L' + (x - 1.2 * s) + ',' + (y + s) + 'Z', fill: fill, stroke: stroke, 'stroke-width': 1.5 }, g);
    if (k === 3) return el('path', { d: 'M' + x + ',' + (y - 1.35 * s) + 'L' + (x + 1.35 * s) + ',' + y + 'L' + x + ',' + (y + 1.35 * s) + 'L' + (x - 1.35 * s) + ',' + y + 'Z', fill: fill, stroke: stroke, 'stroke-width': 1.5 }, g);
    return el('path', { d: 'M' + (x - s) + ',' + (y - 1.3 * s) + 'L' + (x + s) + ',' + (y - 1.3 * s) + 'L' + (x + 1.3 * s) + ',' + y + 'L' + (x + s) + ',' + (y + 1.3 * s) + 'L' + (x - s) + ',' + (y + 1.3 * s) + 'L' + (x - 1.3 * s) + ',' + y + 'Z', fill: fill, stroke: stroke, 'stroke-width': 1.5 }, g);
  }

  function mount(root) {
    while (root.firstChild) root.removeChild(root.firstChild);
    var W = 360, H = 300, X0 = 28, Y0 = 280, S = 32;
    function px(v) { return [X0 + v[0] * S, Y0 - v[1] * S]; }
    function unpx(x, y) { return [clamp((x - X0) / S, 0, XMAX), clamp((Y0 - y) / S, 0, YMAX)]; }
    var st = { preset: 'six', K: 2, method: 'chosen', seed: 1, chosen: [0, 1] };
    var pts, C, a, phase, iter, hist, done;

    var svg = el('svg', { viewBox: '0 0 ' + W + ' ' + H, width: '100%', role: 'img',
      'aria-label': 'Points in the plane, coloured and shaped by cluster, with the centroids drawn as crosses' }, root);
    svg.style.maxWidth = '600px'; svg.style.margin = '0 auto'; svg.style.touchAction = 'none';
    var bg = el('rect', { x: X0, y: Y0 - YMAX * S, width: XMAX * S, height: YMAX * S, fill: 'transparent' }, svg);
    var cells = el('g', {}, svg);
    for (var t = 0; t <= XMAX; t++) {
      el('line', { x1: X0 + t * S, y1: Y0, x2: X0 + t * S, y2: Y0 - YMAX * S, stroke: COL.grid }, svg);
      if (t % 2 === 0) el('text', { x: X0 + t * S, y: Y0 + 13, fill: COL.muted, 'font-size': 11, 'text-anchor': 'middle' }, svg).textContent = t;
    }
    for (t = 0; t <= YMAX; t++) {
      el('line', { x1: X0, y1: Y0 - t * S, x2: X0 + XMAX * S, y2: Y0 - t * S, stroke: COL.grid }, svg);
      if (t % 2 === 0) el('text', { x: X0 - 6, y: Y0 - t * S + 4, fill: COL.muted, 'font-size': 11, 'text-anchor': 'end' }, svg).textContent = t;
    }
    var layer = el('g', {}, svg);

    var c1 = h('div', { 'class': 'demo-controls' }, root);
    var lp = h('label', {}, c1, 'Points ');
    var selP = h('select', { 'aria-label': 'Point set' }, lp);
    [['six', 'Six points A to F'], ['rect', 'Rectangle'], ['blobs', 'Three blobs']].forEach(function (o) { h('option', { value: o[0] }, selP, o[1]); });
    var lk = h('label', {}, c1, 'K ');
    var rK = h('input', { type: 'range', min: 2, max: 5, step: 1, value: 2, 'aria-label': 'Number of clusters K' }, lk);
    var outK = h('span', {}, lk, ' 2');
    var ls = h('label', {}, c1, 'Seeds ');
    var selS = h('select', { 'aria-label': 'Seeding method' }, ls);
    var c2 = h('div', { 'class': 'demo-controls' }, root);
    var bStep = h('button', { type: 'button' }, c2, 'Step');
    var bRun = h('button', { type: 'button' }, c2, 'Run to convergence');
    var bReseed = h('button', { type: 'button' }, c2, 'New random seeds');
    var bReset = h('button', { type: 'button' }, c2, 'Restart');
    var readout = h('div', { 'class': 'demo-readout', 'aria-live': 'polite' }, root);

    function seedOptions() {
      while (selS.firstChild) selS.removeChild(selS.firstChild);
      var opts = st.preset === 'six' ? [['AB', 'A and B'], ['DE', 'D and E'], ['random', 'Random points'], ['kpp', 'k-means++']]
        : [['first', 'First K points'], ['random', 'Random points'], ['kpp', 'k-means++']];
      opts.forEach(function (o) { h('option', { value: o[0] }, selS, o[1]); });
    }
    function methodFromSelect() {
      var v = selS.value;
      if (v === 'AB') { st.method = 'chosen'; st.chosen = [0, 1]; }
      else if (v === 'DE') { st.method = 'chosen'; st.chosen = [3, 4]; }
      else if (v === 'first') { st.method = 'chosen'; st.chosen = []; }
      else st.method = v === 'kpp' ? 'kpp' : 'random';
    }
    function restart() {
      C = seedCentroids(pts, st.K, st.method, st.seed, st.chosen);
      a = pts.map(function () { return -1; });
      phase = 'assign'; iter = 0; hist = []; done = false;
      draw();
    }
    function step() {
      if (done) return;
      if (phase === 'assign') {
        iter++;
        var r = assign(pts, C, iter > 1 ? a : null);
        a = r.a;
        hist.push(rss(pts, C, a));
        if (!r.changed && iter > 1) done = true;
        phase = 'update';
      } else {
        C = update(pts, C, a);
        hist.push(rss(pts, C, a));
        phase = 'assign';
      }
      draw();
    }
    function run() { for (var i = 0; i < 400 && !done; i++) step(); }

    function draw() {
      while (layer.firstChild) layer.removeChild(layer.firstChild);
      while (cells.firstChild) cells.removeChild(cells.firstChild);
      // shade the plane by nearest centroid (the regions the next assignment step will use)
      var G = 0.5;
      for (var gx = 0; gx < XMAX; gx += G) {
        for (var gy = 0; gy < YMAX; gy += G) {
          var c = [gx + G / 2, gy + G / 2], best = 0, bd = Infinity;
          C.forEach(function (cc, k) { var d = d2(c, cc); if (d < bd) { bd = d; best = k; } });
          var p = px([gx, gy + G]);
          el('rect', { x: p[0], y: p[1], width: G * S, height: G * S, fill: SERIES[best], 'fill-opacity': 0.09 }, cells);
        }
      }
      pts.forEach(function (p, i) {
        if (a[i] < 0) return;
        var q = px(p.v), cc = px(C[a[i]]);
        el('line', { x1: q[0], y1: q[1], x2: cc[0], y2: cc[1], stroke: SERIES[a[i]], 'stroke-opacity': 0.55, 'stroke-dasharray': '3 3' }, layer);
      });
      var showLabels = pts.length <= 12;
      pts.forEach(function (p, i) {
        var q = px(p.v);
        var g = el('g', { 'data-i': i, style: 'cursor:grab' }, layer);
        if (a[i] < 0) el('circle', { cx: q[0], cy: q[1], r: 5, fill: COL.s2, stroke: COL.text, 'stroke-width': 1.5 }, g);
        else marker(g, a[i], q[0], q[1], 5, SERIES[a[i]], COL.s1);
        el('circle', { cx: q[0], cy: q[1], r: 14, fill: 'transparent' }, g);   // a larger touch target
      });
      C.forEach(function (c, k) {
        var q = px(c);
        el('path', { d: 'M' + (q[0] - 8) + ',' + (q[1] - 8) + 'l16,16M' + (q[0] + 8) + ',' + (q[1] - 8) + 'l-16,16',
          stroke: COL.s1, 'stroke-width': 6, 'stroke-linecap': 'round' }, layer);
        el('path', { d: 'M' + (q[0] - 8) + ',' + (q[1] - 8) + 'l16,16M' + (q[0] + 8) + ',' + (q[1] - 8) + 'l-16,16',
          stroke: SERIES[k], 'stroke-width': 3, 'stroke-linecap': 'round' }, layer);
      });
      // labels last, with a dark outline, so centroids never hide them
      if (showLabels) pts.forEach(function (p) {
        var q = px(p.v);
        var tx = el('text', { x: q[0] + 8, y: q[1] - 7, fill: COL.text, 'font-size': 12, stroke: COL.s1,
          'stroke-width': 3, 'paint-order': 'stroke', 'pointer-events': 'none' }, layer);
        tx.textContent = p.id;
      });
      var groups = C.map(function (_, k) {
        return pts.filter(function (_, i) { return a[i] === k; }).map(function (p) { return p.id; });
      });
      var next = done ? 'converged: no document changed cluster' :
        (phase === 'assign' ? 'next: assignment step ' + (iter + 1) : 'next: update step ' + iter);
      readout.textContent = 'Iteration ' + iter + ', ' + next + '. RSS after each half-step: ' +
        (hist.length ? hist.map(function (x) { return x.toFixed(x < 10 ? 3 : 2); }).join(' → ') : '(none yet)') +
        (showLabels && iter ? '. Clusters: ' + groups.map(function (g) { return '{' + g.join(', ') + '}'; }).join(' ') : '') +
        '. Centroids: ' + C.map(function (c) { return '(' + c[0].toFixed(2) + ', ' + c[1].toFixed(2) + ')'; }).join(' ');
      bStep.disabled = done; bRun.disabled = done;
      bReseed.disabled = st.method === 'chosen';
    }

    // dragging points and adding points
    var drag = null;
    function svgPoint(evt) {
      var r = svg.getBoundingClientRect();
      return [(evt.clientX - r.left) * W / r.width, (evt.clientY - r.top) * H / r.height];
    }
    svg.addEventListener('pointerdown', function (evt) {
      var g = evt.target.closest ? evt.target.closest('g[data-i]') : null;
      if (g) { drag = +g.getAttribute('data-i'); svg.setPointerCapture(evt.pointerId); evt.preventDefault(); return; }
      var sp = svgPoint(evt), v = unpx(sp[0], sp[1]);
      if (sp[0] < X0 || sp[1] > Y0 || pts.length >= 60) return;
      pts.push({ id: String.fromCharCode(65 + (pts.length % 26)) + (pts.length >= 26 ? Math.floor(pts.length / 26) : ''), v: v });
      restart();
    });
    svg.addEventListener('pointermove', function (evt) {
      if (drag === null) return;
      var sp = svgPoint(evt);
      pts[drag].v = unpx(sp[0], sp[1]);
      restart();
    });
    function endDrag() { drag = null; }
    svg.addEventListener('pointerup', endDrag);
    svg.addEventListener('pointercancel', endDrag);

    selP.addEventListener('change', function () {
      st.preset = selP.value; pts = presetPoints(st.preset); seedOptions();
      if (st.preset !== 'six') { st.K = st.preset === 'blobs' ? 3 : 2; rK.value = st.K; outK.textContent = ' ' + st.K; }
      methodFromSelect(); restart();
    });
    rK.addEventListener('input', function () { st.K = +rK.value; outK.textContent = ' ' + st.K; restart(); });
    selS.addEventListener('change', function () { methodFromSelect(); restart(); });
    bStep.addEventListener('click', step);
    bRun.addEventListener('click', run);
    bReseed.addEventListener('click', function () { st.seed++; restart(); });
    bReset.addEventListener('click', restart);

    pts = presetPoints('six'); seedOptions(); methodFromSelect(); restart();

    if (location.search.indexOf('demotest') >= 0) {
      selS.value = 'DE'; selS.dispatchEvent(new Event('change')); bRun.click();
      rK.value = 3; rK.dispatchEvent(new Event('input'));
      selS.value = 'kpp'; selS.dispatchEvent(new Event('change')); bReseed.click(); bRun.click();
      selP.value = 'blobs'; selP.dispatchEvent(new Event('change')); bRun.click();
      selP.value = 'six'; selP.dispatchEvent(new Event('change'));
      rK.value = 2; rK.dispatchEvent(new Event('input'));
      selS.value = 'AB'; selS.dispatchEvent(new Event('change'));
      for (var i = 0; i < 5; i++) bStep.click();
    }
  }

  // exported for tests in a console: window.kmeansStepper
  if (typeof window !== 'undefined') window.kmeansStepper = { assign: assign, update: update, rss: rss, seedCentroids: seedCentroids, presetPoints: presetPoints };
  document.querySelectorAll('.demo[data-demo="k-means-stepper"]').forEach(mount);
})();
