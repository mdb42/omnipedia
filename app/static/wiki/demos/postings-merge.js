/* Postings intersection, stepped: the linear merge, optionally with skip pointers on the
   longer list (Manning, Raghavan, and Schuetze 2008, Figure 2.10). Counts docID comparisons
   (main-loop iterations) and skip checks exactly as tools/experiments/boolean/skip_pointers.py does. */
(function () {
  'use strict';
  var NS = 'http://www.w3.org/2000/svg';
  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', s1: '#16161e', s2: '#1e1e2a',
    accent: '#7c8cf8', blue: '#3987e5', orange: '#d95926', aqua: '#199e70', yellow: '#c98500' };

  function range3() { var a = []; for (var v = 3; v <= 147; v += 3) a.push(v); return a; }
  var EXAMPLES = {
    brutus: { name: 'Brutus AND Calpurnia', long: [1, 2, 4, 11, 31, 45, 173, 174], short: [2, 31, 54, 101],
      longName: 'Brutus', shortName: 'Calpurnia', perRow: 8 },
    mult3: { name: 'Multiples of 3 AND 40, 41, 90, 141', long: range3(), short: [40, 41, 90, 141],
      longName: 'long', shortName: 'short', perRow: 7 }
  };

  /* ---- pure computation ---- */
  function skipsFor(n, s) {
    var sk = {};
    if (!s) return sk;
    for (var k = 0; k < n; k += s) if (k + s < n) sk[k] = k + s;
    return sk;
  }

  // Returns the list of states after each main-loop iteration (state 0 = before any).
  function simulate(p1, p2, s1) {
    var sk = skipsFor(p1.length, s1);
    var i = 0, j = 0, comps = 0, checks = 0, followed = 0, out = [];
    var seen1 = {}, seen2 = {}, jumped = {};
    function snap(msg) {
      return { i: i, j: j, comps: comps, checks: checks, followed: followed, out: out.slice(), msg: msg,
        seen1: Object.assign({}, seen1), seen2: Object.assign({}, seen2), jumped: Object.assign({}, jumped) };
    }
    var states = [snap('Pointers at the start of each list.')];
    while (i < p1.length && j < p2.length) {
      comps++;
      var a = p1[i], b = p2[j], msg;
      seen1[i] = true; seen2[j] = true;
      if (a === b) {
        out.push(a); i++; j++;
        msg = a + ' = ' + b + ': output ' + a + ', advance both.';
      } else if (a < b) {
        var moved = false, path = [];
        if (sk[i] !== undefined) {
          checks++;
          if (p1[sk[i]] <= b) {
            while (true) {
              for (var q = i + 1; q < sk[i]; q++) jumped[q] = true;
              i = sk[i]; followed++; moved = true; path.push(p1[i]);
              if (sk[i] === undefined) break;
              checks++;
              if (p1[sk[i]] > b) break;
            }
          }
        }
        if (moved) {
          msg = a + ' < ' + b + ': skip to ' + path.join(', then ') + '.';
        } else {
          var why = sk[i] !== undefined ? ' (skip target ' + p1[sk[i]] + ' > ' + b + ')' : '';
          i++;
          msg = a + ' < ' + b + ': step to the next entry' + why + '.';
        }
      } else {
        j++;
        msg = a + ' > ' + b + ': advance the short list.';
      }
      states.push(snap(msg));
    }
    var last = states[states.length - 1];
    last.msg += (i >= p1.length ? ' The long list' : ' The short list') + ' is exhausted: done.';
    return { states: states, skips: sk };
  }

  /* ---- drawing ---- */
  function el(tag, attrs, text) {
    var e = document.createElementNS(NS, tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text !== undefined) e.textContent = text;
    return e;
  }

  function mount(root) {
    while (root.firstChild) root.removeChild(root.firstChild);
    var controls = document.createElement('div');
    controls.className = 'demo-controls';
    var exSel = document.createElement('select');
    exSel.setAttribute('aria-label', 'Example lists');
    Object.keys(EXAMPLES).forEach(function (k) {
      var o = document.createElement('option'); o.value = k; o.textContent = EXAMPLES[k].name; exSel.appendChild(o);
    });
    // the skip-pointers article opens on its own traced example
    var onSkips = /skip-pointers/.test(location.pathname);
    exSel.value = onSkips ? 'mult3' : 'brutus';
    var skSel = document.createElement('select');
    skSel.setAttribute('aria-label', 'Skip spacing on the longer list');
    [0, 2, 3, 5, 7, 10, 14].forEach(function (s) {
      var o = document.createElement('option'); o.value = s;
      o.textContent = s ? 'skip every ' + s : 'no skips'; skSel.appendChild(o);
    });
    skSel.value = onSkips ? '7' : '0';
    var stepB = document.createElement('button'); stepB.type = 'button'; stepB.textContent = 'Step';
    var runB = document.createElement('button'); runB.type = 'button'; runB.textContent = 'Run to end';
    var resetB = document.createElement('button'); resetB.type = 'button'; resetB.textContent = 'Reset';
    [exSel, skSel, stepB, runB, resetB].forEach(function (c) { controls.appendChild(c); });
    var svg = el('svg', { role: 'img', 'aria-label': 'Two postings lists with pointers', width: '100%',
      style: 'display:block;max-width:560px;margin:0 auto' });
    var msgBox = document.createElement('div');
    msgBox.className = 'demo-readout';
    msgBox.setAttribute('aria-live', 'polite');
    var readout = document.createElement('div');
    readout.className = 'demo-readout';
    root.appendChild(controls); root.appendChild(svg); root.appendChild(msgBox); root.appendChild(readout);

    var sim, t, ex;
    function rebuild() {
      ex = EXAMPLES[exSel.value];
      sim = simulate(ex.long, ex.short, parseInt(skSel.value, 10));
      t = 0;
      render();
    }
    function render() {
      var st = sim.states[t];
      while (svg.firstChild) svg.removeChild(svg.firstChild);
      var per = ex.perRow, cw = 46, ch = 30, gx = 6, gy = 26, x0 = 4;
      // list names sit above their rows, not beside them, so the cells get the full width
      var rows = Math.ceil(ex.long.length / per);
      var width = x0 + per * (cw + gx) - gx + 4;
      var yLong = 40, yShort = yLong + rows * (ch + gy) + 30;
      var height = yShort + ch + 20;
      svg.setAttribute('viewBox', '0 0 ' + width + ' ' + height);
      svg.appendChild(el('text', { x: x0, y: 14, fill: COL.muted, 'font-size': 13 }, ex.longName));
      svg.appendChild(el('text', { x: x0, y: yShort - 8, fill: COL.muted, 'font-size': 13 }, ex.shortName));
      function cell(x, y, v, state, ptr, skipTo) {
        var stroke = COL.grid, fill = 'none', tc = COL.muted, dash = '3,3';
        if (state === 'seen') { stroke = COL.blue; fill = COL.s2; tc = COL.text; dash = ''; }
        if (state === 'jumped') { tc = '#5a6270'; }
        if (state === 'out') { stroke = COL.aqua; fill = COL.aqua; tc = '#0f0f13'; dash = ''; }
        var r = el('rect', { x: x, y: y, width: cw, height: ch, rx: 4, fill: fill, stroke: stroke, 'stroke-width': 1.5 });
        if (dash) r.setAttribute('stroke-dasharray', dash);
        svg.appendChild(r);
        var tx = el('text', { x: x + cw / 2, y: y + ch / 2 + 5, fill: tc, 'font-size': 14, 'text-anchor': 'middle' }, String(v));
        if (state === 'jumped') tx.setAttribute('text-decoration', 'line-through');
        svg.appendChild(tx);
        if (skipTo !== undefined) {
          svg.appendChild(el('text', { x: x + cw / 2, y: y - 4, fill: COL.orange, 'font-size': 11, 'text-anchor': 'middle' }, '↷' + skipTo));
        }
        if (ptr) {
          svg.appendChild(el('path', { d: 'M' + (x + cw / 2) + ' ' + (y + ch + 3) + ' l-7 11 h14 z', fill: COL.yellow }));
        }
      }
      var outSet = {};
      st.out.forEach(function (v) { outSet[v] = true; });
      ex.long.forEach(function (v, k) {
        var r = Math.floor(k / per), c = k % per;
        var state = outSet[v] ? 'out' : st.seen1[k] ? 'seen' : st.jumped[k] ? 'jumped' : '';
        var sk = sim.skips[k] !== undefined ? ex.long[sim.skips[k]] : undefined;
        cell(x0 + c * (cw + gx), yLong + r * (ch + gy), v, state, k === st.i, sk);
      });
      ex.short.forEach(function (v, k) {
        var state = outSet[v] ? 'out' : st.seen2[k] ? 'seen' : '';
        cell(x0 + k * (cw + gx), yShort, v, state, k === st.j);
      });
      msgBox.textContent = 'Step ' + t + ' of ' + (sim.states.length - 1) + '. ' + st.msg;
      readout.textContent = 'DocID comparisons ' + st.comps + ' · skip checks ' + st.checks +
        ' (' + st.followed + ' skips followed) · total ' + (st.comps + st.checks) +
        ' · result {' + st.out.join(', ') + '}';
      stepB.disabled = t >= sim.states.length - 1;
      runB.disabled = stepB.disabled;
    }
    exSel.addEventListener('change', rebuild);
    skSel.addEventListener('change', rebuild);
    stepB.addEventListener('click', function () { if (t < sim.states.length - 1) { t++; render(); } });
    runB.addEventListener('click', function () { t = sim.states.length - 1; render(); });
    resetB.addEventListener('click', function () { t = 0; render(); });
    rebuild();

    if (/demotest/.test(location.search)) {
      // the article's numbers: plain merge 8 (Brutus) and 49 (multiples of 3); skips every 7: 24 + 8
      var checksOk = [['brutus', 0, 8, 0], ['mult3', 0, 49, 0], ['mult3', 7, 24, 8], ['mult3', 5, 17, 11]];
      checksOk.forEach(function (c) {
        var e = EXAMPLES[c[0]], s = simulate(e.long, e.short, c[1]), last = s.states[s.states.length - 1];
        if (last.comps !== c[2] || last.checks !== c[3]) console.error('postings-merge mismatch', c, last.comps, last.checks);
      });
      exSel.value = 'mult3'; skSel.value = '7'; rebuild();
      for (var n = 0; n < 12; n++) stepB.click();
    }
  }

  function init() {
    var roots = document.querySelectorAll('.demo[data-demo="postings-merge"]');
    for (var k = 0; k < roots.length; k++) mount(roots[k]);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
