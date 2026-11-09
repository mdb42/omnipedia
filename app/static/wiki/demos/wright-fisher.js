/* Wright-Fisher populations for /wiki/natural-selection-for-computer-scientists.
   Twenty populations of N haploid individuals start with a share p0 of type A, whose fitness
   is 1 + s against 1. Each generation, the number of A is a binomial draw of N with
   probability p (1 + s) / (1 + s p). The dashed curve is the deterministic recursion for an
   infinite population; the readout compares the share of populations in which A fixed with
   the diffusion approximation u = (1 - e^(-2 N s p0)) / (1 - e^(-2 N s)), as in
   tools/experiments/evolution/selection_dynamics.py. */
(function () {
  'use strict';

  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', surface: '#16161e',
              s: ['#3987e5', '#d95926', '#199e70', '#c98500', '#d55181', '#008300', '#9085e9', '#e66767'] };
  var SVGNS = 'http://www.w3.org/2000/svg';
  var POPS = 20, GENS = 200;

  /* ---- computation (pure functions) ---- */

  function mulberry32(a) {
    return function () {
      a = (a + 0x6D2B79F5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function selected(p, s) { return p * (1 + s) / (1 + s * p); }

  function deterministic(p0, s, gens) {
    var out = [p0], p = p0;
    for (var t = 0; t < gens; t++) { p = selected(p, s); out.push(p); }
    return out;
  }

  function diffusionU(N, s, p0) {
    if (s === 0) return p0;
    return (1 - Math.exp(-2 * N * s * p0)) / (1 - Math.exp(-2 * N * s));
  }

  function simulate(N, s, k0, seed) {
    var rnd = mulberry32(seed), runs = [];
    for (var r = 0; r < POPS; r++) {
      var k = k0, traj = [k / N];
      for (var t = 0; t < GENS; t++) {
        if (k > 0 && k < N) {
          var q = selected(k / N, s), c = 0;
          for (var i = 0; i < N; i++) if (rnd() < q) c++;
          k = c;
        }
        traj.push(k / N);
      }
      runs.push(traj);
    }
    return runs;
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
    var state = { N: 20, s: 0.05, p0: 0.1, seed: 1 };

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
    var nSel = document.createElement('select');
    [10, 20, 50, 100, 200, 500].forEach(function (v) {
      var o = document.createElement('option'); o.value = v; o.textContent = v;
      if (v === state.N) o.selected = true; nSel.appendChild(o);
    });
    labelled('N', nSel);
    function range(min, max, step, val, aria) {
      var r = document.createElement('input');
      r.type = 'range'; r.min = min; r.max = max; r.step = step; r.value = val;
      r.setAttribute('aria-label', aria);
      return r;
    }
    var sIn = range(-0.05, 0.15, 0.01, state.s, 'selective advantage s');
    var sOut = labelled('s', sIn);
    var pIn = range(0.02, 0.5, 0.02, state.p0, 'starting frequency p0');
    var pOut = labelled('p₀', pIn);
    var again = document.createElement('button');
    again.type = 'button'; again.textContent = 'New runs';
    again.addEventListener('click', function () { state.seed++; render(); });
    controls.appendChild(again);
    root.appendChild(controls);

    // a narrower viewBox on phones keeps the axis labels legible after scaling
    var W = root.clientWidth && root.clientWidth < 520 ? 380 : 640, H = 300, L = 44, R = 14, T = 12, B = 38;
    var svg = el('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img',
                          'aria-label': 'Frequency of type A over 200 generations in 20 populations' });
    root.appendChild(svg);
    var out = document.createElement('div');
    out.className = 'demo-readout';
    out.setAttribute('aria-live', 'polite');
    out.style.marginTop = '0.5rem';
    root.appendChild(out);

    function sx(t) { return L + t / GENS * (W - L - R); }
    function sy(p) { return H - B - p * (H - T - B); }

    function render() {
      var N = state.N, s = state.s, k0 = Math.max(1, Math.round(state.p0 * N)), p0 = k0 / N;
      sOut.textContent = ' ' + (s >= 0 ? '+' : '') + s.toFixed(2);
      pOut.textContent = ' ' + state.p0.toFixed(2);
      var runs = simulate(N, s, k0, state.seed), det = deterministic(p0, s, GENS);
      while (svg.firstChild) svg.removeChild(svg.firstChild);
      var g = el('g', {}, svg), t, v;
      for (t = 0; t <= GENS; t += 50) {
        el('line', { x1: sx(t), x2: sx(t), y1: sy(0), y2: sy(1), stroke: COL.grid }, g);
        el('text', { x: sx(t), y: H - B + 15, fill: COL.muted, 'font-size': 12, 'text-anchor': 'middle' }, g).textContent = t;
      }
      for (v = 0; v <= 1.0001; v += 0.25) {
        el('line', { x1: sx(0), x2: sx(GENS), y1: sy(v), y2: sy(v), stroke: COL.grid }, g);
        el('text', { x: L - 6, y: sy(v) + 4, fill: COL.muted, 'font-size': 12, 'text-anchor': 'end' }, g).textContent = v.toFixed(2);
      }
      el('text', { x: (L + W - R) / 2, y: H - 5, fill: COL.text, 'font-size': 13, 'text-anchor': 'middle' }, g).textContent = 'generation';
      el('text', { x: 12, y: (T + H - B) / 2, fill: COL.text, 'font-size': 13, 'text-anchor': 'middle',
                   transform: 'rotate(-90 12 ' + ((T + H - B) / 2) + ')' }, g).textContent = 'frequency of A';
      var fixed = 0, lost = 0;
      runs.forEach(function (traj) {
        var last = traj[traj.length - 1];
        if (last === 1) fixed++; else if (last === 0) lost++;
        el('polyline', { points: traj.map(function (p, i) { return sx(i).toFixed(1) + ',' + sy(p).toFixed(1); }).join(' '),
                         fill: 'none', stroke: COL.s[0], 'stroke-width': 1.1, 'stroke-opacity': 0.65 }, g);
      });
      el('polyline', { points: det.map(function (p, i) { return sx(i).toFixed(1) + ',' + sy(p).toFixed(1); }).join(' '),
                       fill: 'none', stroke: COL.s[1], 'stroke-width': 2.4, 'stroke-dasharray': '7 4' }, g);
      var u = diffusionU(N, s, p0);
      out.textContent = 'Start: ' + k0 + ' of ' + N + ' (p₀ = ' + p0.toFixed(3) + '). After ' + GENS + ' generations: A fixed in ' +
        fixed + ', lost in ' + lost + ', still mixed in ' + (POPS - fixed - lost) + ' of ' + POPS + ' populations. ' +
        'Diffusion approximation: A eventually fixes with probability ' + u.toFixed(3) + ' (about ' + (POPS * u).toFixed(1) +
        ' of ' + POPS + '). Neutral benchmark p₀ = ' + p0.toFixed(3) + '; 2Ns = ' + (2 * N * s).toFixed(1) +
        '. Dashed: infinite population, p at generation 50 = ' + det[50].toFixed(3) + '.';
    }

    nSel.addEventListener('change', function () { state.N = +nSel.value; render(); });
    sIn.addEventListener('input', function () { state.s = Math.round(+sIn.value * 100) / 100; render(); });
    pIn.addEventListener('input', function () { state.p0 = Math.round(+pIn.value * 100) / 100; render(); });
    render();

    if (location.search.indexOf('demotest') >= 0) {
      // the article's numbers: u = 0.210 for N = 20 and 0.993 for N = 500 (s = 0.05, p0 = 0.1)
      if (Math.abs(diffusionU(20, 0.05, 0.1) - 0.2096) > 5e-4) console.error('diffusion mismatch N=20');
      if (Math.abs(diffusionU(500, 0.05, 0.1) - 0.9933) > 5e-4) console.error('diffusion mismatch N=500');
      if (Math.abs(deterministic(0.1, 0.05, 50)[50] - 0.560) > 5e-4) console.error('deterministic mismatch');
      again.click(); again.click();
      sIn.value = 0.1; sIn.dispatchEvent(new Event('input'));
      nSel.value = 500; nSel.dispatchEvent(new Event('change'));
      pIn.value = 0.04; pIn.dispatchEvent(new Event('input'));
    }
  }

  function init() {
    var nodes = document.querySelectorAll('.demo[data-demo="wright-fisher"]');
    for (var i = 0; i < nodes.length; i++) mount(nodes[i]);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
