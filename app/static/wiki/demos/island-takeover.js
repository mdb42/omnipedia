/* Takeover in an island model, for /wiki/island-model-genetic-algorithms.
   256 individuals in 8 islands of 32, selection only, as in
   tools/experiments/evolution/island_dynamics.py part 2: one individual is better than the
   rest; each generation every slot holds a binary tournament among two members of its own
   island (drawn with replacement) and takes the winner if it is strictly fitter. Every tau
   generations every island holding the best sends one copy along each outgoing link of the
   topology, replacing a member that is not the best. The readout compares the takeover time
   with diameter x tau, and "30 runs" gives the median over 30 seeded runs (the article's
   medians come from numpy's generator, so they agree in distribution, not run for run). */
(function () {
  'use strict';

  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', surface: '#16161e', surface2: '#1e1e2a',
              accent: '#7c8cf8', s: ['#3987e5', '#d95926', '#199e70', '#c98500'] };
  var SVGNS = 'http://www.w3.org/2000/svg';
  var M = 8, SIZE = 32, N = M * SIZE, MAXG = 400;

  /* ---- computation (pure functions) ---- */

  function mulberry32(a) {
    return function () {
      a = (a + 0x6D2B79F5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  // sources[i] lists the islands that send to island i
  function topology(name) {
    var s = [], i, k;
    for (i = 0; i < M; i++) {
      if (name === 'ring1') s.push([(i + M - 1) % M]);
      else if (name === 'ring2') s.push([(i + M - 1) % M, (i + 1) % M]);
      else if (name === 'torus') {
        var r = Math.floor(i / 4), c = i % 4;
        s.push([((r + 1) % 2) * 4 + c, r * 4 + (c + 3) % 4, r * 4 + (c + 1) % 4]);
      } else if (name === 'cube') { var l = []; for (k = 0; k < 3; k++) l.push(i ^ (1 << k)); s.push(l); }
      else { var a = []; for (k = 0; k < M; k++) if (k !== i) a.push(k); s.push(a); }
    }
    return s;
  }

  function diameter(src) {
    var out = [], i, worst = 0;
    for (i = 0; i < M; i++) out.push([]);
    src.forEach(function (l, i) { l.forEach(function (j) { out[j].push(i); }); });
    for (var s0 = 0; s0 < M; s0++) {
      var dist = {}, q = [s0]; dist[s0] = 0;
      while (q.length) {
        var u = q.shift();
        out[u].forEach(function (v) { if (!(v in dist)) { dist[v] = dist[u] + 1; q.push(v); } });
      }
      for (var k in dist) worst = Math.max(worst, dist[k]);
    }
    return worst;
  }

  function newRun(seed) {
    var rnd = mulberry32(seed), fit = new Uint8Array(N);
    fit[Math.floor(rnd() * N)] = 1;
    return { rnd: rnd, fit: fit, g: 0, curve: [1 / N] };
  }

  function step(run, src, tau) {
    var fit = run.fit, rnd = run.rnd, next = new Uint8Array(N), i;
    for (i = 0; i < N; i++) {
      var base = Math.floor(i / SIZE) * SIZE;
      var a = fit[base + Math.floor(rnd() * SIZE)], b = fit[base + Math.floor(rnd() * SIZE)];
      next[i] = Math.max(fit[i], a, b);
    }
    run.g++;
    if (run.g % tau === 0) {
      var has = [];
      for (i = 0; i < M; i++) has.push(islandCount(next, i) > 0);
      for (i = 0; i < M; i++) {
        src[i].forEach(function (j) {
          if (!has[j]) return;
          for (var k = i * SIZE; k < (i + 1) * SIZE; k++) if (!next[k]) { next[k] = 1; break; }
        });
      }
    }
    run.fit = next;
    run.curve.push(share(next));
  }

  function islandCount(fit, i) {
    var c = 0;
    for (var k = i * SIZE; k < (i + 1) * SIZE; k++) c += fit[k];
    return c;
  }

  function share(fit) { var c = 0; for (var i = 0; i < N; i++) c += fit[i]; return c / N; }

  function takeoverTime(seed, src, tau) {
    var r = newRun(seed);
    while (share(r.fit) < 1 && r.g < 5000) step(r, src, tau);
    return r.g;
  }

  function median(xs) {
    var s = xs.slice().sort(function (a, b) { return a - b; }), n = s.length;
    return n % 2 ? s[(n - 1) / 2] : (s[n / 2 - 1] + s[n / 2]) / 2;
  }

  /* ---- drawing ---- */

  function el(tag, attrs, parent) {
    var e = document.createElementNS(SVGNS, tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }

  var NAMES = { ring1: 'one-way ring', ring2: 'two-way ring', torus: '2 × 4 torus', cube: 'hypercube', full: 'complete' };

  function mount(root) {
    while (root.firstChild) root.removeChild(root.firstChild);
    var state = { topo: 'ring1', tau: 5, seed: 1, timer: null, batch: '' };
    var src = topology(state.topo), run = newRun(state.seed);

    var controls = document.createElement('div');
    controls.className = 'demo-controls';
    function labelled(text, input) {
      var lab = document.createElement('label');
      lab.textContent = text + ' ';
      lab.appendChild(input);
      var o = document.createElement('span');
      lab.appendChild(o);
      controls.appendChild(lab);
      return o;
    }
    var sel = document.createElement('select');
    Object.keys(NAMES).forEach(function (k) {
      var o = document.createElement('option'); o.value = k; o.textContent = NAMES[k]; sel.appendChild(o);
    });
    labelled('topology', sel);
    var tauIn = document.createElement('input');
    tauIn.type = 'range'; tauIn.min = 1; tauIn.max = 30; tauIn.step = 1; tauIn.value = state.tau;
    tauIn.setAttribute('aria-label', 'migration interval');
    var tauOut = labelled('interval τ', tauIn);
    function button(text, fn) {
      var b = document.createElement('button'); b.type = 'button'; b.textContent = text;
      b.addEventListener('click', fn); controls.appendChild(b); return b;
    }
    var stepB = button('Step', function () { stop(); advance(1); });
    var runB = button('Run', function () { if (state.timer) stop(); else start(); });
    var resetB = button('New run', function () { stop(); state.seed++; run = newRun(state.seed); state.batch = ''; render(); });
    var batchB = button('30 runs', function () {
      var ts = [];
      for (var s = 1001; s <= 1030; s++) ts.push(takeoverTime(s, src, state.tau));
      state.batch = '30 runs: median takeover ' + median(ts) + ' generations (range ' +
        Math.min.apply(null, ts) + ' to ' + Math.max.apply(null, ts) + ').';
      render();
    });
    root.appendChild(controls);

    // phones: each island drawn as two rows of 16 cells in a narrower viewBox
    var narrow = root.clientWidth && root.clientWidth < 520;
    var FS = narrow ? 1.35 : 1;  // the narrow viewBox is drawn at about 0.7 scale on a phone
    var COLS = narrow ? 16 : 32, ROWS = SIZE / COLS, cw = narrow ? 13 : 12, ch = narrow ? 9 : 14;
    var W = narrow ? 380 : 640, H = narrow ? 420 : 330;
    var svg = el('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img',
                          'aria-label': 'Eight islands of 32 individuals; filled cells hold the best individual' });
    root.appendChild(svg);
    var out = document.createElement('div');
    out.className = 'demo-readout';
    out.setAttribute('aria-live', 'polite');
    out.style.marginTop = '0.5rem';
    root.appendChild(out);

    function advance(k) {
      for (var i = 0; i < k && share(run.fit) < 1 && run.g < MAXG; i++) step(run, src, state.tau);
      render();
    }
    function start() {
      runB.textContent = 'Pause';
      state.timer = setInterval(function () {
        if (share(run.fit) >= 1 || run.g >= MAXG) { stop(); return; }
        advance(1);
      }, 120);
    }
    function stop() {
      if (state.timer) clearInterval(state.timer);
      state.timer = null; runB.textContent = 'Run';
    }

    function render() {
      tauOut.textContent = ' ' + state.tau;
      while (svg.firstChild) svg.removeChild(svg.firstChild);
      // islands as rows of 32 cells
      var x0 = 70, y0 = 10, gap = 6, i, k, bh = ROWS * ch + (ROWS - 1) * 2;
      for (i = 0; i < M; i++) {
        var y = y0 + i * (bh + gap), c = islandCount(run.fit, i);
        el('text', { x: x0 - 8, y: y + bh / 2 + 4, fill: c ? COL.text : COL.muted, 'font-size': 12 * FS,
                     'text-anchor': 'end' }, svg).textContent = 'island ' + i;
        for (k = 0; k < SIZE; k++) {
          el('rect', { x: x0 + (k % COLS) * (cw + 2), y: y + Math.floor(k / COLS) * (ch + 2), width: cw, height: ch, rx: 2,
                       fill: run.fit[i * SIZE + k] ? COL.s[1] : COL.surface2,
                       stroke: COL.grid, 'stroke-width': 0.6 }, svg);
        }
        el('text', { x: x0 + COLS * (cw + 2) + 6, y: y + bh / 2 + 4, fill: COL.muted, 'font-size': 11 * FS }, svg)
          .textContent = c + '/32';
      }
      // share against generation
      var px = 70, pw = W - px - 20, py = y0 + M * (bh + gap) + 14, ph = H - py - 26;
      var gmax = Math.max(40, run.curve.length - 1);
      el('rect', { x: px, y: py, width: pw, height: ph, fill: 'none', stroke: COL.grid }, svg);
      [0, 0.5, 1].forEach(function (v) {
        var yy = py + ph - v * ph;
        el('text', { x: px - 6, y: yy + 4, fill: COL.muted, 'font-size': 11 * FS, 'text-anchor': 'end' }, svg).textContent = v;
      });
      for (var t = 0; t <= gmax; t += (gmax > 200 ? 50 : gmax > 80 ? 20 : 10)) {
        var xx = px + t / gmax * pw;
        el('line', { x1: xx, x2: xx, y1: py, y2: py + ph, stroke: COL.grid, 'stroke-width': 0.6 }, svg);
        el('text', { x: xx, y: py + ph + 14, fill: COL.muted, 'font-size': 11 * FS, 'text-anchor': 'middle' }, svg).textContent = t;
      }
      for (t = state.tau; t <= gmax; t += state.tau) {
        if (state.tau < 3) break;
        var xm = px + t / gmax * pw;
        el('line', { x1: xm, x2: xm, y1: py + ph - 5, y2: py + ph, stroke: COL.accent, 'stroke-width': 1 }, svg);
      }
      el('polyline', { points: run.curve.map(function (p, j) {
        return (px + j / gmax * pw).toFixed(1) + ',' + (py + ph - p * ph).toFixed(1); }).join(' '),
        fill: 'none', stroke: COL.s[0], 'stroke-width': 2 }, svg);
      el('text', { x: px + 6, y: py + 14, fill: COL.text, 'font-size': 11 * FS }, svg).textContent = 'share of the population that is the best';

      var d = diameter(src), sh = share(run.fit), reached = 0;
      for (i = 0; i < M; i++) if (islandCount(run.fit, i) > 0) reached++;
      var done = sh >= 1 ? ' Takeover complete at generation ' + run.g + '.' : '';
      out.textContent = NAMES[state.topo] + ': diameter ' + d + ', so diameter × τ = ' + (d * state.tau) +
        ' (add about 5 generations to fill the last island). Generation ' + run.g + ': ' +
        Math.round(sh * N) + ' of 256 are the best, in ' + reached + ' of 8 islands.' + done +
        (state.batch ? ' ' + state.batch : '');
    }

    sel.addEventListener('change', function () {
      stop(); state.topo = sel.value; src = topology(state.topo); run = newRun(state.seed); state.batch = ''; render();
    });
    tauIn.addEventListener('input', function () {
      stop(); state.tau = +tauIn.value; run = newRun(state.seed); state.batch = ''; render();
    });
    render();

    if (location.search.indexOf('demotest') >= 0) {
      if (diameter(topology('ring1')) !== 7 || diameter(topology('ring2')) !== 4 ||
          diameter(topology('torus')) !== 3 || diameter(topology('cube')) !== 3 ||
          diameter(topology('full')) !== 1) console.error('diameter mismatch');
      stepB.click(); stepB.click();
      sel.value = 'ring2'; sel.dispatchEvent(new Event('change'));
      tauIn.value = 5; tauIn.dispatchEvent(new Event('input'));
      resetB.click();
      advance(12);
      batchB.click();
    }
  }

  function init() {
    var nodes = document.querySelectorAll('.demo[data-demo="island-takeover"]');
    for (var i = 0; i < nodes.length; i++) mount(nodes[i]);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
