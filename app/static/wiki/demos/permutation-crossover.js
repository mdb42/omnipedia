/* Permutation crossover stepped position by position, for /wiki/crossover-and-mutation-operators:
   partially mapped crossover (PMX), order crossover (OX) and cycle crossover (CX) on the
   article's parents P1 = 1..9 and P2 = 9 3 7 8 2 6 5 1 4, or on other random parents.
   The children match tools/experiments/evolution/operators.py and
   tools/figures/crossover-and-mutation-operators.py for the same parents and segment. */
(function () {
  'use strict';

  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', surface: '#16161e', surface2: '#1e1e2a',
              accent: '#7c8cf8', s: ['#3987e5', '#d95926', '#199e70', '#c98500', '#d55181'] };
  var SVGNS = 'http://www.w3.org/2000/svg';
  var P1 = [1, 2, 3, 4, 5, 6, 7, 8, 9];
  var P2 = [9, 3, 7, 8, 2, 6, 5, 1, 4];

  /* ---- computation (pure functions); positions are 0-based, segment is a..b-1 ---- */

  function indexOf(p) { var m = {}; p.forEach(function (v, i) { m[v] = i; }); return m; }

  // Each step: { text, set: [[position, value, source 1|2], ...], focus: [positions] }
  function pmxSteps(p1, p2, a, b) {
    var n = p1.length, steps = [], seg = {}, pos1 = indexOf(p1), i;
    var first = [];
    for (i = a; i < b; i++) { seg[p1[i]] = true; first.push([i, p1[i], 1]); }
    steps.push({ text: 'Copy P1\'s segment, positions ' + (a + 1) + ' to ' + b + ', into the child.',
                 set: first, focus: range(a, b) });
    for (i = 0; i < n; i++) {
      if (i >= a && i < b) continue;
      var v = p2[i], chain = [v];
      while (seg[v]) { v = p2[pos1[v]]; chain.push(v); }
      var t = 'Position ' + (i + 1) + ': P2 has ' + chain[0];
      if (chain.length === 1) t += ', which is not in the child yet, so copy it.';
      else t += ', already in the child. Follow the segment\'s mapping (a P1 value maps to the P2 value ' +
               'at the same position): ' + chain.join(' → ') + '. Place ' + v + '.';
      steps.push({ text: t, set: [[i, v, 2]], focus: [i] });
    }
    return steps;
  }

  function oxSteps(p1, p2, a, b) {
    var n = p1.length, steps = [], seg = {}, first = [], i;
    for (i = a; i < b; i++) { seg[p1[i]] = true; first.push([i, p1[i], 1]); }
    steps.push({ text: 'Copy P1\'s segment, positions ' + (a + 1) + ' to ' + b + ', into the child. ' +
                 'Then read P2 from position ' + (b % n + 1) + ' onward, wrapping around, and skip values already present.',
                 set: first, focus: range(a, b) });
    var order = [], skipped = [];
    for (i = 0; i < n; i++) {
      var v = p2[(b + i) % n];
      if (seg[v]) skipped.push(v); else order.push(v);
    }
    for (i = 0; i < order.length; i++) {
      var slot = (b + i) % n;
      steps.push({ text: 'Position ' + (slot + 1) + ': the next value of P2, in P2\'s order after the segment, ' +
                   'that is not yet in the child is ' + order[i] + '.' +
                   (i === 0 && skipped.length ? ' (Skipped throughout: ' + skipped.join(', ') + '.)' : ''),
                   set: [[slot, order[i], 2]], focus: [slot] });
    }
    return steps;
  }

  function cycles(p1, p2) {
    var pos1 = indexOf(p1), seen = {}, out = [];
    for (var s = 0; s < p1.length; s++) {
      if (seen[s]) continue;
      var c = [], i = s;
      while (!seen[i]) { seen[i] = true; c.push(i); i = pos1[p2[i]]; }
      out.push(c);
    }
    return out;
  }

  function cxSteps(p1, p2) {
    var steps = [];
    cycles(p1, p2).forEach(function (c, k) {
      var src = k % 2 === 0 ? 1 : 2, p = src === 1 ? p1 : p2;
      var walk = c.map(function (i) { return (i + 1); }).join(' → ');
      steps.push({
        text: 'Cycle ' + (k + 1) + ': start at position ' + (c[0] + 1) + '; P2\'s value there sits in P1 at the next ' +
              'position, and so on, until the walk returns: positions ' + walk + '. Take these positions from P' + src +
              (src === 1 ? ' (odd-numbered cycles come from P1).' : ' (even-numbered cycles come from P2).'),
        set: c.map(function (i) { return [i, p[i], src]; }), focus: c });
    });
    return steps;
  }

  function range(a, b) { var r = []; for (var i = a; i < b; i++) r.push(i); return r; }

  function stepsFor(op, p1, p2, a, b) {
    if (op === 'PMX') return pmxSteps(p1, p2, a, b);
    if (op === 'OX') return oxSteps(p1, p2, a, b);
    return cxSteps(p1, p2);
  }

  function childOf(steps, n, upto) {
    var c = [], src = [];
    for (var i = 0; i < n; i++) { c.push(null); src.push(0); }
    for (var k = 0; k < upto; k++) steps[k].set.forEach(function (s) { c[s[0]] = s[1]; src[s[0]] = s[2]; });
    return { child: c, src: src };
  }

  // Deterministic generator for "New parents" (no Math.random, so the demo is reproducible).
  function lcg(seed) {
    var x = seed >>> 0;
    return function () { x = (Math.imul(x, 1664525) + 1013904223) >>> 0; return x / 4294967296; };
  }
  function shuffled(n, rnd) {
    var p = range(1, n + 1);
    for (var i = n - 1; i > 0; i--) { var j = Math.floor(rnd() * (i + 1)); var t = p[i]; p[i] = p[j]; p[j] = t; }
    return p;
  }

  /* ---- drawing ---- */

  function el(name, attrs, parent) {
    var e = document.createElementNS(SVGNS, name);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }

  function mount(root) {
    while (root.firstChild) root.removeChild(root.firstChild);
    var state = { op: 'PMX', a: 3, b: 7, k: 0, p1: P1.slice(), p2: P2.slice(), rnd: lcg(7) };

    var controls = document.createElement('div');
    controls.className = 'demo-controls';
    var sel = document.createElement('select');
    sel.setAttribute('aria-label', 'Crossover operator');
    [['PMX', 'Partially mapped (PMX)'], ['OX', 'Order (OX)'], ['CX', 'Cycle (CX)']].forEach(function (o) {
      var opt = document.createElement('option'); opt.value = o[0]; opt.textContent = o[1]; sel.appendChild(opt);
    });
    controls.appendChild(sel);

    function slider(label, min, max, val) {
      var wrap = document.createElement('label');
      wrap.style.display = 'flex'; wrap.style.alignItems = 'center'; wrap.style.gap = '0.4rem';
      var span = document.createElement('span'); span.textContent = label;
      var inp = document.createElement('input');
      inp.type = 'range'; inp.min = min; inp.max = max; inp.step = 1; inp.value = val;
      var out = document.createElement('span'); out.className = 'demo-readout'; out.textContent = val;
      wrap.appendChild(span); wrap.appendChild(inp); wrap.appendChild(out);
      controls.appendChild(wrap);
      return { input: inp, out: out };
    }
    var sA = slider('segment from', 1, 9, 4);
    var sB = slider('to', 1, 9, 7);

    function button(text) {
      var bt = document.createElement('button'); bt.type = 'button'; bt.textContent = text;
      controls.appendChild(bt); return bt;
    }
    var bStep = button('Step'), bAll = button('Finish'), bReset = button('Reset'),
        bNew = button('New parents'), bOrig = button('Article\'s parents');
    root.appendChild(controls);

    var svg = el('svg', { viewBox: '0 0 360 178', role: 'img',
                          'aria-label': 'Parents P1 and P2 and the child being built' }, root);
    var readout = document.createElement('div');
    readout.className = 'demo-readout';
    readout.setAttribute('aria-live', 'polite');
    readout.style.minHeight = '4.5em';
    root.appendChild(readout);

    function steps() { return stepsFor(state.op, state.p1, state.p2, state.a, state.b); }

    function draw() {
      while (svg.firstChild) svg.removeChild(svg.firstChild);
      var st = steps(), n = state.p1.length;
      if (state.k > st.length) state.k = st.length;
      var built = childOf(st, n, state.k);
      var focus = state.k > 0 ? st[state.k - 1].focus : [];
      var x0 = 52, w = 33, h = 30, rows = [['P1', state.p1, 22], ['P2', state.p2, 66], ['child', built.child, 120]];
      var cyc = state.op === 'CX' ? cycles(state.p1, state.p2) : null, cycOf = {};
      if (cyc) cyc.forEach(function (c, k) { c.forEach(function (i) { cycOf[i] = k; }); });
      for (var i = 0; i < n; i++) {
        el('text', { x: x0 + i * w + (w - 4) / 2, y: 14, 'text-anchor': 'middle', 'font-size': 12, fill: COL.muted },
           svg).textContent = i + 1;
      }
      if (state.op !== 'CX') {
        el('rect', { x: x0 + state.a * w - 3, y: 18, width: (state.b - state.a) * w + 2, height: 152, rx: 4,
                     fill: 'none', stroke: COL.accent, 'stroke-dasharray': '4 3', 'stroke-width': 1.2 }, svg);
      }
      rows.forEach(function (r, ri) {
        el('text', { x: x0 - 8, y: r[2] + h / 2 + 4, 'text-anchor': 'end', 'font-size': 12, fill: COL.text }, svg)
          .textContent = r[0];
        for (var i = 0; i < n; i++) {
          var v = r[1][i], src = ri === 2 ? built.src[i] : ri + 1;
          var fill = COL.surface2, stroke = COL.grid, tc = COL.text, dash = null;
          if (ri < 2 && cyc) {
            stroke = COL.s[cycOf[i] % 5]; dash = ['', '4 2', '1 2'][cycOf[i] % 3];
          } else if (ri === 2 && src === 1) { fill = COL.s[0]; stroke = COL.s[0]; tc = '#ffffff'; }
          else if (ri === 2 && src === 2) { fill = COL.surface2; stroke = COL.s[1]; }
          var rect = el('rect', { x: x0 + i * w, y: r[2], width: w - 4, height: h, rx: 3, fill: fill,
                                  stroke: stroke, 'stroke-width': ri === 2 && src ? 2 : 1.4 }, svg);
          if (dash) rect.setAttribute('stroke-dasharray', dash);
          if (ri === 2 && focus.indexOf(i) >= 0) {
            el('rect', { x: x0 + i * w - 2, y: r[2] - 2, width: w, height: h + 4, rx: 4, fill: 'none',
                         stroke: COL.accent, 'stroke-width': 2 }, svg);
          }
          if (v !== null) {
            el('text', { x: x0 + i * w + (w - 4) / 2, y: r[2] + h / 2 + 5, 'text-anchor': 'middle', 'font-size': 14,
                         'font-weight': 'bold', fill: tc }, svg).textContent = v;
          }
          if (ri === 2 && src) {
            el('text', { x: x0 + i * w + (w - 4) / 2, y: r[2] + h + 13, 'text-anchor': 'middle', 'font-size': 11.5,
                         fill: src === 1 ? COL.s[0] : COL.s[1] }, svg).textContent = 'P' + src;
          }
        }
      });
      var done = state.k >= st.length, text = state.k === 0 ? 'Press Step to build the child.' : st[state.k - 1].text;
      if (done) {
        var c = built.child, same2 = 0, same1 = 0;
        for (var j = 0; j < n; j++) { if (c[j] === state.p2[j]) same2++; if (c[j] === state.p1[j]) same1++; }
        text += ' Child: ' + c.join(' ') + '. It keeps P1\'s value at ' + same1 + ' positions and P2\'s at ' +
                same2 + (state.op === 'CX' ? '; every value sits where one of the parents had it.' : '.');
      }
      readout.textContent = 'Step ' + state.k + ' of ' + st.length + '. ' + text;
      sA.input.disabled = sB.input.disabled = state.op === 'CX';
      bStep.disabled = bAll.disabled = done;
    }

    function setSegment(which) {
      var a = +sA.input.value, b = +sB.input.value;
      if (a > b) { if (which === 'a') b = a; else a = b; }
      sA.input.value = a; sB.input.value = b; sA.out.textContent = a; sB.out.textContent = b;
      state.a = a - 1; state.b = b; state.k = 0; draw();
    }
    sel.addEventListener('change', function () { state.op = sel.value; state.k = 0; draw(); });
    sA.input.addEventListener('input', function () { setSegment('a'); });
    sB.input.addEventListener('input', function () { setSegment('b'); });
    bStep.addEventListener('click', function () { state.k++; draw(); });
    bAll.addEventListener('click', function () { state.k = steps().length; draw(); });
    bReset.addEventListener('click', function () { state.k = 0; draw(); });
    bNew.addEventListener('click', function () {
      state.p1 = shuffled(9, state.rnd); state.p2 = shuffled(9, state.rnd); state.k = 0; draw();
    });
    bOrig.addEventListener('click', function () { state.p1 = P1.slice(); state.p2 = P2.slice(); state.k = 0; draw(); });
    draw();

    if (location.search.indexOf('demotest') >= 0) {
      sel.value = 'OX'; sel.dispatchEvent(new Event('change'));
      sA.input.value = 3; sA.input.dispatchEvent(new Event('input'));
      sB.input.value = 6; sB.input.dispatchEvent(new Event('input'));
      bStep.click(); bStep.click(); bStep.click();
      sel.value = 'CX'; sel.dispatchEvent(new Event('change')); bAll.click();
      bNew.click(); bAll.click(); bOrig.click();
      sel.value = 'PMX'; sel.dispatchEvent(new Event('change'));
      sA.input.value = 4; sA.input.dispatchEvent(new Event('input'));
      sB.input.value = 7; sB.input.dispatchEvent(new Event('input'));
      for (var t = 0; t < 4; t++) bStep.click();
    }
  }

  // Exposed for checking the numbers against the Python scripts (no effect on the page).
  window.__permutationCrossover = { pmxSteps: pmxSteps, oxSteps: oxSteps, cxSteps: cxSteps, childOf: childOf };

  function init() {
    document.querySelectorAll('.demo[data-demo="permutation-crossover"]').forEach(mount);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
