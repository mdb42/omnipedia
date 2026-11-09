/* Rocchio and Ide relevance feedback in a plane whose axes are the weights of two terms,
   "rocket" and "nozzle". Same documents and formulas as tools/experiments/feedback/rocchio2d.py:
   with R1, R2 relevant, N1, N2 nonrelevant, alpha 1, beta 0.75, gamma 0.15 the revised query is
   (1.18, 0.63) at 28.1 degrees, and Ide dec-hi gives (1.1, 1.7). */
(function () {
  'use strict';
  var NS = 'http://www.w3.org/2000/svg';
  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', s1: '#16161e', accent: '#7c8cf8',
    blue: '#3987e5', orange: '#d95926', aqua: '#199e70', yellow: '#c98500', magenta: '#d55181' };
  var Q0 = [1, 0];
  var DOCS = [
    { id: 'R1', v: [0.6, 0.8], j: 'rel' }, { id: 'R2', v: [0.2, 0.9], j: 'rel' },
    { id: 'N1', v: [0.9, 0.1], j: 'non' }, { id: 'N2', v: [0.7, 0.0], j: 'non' },
    { id: 'U1', v: [0.1, 0.7], j: 'none' }, { id: 'U2', v: [0.8, 0.3], j: 'none' }
  ];
  var JUDGE_NEXT = { rel: 'non', non: 'none', none: 'rel' };
  var JUDGE_NAME = { rel: 'relevant', non: 'nonrelevant', none: 'not judged' };

  /* ---- pure computation ---- */
  function cos(a, b) {
    var na = Math.hypot(a[0], a[1]), nb = Math.hypot(b[0], b[1]);
    return na && nb ? (a[0] * b[0] + a[1] * b[1]) / (na * nb) : 0;
  }
  function centroid(vs) {
    if (!vs.length) return null;
    var x = 0, y = 0;
    vs.forEach(function (v) { x += v[0]; y += v[1]; });
    return [x / vs.length, y / vs.length];
  }
  // docs: [{id, v, j}], method: 'rocchio' | 'ide-regular' | 'ide-dec-hi'
  function revise(docs, method, a, b, g) {
    var rel = docs.filter(function (d) { return d.j === 'rel'; });
    var non = docs.filter(function (d) { return d.j === 'non'; });
    var q, used = non;
    if (method === 'rocchio') {
      var cr = centroid(rel.map(function (d) { return d.v; }));
      var cn = centroid(non.map(function (d) { return d.v; }));
      q = [a * Q0[0], a * Q0[1]];
      if (cr) { q[0] += b * cr[0]; q[1] += b * cr[1]; }
      if (cn) { q[0] -= g * cn[0]; q[1] -= g * cn[1]; }
      return { q: [Math.max(q[0], 0), Math.max(q[1], 0)], raw: q, cr: cr, cn: cn, used: non };
    }
    q = [Q0[0], Q0[1]];
    rel.forEach(function (d) { q[0] += d.v[0]; q[1] += d.v[1]; });
    if (method === 'ide-dec-hi' && non.length) {
      // the nonrelevant document the original query ranks highest (ties: lower id)
      var top = non.slice().sort(function (x, y) {
        return cos(Q0, y.v) - cos(Q0, x.v) || (x.id < y.id ? -1 : 1);
      })[0];
      used = [top];
    }
    used.forEach(function (d) { q[0] -= d.v[0]; q[1] -= d.v[1]; });
    return { q: [Math.max(q[0], 0), Math.max(q[1], 0)], raw: q, cr: null, cn: null, used: used };
  }
  function ranking(docs, q) {
    return docs.map(function (d) { return { d: d, c: cos(q, d.v) }; })
      .sort(function (x, y) { return y.c - x.c || (x.d.id < y.d.id ? -1 : 1); });
  }
  function angle(q) { return Math.atan2(q[1], q[0]) * 180 / Math.PI; }

  /* ---- drawing ---- */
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

  function mount(root) {
    while (root.firstChild) root.removeChild(root.firstChild);
    var docs = DOCS.map(function (d) { return { id: d.id, v: d.v, j: d.j }; });
    var state = { method: 'rocchio', a: 1, b: 0.75, g: 0.15 };

    var W = 360, H = 300, X0 = 40, Y0 = 260, S = 200;   // plane units to pixels
    function px(v) { return [X0 + v[0] * S, Y0 - v[1] * S]; }
    var svg = el('svg', { viewBox: '0 0 ' + W + ' ' + H, width: '100%', role: 'img',
      'aria-label': 'Query vectors and documents in the plane of two term weights' }, root);
    svg.style.maxWidth = '560px';
    svg.style.display = 'block';
    svg.style.margin = '0 auto';
    var defs = el('defs', {}, svg);
    function marker(id, color) {
      var m = el('marker', { id: id, viewBox: '0 0 10 10', refX: 9, refY: 5, markerWidth: 7, markerHeight: 7,
        orient: 'auto-start-reverse' }, defs);
      el('path', { d: 'M0,0 L10,5 L0,10 z', fill: color }, m);
    }
    var uid = 'rp' + Math.random().toString(36).slice(2, 8);
    marker(uid + 'b', COL.blue);
    marker(uid + 'y', COL.yellow);
    for (var t = 0; t <= 6; t++) {
      var gx = X0 + t * 0.2 * S, gy = Y0 - t * 0.2 * S;
      if (gx <= W - 10) el('line', { x1: gx, y1: Y0, x2: gx, y2: 20, stroke: COL.grid }, svg);
      if (gy >= 20) el('line', { x1: X0, y1: gy, x2: W - 10, y2: gy, stroke: COL.grid }, svg);
      if (t % 2 === 0) {
        if (gx <= W - 10) el('text', { x: gx, y: Y0 + 14, fill: COL.muted, 'font-size': 11, 'text-anchor': 'middle' }, svg).textContent = (t * 0.2).toFixed(1);
        if (gy >= 20) el('text', { x: X0 - 6, y: gy + 4, fill: COL.muted, 'font-size': 11, 'text-anchor': 'end' }, svg).textContent = (t * 0.2).toFixed(1);
      }
    }
    el('text', { x: W - 12, y: Y0 + 30, fill: COL.text, 'font-size': 12, 'text-anchor': 'end' }, svg).textContent = 'rocket →';
    el('text', { x: 8, y: 14, fill: COL.text, 'font-size': 12 }, svg).textContent = '↑ nozzle';
    var layer = el('g', {}, svg);

    var controls = h('div', { 'class': 'demo-controls' }, root);
    var lab = h('label', {}, controls, 'Method ');
    var sel = h('select', { 'aria-label': 'Feedback method' }, lab);
    [['rocchio', 'Rocchio'], ['ide-regular', 'Ide regular'], ['ide-dec-hi', 'Ide dec-hi']].forEach(function (o) {
      h('option', { value: o[0] }, sel, o[1]);
    });
    var sliders = {};
    [['a', 'α'], ['b', 'β'], ['g', 'γ']].forEach(function (p) {
      var l = h('label', {}, controls, p[1] + ' ');
      var r = h('input', { type: 'range', min: 0, max: 2, step: 0.05, value: state[p[0]], 'aria-label': p[1] }, l);
      var out = h('span', {}, l, ' ' + state[p[0]].toFixed(2));
      r.addEventListener('input', function () { state[p[0]] = parseFloat(r.value); out.textContent = ' ' + state[p[0]].toFixed(2); draw(); });
      sliders[p[0]] = { r: r, out: out };
    });
    var judge = h('div', { 'class': 'demo-controls' }, root);
    h('span', {}, judge, 'Judgments (press to change): ');
    var jbtn = {};
    docs.forEach(function (d) {
      var btn = h('button', { type: 'button' }, judge);
      btn.addEventListener('click', function () { d.j = JUDGE_NEXT[d.j]; draw(); });
      jbtn[d.id] = btn;
    });
    var reset = h('button', { type: 'button' }, judge, 'Reset');
    reset.addEventListener('click', function () {
      docs.forEach(function (d, i) { d.j = DOCS[i].j; });
      state.method = 'rocchio'; sel.value = 'rocchio';
      [['a', 1], ['b', 0.75], ['g', 0.15]].forEach(function (p) {
        state[p[0]] = p[1]; sliders[p[0]].r.value = p[1]; sliders[p[0]].out.textContent = ' ' + p[1].toFixed(2);
      });
      draw();
    });
    sel.addEventListener('change', function () { state.method = sel.value; draw(); });
    var readout = h('div', { 'class': 'demo-readout', 'aria-live': 'polite' }, root);

    function arrow(v, color, mk, dash, width) {
      var p0 = px([0, 0]), p1 = px(v);
      el('line', { x1: p0[0], y1: p0[1], x2: p1[0], y2: p1[1], stroke: color, 'stroke-width': width || 2.5,
        'stroke-dasharray': dash || '', 'marker-end': 'url(#' + mk + ')' }, layer);
    }
    function draw() {
      while (layer.firstChild) layer.removeChild(layer.firstChild);
      var r = revise(docs, state.method, state.a, state.b, state.g);
      var isR = state.method === 'rocchio';
      ['a', 'b', 'g'].forEach(function (k) { sliders[k].r.disabled = !isR; });
      arrow(Q0, COL.blue, uid + 'b');
      var p = px(Q0);
      el('text', { x: p[0] - 4, y: p[1] + 16, fill: COL.blue, 'font-size': 12 }, layer).textContent = 'q0';
      var len = Math.hypot(r.q[0], r.q[1]);
      if (len > 0) {
        var shown = len > 1.35 ? [r.q[0] / len * 1.35, r.q[1] / len * 1.35] : r.q;
        arrow(shown, COL.yellow, uid + 'y', len > 1.35 ? '6 3' : '');
        var pq = px(shown);
        el('text', { x: Math.min(pq[0] + 4, W - 70), y: Math.max(pq[1] - 6, 30), fill: COL.yellow, 'font-size': 12 }, layer)
          .textContent = 'qm' + (len > 1.35 ? ' (shortened)' : '');
      }
      [[r.cr, COL.aqua], [r.cn, COL.orange]].forEach(function (c) {
        if (!c[0]) return;
        var pc = px(c[0]);
        el('path', { d: 'M' + (pc[0] - 6) + ',' + pc[1] + 'h12M' + pc[0] + ',' + (pc[1] - 6) + 'v12',
          stroke: c[1], 'stroke-width': 3 }, layer);
      });
      docs.forEach(function (d) {
        var pd = px(d.v);
        var color = d.j === 'rel' ? COL.aqua : d.j === 'non' ? COL.orange : COL.text;
        if (d.j === 'non') {
          el('path', { d: 'M' + (pd[0] - 5) + ',' + (pd[1] - 5) + 'l10,10M' + (pd[0] + 5) + ',' + (pd[1] - 5) + 'l-10,10',
            stroke: color, 'stroke-width': 3 }, layer);
        } else {
          el('circle', { cx: pd[0], cy: pd[1], r: 5.5, fill: d.j === 'rel' ? color : 'none', stroke: color,
            'stroke-width': 2 }, layer);
        }
        var used = r.used.indexOf(d) >= 0 && !isR;
        // N2's label goes on the left, clear of the nonrelevant centroid at (0.8, 0.05)
        var left = d.id === 'N2';
        el('text', { x: left ? pd[0] - 8 : pd[0] + 8, y: pd[1] - 6, fill: color, 'font-size': 12,
          'text-anchor': left ? 'end' : 'start',
          'text-decoration': used ? 'underline' : '' }, layer).textContent = d.id;
        jbtn[d.id].textContent = d.id + ': ' + JUDGE_NAME[d.j];
      });
      var rk = ranking(docs, r.q);
      var clipped = r.raw[0] < 0 || r.raw[1] < 0;
      readout.textContent = 'Revised query (' + r.q[0].toFixed(2) + ', ' + r.q[1].toFixed(2) + '), ' +
        angle(r.q).toFixed(1) + '° from the rocket axis' + (clipped ? ' (a negative weight was set to 0)' : '') +
        (state.method === 'ide-dec-hi' && r.used.length ? '. Subtracted: ' + r.used[0].id + ' only' : '') +
        '. Ranking by cosine: ' + rk.map(function (x) {
          return x.d.id + ' ' + x.c.toFixed(3) + (x.d.j === 'none' ? '*' : '');
        }).join(', ') + '. (* not judged)';
    }
    draw();

    if (location.search.indexOf('demotest') >= 0) {
      sliders.b.r.value = 1.5; sliders.b.r.dispatchEvent(new Event('input'));
      sliders.g.r.value = 0.5; sliders.g.r.dispatchEvent(new Event('input'));
      jbtn.U1.click();
      sel.value = 'ide-dec-hi'; sel.dispatchEvent(new Event('change'));
      sel.value = 'ide-regular'; sel.dispatchEvent(new Event('change'));
      reset.click();
      sel.value = 'ide-dec-hi'; sel.dispatchEvent(new Event('change'));
    }
  }

  document.querySelectorAll('.demo[data-demo="rocchio-plane"]').forEach(mount);
})();
