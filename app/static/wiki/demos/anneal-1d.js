/* Hill climbing against simulated annealing on the 1-D landscape of /wiki/hill-climbing and
   /wiki/escaping-local-optima (maximize f on x = 0..60, neighbors x - 1 and x + 1).
   Annealing proposes x - 1 or x + 1 with probability 1/2 each (a proposal off the end is
   rejected) and accepts a fall of d with probability exp(-d / T), as in
   tools/experiments/evolution/escaping_examples.py. The bars count visits since the last
   reset or temperature change; the outline is the Boltzmann distribution exp(f / T) / Z that
   annealing at a fixed T samples in the long run. */
(function () {
  'use strict';

  var F = [3, 4, 5, 6, 7, 8, 9, 10, 11, 10, 9, 8, 7, 6, 5, 6, 7, 8, 9, 10, 11, 11, 11, 11, 11, 11, 11,
           12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 20, 19, 18, 17, 16, 15, 16, 17, 18, 18, 18, 18, 18,
           18, 17, 16, 15, 14, 13, 12, 13, 14, 15, 16];
  var N = F.length, SIDEWAYS = 100;
  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', surface: '#16161e', surface2: '#1e1e2a',
              accent: '#7c8cf8', s: ['#3987e5', '#d95926', '#199e70', '#c98500', '#d55181'] };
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

  // Probability of accepting a move that changes f by delta (maximization), at temperature T.
  function acceptProb(delta, T) {
    if (delta >= 0) return 1;
    if (T <= 0) return 0;
    return Math.exp(delta / T);
  }

  // One annealing step. Returns the new x and whether a worsening move was accepted.
  function stepSA(x, T, r) {
    var y = r() < 0.5 ? x - 1 : x + 1;
    if (y < 0 || y >= N) return { x: x, worse: false };
    var d = F[y] - F[x];
    if (d >= 0 || r() < acceptProb(d, T)) return { x: y, worse: d < 0 };
    return { x: x, worse: false };
  }

  // One step of steepest ascent (random choice among equally good best neighbors).
  // sideways: the number of consecutive sideways moves allowed. Returns null when stuck.
  function stepHC(x, run, sideways, r) {
    var nb = [], best = -Infinity, i;
    if (x > 0) nb.push(x - 1);
    if (x < N - 1) nb.push(x + 1);
    for (i = 0; i < nb.length; i++) best = Math.max(best, F[nb[i]]);
    if (best < F[x] || (best === F[x] && run >= sideways)) return null;
    var ties = nb.filter(function (y) { return F[y] === best; });
    var y = ties[Math.floor(r() * ties.length)];
    return { x: y, run: best === F[x] ? run + 1 : 0 };
  }

  function boltzmann(T) {
    var top = Math.max.apply(null, F), w = F.map(function (v) { return Math.exp((v - top) / T); });
    var z = w.reduce(function (a, b) { return a + b; }, 0);
    return w.map(function (v) { return v / z; });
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
  var TS = [0.1, 0.2, 0.3, 0.5, 0.7, 1, 1.5, 2, 3, 5, 7, 10];
  function tFromSlider(v) { return TS[v]; }
  function sliderFromT(T) {          // nearest listed temperature (on a log scale)
    var best = 0;
    TS.forEach(function (t, i) { if (Math.abs(Math.log(t / T)) < Math.abs(Math.log(TS[best] / T))) best = i; });
    return best;
  }

  function mount(root) {
    while (root.firstChild) root.removeChild(root.firstChild);
    var st = { mode: 'sa', x: 3, T: 2, cool: false, steps: 0, run: 0, stuck: false, best: F[3],
               visits: [], seed: 1, r: rng(1), worse: 0 };

    var c1 = html('div', { 'class': 'demo-controls' }, root);
    var sel = html('select', { 'aria-label': 'search method' }, c1);
    [['hc', 'Hill climbing'], ['hcs', 'Hill climbing, 100 sideways moves'], ['sa', 'Simulated annealing']]
      .forEach(function (o) { var op = html('option', { value: o[0] }, sel, o[1]); if (o[0] === 'sa') op.selected = true; });
    var bStep = html('button', { type: 'button' }, c1, 'Step');
    var b100 = html('button', { type: 'button' }, c1, 'Run 100');
    var b5k = html('button', { type: 'button' }, c1, 'Run 5,000');
    var bNew = html('button', { type: 'button' }, c1, 'New random start');

    var c2 = html('div', { 'class': 'demo-controls' }, root);
    var lab = html('label', {}, c2, 'Temperature T ');
    var slider = html('input', { type: 'range', min: '0', max: String(TS.length - 1), step: '1', value: String(sliderFromT(2)),
                                 'aria-label': 'temperature T, from 0.1 to 10' }, lab);
    var tOut = html('span', { 'class': 'demo-readout' }, lab);
    var coolLab = html('label', {}, c2);
    var cool = html('input', { type: 'checkbox', 'aria-label': 'cool geometrically' }, coolLab);
    coolLab.appendChild(document.createTextNode(' cool (T × 0.999 per step)'));

    var W = 420, H = 250, L = 30, R = 8, T0 = 10, B = 28, HB = 46;
    var svg = el('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img', style: 'max-width: 640px; margin: 0 auto',
                          'aria-label': 'Landscape f(x) with the current state, and a histogram of visited states' }, root);
    var readout = html('div', { 'class': 'demo-readout' }, root);
    readout.setAttribute('aria-live', 'polite');
    html('div', { 'class': 'demo-readout' }, root,
         'Top: f(x), with the current state as a ring. Bottom bars: share of steps spent at each x since the last ' +
         'reset or change of T; the outline is the Boltzmann distribution at the current T.');

    function sx(x) { return L + (x + 0.5) / N * (W - L - R); }
    function sy(v) { return T0 + (1 - v / 22) * (H - T0 - B - HB - 8); }
    var yBase = H - B, hTop = H - B - HB;

    function resetVisits() { st.visits = F.map(function () { return 0; }); st.visits[st.x] = 1; }

    function draw() {
      while (svg.firstChild) svg.removeChild(svg.firstChild);
      [0, 5, 10, 15, 20].forEach(function (v) {
        el('line', { x1: L, x2: W - R, y1: sy(v), y2: sy(v), stroke: COL.grid, 'stroke-width': 1 }, svg);
        el('text', { x: L - 5, y: sy(v) + 4, 'text-anchor': 'end', fill: COL.muted, 'font-size': 11 }, svg).textContent = v;
      });
      var pts = F.map(function (v, x) { return sx(x).toFixed(1) + ',' + sy(v).toFixed(1); }).join(' ');
      el('polyline', { points: pts, fill: 'none', stroke: COL.text, 'stroke-width': 1.6 }, svg);
      // histogram and Boltzmann outline
      var tot = st.visits.reduce(function (a, b) { return a + b; }, 0) || 1;
      var bz = boltzmann(st.T);
      var scale = Math.max(0.25, Math.max.apply(null, bz), Math.max.apply(null, st.visits) / tot);
      var bw = (W - L - R) / N;
      st.visits.forEach(function (v, x) {
        var h = v / tot / scale * HB;
        if (h > 0) el('rect', { x: sx(x) - bw / 2 + 0.5, y: yBase - h, width: bw - 1, height: h, fill: COL.s[0], opacity: 0.85 }, svg);
      });
      if (st.mode === 'sa') {
        var bp = bz.map(function (p, x) { return sx(x).toFixed(1) + ',' + (yBase - p / scale * HB).toFixed(1); }).join(' ');
        el('polyline', { points: bp, fill: 'none', stroke: COL.s[1], 'stroke-width': 1.4, 'stroke-dasharray': '4 2' }, svg);
      }
      el('line', { x1: L, x2: W - R, y1: yBase, y2: yBase, stroke: COL.muted, 'stroke-width': 1 }, svg);
      el('line', { x1: L, x2: W - R, y1: hTop - 2, y2: hTop - 2, stroke: COL.grid, 'stroke-width': 1 }, svg);
      [0, 10, 20, 30, 40, 50, 60].forEach(function (x) {
        el('text', { x: sx(x), y: yBase + 14, 'text-anchor': 'middle', fill: COL.muted, 'font-size': 11 }, svg).textContent = x;
      });
      el('text', { x: W - R, y: H - 2, 'text-anchor': 'end', fill: COL.muted, 'font-size': 11 }, svg).textContent = 'state x';
      // current state
      el('circle', { cx: sx(st.x), cy: sy(F[st.x]), r: 7, fill: 'none', stroke: COL.s[2], 'stroke-width': 2.5 }, svg);
      el('circle', { cx: sx(st.x), cy: sy(F[st.x]), r: 2.5, fill: COL.s[2] }, svg);

      tOut.textContent = ' ' + st.T.toFixed(st.T < 1 ? 3 : 2);
      var txt = 'step ' + st.steps + '   x = ' + st.x + '   f(x) = ' + F[st.x] + '   best f seen = ' + st.best;
      if (st.mode === 'sa') {
        var pl = st.x > 0 ? acceptProb(F[st.x - 1] - F[st.x], st.T) : 0;
        var pr = st.x < N - 1 ? acceptProb(F[st.x + 1] - F[st.x], st.T) : 0;
        txt += '\nP(accept left) = ' + pl.toFixed(4) + '   P(accept right) = ' + pr.toFixed(4) +
               '   worsening moves accepted: ' + st.worse;
        txt += '\nBoltzmann P(x = 36) at this T = ' + bz[36].toFixed(4) +
               '   share of steps at x = 36: ' + (st.visits[36] / tot).toFixed(4);
      } else {
        txt += st.stuck ? '\nstopped: no better neighbor' + (st.mode === 'hcs' ? ' (or sideways budget used)' : '') +
                          (F[st.x] === 21 ? ', at the global maximum' : ', not the global maximum')
                        : '\nconsecutive sideways moves: ' + st.run;
      }
      readout.textContent = '';
      txt.split('\n').forEach(function (line, i) {
        if (i) readout.appendChild(document.createElement('br'));
        readout.appendChild(document.createTextNode(line));
      });
    }

    function step(n) {
      for (var i = 0; i < n; i++) {
        if (st.mode === 'sa') {
          var res = stepSA(st.x, st.T, st.r);
          st.x = res.x;
          if (res.worse) st.worse++;
          if (st.cool) st.T = Math.max(0.1, st.T * 0.999);
        } else {
          if (st.stuck) break;
          var h = stepHC(st.x, st.run, st.mode === 'hcs' ? SIDEWAYS : 0, st.r);
          if (!h) { st.stuck = true; break; }
          st.x = h.x; st.run = h.run;
        }
        st.steps++;
        st.visits[st.x]++;
        st.best = Math.max(st.best, F[st.x]);
      }
      if (st.cool) slider.value = String(sliderFromT(st.T));
      draw();
    }

    function restart(x) {
      st.x = x; st.steps = 0; st.run = 0; st.stuck = false; st.best = F[x]; st.worse = 0;
      resetVisits(); draw();
    }

    sel.addEventListener('change', function () { st.mode = sel.value; restart(st.x); });
    bStep.addEventListener('click', function () { step(1); });
    b100.addEventListener('click', function () { step(100); });
    b5k.addEventListener('click', function () { step(5000); });
    bNew.addEventListener('click', function () { restart(Math.floor(st.r() * N)); });
    slider.addEventListener('input', function () { st.T = tFromSlider(+slider.value); resetVisits(); draw(); });
    cool.addEventListener('change', function () { st.cool = cool.checked; });

    resetVisits();
    draw();

    if (location.search.indexOf('demotest') >= 0) {
      step(5000);                                   // T = 2: wanders widely
      slider.value = String(sliderFromT(0.5)); st.T = tFromSlider(+slider.value); resetVisits();
      step(5000);
      cool.checked = true; st.cool = true;
      step(100);
      sel.value = 'hcs'; st.mode = 'hcs'; restart(3); step(200);
      sel.value = 'sa'; st.mode = 'sa'; st.cool = false; cool.checked = false;
      slider.value = String(sliderFromT(1)); st.T = tFromSlider(+slider.value);
      restart(8); step(5000);
    }
  }

  function init() {
    var roots = document.querySelectorAll('.demo[data-demo="anneal-1d"]');
    for (var i = 0; i < roots.length; i++) mount(roots[i]);
  }

  if (typeof document !== 'undefined') {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
    else init();
  }

  if (typeof module !== 'undefined') module.exports = { F: F, acceptProb: acceptProb, boltzmann: boltzmann };
})();
