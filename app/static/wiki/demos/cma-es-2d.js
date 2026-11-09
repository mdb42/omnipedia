/* CMA-ES on a two-dimensional function, one generation at a time (/wiki/cma-es).
   The algorithm is Hansen's (2016, Appendix A) with positive weights only, as in
   tools/experiments/evolution/cmaes.py, for n = 2 (lambda = 6, mu = 3). Its arithmetic is
   identical to the Python twin tools/experiments/evolution/cmaes_2d.py: mulberry32 random
   numbers, Box-Muller normals (cosine branch), a closed-form 2 x 2 eigendecomposition, and a
   stable ranking. With seed 1 the first generation on the ellipse is the article's worked
   example. The checkboxes switch off the rank-one update (c1 = 0), the rank-mu update
   (c_mu = 0) or step-size control (sigma fixed). */
(function () {
  'use strict';

  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', surface: '#16161e', surface2: '#1e1e2a',
              accent: '#7c8cf8', s: ['#3987e5', '#d95926', '#199e70', '#c98500', '#d55181'] };
  var SVGNS = 'http://www.w3.org/2000/svg';

  /* ---- computation (pure functions) ---- */

  var ANGLE = Math.PI / 6, KAPPA = 100;
  var FUNCS = {
    ellipse: { label: 'Rotated ellipse (condition 100)', m0: [-2, 2], sigma0: 1, opt: [0, 0], view: [-3, 3, -3, 3] },
    rosenbrock: { label: 'Rosenbrock', m0: [-1.2, 1], sigma0: 0.5, opt: [1, 1], view: [-2, 2, -1, 3] },
    sphere: { label: 'Sphere', m0: [2, 2], sigma0: 1, opt: [0, 0], view: [-3, 3, -3, 3] }
  };

  function fValue(name, x) {
    var x1 = x[0], x2 = x[1];
    if (name === 'ellipse') {
      var c = Math.cos(ANGLE), s = Math.sin(ANGLE);
      var u = c * x1 + s * x2, v = -s * x1 + c * x2;
      return u * u + KAPPA * v * v;
    }
    if (name === 'rosenbrock') return 100 * Math.pow(x2 - x1 * x1, 2) + Math.pow(1 - x1, 2);
    return x1 * x1 + x2 * x2;
  }

  function mulberry32(seed) {
    var a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      var t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function normal(r) {
    var u1 = r(), u2 = r();
    return Math.sqrt(-2 * Math.log(1 - u1)) * Math.cos(2 * Math.PI * u2);
  }

  // Symmetric 2 x 2 [[a, b], [b, c]]: columns of B are unit eigenvectors, D = sqrt(eigenvalues), D[0] >= D[1].
  function eig2(C) {
    var a = C[0][0], b = C[0][1], c = C[1][1];
    var mean = (a + c) / 2, h = Math.sqrt(Math.pow((a - c) / 2, 2) + b * b);
    var l1 = mean + h, l2 = mean - h, v1;
    if (b === 0) v1 = a >= c ? [1, 0] : [0, 1];
    else {
      var vx = l1 - c, vy = b, nv = Math.hypot(vx, vy);
      v1 = [vx / nv, vy / nv];
    }
    var v2 = [-v1[1], v1[0]];
    return { B: [[v1[0], v2[0]], [v1[1], v2[1]]], D: [Math.sqrt(Math.max(l1, 0)), Math.sqrt(Math.max(l2, 0))] };
  }

  function create(name, seed, opts) {
    var n = 2, lam = 4 + Math.floor(3 * Math.log(n)), mu = Math.floor(lam / 2), i;
    var raw = [], s = 0;
    for (i = 0; i < mu; i++) { raw.push(Math.log((lam + 1) / 2) - Math.log(i + 1)); s += raw[i]; }
    var w = raw.map(function (v) { return v / s; });
    var me = 1 / w.reduce(function (a, v) { return a + v * v; }, 0);
    var cs = (me + 2) / (n + me + 5);
    var c1 = 2 / (Math.pow(n + 1.3, 2) + me);
    var cmu = Math.min(1 - c1, 2 * (0.25 + me + 1 / me - 2) / (Math.pow(n + 2, 2) + me));
    return {
      name: name, n: n, lam: lam, mu: mu, w: w, mueff: me, r: mulberry32(seed), seed: seed,
      cs: cs, ds: 1 + 2 * Math.max(0, Math.sqrt((me - 1) / (n + 1)) - 1) + cs,
      cc: (4 + me / n) / (n + 4 + 2 * me / n),
      c1: opts.rankOne ? c1 : 0, cmu: opts.rankMu ? cmu : 0, csa: opts.csa,
      chiN: Math.sqrt(n) * (1 - 1 / (4 * n) + 1 / (21 * n * n)),
      m: FUNCS[name].m0.slice(), sigma: FUNCS[name].sigma0,
      C: [[1, 0], [0, 1]], B: [[1, 0], [0, 1]], D: [1, 1], ps: [0, 0], pc: [0, 0], g: 0, evals: 0, nps: 0, hs: 1
    };
  }

  // One generation; mutates es and returns the sampled points and the distribution they came from.
  function step(es) {
    var lam = es.lam, mu = es.mu, B = es.B, D = es.D, m = es.m, sigma = es.sigma, k, i, j;
    var Y = [], X = [], F = [];
    for (k = 0; k < lam; k++) {
      var z0 = normal(es.r), z1 = normal(es.r);
      var d0 = D[0] * z0, d1 = D[1] * z1;
      var y = [B[0][0] * d0 + B[0][1] * d1, B[1][0] * d0 + B[1][1] * d1];
      var x = [m[0] + sigma * y[0], m[1] + sigma * y[1]];
      Y.push(y); X.push(x); F.push(fValue(es.name, x));
    }
    es.evals += lam;
    var order = [];
    for (k = 0; k < lam; k++) order.push(k);
    order.sort(function (a, b) { return F[a] - F[b] || a - b; });
    var sel = order.slice(0, mu);
    var yw = [0, 0];
    for (j = 0; j < 2; j++) for (i = 0; i < mu; i++) yw[j] += es.w[i] * Y[sel[i]][j];
    var mOld = m.slice(), Bold = B, Dold = D, sigmaOld = sigma, Cold = es.C;
    es.m = [m[0] + sigma * yw[0], m[1] + sigma * yw[1]];
    var bt0 = (B[0][0] * yw[0] + B[1][0] * yw[1]) / D[0], bt1 = (B[0][1] * yw[0] + B[1][1] * yw[1]) / D[1];
    var cy = [B[0][0] * bt0 + B[0][1] * bt1, B[1][0] * bt0 + B[1][1] * bt1];
    es.g += 1;
    var a = Math.sqrt(es.cs * (2 - es.cs) * es.mueff);
    es.ps = [(1 - es.cs) * es.ps[0] + a * cy[0], (1 - es.cs) * es.ps[1] + a * cy[1]];
    var nps = Math.hypot(es.ps[0], es.ps[1]);
    if (es.csa) es.sigma = sigma * Math.exp((es.cs / es.ds) * (nps / es.chiN - 1));
    var hs = nps / Math.sqrt(1 - Math.pow(1 - es.cs, 2 * es.g)) < (1.4 + 2 / (es.n + 1)) * es.chiN ? 1 : 0;
    var ac = Math.sqrt(es.cc * (2 - es.cc) * es.mueff);
    es.pc = [(1 - es.cc) * es.pc[0] + hs * ac * yw[0], (1 - es.cc) * es.pc[1] + hs * ac * yw[1]];
    var delta = (1 - hs) * es.cc * (2 - es.cc);
    var keep = 1 + es.c1 * delta - es.c1 - es.cmu;
    var Cn = [[0, 0], [0, 0]], r, c;
    for (r = 0; r < 2; r++) for (c = 0; c < 2; c++) {
      var rm = 0;
      for (i = 0; i < mu; i++) rm += es.w[i] * Y[sel[i]][r] * Y[sel[i]][c];
      Cn[r][c] = keep * Cold[r][c] + es.c1 * es.pc[r] * es.pc[c] + es.cmu * rm;
    }
    Cn[0][1] = Cn[1][0] = (Cn[0][1] + Cn[1][0]) / 2;
    es.C = Cn;
    var e = eig2(Cn);
    es.B = e.B; es.D = e.D; es.nps = nps; es.hs = hs;
    return { X: X, F: F, sel: sel, mOld: mOld, Bold: Bold, Dold: Dold, sigmaOld: sigmaOld };
  }

  function axisAngle(es) {
    var d = Math.atan2(es.B[1][0], es.B[0][0]) * 180 / Math.PI;
    return ((d + 90) % 180 + 180) % 180 - 90;
  }

  // Line segments of the contour f = level on a grid (marching squares, saddles resolved arbitrarily).
  function contourSegments(vals, nx, ny, level) {
    var segs = [], i, j;
    function interp(p, q, vp, vq) { var t = (level - vp) / (vq - vp); return [p[0] + t * (q[0] - p[0]), p[1] + t * (q[1] - p[1])]; }
    for (j = 0; j < ny - 1; j++) for (i = 0; i < nx - 1; i++) {
      var c = [[i, j], [i + 1, j], [i + 1, j + 1], [i, j + 1]];
      var v = c.map(function (p) { return vals[p[1] * nx + p[0]]; });
      var pts = [];
      for (var e = 0; e < 4; e++) {
        var a = e, b = (e + 1) % 4;
        if ((v[a] < level) !== (v[b] < level)) pts.push(interp(c[a], c[b], v[a], v[b]));
      }
      if (pts.length >= 2) segs.push([pts[0], pts[1]]);
      if (pts.length === 4) segs.push([pts[2], pts[3]]);
    }
    return segs;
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
  function fmt(v) {
    if (v === 0) return '0';
    var a = Math.abs(v);
    return a >= 0.01 && a < 1e4 ? v.toFixed(a < 1 ? 4 : 3) : v.toExponential(2);
  }

  function mount(root) {
    while (root.firstChild) root.removeChild(root.firstChild);
    var st = { name: 'ellipse', seed: 1, opts: { rankOne: true, rankMu: true, csa: true }, follow: false };

    var c1 = html('div', { 'class': 'demo-controls' }, root);
    var sel = html('select', { 'aria-label': 'objective function' }, c1);
    Object.keys(FUNCS).forEach(function (k) { html('option', { value: k }, sel, FUNCS[k].label); });
    var bStep = html('button', { type: 'button' }, c1, 'Step');
    var b10 = html('button', { type: 'button' }, c1, 'Run 10');
    var bReset = html('button', { type: 'button' }, c1, 'Reset');
    var bSeed = html('button', { type: 'button' }, c1, 'New seed');
    var c2 = html('div', { 'class': 'demo-controls' }, root);
    function check(label, on) {
      var lab = html('label', {}, c2);
      var box = html('input', { type: 'checkbox' }, lab);
      box.checked = on;
      lab.appendChild(document.createTextNode(' ' + label));
      return box;
    }
    var cbOne = check('rank-one update', true), cbMu = check('rank-μ update', true),
        cbCsa = check('step-size control', true), cbFollow = check('zoom to distribution', false);

    var W = 400, H = 400, PAD = 6;
    var svg = el('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img', style: 'max-width: 520px; margin: 0 auto',
                          'aria-label': 'Contours of the function, the search distribution as an ellipse, and the sampled points' }, root);
    var HW = 400, HH = 120;
    var hsvg = el('svg', { viewBox: '0 0 ' + HW + ' ' + HH, role: 'img', style: 'max-width: 520px; margin: 0.5rem auto 0',
                           'aria-label': 'History of log10 f(m) and log10 sigma by generation' }, root);
    var readout = html('div', { 'class': 'demo-readout' }, root);
    readout.setAttribute('aria-live', 'polite');
    html('div', { 'class': 'demo-readout' }, root,
         'Dashed ellipse: the distribution the generation sampled from (one standard deviation, σ²C). ' +
         'Orange dots: the 3 selected of 6 samples, numbered by rank; hollow: rejected. Solid ellipse: the updated ' +
         'distribution around the new mean. Yellow arrow: σ·p_c, the evolution path. + marks the optimum.');

    function reset() {
      st.es = create(st.name, st.seed, st.opts);
      st.last = null;
      st.hist = [{ g: 0, f: fValue(st.name, st.es.m), sigma: st.es.sigma }];
      st.trail = [st.es.m.slice()];
      draw();
    }

    function view() {
      var v = FUNCS[st.name].view;
      if (!st.follow) return v;
      var es = st.es, h = Math.max(4 * es.sigma * es.D[0], 1e-12);
      return [es.m[0] - h, es.m[0] + h, es.m[1] - h, es.m[1] + h];
    }

    function draw() {
      var es = st.es, v = view(), i, j;
      function sx(x) { return PAD + (x - v[0]) / (v[1] - v[0]) * (W - 2 * PAD); }
      function sy(y) { return H - PAD - (y - v[2]) / (v[3] - v[2]) * (H - 2 * PAD); }
      while (svg.firstChild) svg.removeChild(svg.firstChild);
      el('rect', { x: PAD, y: PAD, width: W - 2 * PAD, height: H - 2 * PAD, fill: COL.surface, stroke: COL.grid }, svg);
      // contours at log-spaced levels between the smallest and largest value in view
      var nx = 81, ny = 81, vals = [], lo = Infinity, hi = -Infinity;
      for (j = 0; j < ny; j++) for (i = 0; i < nx; i++) {
        var fv = fValue(st.name, [v[0] + i / (nx - 1) * (v[1] - v[0]), v[2] + j / (ny - 1) * (v[3] - v[2])]);
        vals.push(fv);
        if (fv > 0) { lo = Math.min(lo, fv); hi = Math.max(hi, fv); }
      }
      var llo = Math.log10(lo), lhi = Math.log10(hi), d = '';
      for (var L = 0; L < 9; L++) {
        var lev = Math.pow(10, llo + (lhi - llo) * (L + 0.5) / 9);
        contourSegments(vals, nx, ny, lev).forEach(function (sg) {
          function px(p) { return sx(v[0] + p[0] / (nx - 1) * (v[1] - v[0])).toFixed(1) + ',' + sy(v[2] + p[1] / (ny - 1) * (v[3] - v[2])).toFixed(1); }
          d += 'M' + px(sg[0]) + 'L' + px(sg[1]);
        });
      }
      el('path', { d: d, stroke: COL.muted, 'stroke-opacity': 0.45, 'stroke-width': 1, fill: 'none' }, svg);
      var clip = el('clipPath', { id: 'cma2d-clip-' + mountId }, svg);
      el('rect', { x: PAD, y: PAD, width: W - 2 * PAD, height: H - 2 * PAD }, clip);
      var g = el('g', { 'clip-path': 'url(#cma2d-clip-' + mountId + ')' }, svg);
      // optimum
      var o = FUNCS[st.name].opt;
      el('path', { d: 'M' + (sx(o[0]) - 7) + ',' + sy(o[1]) + 'h14M' + sx(o[0]) + ',' + (sy(o[1]) - 7) + 'v14',
                   stroke: COL.text, 'stroke-width': 1.5 }, g);
      // trail of the mean
      el('polyline', { points: st.trail.map(function (p) { return sx(p[0]).toFixed(1) + ',' + sy(p[1]).toFixed(1); }).join(' '),
                       fill: 'none', stroke: COL.accent, 'stroke-width': 1.2, 'stroke-opacity': 0.7 }, g);
      function ellipse(m, sigma, B, D, attrs) {
        var pts = [];
        for (var t = 0; t <= 64; t++) {
          var a = t / 64 * 2 * Math.PI, c0 = D[0] * Math.cos(a), c1 = D[1] * Math.sin(a);
          pts.push(sx(m[0] + sigma * (B[0][0] * c0 + B[0][1] * c1)).toFixed(1) + ',' +
                   sy(m[1] + sigma * (B[1][0] * c0 + B[1][1] * c1)).toFixed(1));
        }
        attrs.points = pts.join(' ');
        attrs.fill = 'none';
        el('polyline', attrs, g);
      }
      var last = st.last;
      if (last) {
        ellipse(last.mOld, last.sigmaOld, last.Bold, last.Dold, { stroke: COL.s[0], 'stroke-width': 1.5, 'stroke-dasharray': '5 4' });
        last.X.forEach(function (x, k) {
          var rank = last.sel.indexOf(k);
          if (rank < 0) el('circle', { cx: sx(x[0]), cy: sy(x[1]), r: 4, fill: 'none', stroke: COL.muted, 'stroke-width': 1.5 }, g);
        });
        last.sel.forEach(function (k, rank) {
          var x = last.X[k];
          el('circle', { cx: sx(x[0]), cy: sy(x[1]), r: 5, fill: COL.s[1] }, g);
          el('text', { x: sx(x[0]) + 7, y: sy(x[1]) - 6, fill: COL.s[1], 'font-size': 12 }, g).textContent = String(rank + 1);
        });
        el('circle', { cx: sx(last.mOld[0]), cy: sy(last.mOld[1]), r: 3, fill: COL.s[0] }, g);
      }
      ellipse(es.m, es.sigma, es.B, es.D, { stroke: COL.s[0], 'stroke-width': 2.2 });
      var tip = [es.m[0] + es.sigma * es.pc[0], es.m[1] + es.sigma * es.pc[1]];
      var x0 = sx(es.m[0]), y0 = sy(es.m[1]), x1 = sx(tip[0]), y1 = sy(tip[1]);
      var len = Math.hypot(x1 - x0, y1 - y0);
      if (len > 2) {
        var ux = (x1 - x0) / len, uy = (y1 - y0) / len;
        el('line', { x1: x0, y1: y0, x2: x1, y2: y1, stroke: COL.s[3], 'stroke-width': 2 }, g);
        el('path', { d: 'M' + x1 + ',' + y1 + 'L' + (x1 - 8 * ux - 4 * uy) + ',' + (y1 - 8 * uy + 4 * ux) +
                        'L' + (x1 - 8 * ux + 4 * uy) + ',' + (y1 - 8 * uy - 4 * ux) + 'Z', fill: COL.s[3] }, g);
      }
      el('circle', { cx: x0, cy: y0, r: 4.5, fill: COL.s[2], stroke: COL.surface, 'stroke-width': 1 }, g);
      el('text', { x: W - PAD - 4, y: H - PAD - 6, 'text-anchor': 'end', fill: COL.muted, 'font-size': 11 }, svg).textContent =
        'x1 ' + fmt(v[0]) + ' to ' + fmt(v[1]) + ',  x2 ' + fmt(v[2]) + ' to ' + fmt(v[3]);
      drawHistory();
      var lines = [
        'generation ' + es.g + '   evaluations ' + es.evals + '   f(m) = ' + fmt(fValue(st.name, es.m)),
        'm = (' + fmt(es.m[0]) + ', ' + fmt(es.m[1]) + ')   σ = ' + fmt(es.sigma) + '   |p_σ| / E|N(0,I)| = ' + fmt(es.nps / es.chiN) +
          '   h_σ = ' + es.hs,
        'C = [' + fmt(es.C[0][0]) + ', ' + fmt(es.C[0][1]) + '; ' + fmt(es.C[1][0]) + ', ' + fmt(es.C[1][1]) + ']   axis ratio √(λ1/λ2) = ' +
          fmt(es.D[0] / es.D[1]) + '   long axis at ' + axisAngle(es).toFixed(1) + '°',
        'seed ' + st.seed + (st.name === 'ellipse' ? '   (the ellipse’s long axis is at 30°; the ideal axis ratio is 10)' : '')
      ];
      readout.textContent = '';
      lines.forEach(function (line, i) {
        if (i) readout.appendChild(document.createElement('br'));
        readout.appendChild(document.createTextNode(line));
      });
    }

    function drawHistory() {
      while (hsvg.firstChild) hsvg.removeChild(hsvg.firstChild);
      var L = 34, R = 70, T = 8, B = 20, hs = st.hist;
      var gmax = Math.max(20, hs[hs.length - 1].g);
      var ys = [];
      hs.forEach(function (h) { ys.push(Math.log10(Math.max(h.f, 1e-300)), Math.log10(h.sigma)); });
      var ymin = Math.floor(Math.min.apply(null, ys)), ymax = Math.ceil(Math.max.apply(null, ys));
      if (ymax - ymin < 2) ymax = ymin + 2;
      function px(gn) { return L + gn / gmax * (HW - L - R); }
      function py(y) { return T + (ymax - y) / (ymax - ymin) * (HH - T - B); }
      var stepY = Math.max(1, Math.ceil((ymax - ymin) / 4));
      for (var y = ymin; y <= ymax; y += stepY) {
        el('line', { x1: L, x2: HW - R, y1: py(y), y2: py(y), stroke: COL.grid }, hsvg);
        el('text', { x: L - 4, y: py(y) + 4, 'text-anchor': 'end', fill: COL.muted, 'font-size': 11 }, hsvg).textContent = y;
      }
      el('text', { x: HW - R, y: HH - 4, 'text-anchor': 'end', fill: COL.muted, 'font-size': 11 }, hsvg).textContent = 'generation (0 to ' + gmax + ')';
      el('text', { x: L, y: HH - 4, fill: COL.muted, 'font-size': 11 }, hsvg).textContent = 'log10';
      var pf = hs.map(function (h) { return px(h.g).toFixed(1) + ',' + py(Math.log10(Math.max(h.f, 1e-300))).toFixed(1); }).join(' ');
      var ps = hs.map(function (h) { return px(h.g).toFixed(1) + ',' + py(Math.log10(h.sigma)).toFixed(1); }).join(' ');
      el('polyline', { points: pf, fill: 'none', stroke: COL.s[0], 'stroke-width': 2 }, hsvg);
      el('polyline', { points: ps, fill: 'none', stroke: COL.s[1], 'stroke-width': 2, 'stroke-dasharray': '5 3' }, hsvg);
      var lastH = hs[hs.length - 1];
      var yf = py(Math.log10(Math.max(lastH.f, 1e-300))), ysg = py(Math.log10(lastH.sigma));
      if (Math.abs(yf - ysg) < 12) { if (yf < ysg) { yf -= 6; ysg += 6; } else { yf += 6; ysg -= 6; } }
      el('text', { x: px(lastH.g) + 4, y: yf + 4, fill: COL.s[0], 'font-size': 11 }, hsvg).textContent = 'f(m)';
      el('text', { x: px(lastH.g) + 4, y: ysg + 4, fill: COL.s[1], 'font-size': 11 }, hsvg).textContent = 'σ';
    }

    function run(k) {
      for (var i = 0; i < k; i++) {
        st.last = step(st.es);
        st.hist.push({ g: st.es.g, f: fValue(st.name, st.es.m), sigma: st.es.sigma });
        st.trail.push(st.es.m.slice());
      }
      draw();
    }

    var mountId = ++mounted;
    sel.addEventListener('change', function () { st.name = sel.value; reset(); });
    bStep.addEventListener('click', function () { run(1); });
    b10.addEventListener('click', function () { run(10); });
    bReset.addEventListener('click', reset);
    bSeed.addEventListener('click', function () { st.seed += 1; reset(); });
    cbOne.addEventListener('change', function () { st.opts.rankOne = cbOne.checked; reset(); });
    cbMu.addEventListener('change', function () { st.opts.rankMu = cbMu.checked; reset(); });
    cbCsa.addEventListener('change', function () { st.opts.csa = cbCsa.checked; reset(); });
    cbFollow.addEventListener('change', function () { st.follow = cbFollow.checked; draw(); });

    reset();

    if (location.search.indexOf('demotest') >= 0) {
      run(60);
      cbFollow.checked = true; st.follow = true; draw();
      sel.value = 'rosenbrock'; st.name = 'rosenbrock'; reset(); run(40);
      cbOne.checked = false; st.opts.rankOne = false; reset(); run(20);
      cbOne.checked = true; st.opts.rankOne = true;
      cbCsa.checked = false; st.opts.csa = false; reset(); run(20);
      cbCsa.checked = true; st.opts.csa = true;
      st.seed = 2; reset(); run(10);
      cbFollow.checked = false; st.follow = false;
      sel.value = 'ellipse'; st.name = 'ellipse'; st.seed = 1; reset(); run(12);
    }
  }

  var mounted = 0;

  function init() {
    var roots = document.querySelectorAll('.demo[data-demo="cma-es-2d"]');
    for (var i = 0; i < roots.length; i++) mount(roots[i]);
  }

  if (typeof document !== 'undefined') {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
    else init();
  }

  if (typeof module !== 'undefined') module.exports = { create: create, step: step, fValue: fValue, axisAngle: axisAngle, eig2: eig2 };
})();
