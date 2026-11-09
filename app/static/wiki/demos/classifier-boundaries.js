/* Rocchio and k-nearest-neighbour decision regions in a plane. The starting points are the toy
   training set of tools/experiments/reuters/toy2d.py: class A is one cloud, class B two clouds on
   either side of it. With those points Rocchio misclassifies 4 of the 14 training points, kNN's
   leave-one-out errors are 0 for k = 1, 3, 5 and 8 for k = 7, and the test point (2.4, 5.8) goes
   to A under Rocchio and to B under kNN for k = 1 to 7. Drag any point (or focus it with Tab
   and use the arrow keys); the regions are recomputed. */
(function () {
  'use strict';
  var NS = 'http://www.w3.org/2000/svg';
  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', s1: '#16161e', bg: '#0f0f13',
    A: '#3987e5', B: '#d95926' };
  var A0 = [[4.2, 6.0], [5.0, 6.6], [5.8, 6.1], [4.6, 5.2], [5.4, 5.4], [5.0, 7.4]];
  var B0 = [[1.2, 5.2], [2.0, 6.4], [1.6, 4.0], [2.6, 5.0], [8.0, 4.4], [8.8, 5.6], [7.6, 5.8], [8.4, 3.4]];
  var T0 = [2.4, 5.8];
  var XMIN = 0.4, XMAX = 9.6, YMIN = 2.8, YMAX = 8.2;

  /* ---- pure computation (same rules as toy2d.py) ---- */
  function mean(ps) {
    var x = 0, y = 0;
    ps.forEach(function (p) { x += p[0]; y += p[1]; });
    return [x / ps.length, y / ps.length];
  }
  function rocchioFit(A, B) {
    var mA = mean(A), mB = mean(B);
    // nearer to mA  <=>  w . x > b, w = 2 (mA - mB), b = |mA|^2 - |mB|^2
    return { mA: mA, mB: mB, w: [2 * (mA[0] - mB[0]), 2 * (mA[1] - mB[1])],
      b: mA[0] * mA[0] + mA[1] * mA[1] - mB[0] * mB[0] - mB[1] * mB[1] };
  }
  function rocchioIsA(fit, p) { return fit.w[0] * p[0] + fit.w[1] * p[1] > fit.b; }
  // unweighted majority of the k nearest (Euclidean); ties in distance keep list order, A before B
  function knnIsA(A, B, p, k) {
    var all = A.map(function (q) { return { q: q, a: true }; }).concat(B.map(function (q) { return { q: q, a: false }; }));
    all.forEach(function (o) { o.d = (o.q[0] - p[0]) * (o.q[0] - p[0]) + (o.q[1] - p[1]) * (o.q[1] - p[1]); });
    all.sort(function (u, v) { return u.d - v.d; });   // Array.prototype.sort is stable
    var votes = 0, n = Math.min(k, all.length);
    for (var i = 0; i < n; i++) if (all[i].a) votes++;
    return votes * 2 > n;
  }
  function rocchioTrainErrors(A, B) {
    var f = rocchioFit(A, B), e = 0;
    A.forEach(function (p) { if (!rocchioIsA(f, p)) e++; });
    B.forEach(function (p) { if (rocchioIsA(f, p)) e++; });
    return e;
  }
  function knnLooErrors(A, B, k) {
    var e = 0;
    A.forEach(function (p, i) { if (!knnIsA(A.filter(function (_, j) { return j !== i; }), B, p, k)) e++; });
    B.forEach(function (p, i) { if (knnIsA(A, B.filter(function (_, j) { return j !== i; }), p, k)) e++; });
    return e;
  }

  /* ---- drawing ---- */
  function el(tag, attrs, parent) {
    var e = document.createElementNS(NS, tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function h(tag, attrs, parent, text) {
    var e = document.createElement(tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text) e.textContent = text;
    if (parent) parent.appendChild(e);
    return e;
  }

  function mount(root) {
    while (root.firstChild) root.removeChild(root.firstChild);
    var state = { A: A0.map(function (p) { return p.slice(); }), B: B0.map(function (p) { return p.slice(); }),
      T: T0.slice(), method: 'rocchio', k: 1 };
    var W = 600, H = Math.round(W * (YMAX - YMIN) / (XMAX - XMIN));
    var S = W / (XMAX - XMIN);
    function px(p) { return [(p[0] - XMIN) * S, (YMAX - p[1]) * S]; }
    function unpx(x, y) { return [x / S + XMIN, YMAX - y / S]; }

    var controls = h('div', { 'class': 'demo-controls' }, root);
    var lab = h('label', {}, controls, 'Shade by ');
    var sel = h('select', { 'aria-label': 'Classifier used for the shaded regions' }, lab);
    [['rocchio', 'Rocchio'], ['knn', 'kNN']].forEach(function (o) { h('option', { value: o[0] }, sel, o[1]); });
    var kl = h('label', {}, controls, 'k ');
    var kr = h('input', { type: 'range', min: 1, max: 13, step: 2, value: 1, 'aria-label': 'Number of neighbours k' }, kl);
    var kout = h('span', {}, kl, ' 1');
    var reset = h('button', { type: 'button' }, controls, 'Reset points');

    var svg = el('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img',
      'aria-label': 'Training points of two classes in a plane with the decision regions of the chosen classifier' }, root);
    var NX = 92, NY = Math.round(NX * (YMAX - YMIN) / (XMAX - XMIN)), cw = W / NX, ch = H / NY;
    var cells = [];
    // opaque cells inside one translucent group, so overlapping cell edges leave no seams
    var cellLayer = el('g', { opacity: 0.18, 'shape-rendering': 'crispEdges' }, svg);
    for (var iy = 0; iy < NY; iy++) for (var ix = 0; ix < NX; ix++) {
      var r = el('rect', { x: ix * cw, y: iy * ch, width: cw + 0.6, height: ch + 0.6 }, cellLayer);
      cells.push({ r: r, p: unpx((ix + 0.5) * cw, (iy + 0.5) * ch) });
    }
    var lineLayer = el('g', {}, svg), ptLayer = el('g', {}, svg);
    var readout = h('div', { 'class': 'demo-readout', 'aria-live': 'polite' }, root);

    function pointGlyph(cls, i) {
      var g = el('g', { tabindex: 0, role: 'button', style: 'cursor: grab; outline: none; touch-action: none',
        'aria-label': (cls === 'T' ? 'test point' : 'class ' + cls + ' point ' + (i + 1)) + ', drag or use arrow keys' }, ptLayer);
      if (cls === 'A') el('circle', { r: 9, fill: COL.A, stroke: COL.bg, 'stroke-width': 2 }, g);
      else if (cls === 'B') el('rect', { x: -8, y: -8, width: 16, height: 16, fill: COL.B, stroke: COL.bg, 'stroke-width': 2 }, g);
      else el('path', { d: 'M0,-12 L3.5,-4 L12,-4 L5,1.5 L7.5,10 L0,5 L-7.5,10 L-5,1.5 L-12,-4 L-3.5,-4 Z', fill: COL.text, stroke: COL.bg, 'stroke-width': 1.5 }, g);
      el('circle', { r: 20, fill: 'transparent' }, g);   // larger hit target for touch
      var ring = el('circle', { r: 14, fill: 'none', stroke: COL.text, 'stroke-width': 1.5, visibility: 'hidden' }, g);
      g.addEventListener('focus', function () { ring.setAttribute('visibility', 'visible'); });
      g.addEventListener('blur', function () { ring.setAttribute('visibility', 'hidden'); });
      function ref() { return cls === 'T' ? state.T : state[cls][i]; }
      function setPos(p) {
        var q = ref();
        q[0] = Math.min(XMAX - 0.1, Math.max(XMIN + 0.1, Math.round(p[0] * 10) / 10));
        q[1] = Math.min(YMAX - 0.1, Math.max(YMIN + 0.1, Math.round(p[1] * 10) / 10));
        draw();
      }
      g.addEventListener('pointerdown', function (ev) {
        ev.preventDefault(); g.focus(); g.setPointerCapture(ev.pointerId);
        function move(e) {
          var pt = svg.createSVGPoint(); pt.x = e.clientX; pt.y = e.clientY;
          var loc = pt.matrixTransform(svg.getScreenCTM().inverse());
          setPos(unpx(loc.x, loc.y));
        }
        function up() { g.removeEventListener('pointermove', move); g.removeEventListener('pointerup', up); }
        g.addEventListener('pointermove', move); g.addEventListener('pointerup', up);
      });
      g.addEventListener('keydown', function (e) {
        var d = { ArrowLeft: [-0.1, 0], ArrowRight: [0.1, 0], ArrowUp: [0, 0.1], ArrowDown: [0, -0.1] }[e.key];
        if (!d) return;
        e.preventDefault();
        var q = ref(); setPos([q[0] + d[0], q[1] + d[1]]);
      });
      return { g: g, ref: ref };
    }
    var glyphs = [];
    state.A.forEach(function (_, i) { glyphs.push(pointGlyph('A', i)); });
    state.B.forEach(function (_, i) { glyphs.push(pointGlyph('B', i)); });
    glyphs.push(pointGlyph('T', 0));

    // enlarge glyphs, hit targets and labels when the SVG is drawn narrow (phones)
    function glyphScale() {
      var wpx = svg.getBoundingClientRect().width;
      return wpx > 0 ? Math.min(2, Math.max(1, 420 / wpx)) : 1;
    }
    function draw() {
      var gs = glyphScale();
      var fit = rocchioFit(state.A, state.B);
      cells.forEach(function (c) {
        var a = state.method === 'rocchio' ? rocchioIsA(fit, c.p) : knnIsA(state.A, state.B, c.p, state.k);
        c.r.setAttribute('fill', a ? COL.A : COL.B);
      });
      while (lineLayer.firstChild) lineLayer.removeChild(lineLayer.firstChild);
      // Rocchio boundary w . x = b, clipped to the view, always drawn dashed for comparison
      var w = fit.w, b = fit.b, pts = [];
      if (Math.abs(w[1]) > 1e-9) {
        [XMIN, XMAX].forEach(function (x) { pts.push([x, (b - w[0] * x) / w[1]]); });
      } else if (Math.abs(w[0]) > 1e-9) {
        [YMIN, YMAX].forEach(function (y) { pts.push([b / w[0], y]); });
      }
      if (pts.length === 2) {
        var p0 = px(pts[0]), p1 = px(pts[1]);
        el('line', { x1: p0[0], y1: p0[1], x2: p1[0], y2: p1[1], stroke: COL.text, 'stroke-width': 1.5,
          'stroke-dasharray': '6 4' }, lineLayer);
      }
      [[fit.mA, COL.A, '+'], [fit.mB, COL.B, '×']].forEach(function (m) {
        var q = px(m[0]);
        var t = el('text', { x: q[0], y: q[1] + 9 * gs, fill: m[1], stroke: COL.bg, 'stroke-width': 3, 'paint-order': 'stroke',
          'font-size': Math.round(30 * gs), 'font-weight': 'bold', 'text-anchor': 'middle' }, lineLayer);
        t.textContent = m[2];
      });
      el('text', { x: 8, y: H - 10, fill: COL.text, 'font-size': Math.round(16 * gs), stroke: COL.bg, 'stroke-width': 3, 'paint-order': 'stroke' },
        lineLayer).textContent = 'dashed: Rocchio boundary;  + × centroids';
      glyphs.forEach(function (gl) {
        var q = px(gl.ref());
        gl.g.setAttribute('transform', 'translate(' + q[0].toFixed(1) + ',' + q[1].toFixed(1) + ') scale(' + gs.toFixed(2) + ')');
      });
      var n = state.A.length + state.B.length;
      var tR = rocchioIsA(fit, state.T) ? 'A' : 'B';
      var tK = knnIsA(state.A, state.B, state.T, state.k) ? 'A' : 'B';
      readout.textContent = 'Centroids A (' + fit.mA[0].toFixed(2) + ', ' + fit.mA[1].toFixed(2) + '), B (' +
        fit.mB[0].toFixed(2) + ', ' + fit.mB[1].toFixed(2) + '). Rocchio misclassifies ' + rocchioTrainErrors(state.A, state.B) +
        ' of ' + n + ' training points. kNN, k = ' + state.k + ': ' + knnLooErrors(state.A, state.B, state.k) +
        ' leave-one-out errors. Test point (' + state.T[0].toFixed(1) + ', ' + state.T[1].toFixed(1) + '): Rocchio says ' + tR +
        ', kNN says ' + tK + '.';
    }

    sel.addEventListener('change', function () { state.method = sel.value; draw(); });
    kr.addEventListener('input', function () { state.k = parseInt(kr.value, 10); kout.textContent = ' ' + state.k; draw(); });
    reset.addEventListener('click', function () {
      A0.forEach(function (p, i) { state.A[i][0] = p[0]; state.A[i][1] = p[1]; });
      B0.forEach(function (p, i) { state.B[i][0] = p[0]; state.B[i][1] = p[1]; });
      state.T[0] = T0[0]; state.T[1] = T0[1];
      draw();
    });
    draw();
    var lastGs = glyphScale();
    window.addEventListener('resize', function () {
      var g2 = glyphScale();
      if (Math.abs(g2 - lastGs) > 0.01) { lastGs = g2; draw(); }
    });

    if (location.search.indexOf('demotest') >= 0) {
      var log = [];
      sel.value = 'knn'; sel.dispatchEvent(new Event('change'));
      [1, 3, 5, 7].forEach(function (k) {
        kr.value = k; kr.dispatchEvent(new Event('input'));
        log.push('k=' + k + ' loo ' + knnLooErrors(state.A, state.B, k) + ' test ' + (knnIsA(state.A, state.B, state.T, k) ? 'A' : 'B'));
      });
      log.push('rocchio train errors ' + rocchioTrainErrors(state.A, state.B) + ' test ' + (rocchioIsA(rocchioFit(state.A, state.B), state.T) ? 'A' : 'B'));
      console.log('classifier-boundaries demotest: ' + log.join('; '));
      kr.value = 5; kr.dispatchEvent(new Event('input'));
      // move the right-hand B cloud next to A, then nudge the test point with the keyboard
      glyphs[6 + 4].ref()[0] = 6.6;
      glyphs[6 + 6].ref()[0] = 6.4;
      for (var i = 0; i < 5; i++) glyphs[glyphs.length - 1].g.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowRight' }));
      draw();
    }
  }

  document.querySelectorAll('.demo[data-demo="classifier-boundaries"]').forEach(mount);
})();
