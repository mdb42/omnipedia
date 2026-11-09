/* NK landscape explorer for /wiki/fitness-landscapes. Every point of a small NK landscape is
   drawn by its Hamming distance to the global optimum (x) and its fitness (y). Change K and
   watch local optima multiply and the fitness-distance correlation fade; press Climb to run
   steepest ascent from a random start. The landscape is built exactly as in
   tools/experiments/evolution/nk_demo_check.py (mulberry32 generator, locus i reads loci
   i..i+K around a ring), which reproduces the numbers quoted in the article. */
(function () {
  'use strict';

  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', surface: '#16161e', surface2: '#1e1e2a',
              accent: '#7c8cf8',
              s: ['#3987e5', '#d95926', '#199e70', '#c98500', '#d55181', '#008300', '#9085e9', '#e66767'] };
  var SVGNS = 'http://www.w3.org/2000/svg';

  /* ---- computation (pure functions) ---- */

  function mulberry32(a) {
    return function () {
      a = (a + 0x6D2B79F5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  // Fitness of every point of an NK landscape: mean over loci of a table lookup.
  function makeNK(N, K, seed) {
    var rnd = mulberry32(seed), M = 1 << (K + 1), contrib = [], i, j, x;
    for (i = 0; i < N; i++) {
      var row = new Float64Array(M);
      for (j = 0; j < M; j++) row[j] = rnd();
      contrib.push(row);
    }
    var size = 1 << N, f = new Float64Array(size);
    for (x = 0; x < size; x++) {
      var tot = 0;
      for (i = 0; i < N; i++) {
        var idx = 0;
        for (j = 0; j <= K; j++) idx |= ((x >> ((i + j) % N)) & 1) << j;
        tot += contrib[i][idx];
      }
      f[x] = tot / N;
    }
    return f;
  }

  function popcount(x) { var c = 0; while (x) { c += x & 1; x >>= 1; } return c; }

  function analyse(f, N) {
    var size = f.length, best = 0, x, i, nLocal = 0, local = new Uint8Array(size);
    for (x = 1; x < size; x++) if (f[x] > f[best]) best = x;
    for (x = 0; x < size; x++) {
      var ok = 1;
      for (i = 0; i < N; i++) if (f[x ^ (1 << i)] > f[x]) { ok = 0; break; }
      local[x] = ok; nLocal += ok;
    }
    var dist = new Float64Array(size);
    for (x = 0; x < size; x++) dist[x] = popcount(x ^ best);
    // fitness-distance correlation and the one-step correlation over all edges
    var fdc = corr(f, dist), a = [], b = [];
    for (x = 0; x < size; x++) for (i = 0; i < N; i++) { a.push(f[x]); b.push(f[x ^ (1 << i)]); }
    // steepest ascent from every start: share that ends at the global optimum
    var reach = 0;
    for (x = 0; x < size; x++) { var p = climb(f, N, x); if (p[p.length - 1] === best) reach++; }
    return { best: best, local: local, nLocal: nLocal, dist: dist, fdc: fdc, rho1: corr(a, b),
             reach: reach / size };
  }

  function corr(u, v) {
    var n = u.length, mu = 0, mv = 0, i;
    for (i = 0; i < n; i++) { mu += u[i]; mv += v[i]; }
    mu /= n; mv /= n;
    var suv = 0, suu = 0, svv = 0;
    for (i = 0; i < n; i++) { var du = u[i] - mu, dv = v[i] - mv; suv += du * dv; suu += du * du; svv += dv * dv; }
    return suv / Math.sqrt(suu * svv);
  }

  // Steepest ascent: move to the best neighbour while it is strictly better (ties: lowest bit).
  function climb(f, N, x) {
    var path = [x];
    for (;;) {
      var nb = -1, fb = f[x];
      for (var i = 0; i < N; i++) { var y = x ^ (1 << i); if (f[y] > fb) { fb = f[y]; nb = y; } }
      if (nb < 0) return path;
      x = nb; path.push(x);
    }
  }

  function rho1Theory(N, K) { var M = Math.pow(2, K + 1); return 1 - (K + 1) / N * M / (M - 1); }

  /* ---- drawing ---- */

  function el(tag, attrs, parent) {
    var e = document.createElementNS(SVGNS, tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }

  function mount(root) {
    while (root.firstChild) root.removeChild(root.firstChild);
    var state = { N: 10, K: 2, seed: 1, path: null, climbs: 0, startRnd: mulberry32(99) };

    var controls = document.createElement('div');
    controls.className = 'demo-controls';
    function labelled(text, input) {
      var lab = document.createElement('label');
      lab.textContent = text + ' ';
      lab.appendChild(input);
      controls.appendChild(lab);
      return lab;
    }
    var nSel = document.createElement('select');
    [8, 10, 12].forEach(function (v) {
      var o = document.createElement('option'); o.value = v; o.textContent = v;
      if (v === 10) o.selected = true; nSel.appendChild(o);
    });
    labelled('N', nSel);
    var kIn = document.createElement('input');
    kIn.type = 'range'; kIn.min = 0; kIn.max = 9; kIn.value = 2;
    kIn.setAttribute('aria-label', 'K, the number of other loci each locus depends on');
    var kLab = labelled('K', kIn);
    var kOut = document.createElement('span');
    kLab.appendChild(kOut);
    function button(text, fn) {
      var b = document.createElement('button');
      b.type = 'button'; b.textContent = text; b.addEventListener('click', fn);
      controls.appendChild(b); return b;
    }
    var climbBtn = button('Climb', function () {
      var size = 1 << state.N;
      var start = Math.floor(state.startRnd() * size);
      state.path = climb(state.f, state.N, start);
      state.climbs++;
      draw();
    });
    var newBtn = button('New instance', function () { state.seed++; rebuild(); });
    root.appendChild(controls);

    // a narrower viewBox on phones keeps the axis labels legible after scaling
    var W = root.clientWidth && root.clientWidth < 520 ? 380 : 640, H = 330, L = 46, R = 14, T = 14, B = 40;
    var svg = el('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img',
                          'aria-label': 'Fitness against distance to the global optimum for every point of the fitness landscape' });
    root.appendChild(svg);
    var out = document.createElement('div');
    out.className = 'demo-readout';
    out.setAttribute('aria-live', 'polite');
    out.style.marginTop = '0.5rem';
    root.appendChild(out);

    function rebuild() {
      state.f = makeNK(state.N, state.K, state.seed);
      state.A = analyse(state.f, state.N);
      state.path = null;
      draw();
    }

    function draw() {
      var N = state.N, f = state.f, A = state.A, size = f.length, x;
      kOut.textContent = ' ' + state.K;
      var fmin = Infinity, fmax = -Infinity;
      for (x = 0; x < size; x++) { fmin = Math.min(fmin, f[x]); fmax = Math.max(fmax, f[x]); }
      var lo = Math.floor(fmin * 20) / 20, hi = Math.ceil(fmax * 20) / 20;
      function sx(d) { return L + d / N * (W - L - R); }
      function sy(v) { return H - B - (v - lo) / (hi - lo) * (H - T - B); }
      function jit(x) { return (((x * 2654435761) >>> 0) % 1000 / 1000 - 0.5) * 0.55; }
      while (svg.firstChild) svg.removeChild(svg.firstChild);
      var g = el('g', {}, svg), d, v;
      for (d = 0; d <= N; d++) {
        el('line', { x1: sx(d), x2: sx(d), y1: sy(lo), y2: sy(hi), stroke: COL.grid }, g);
        el('text', { x: sx(d), y: H - B + 15, fill: COL.muted, 'font-size': 12, 'text-anchor': 'middle' }, g).textContent = d;
      }
      for (v = Math.ceil(lo * 10 - 1e-9) / 10; v <= hi + 1e-9; v = Math.round(v * 10 + 1) / 10) {
        el('line', { x1: sx(0), x2: sx(N), y1: sy(v), y2: sy(v), stroke: COL.grid }, g);
        el('text', { x: L - 6, y: sy(v) + 4, fill: COL.muted, 'font-size': 12, 'text-anchor': 'end' }, g).textContent = v.toFixed(1);
      }
      el('text', { x: (L + W - R) / 2, y: H - 6, fill: COL.text, 'font-size': 13, 'text-anchor': 'middle' }, g)
        .textContent = 'Hamming distance to the global optimum';
      el('text', { x: 13, y: (T + H - B) / 2, fill: COL.text, 'font-size': 13, 'text-anchor': 'middle',
                   transform: 'rotate(-90 13 ' + ((T + H - B) / 2) + ')' }, g).textContent = 'fitness';
      var r = N === 12 ? 1.3 : 1.9;
      var pts = el('g', { fill: COL.s[0], 'fill-opacity': 0.45 }, g);
      for (x = 0; x < size; x++) {
        if (A.local[x]) continue;
        el('circle', { cx: (sx(A.dist[x] + jit(x))).toFixed(1), cy: sy(f[x]).toFixed(1), r: r }, pts);
      }
      for (x = 0; x < size; x++) {
        if (!A.local[x] || x === A.best) continue;
        var cx = sx(A.dist[x] + jit(x)), cy = sy(f[x]);
        el('polygon', { points: [cx, cy - 4.5, cx + 4, cy, cx, cy + 4.5, cx - 4, cy].join(' '),
                        fill: COL.s[1], stroke: '#0f0f13', 'stroke-width': 0.6 }, g);
      }
      var bx = sx(0), by = sy(f[A.best]);
      el('circle', { cx: bx, cy: by, r: 6, fill: COL.s[3], stroke: '#0f0f13' }, g);
      if (state.path) {
        var pp = state.path.map(function (y) { return sx(A.dist[y] + jit(y)).toFixed(1) + ',' + sy(f[y]).toFixed(1); });
        el('polyline', { points: pp.join(' '), fill: 'none', stroke: COL.text, 'stroke-width': 1.6 }, g);
        state.path.forEach(function (y, k) {
          el('circle', { cx: sx(A.dist[y] + jit(y)), cy: sy(f[y]), r: k === 0 ? 3.5 : 2.5, fill: COL.text }, g);
        });
      }
      var end = state.path ? state.path[state.path.length - 1] : -1;
      var msg = 'N = ' + N + ', K = ' + state.K + ', instance ' + state.seed + ': ' + A.nLocal +
                ' local optima of ' + size + ' points (orange diamonds; the yellow circle is the global optimum). ' +
                'FDC ' + A.fdc.toFixed(3) + '. One-step correlation ρ(1) ' + A.rho1.toFixed(3) +
                ' (formula, averaged over instances: ' + rho1Theory(N, state.K).toFixed(3) + '). Steepest ascent from every start reaches the global optimum ' +
                (100 * A.reach).toFixed(1) + '% of the time.';
      if (state.path) {
        msg += ' Last climb: ' + (state.path.length - 1) + ' steps from distance ' + A.dist[state.path[0]] +
               ', stopped at ' + (end === A.best ? 'the global optimum.' : 'a local optimum of fitness ' + f[end].toFixed(3) +
               ' (global ' + f[A.best].toFixed(3) + ').');
      }
      out.textContent = msg;
    }

    nSel.addEventListener('change', function () {
      state.N = +nSel.value;
      kIn.max = state.N - 1;
      if (state.K > state.N - 1) { state.K = state.N - 1; kIn.value = state.K; }
      rebuild();
    });
    kIn.addEventListener('input', function () { state.K = +kIn.value; rebuild(); });
    rebuild();

    if (location.search.indexOf('demotest') >= 0) {
      // the article's numbers for the default landscape (N = 10, K = 2, landscape 1)
      var want = { nLocal: 8, fdc: -0.3544, reach: 0.2910 };
      if (state.A.nLocal !== want.nLocal) console.error('local optima mismatch', state.A.nLocal);
      if (Math.abs(state.A.fdc - want.fdc) > 1e-4) console.error('FDC mismatch', state.A.fdc);
      if (Math.abs(state.A.reach - want.reach) > 5e-4) console.error('reach mismatch', state.A.reach);
      kIn.value = 6; kIn.dispatchEvent(new Event('input'));
      for (var t = 0; t < 3; t++) climbBtn.click();
      nSel.value = 12; nSel.dispatchEvent(new Event('change'));
      newBtn.click();
      climbBtn.click();
    }
  }

  function init() {
    var nodes = document.querySelectorAll('.demo[data-demo="nk-landscape"]');
    for (var i = 0; i < nodes.length; i++) mount(nodes[i]);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
