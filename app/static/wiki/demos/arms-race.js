/* Two-population numbers game, for /wiki/red-queen-dynamics.
   The algorithm of tools/experiments/evolution/red_queen_extra.py part 1: hosts and parasites
   are real numbers, a host beats a parasite when its number is larger, 50 of each, every host
   meets every parasite, fitness is the fraction of the other population beaten, then binary
   tournament selection (ties to the first draw) and Gaussian mutation in each population.
   The article's medians come from numpy's generator over 30 seeds; this demo runs one seeded
   run at a time with its own generator, so it matches them in behaviour, not digit for digit.
   Controls: the parasites' head start, and each population's mutation size. */
(function () {
  'use strict';

  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', surface2: '#1e1e2a',
              s: ['#3987e5', '#d95926', '#199e70', '#c98500'] };
  var SVGNS = 'http://www.w3.org/2000/svg';
  var N = 50, MAXG = 300;

  /* ---- computation (pure functions) ---- */

  function mulberry32(a) {
    return function () {
      a = (a + 0x6D2B79F5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function gauss(rnd) {
    var u = 1 - rnd(), v = rnd();
    return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v);
  }

  function mean(xs) { var s = 0; for (var i = 0; i < xs.length; i++) s += xs[i]; return s / xs.length; }

  function newRun(seed, head) {
    var rnd = mulberry32(seed), h = [], p = [], i;
    for (i = 0; i < N; i++) h.push(rnd());
    for (i = 0; i < N; i++) p.push(rnd() + head);
    return { rnd: rnd, hosts: h, paras: p, g: 0, hm: [], pm: [], hf: [], engaged: [] };
  }

  function select(rnd, pop, fit, sigma) {
    var out = [];
    for (var i = 0; i < N; i++) {
      var a = Math.floor(rnd() * N), b = Math.floor(rnd() * N);
      var w = fit[b] > fit[a] ? b : a;
      out.push(pop[w] + sigma * gauss(rnd));
    }
    return out;
  }

  function step(run, sh, sp) {
    var hf = [], pf = [], i, j, wins = 0;
    for (j = 0; j < N; j++) pf.push(0);
    for (i = 0; i < N; i++) {
      var c = 0;
      for (j = 0; j < N; j++) {
        if (run.hosts[i] > run.paras[j]) c++; else pf[j]++;
      }
      hf.push(c / N);
      wins += c;
    }
    for (j = 0; j < N; j++) pf[j] /= N;
    run.hm.push(mean(run.hosts));
    run.pm.push(mean(run.paras));
    run.hf.push(wins / (N * N));
    run.engaged.push(wins > 0 && wins < N * N);
    run.hosts = select(run.rnd, run.hosts, hf, sh);
    run.paras = select(run.rnd, run.paras, pf, sp);
    run.g++;
  }

  /* ---- drawing ---- */

  function el(tag, attrs, parent) {
    var e = document.createElementNS(SVGNS, tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }

  function mount(root) {
    while (root.firstChild) root.removeChild(root.firstChild);
    var state = { head: 0, sh: 0.05, sp: 0.05, seed: 1, timer: null };
    var run = newRun(state.seed, state.head);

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
    var headSel = document.createElement('select');
    [0, 0.5, 1, 3].forEach(function (v) {
      var o = document.createElement('option'); o.value = v; o.textContent = v; headSel.appendChild(o);
    });
    labelled('parasites start ahead by', headSel);
    function range(val, aria) {
      var r = document.createElement('input');
      r.type = 'range'; r.min = 0.01; r.max = 0.2; r.step = 0.01; r.value = val;
      r.setAttribute('aria-label', aria);
      return r;
    }
    var shIn = range(state.sh, 'host mutation size'), shOut = labelled('host σ', shIn);
    var spIn = range(state.sp, 'parasite mutation size'), spOut = labelled('parasite σ', spIn);
    function button(text, fn) {
      var b = document.createElement('button'); b.type = 'button'; b.textContent = text;
      b.addEventListener('click', fn); controls.appendChild(b); return b;
    }
    var runB = button('Run', function () { if (state.timer) stop(); else start(); });
    var stepB = button('+10 generations', function () { stop(); advance(10); });
    var resetB = button('New run', function () { stop(); state.seed++; reset(); });
    root.appendChild(controls);

    var narrow = root.clientWidth && root.clientWidth < 520;
    var FS = narrow ? 1.35 : 1;  // the narrow viewBox is drawn at about 0.7 scale on a phone
    var W = narrow ? 380 : 640, H = 372, L = narrow ? 44 : 52, R = 14;
    var svg = el('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img',
                          'aria-label': 'Mean values of hosts and parasites, and the hosts’ relative fitness, by generation' });
    root.appendChild(svg);
    var out = document.createElement('div');
    out.className = 'demo-readout';
    out.setAttribute('aria-live', 'polite');
    out.style.marginTop = '0.5rem';
    root.appendChild(out);

    function reset() { run = newRun(state.seed, state.head); render(); }
    function advance(k) { for (var i = 0; i < k && run.g < MAXG; i++) step(run, state.sh, state.sp); render(); }
    function start() {
      runB.textContent = 'Pause';
      state.timer = setInterval(function () { if (run.g >= MAXG) { stop(); return; } advance(2); }, 60);
    }
    function stop() { if (state.timer) clearInterval(state.timer); state.timer = null; runB.textContent = 'Run'; }

    function panel(y0, h, lo, hi, series, label, ticks) {
      var x0 = L, w = W - L - R;
      el('rect', { x: x0, y: y0, width: w, height: h, fill: 'none', stroke: COL.grid }, svg);
      ticks.forEach(function (v) {
        var yy = y0 + h - (v - lo) / (hi - lo) * h;
        el('line', { x1: x0, x2: x0 + w, y1: yy, y2: yy, stroke: COL.grid, 'stroke-width': 0.6 }, svg);
        el('text', { x: x0 - 5, y: yy + 4, fill: COL.muted, 'font-size': 11 * FS, 'text-anchor': 'end' }, svg).textContent = v;
      });
      el('text', { x: x0 + 6, y: y0 + 14, fill: COL.text, 'font-size': 12 * FS }, svg).textContent = label;
      series.forEach(function (s) {
        if (!s.data.length) return;
        var pts = s.data.map(function (v, i) {
          var yy = y0 + h - (Math.max(lo, Math.min(hi, v)) - lo) / (hi - lo) * h;
          return (x0 + i / MAXG * w).toFixed(1) + ',' + yy.toFixed(1);
        }).join(' ');
        el('polyline', { points: pts, fill: 'none', stroke: s.col, 'stroke-width': 1.8,
                         'stroke-dasharray': s.dash || '' }, svg);
      });
    }

    function render() {
      shOut.textContent = ' ' + state.sh.toFixed(2);
      spOut.textContent = ' ' + state.sp.toFixed(2);
      while (svg.firstChild) svg.removeChild(svg.firstChild);
      var all = run.hm.concat(run.pm, [0, 1]);
      var hi = Math.max.apply(null, all), lo = Math.min.apply(null, all);
      hi = Math.ceil(hi + 0.5); lo = Math.floor(Math.min(0, lo));
      var step5 = Math.max(1, Math.ceil((hi - lo) / 4));
      var ticks = []; for (var v = lo; v <= hi; v += step5) ticks.push(v);
      panel(8, 180, lo, hi, [{ data: run.hm, col: COL.s[0] }, { data: run.pm, col: COL.s[1], dash: '6 4' }],
            'mean value: hosts (solid), parasites (dashed)', ticks);
      panel(206, 120, 0, 1, [{ data: run.hf, col: COL.s[2] }], 'hosts’ mean relative fitness', [0, 0.5, 1]);
      [0, 100, 200, 300].forEach(function (t) {
        el('text', { x: L + t / MAXG * (W - L - R), y: H - 18, fill: COL.muted, 'font-size': 11 * FS,
                     'text-anchor': 'middle' }, svg).textContent = t;
      });
      el('text', { x: (L + W - R) / 2, y: H - 3, fill: COL.text, 'font-size': 11 * FS, 'text-anchor': 'middle' }, svg)
        .textContent = 'generation';
      var k = run.hm.length - 1;
      if (k < 0) { out.textContent = 'Generation 0. Press Run.'; return; }
      var eng = run.engaged.filter(function (e) { return e; }).length;
      out.textContent = 'Generation ' + run.g + ': host mean ' + run.hm[k].toFixed(2) + ', parasite mean ' +
        run.pm[k].toFixed(2) + ', hosts win ' + Math.round(run.hf[k] * 100) + '% of contests. ' +
        'Engaged (contests not all won by one side) in ' + eng + ' of ' + run.engaged.length + ' generations.';
    }

    headSel.addEventListener('change', function () { stop(); state.head = +headSel.value; reset(); });
    shIn.addEventListener('input', function () { state.sh = Math.round(+shIn.value * 100) / 100; render(); });
    spIn.addEventListener('input', function () { state.sp = Math.round(+spIn.value * 100) / 100; render(); });
    render();

    if (location.search.indexOf('demotest') >= 0) {
      stepB.click(); stepB.click();
      spIn.value = 0.1; spIn.dispatchEvent(new Event('input'));
      advance(100);
      headSel.value = 3; headSel.dispatchEvent(new Event('change'));
      resetB.click();
      advance(150);
    }
  }

  function init() {
    var nodes = document.querySelectorAll('.demo[data-demo="arms-race"]');
    for (var i = 0; i < nodes.length; i++) mount(nodes[i]);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
