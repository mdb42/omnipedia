/* MAP-Elites on the planar arm, for /wiki/map-elites-and-novelty-search. The same benchmark
   and methods as tools/experiments/evolution/map_elites.py: a 12-joint arm with links of 1/12,
   genotype x in [0,1]^12 mapped to angles 2 pi (x - 0.5), behavior = end-effector position on
   a 50 x 50 grid over [-1,1]^2, quality q = 1 - var(angles) / pi^2. MAP-Elites (1,000 random
   genotypes, then batches of 100 parents drawn uniformly from the filled cells), a GA
   (population 100, binary tournament, elitism of one) and random sampling, all with Gaussian
   mutation of SD 0.1 clipped to [0,1]. The random numbers come from mulberry32, not numpy, so a
   run differs from the script's runs; over seeds the results match the article's table to
   within the spread it reports (checked by tools/experiments/evolution/map_elites_demo_check.js). */
(function () {
  'use strict';

  var N = 12, LINK = 1 / 12, GRID = 50, SIGMA = 0.1, BATCH = 100, INIT = 1000;
  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', surface: '#16161e', surface2: '#1e1e2a',
              accent: '#7c8cf8', s: ['#3987e5', '#d95926', '#199e70', '#c98500', '#d55181'] };
  var RAMP = ['#104281', '#184f95', '#1c5cab', '#256abf', '#2a78d6', '#3987e5', '#5598e7', '#6da7ec', '#86b6ef', '#9ec5f4'];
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

  function gaussian(rnd) {
    var u = 1 - rnd(), v = rnd();
    return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
  }

  // forward kinematics and quality of one genotype
  function evaluate(x) {
    var cum = 0, bx = 0, by = 0, mean = 0, i, y = new Array(N);
    for (i = 0; i < N; i++) { y[i] = 2 * Math.PI * (x[i] - 0.5); mean += y[i]; }
    mean /= N;
    var v = 0;
    for (i = 0; i < N; i++) {
      cum += y[i]; bx += LINK * Math.cos(cum); by += LINK * Math.sin(cum);
      v += (y[i] - mean) * (y[i] - mean);
    }
    v /= N;
    var ix = Math.min(Math.floor((bx + 1) / 2 * GRID), GRID - 1);
    var iy = Math.min(Math.floor((by + 1) / 2 * GRID), GRID - 1);
    return { q: 1 - v / (Math.PI * Math.PI), bx: bx, by: by, cell: ix * GRID + iy };
  }

  function anglesToGenotype(y) { return y.map(function (a) { return a / (2 * Math.PI) + 0.5; }); }

  function armPoints(x) {
    var cum = 0, px = 0, py = 0, pts = [[0, 0]];
    for (var i = 0; i < N; i++) {
      cum += 2 * Math.PI * (x[i] - 0.5);
      px += LINK * Math.cos(cum); py += LINK * Math.sin(cum);
      pts.push([px, py]);
    }
    return pts;
  }

  function mutate(rnd, x) {
    var c = new Array(N);
    for (var i = 0; i < N; i++) c[i] = Math.min(1, Math.max(0, x[i] + SIGMA * gaussian(rnd)));
    return c;
  }

  function randomGenotype(rnd) { var c = new Array(N); for (var i = 0; i < N; i++) c[i] = rnd(); return c; }

  function newArchive() { return { q: new Float64Array(GRID * GRID).fill(-Infinity), x: new Array(GRID * GRID), filled: [] }; }

  function insert(arch, x) {
    var e = evaluate(x);
    if (e.q > arch.q[e.cell]) {
      if (arch.q[e.cell] === -Infinity) arch.filled.push(e.cell);
      arch.q[e.cell] = e.q; arch.x[e.cell] = x;
    }
    return e.q;
  }

  function stats(arch) {
    var qd = 0, best = -Infinity;
    for (var i = 0; i < arch.filled.length; i++) { var q = arch.q[arch.filled[i]]; qd += q; if (q > best) best = q; }
    return { cells: arch.filled.length, coverage: arch.filled.length / (GRID * GRID), qd: qd, best: best };
  }

  // a run: method in {'map-elites', 'ga', 'random'}; step() spends one batch of 100 evaluations
  function newRun(method, seed) {
    var run = { method: method, rnd: mulberry32(seed), arch: newArchive(), used: 0, pop: null, popQ: null };
    return run;
  }

  function step(run) {
    var rnd = run.rnd, arch = run.arch, i, kids = [];
    if (run.method === 'random' || (run.method === 'map-elites' && run.used < INIT)) {
      for (i = 0; i < BATCH; i++) kids.push(randomGenotype(rnd));
      for (i = 0; i < BATCH; i++) insert(arch, kids[i]);
    } else if (run.method === 'map-elites') {
      var f = arch.filled.slice();
      for (i = 0; i < BATCH; i++) kids.push(mutate(rnd, arch.x[f[Math.floor(rnd() * f.length)]]));
      for (i = 0; i < BATCH; i++) insert(arch, kids[i]);
    } else {
      if (!run.pop) {
        run.pop = []; run.popQ = [];
        for (i = 0; i < BATCH; i++) { var g = randomGenotype(rnd); run.pop.push(g); run.popQ.push(insert(arch, g)); }
        run.used += BATCH; return;
      }
      var kq = [];
      for (i = 0; i < BATCH; i++) {
        var a = Math.floor(rnd() * BATCH), b = Math.floor(rnd() * BATCH);
        var w = run.popQ[a] >= run.popQ[b] ? a : b;
        kids.push(mutate(rnd, run.pop[w]));
      }
      for (i = 0; i < BATCH; i++) kq.push(insert(arch, kids[i]));
      var best = 0, worst = 0;
      for (i = 1; i < BATCH; i++) { if (run.popQ[i] > run.popQ[best]) best = i; if (kq[i] < kq[worst]) worst = i; }
      if (run.popQ[best] > kq[worst]) { kids[worst] = run.pop[best]; kq[worst] = run.popQ[best]; }
      run.pop = kids; run.popQ = kq;
    }
    run.used += BATCH;
  }

  function runTo(run, evals) { while (run.used < evals) step(run); return stats(run.arch); }

  var api = { evaluate: evaluate, anglesToGenotype: anglesToGenotype, newRun: newRun, runTo: runTo, stats: stats };
  if (typeof module !== 'undefined' && module.exports) { module.exports = api; return; }

  /* ---- drawing ---- */

  function el(tag, attrs, parent) {
    var e = document.createElementNS(SVGNS, tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }

  function colourFor(q) {
    if (q === -Infinity) return null;
    var t = Math.max(0, Math.min(0.9999, (q - 0.6) / 0.4));
    return RAMP[Math.floor(t * RAMP.length)];
  }

  function mount(root) {
    while (root.firstChild) root.removeChild(root.firstChild);
    var state = { method: 'map-elites', seed: 1, run: null, selected: -1, timer: null };

    var controls = document.createElement('div');
    controls.className = 'demo-controls';
    var lab = document.createElement('label');
    lab.textContent = 'Method ';
    var sel = document.createElement('select');
    [['map-elites', 'MAP-Elites'], ['ga', 'Genetic algorithm'], ['random', 'Random sampling']].forEach(function (o) {
      var op = document.createElement('option'); op.value = o[0]; op.textContent = o[1]; sel.appendChild(op);
    });
    lab.appendChild(sel);
    controls.appendChild(lab);
    function button(text) { var b = document.createElement('button'); b.type = 'button'; b.textContent = text; controls.appendChild(b); return b; }
    var stepBtn = button('+1,000 evaluations');
    var runBtn = button('Run to 100,000');
    var resetBtn = button('New run');
    root.appendChild(controls);

    var svg = el('svg', { viewBox: '-4 -4 308 308', role: 'img', 'aria-label': 'Archive of elites over the arm workspace' });
    svg.style.width = '100%'; svg.style.maxWidth = '460px'; svg.style.margin = '0 auto'; svg.style.cursor = 'crosshair';
    root.appendChild(svg);
    el('rect', { x: 0, y: 0, width: 300, height: 300, fill: COL.surface, stroke: COL.grid }, svg);
    var cellsG = el('g', {}, svg);
    var S = 300 / GRID, rects = new Array(GRID * GRID);
    for (var ix = 0; ix < GRID; ix++) {
      for (var iy = 0; iy < GRID; iy++) {
        rects[ix * GRID + iy] = el('rect', { x: ix * S, y: 300 - (iy + 1) * S, width: S + 0.05, height: S + 0.05, fill: 'none' }, cellsG);
      }
    }
    el('circle', { cx: 150, cy: 150, r: 150, fill: 'none', stroke: COL.muted, 'stroke-dasharray': '4 4', 'stroke-width': 1 }, svg);
    var armG = el('g', {}, svg);
    el('circle', { cx: 150, cy: 150, r: 4, fill: COL.s[0] }, svg);

    var out = document.createElement('div');
    out.className = 'demo-readout';
    root.appendChild(out);
    var note = document.createElement('div');
    note.className = 'demo-readout';
    note.textContent = 'Tap or click a filled cell to draw its elite arm. Darker cells hold worse elites (q below 0.6 is drawn darkest).';
    root.appendChild(note);

    function toXY(c) { var ix = Math.floor(c / GRID), iy = c % GRID; return [ix, iy]; }

    function drawArm() {
      while (armG.firstChild) armG.removeChild(armG.firstChild);
      var c = state.selected;
      if (c < 0 || state.run.arch.q[c] === -Infinity) return;
      var pts = armPoints(state.run.arch.x[c]).map(function (p) { return [150 + 150 * p[0], 150 - 150 * p[1]]; });
      var ij = toXY(c);
      el('rect', { x: ij[0] * S, y: 300 - (ij[1] + 1) * S, width: S, height: S, fill: 'none', stroke: COL.s[1], 'stroke-width': 1.5 }, armG);
      el('polyline', { points: pts.map(function (p) { return p[0].toFixed(1) + ',' + p[1].toFixed(1); }).join(' '),
                       fill: 'none', stroke: COL.text, 'stroke-width': 2, 'stroke-linejoin': 'round' }, armG);
      pts.forEach(function (p, k) { if (k > 0) el('circle', { cx: p[0], cy: p[1], r: k === N ? 3.5 : 2, fill: k === N ? COL.s[1] : COL.text }, armG); });
    }

    function render() {
      var arch = state.run.arch;
      for (var c = 0; c < GRID * GRID; c++) {
        var f = colourFor(arch.q[c]);
        rects[c].setAttribute('fill', f || 'none');
      }
      drawArm();
      var s = stats(arch);
      var txt = 'Evaluations ' + state.run.used.toLocaleString('en-US') + '   filled cells ' + s.cells +
        ' (coverage ' + s.coverage.toFixed(4) + ')   QD-score ' + s.qd.toFixed(1) +
        '   best q ' + (s.cells ? s.best.toFixed(4) : '-');
      if (state.selected >= 0 && arch.q[state.selected] > -Infinity) {
        var e = evaluate(arch.x[state.selected]);
        txt += '   selected elite: end (' + e.bx.toFixed(3) + ', ' + e.by.toFixed(3) + '), q ' + e.q.toFixed(4);
      }
      out.textContent = txt;
    }

    function reset(newSeed) {
      stop();
      if (newSeed) state.seed += 1;
      state.run = newRun(state.method, state.seed);
      state.selected = -1;
      render();
    }
    function stop() { if (state.timer) { clearTimeout(state.timer); state.timer = null; runBtn.textContent = 'Run to 100,000'; } }
    function advance(n) { runTo(state.run, Math.min(100000, state.run.used + n)); render(); }

    sel.addEventListener('change', function () { state.method = sel.value; reset(false); });
    stepBtn.addEventListener('click', function () { stop(); advance(1000); });
    resetBtn.addEventListener('click', function () { reset(true); });
    runBtn.addEventListener('click', function () {
      if (state.timer) { stop(); return; }
      runBtn.textContent = 'Pause';
      (function tick() {
        advance(2000);
        if (state.run.used >= 100000) { stop(); return; }
        state.timer = setTimeout(tick, 30);
      })();
    });
    svg.addEventListener('click', function (ev) {
      var r = svg.getBoundingClientRect();
      var px = (ev.clientX - r.left) / r.width * 308 - 4, py = (ev.clientY - r.top) / r.height * 308 - 4;
      var ix = Math.floor(px / S), iy = Math.floor((300 - py) / S);
      if (ix < 0 || iy < 0 || ix >= GRID || iy >= GRID) return;
      state.selected = ix * GRID + iy;
      render();
    });

    reset(false);

    if (location.search.indexOf('demotest') >= 0) {
      // the article's worked configuration: joint angles alternating +0.3, -0.3 rad
      var y = []; for (var k = 0; k < N; k++) y.push(k % 2 ? -0.3 : 0.3);
      var e = evaluate(anglesToGenotype(y));
      if (Math.abs(e.bx - 0.9777) > 5e-5 || Math.abs(e.by - 0.1478) > 5e-5 || Math.abs(e.q - 0.9909) > 5e-5)
        console.error('worked example mismatch', e.bx, e.by, e.q);
      for (var t = 0; t < 10; t++) stepBtn.click();
      state.selected = 37 * GRID + 30;   // a cell near (0.5, 0.2)
      render();
    }
  }

  function init() {
    var nodes = document.querySelectorAll('.demo[data-demo="map-elites-arm"]');
    for (var i = 0; i < nodes.length; i++) mount(nodes[i]);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
