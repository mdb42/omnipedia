/* The simple genetic algorithm on f(x) = x^2 over 5-bit strings, one generation at a time.
   Article: simple-genetic-algorithm. Same algorithm as tools/experiments/evolution/sga.py:
   roulette spins r = u * sum(f), the first string whose cumulative fitness exceeds r is
   chosen; pool positions 1-2, 3-4, ... are paired; each pair crosses with probability pc at
   a site k uniform in 1..4 (bits after k swapped); every bit of every child flips with
   probability pm; the children replace the population. The random numbers come from a
   seeded generator (mulberry32), so they differ from the Python script's. */
(function () {
  'use strict';
  var NAME = 'sga-x2';
  var P = {
    text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', s1: '#16161e', s2: '#1e1e2a',
    accent: '#7c8cf8',
    series: ['#3987e5', '#d95926', '#199e70', '#c98500', '#d55181', '#008300', '#9085e9', '#e66767']
  };
  var L = 5;
  var GOLDBERG = ['01101', '11000', '01000', '10011'];
  var SVGNS = 'http://www.w3.org/2000/svg';

  /* ---------------------------------------------------------------- computation */

  function mulberry32(a) {
    return function () {
      a |= 0; a = (a + 0x6D2B79F5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function decode(s) { return parseInt(s, 2); }
  function fitness(s) { var x = decode(s); return x * x; }
  function total(pop) { return pop.reduce(function (t, s) { return t + fitness(s); }, 0); }
  function probs(pop) {
    var tot = total(pop);
    return pop.map(function (s) { return tot > 0 ? fitness(s) / tot : 1 / pop.length; });
  }
  /* index of the string selected by a spin u in [0, 1) */
  function spin(pop, u) {
    var tot = total(pop);
    if (tot === 0) return Math.floor(u * pop.length);
    var r = u * tot, c = 0;
    for (var i = 0; i < pop.length; i++) {
      c += fitness(pop[i]);
      if (c > r) return i;
    }
    return pop.length - 1;
  }
  function crossover(a, b, k) { return [a.slice(0, k) + b.slice(k), b.slice(0, k) + a.slice(k)]; }
  function mutate(s, rng, pm) {
    var out = '', flipped = [];
    for (var i = 0; i < s.length; i++) {
      if (rng() < pm) { out += s[i] === '0' ? '1' : '0'; flipped.push(i); } else out += s[i];
    }
    return { s: out, flipped: flipped };
  }
  function generation(pop, rng, pc, pm) {
    var tot = total(pop), picks = [], rs = [];
    for (var i = 0; i < pop.length; i++) {
      var u = rng();
      picks.push(spin(pop, u));
      rs.push(u * tot);
    }
    var pairs = [], next = [];
    for (var j = 0; j + 1 < pop.length; j += 2) {
      var a = pop[picks[j]], b = pop[picks[j + 1]], k = null, kids = [a, b];
      if (rng() < pc) {
        k = 1 + Math.floor(rng() * (L - 1));
        kids = crossover(a, b, k);
      }
      var m1 = mutate(kids[0], rng, pm), m2 = mutate(kids[1], rng, pm);
      pairs.push({ a: a, b: b, ia: picks[j], ib: picks[j + 1], k: k, c: [m1, m2] });
      next.push(m1.s, m2.s);
    }
    return { picks: picks, rs: rs, pairs: pairs, next: next };
  }
  function randomPop(n, rng) {
    var pop = [];
    for (var i = 0; i < n; i++) {
      var s = '';
      for (var j = 0; j < L; j++) s += rng() < 0.5 ? '0' : '1';
      pop.push(s);
    }
    return pop;
  }
  function stats(pop) {
    var f = pop.map(fitness);
    return { mean: f.reduce(function (t, v) { return t + v; }, 0) / f.length, max: Math.max.apply(null, f) };
  }

  /* ---------------------------------------------------------------- drawing */

  function el(tag, attrs, text) {
    var e = document.createElement(tag);
    if (attrs) for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text !== undefined) e.textContent = text;
    return e;
  }
  function sv(tag, attrs, text) {
    var e = document.createElementNS(SVGNS, tag);
    if (attrs) for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text !== undefined) e.textContent = text;
    return e;
  }
  function fmt(v, d) { return v.toFixed(d); }

  function drawWheel(g, pop, cx, cy, R, lastRs, caption) {
    var tot = total(pop), c = 0;
    var p = probs(pop);
    for (var i = 0; i < pop.length; i++) {
      var a0 = -Math.PI / 2 + 2 * Math.PI * c, a1 = -Math.PI / 2 + 2 * Math.PI * (c + p[i]);
      var col = P.series[i % P.series.length];
      if (p[i] >= 0.999) {
        g.appendChild(sv('circle', { cx: cx, cy: cy, r: R, fill: col, 'fill-opacity': 0.85 }));
      } else if (p[i] > 0) {
        var large = a1 - a0 > Math.PI ? 1 : 0;
        var d = 'M' + cx + ',' + cy + ' L' + (cx + R * Math.cos(a0)) + ',' + (cy + R * Math.sin(a0)) +
          ' A' + R + ',' + R + ' 0 ' + large + ' 1 ' + (cx + R * Math.cos(a1)) + ',' + (cy + R * Math.sin(a1)) + ' Z';
        g.appendChild(sv('path', { d: d, fill: col, 'fill-opacity': 0.85, stroke: P.s1, 'stroke-width': 1.5 }));
      }
      if (p[i] > 0.06) {
        var am = (a0 + a1) / 2;
        g.appendChild(sv('text', { x: cx + 0.62 * R * Math.cos(am), y: cy + 0.62 * R * Math.sin(am) + 5,
          'text-anchor': 'middle', fill: '#ffffff', 'font-size': 17 }, String(i + 1)));
      }
      c += p[i];
    }
    if (lastRs && tot > 0) {
      lastRs.forEach(function (r) {
        var a = -Math.PI / 2 + 2 * Math.PI * (r.u);
        g.appendChild(sv('line', { x1: cx + (R + 4) * Math.cos(a), y1: cy + (R + 4) * Math.sin(a),
          x2: cx + (R + 16) * Math.cos(a), y2: cy + (R + 16) * Math.sin(a), stroke: P.text, 'stroke-width': 2 }));
      });
    }
    g.appendChild(sv('text', { x: cx, y: cy + R + 38, 'text-anchor': 'middle', fill: P.muted, 'font-size': 17 },
      caption));
  }

  function drawHistory(g, hist, x0, y0, w, h) {
    g.appendChild(sv('rect', { x: x0, y: y0, width: w, height: h, fill: 'none', stroke: P.grid }));
    var n = Math.max(hist.length - 1, 1);
    [0, 250, 500, 750, 961].forEach(function (v) {
      var y = y0 + h - h * v / 961;
      g.appendChild(sv('line', { x1: x0, y1: y, x2: x0 + w, y2: y, stroke: P.grid }));
      g.appendChild(sv('text', { x: x0 - 6, y: y + 5, 'text-anchor': 'end', fill: P.muted, 'font-size': 17 }, String(v)));
    });
    function line(key, col, dash) {
      var pts = hist.map(function (s, t) {
        return (x0 + w * t / n).toFixed(1) + ',' + (y0 + h - h * s[key] / 961).toFixed(1);
      }).join(' ');
      g.appendChild(sv('polyline', { points: pts, fill: 'none', stroke: col, 'stroke-width': 2,
        'stroke-dasharray': dash || 'none' }));
    }
    line('max', P.series[1], '6 3');
    line('mean', P.series[0]);
    g.appendChild(sv('text', { x: x0, y: y0 + h + 24, fill: P.series[1], 'font-size': 17 }, 'best (dashed)'));
    g.appendChild(sv('text', { x: x0 + w, y: y0 + h + 24, 'text-anchor': 'end', fill: P.series[0], 'font-size': 17 }, 'mean (solid)'));
    g.appendChild(sv('text', { x: x0 + w / 2, y: y0 + h + 46, 'text-anchor': 'middle', fill: P.muted, 'font-size': 17 },
      'fitness, generations 0 to ' + (hist.length - 1)));
  }

  function cell(tr, text, opts) {
    var td = el(opts && opts.th ? 'th' : 'td', null, text);
    td.style.padding = '0.15rem 0.35rem';
    td.style.textAlign = opts && opts.left ? 'left' : 'right';
    if (opts && opts.mono) td.style.fontFamily = 'var(--font-mono)';
    tr.appendChild(td);
    return td;
  }
  function table(head) {
    var t = el('table');
    t.style.borderCollapse = 'collapse';
    t.style.fontSize = '0.85rem';
    t.style.margin = '0.4rem 0 0.8rem';
    var tr = el('tr');
    head.forEach(function (h) { cell(tr, h, { th: true }); });
    t.appendChild(tr);
    return t;
  }
  /* a string with the crossover cut drawn as | and flipped bits marked */
  function bitsNode(s, k, flipped) {
    var span = el('span');
    span.style.fontFamily = 'var(--font-mono)';
    for (var i = 0; i < s.length; i++) {
      if (k !== null && k !== undefined && i === k) span.appendChild(document.createTextNode('|'));
      var b = el('span', null, s[i]);
      if (flipped && flipped.indexOf(i) >= 0) {
        b.style.color = P.series[1];
        b.style.textDecoration = 'underline';
        b.title = 'flipped by mutation';
      }
      span.appendChild(b);
    }
    return span;
  }

  /* ---------------------------------------------------------------- mount */

  function mount(root) {
    while (root.firstChild) root.removeChild(root.firstChild);
    var state = {};
    var seedCounter = 1;

    var controls = el('div', { class: 'demo-controls' });
    var stepBtn = el('button', { type: 'button' }, 'Step one generation');
    var runBtn = el('button', { type: 'button' }, 'Run 10');
    var resetBtn = el('button', { type: 'button' }, 'Reset');
    var popSel = el('select', { 'aria-label': 'Starting population' });
    [['g', "Goldberg's 4 strings"], ['4', '4 random strings'], ['8', '8 random strings'], ['20', '20 random strings']]
      .forEach(function (o) { var op = el('option', { value: o[0] }, o[1]); popSel.appendChild(op); });
    var pcLab = el('label');
    var pc = el('input', { type: 'range', min: '0', max: '1', step: '0.05', value: '1', 'aria-label': 'Crossover probability' });
    var pcOut = el('span', { class: 'demo-readout' });
    pcLab.appendChild(document.createTextNode('pc '));
    pcLab.appendChild(pc);
    pcLab.appendChild(pcOut);
    var pmLab = el('label', null, 'pm ');
    var pmSel = el('select', { 'aria-label': 'Mutation probability per bit' });
    ['0.001', '0.01', '0.05', '0.2'].forEach(function (v) { pmSel.appendChild(el('option', { value: v }, v)); });
    pmLab.appendChild(pmSel);
    [stepBtn, runBtn, resetBtn, popSel, pcLab, pmLab].forEach(function (c) { controls.appendChild(c); });
    root.appendChild(controls);

    var readout = el('div', { class: 'demo-readout', 'aria-live': 'polite' });
    root.appendChild(readout);
    var figs = el('div');
    figs.style.display = 'flex';
    figs.style.flexWrap = 'wrap';
    figs.style.gap = '0.5rem 1.5rem';
    figs.style.alignItems = 'flex-start';
    var svgW = sv('svg', { viewBox: '0 0 270 290', role: 'img', 'aria-label': 'Roulette wheel' });
    svgW.style.flex = '0 1 260px';
    var svgH = sv('svg', { viewBox: '0 0 380 290', role: 'img', 'aria-label': 'Mean and best fitness by generation' });
    svgH.style.flex = '1 1 260px';
    svgH.style.minWidth = '0';
    svgH.style.maxWidth = '440px';
    svgW.style.minWidth = '0';
    figs.appendChild(svgW);
    figs.appendChild(svgH);
    root.appendChild(figs);
    var popHead = el('div', { class: 'demo-readout' });
    root.appendChild(popHead);
    var popWrap = el('div');
    popWrap.style.overflowX = 'auto';
    root.appendChild(popWrap);
    var lastHead = el('div', { class: 'demo-readout' });
    root.appendChild(lastHead);
    var lastWrap = el('div');
    lastWrap.style.overflowX = 'auto';
    root.appendChild(lastWrap);

    function reset() {
      var choice = popSel.value;
      state.rng = mulberry32(seedCounter * 7919);
      state.pop = choice === 'g' ? GOLDBERG.slice() : randomPop(parseInt(choice, 10), state.rng);
      state.gen = 0;
      state.last = null;
      state.hist = [stats(state.pop)];
      state.bestEver = state.hist[0].max;
      render();
    }
    function step() {
      var res = generation(state.pop, state.rng, parseFloat(pc.value), parseFloat(pmSel.value));
      var tot = total(state.pop);
      res.prev = state.pop;
      res.us = res.rs.map(function (r) { return { u: tot > 0 ? r / tot : 0 }; });
      state.last = res;
      state.pop = res.next;
      state.gen += 1;
      var st = stats(state.pop);
      state.hist.push(st);
      state.bestEver = Math.max(state.bestEver, st.max);
    }

    function render() {
      pcOut.textContent = ' ' + parseFloat(pc.value).toFixed(2);
      var st = stats(state.pop);
      readout.textContent = 'generation ' + state.gen + ' | mean f ' + fmt(st.mean, 1) + ' | best f ' + st.max +
        ' | best ever ' + state.bestEver + (state.bestEver === 961 ? ' (optimum 11111 found)' : '');
      [svgW, svgH].forEach(function (s) { while (s.firstChild) s.removeChild(s.firstChild); });
      var gw = sv('g'), gh = sv('g');
      svgW.appendChild(gw);
      svgH.appendChild(gh);
      drawWheel(gw, state.last ? state.last.prev : state.pop, 135, 125, 100, state.last ? state.last.us : null,
        state.last ? 'generation ' + (state.gen - 1) + ', with its spins' : 'generation ' + state.gen);
      drawHistory(gh, state.hist, 44, 10, 326, 220);

      popHead.textContent = 'Generation ' + state.gen + ': selection probabilities for the next step';
      while (popWrap.firstChild) popWrap.removeChild(popWrap.firstChild);
      var t = table(['#', 'string', 'x', 'f = x²', 'p', 'N·p']);
      var p = probs(state.pop);
      state.pop.forEach(function (s, i) {
        var tr = el('tr');
        cell(tr, String(i + 1));
        cell(tr, s, { mono: true });
        cell(tr, String(decode(s)));
        cell(tr, String(fitness(s)));
        cell(tr, fmt(p[i], 4));
        cell(tr, fmt(p[i] * state.pop.length, 3));
        t.appendChild(tr);
      });
      popWrap.appendChild(t);

      while (lastWrap.firstChild) lastWrap.removeChild(lastWrap.firstChild);
      if (!state.last) {
        lastHead.textContent = 'Press Step to spin the wheel, cross the pairs and mutate.';
        return;
      }
      var L1 = state.last;
      lastHead.textContent = 'Last step (generation ' + (state.gen - 1) + ' to ' + state.gen + '). The wheel shows generation ' +
        (state.gen - 1) + ' with the spins marked. Spins: ' +
        L1.rs.map(function (r, i) { return 'r = ' + fmt(r, 1) + ' → ' + (L1.picks[i] + 1); }).join(', ');
      var t2 = table(['pair', 'parents', 'site', 'children', 'f']);
      L1.pairs.forEach(function (pr, j) {
        var tr = el('tr');
        cell(tr, String(j + 1));
        var td = cell(tr, '', { left: true });
        td.appendChild(bitsNode(pr.a, pr.k));
        td.appendChild(document.createTextNode(' (' + (pr.ia + 1) + '), '));
        td.appendChild(bitsNode(pr.b, pr.k));
        td.appendChild(document.createTextNode(' (' + (pr.ib + 1) + ')'));
        cell(tr, pr.k === null ? 'none' : String(pr.k));
        var td2 = cell(tr, '', { left: true });
        td2.appendChild(bitsNode(pr.c[0].s, null, pr.c[0].flipped));
        td2.appendChild(document.createTextNode(', '));
        td2.appendChild(bitsNode(pr.c[1].s, null, pr.c[1].flipped));
        cell(tr, fitness(pr.c[0].s) + ', ' + fitness(pr.c[1].s));
        t2.appendChild(tr);
      });
      lastWrap.appendChild(t2);
      var nflip = L1.pairs.reduce(function (n, pr) { return n + pr.c[0].flipped.length + pr.c[1].flipped.length; }, 0);
      lastWrap.appendChild(el('div', { class: 'demo-readout' },
        nflip === 0 ? 'No bit was flipped by mutation.' : nflip + ' bit(s) flipped by mutation (underlined).'));
    }

    stepBtn.addEventListener('click', function () { step(); render(); });
    runBtn.addEventListener('click', function () { for (var i = 0; i < 10; i++) step(); render(); });
    resetBtn.addEventListener('click', function () { seedCounter += 1; reset(); });
    popSel.addEventListener('change', function () { seedCounter += 1; reset(); });
    pc.addEventListener('input', render);

    reset();

    if (/demotest/.test(location.search)) {
      stepBtn.click();
      stepBtn.click();
      pc.value = '0.8';
      pmSel.value = '0.05';
      popSel.value = '8';
      popSel.dispatchEvent(new Event('change'));
      runBtn.click();
      stepBtn.click();
    }
  }

  function init() {
    var nodes = document.querySelectorAll('.demo[data-demo="' + NAME + '"]');
    for (var i = 0; i < nodes.length; i++) mount(nodes[i]);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
