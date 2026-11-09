/* NSGA-II survivor selection stepped on the nine-point example of /wiki/nsga-ii:
   domination counts, fronts, crowding distances, and truncation to N survivors.
   Drag a point (or select it and use the arrow keys) to move it; the numbers match
   tools/experiments/evolution/nsga2.py for the same points. */
(function () {
  'use strict';

  var EXAMPLE = [['A', 1, 8], ['B', 2, 5], ['C', 4, 4], ['D', 6, 2], ['E', 9, 1],
                 ['F', 3, 7], ['G', 5, 5], ['H', 7, 3], ['I', 8, 6]];
  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', surface: '#16161e', surface2: '#1e1e2a',
              accent: '#7c8cf8',
              front: ['#3987e5', '#d95926', '#199e70', '#c98500', '#d55181', '#008300', '#9085e9', '#e66767'] };
  var MARK = ['circle', 'square', 'triangle', 'diamond', 'circle', 'square', 'triangle', 'diamond'];
  var SVGNS = 'http://www.w3.org/2000/svg';
  var LO = 0, HI = 10;

  /* ---- computation (pure functions) ---- */

  function dominates(p, q) {
    return p[1] <= q[1] && p[2] <= q[2] && (p[1] < q[1] || p[2] < q[2]);
  }

  // Fast non-dominated sorting (Deb et al., 2002): counts n_p, sets S_p, fronts.
  function sortFronts(pts) {
    var n = [], S = [], i, j;
    for (i = 0; i < pts.length; i++) { n.push(0); S.push([]); }
    for (i = 0; i < pts.length; i++) {
      for (j = 0; j < pts.length; j++) {
        if (i !== j && dominates(pts[i], pts[j])) { S[i].push(j); n[j]++; }
      }
    }
    var counts0 = n.slice(), fronts = [], cur = [];
    for (i = 0; i < pts.length; i++) if (n[i] === 0) cur.push(i);
    var after = [];  // counts after each front has been processed
    while (cur.length) {
      fronts.push(cur);
      var next = [];
      cur.forEach(function (p) {
        S[p].forEach(function (q) { n[q]--; if (n[q] === 0) next.push(q); });
      });
      after.push(n.slice());
      cur = next;
    }
    return { counts: counts0, S: S, fronts: fronts, after: after };
  }

  // Crowding distance of the members of one front; Infinity for boundary points.
  function crowding(pts, front) {
    var d = {}, l = front.length;
    front.forEach(function (i) { d[i] = 0; });
    [1, 2].forEach(function (m) {
      // ties keep their order in the front, like numpy's stable argsort in nsga2.py
      var order = front.slice().sort(function (a, b) {
        return pts[a][m] - pts[b][m] || front.indexOf(a) - front.indexOf(b);
      });
      var fmin = pts[order[0]][m], fmax = pts[order[l - 1]][m];
      d[order[0]] = Infinity; d[order[l - 1]] = Infinity;
      if (fmax === fmin) return;
      for (var k = 1; k < l - 1; k++) {
        d[order[k]] += (pts[order[k + 1]][m] - pts[order[k - 1]][m]) / (fmax - fmin);
      }
    });
    return d;
  }

  // Survivor selection: whole fronts while they fit, then the split front by crowding distance.
  function select(pts, fronts, N) {
    var chosen = [], split = -1, cd = {};
    for (var f = 0; f < fronts.length; f++) {
      var fr = fronts[f];
      var d = crowding(pts, fr);
      fr.forEach(function (i) { cd[i] = d[i]; });
      if (chosen.length >= N) continue;
      if (chosen.length + fr.length <= N) { chosen = chosen.concat(fr); continue; }
      split = f;
      var order = fr.slice().sort(function (a, b) {
        if (d[b] !== d[a]) return d[b] > d[a] ? 1 : -1;
        return fr.indexOf(a) - fr.indexOf(b);   // stable, as in the Python script
      });
      chosen = chosen.concat(order.slice(0, N - chosen.length));
    }
    return { chosen: chosen, split: split, cd: cd };
  }

  /* ---- drawing ---- */

  function el(tag, attrs, parent) {
    var e = document.createElementNS(SVGNS, tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function fmt(x) { return x === Infinity ? '∞' : x.toFixed(4); }

  function mount(root) {
    while (root.firstChild) root.removeChild(root.firstChild);
    var pts = EXAMPLE.map(function (p) { return p.slice(); });
    var state = { step: 0, N: 7, sel: -1 };

    var controls = document.createElement('div');
    controls.className = 'demo-controls';
    function button(label, fn) {
      var b = document.createElement('button');
      b.type = 'button'; b.textContent = label;
      b.addEventListener('click', fn);
      controls.appendChild(b);
      return b;
    }
    var backBtn = button('Back', function () { state.step = Math.max(0, state.step - 1); render(); });
    var stepBtn = button('Step', function () { state.step = Math.min(lastStep(), state.step + 1); render(); });
    button('Reset', function () {
      pts = EXAMPLE.map(function (p) { return p.slice(); });
      state.step = 0; state.N = 7; slider.value = 7; render();
    });
    var lab = document.createElement('label');
    lab.textContent = 'Survivors N ';
    var slider = document.createElement('input');
    slider.type = 'range'; slider.min = 1; slider.max = 8; slider.value = 7;
    slider.setAttribute('aria-label', 'Number of survivors N');
    slider.addEventListener('input', function () { state.N = +slider.value; render(); });
    lab.appendChild(slider);
    var nOut = document.createElement('span');
    lab.appendChild(nOut);
    controls.appendChild(lab);
    root.appendChild(controls);

    var W = 360, H = 300, L = 34, R = 12, T = 12, B = 34;
    var svg = el('svg', { viewBox: '0 0 ' + W + ' ' + H, role: 'img',
                          'aria-label': 'Nine designs in objective space, coloured by front' });
    svg.style.touchAction = 'none';
    svg.style.maxWidth = '480px';
    svg.style.margin = '0 auto';
    root.appendChild(svg);
    var stageText = document.createElement('p');
    stageText.className = 'demo-readout';
    stageText.style.margin = '0.6rem 0';
    stageText.setAttribute('aria-live', 'polite');
    root.appendChild(stageText);
    var table = document.createElement('table');
    table.className = 'demo-readout';
    table.style.borderCollapse = 'collapse';
    table.style.width = '100%';
    var tableWrap = document.createElement('div');   // scrolls sideways on narrow screens
    tableWrap.style.overflowX = 'auto';
    tableWrap.appendChild(table);
    root.appendChild(tableWrap);

    function sx(v) { return L + (v - LO) / (HI - LO) * (W - L - R); }
    function sy(v) { return H - B - (v - LO) / (HI - LO) * (H - T - B); }
    function inv(px, py) {
      return [Math.round(LO + (px - L) / (W - L - R) * (HI - LO)),
              Math.round(LO + (H - B - py) / (H - T - B) * (HI - LO))];
    }

    function analyse() {
      var s = sortFronts(pts);
      var sel = select(pts, s.fronts, state.N);
      return { s: s, sel: sel };
    }
    // Steps: 0 counts; 1..F fronts revealed; F+1 crowding; F+2 selection.
    function lastStep() { return analyse().s.fronts.length + 2; }

    function marker(g, kind, x, y, r, attrs) {
      var a = {}, k;
      for (k in attrs) a[k] = attrs[k];
      if (kind === 'circle') { a.cx = x; a.cy = y; a.r = r; return el('circle', a, g); }
      if (kind === 'square') { a.x = x - r; a.y = y - r; a.width = 2 * r; a.height = 2 * r; return el('rect', a, g); }
      if (kind === 'triangle') { a.points = [x, y - r * 1.2, x - r * 1.1, y + r * 0.8, x + r * 1.1, y + r * 0.8].join(' '); return el('polygon', a, g); }
      a.points = [x, y - r * 1.25, x + r * 1.1, y, x, y + r * 1.25, x - r * 1.1, y].join(' ');
      return el('polygon', a, g);
    }

    function render() {
      var A = analyse(), s = A.s, sel = A.sel, F = s.fronts.length;
      state.step = Math.min(state.step, F + 2);
      slider.max = pts.length - 1;
      if (state.N > pts.length - 1) { state.N = pts.length - 1; slider.value = state.N; }
      nOut.textContent = ' ' + state.N;
      backBtn.disabled = state.step === 0;
      stepBtn.disabled = state.step === F + 2;
      var shown = state.step === 0 ? 0 : Math.min(state.step, F);
      var frontOf = {};
      s.fronts.forEach(function (fr, f) { fr.forEach(function (i) { frontOf[i] = f; }); });
      var showCd = state.step >= F + 1, showSel = state.step === F + 2;

      while (svg.firstChild) svg.removeChild(svg.firstChild);
      var g = el('g', {}, svg);
      for (var v = 0; v <= 10; v += 2) {
        el('line', { x1: sx(v), x2: sx(v), y1: sy(0), y2: sy(10), stroke: COL.grid, 'stroke-width': 1 }, g);
        el('line', { x1: sx(0), x2: sx(10), y1: sy(v), y2: sy(v), stroke: COL.grid, 'stroke-width': 1 }, g);
        el('text', { x: sx(v), y: H - B + 14, fill: COL.muted, 'font-size': 11, 'text-anchor': 'middle' }, g).textContent = v;
        el('text', { x: L - 6, y: sy(v) + 4, fill: COL.muted, 'font-size': 11, 'text-anchor': 'end' }, g).textContent = v;
      }
      el('text', { x: (L + W - R) / 2, y: H - 4, fill: COL.text, 'font-size': 12, 'text-anchor': 'middle' }, g).textContent = 'f1 (minimize)';
      el('text', { x: 11, y: (T + H - B) / 2, fill: COL.text, 'font-size': 12, 'text-anchor': 'middle',
                   transform: 'rotate(-90 11 ' + ((T + H - B) / 2) + ')' }, g).textContent = 'f2 (minimize)';

      // staircase of each revealed front
      for (var f = 0; f < shown; f++) {
        var fr = s.fronts[f].slice().sort(function (a, b) { return pts[a][1] - pts[b][1]; });
        var d = 'M' + sx(pts[fr[0]][1]) + ' ' + sy(10);
        fr.forEach(function (i, k) {
          d += ' L' + sx(pts[i][1]) + ' ' + sy(pts[i][2]);
          var nx = k + 1 < fr.length ? pts[fr[k + 1]][1] : 10;
          d += ' L' + sx(nx) + ' ' + sy(pts[i][2]);
        });
        el('path', { d: d, fill: 'none', stroke: COL.front[f % 8], 'stroke-width': 1.2,
                     'stroke-dasharray': f === 0 ? '' : (f === 1 ? '5 3' : '2 3'), opacity: 0.8 }, g);
      }
      // crowding cuboids on the split front (or the last admitted one)
      if (showCd) {
        var cf = sel.split >= 0 ? sel.split : Math.min(F - 1, 0);
        var frc = s.fronts[cf].slice().sort(function (a, b) { return pts[a][1] - pts[b][1]; });
        for (var k = 1; k < frc.length - 1; k++) {
          var a = pts[frc[k - 1]], b = pts[frc[k + 1]];
          el('rect', { x: sx(a[1]), y: sy(a[2]), width: sx(b[1]) - sx(a[1]), height: sy(b[2]) - sy(a[2]),
                       fill: 'none', stroke: COL.front[cf % 8], 'stroke-dasharray': '3 3', 'stroke-width': 1 }, g);
        }
      }
      pts.forEach(function (p, i) {
        var f = frontOf[i], revealed = f < shown;
        var col = revealed ? COL.front[f % 8] : COL.muted;
        var kept = sel.chosen.indexOf(i) >= 0;
        var hollow = showSel && !kept;
        var mk = marker(g, revealed ? MARK[f % 8] : 'circle', sx(p[1]), sy(p[2]), 7,
                        { fill: hollow ? COL.surface : col, stroke: i === state.sel ? COL.text : col,
                          'stroke-width': i === state.sel ? 2.5 : 1.5, tabindex: 0, role: 'button',
                          'aria-label': p[0] + ' at (' + p[1] + ', ' + p[2] + '); arrow keys move it' });
        mk.style.cursor = 'grab';
        mk.addEventListener('pointerdown', function (ev) { startDrag(ev, i); });
        mk.addEventListener('focus', function () { state.sel = i; });
        mk.addEventListener('keydown', function (ev) { keyMove(ev, i); });
        var label = p[0];
        if (showCd && revealed) label += ' ' + (sel.cd[i] === Infinity ? '∞' : sel.cd[i].toFixed(2));
        el('text', { x: sx(p[1]) + 9, y: sy(p[2]) - 8, fill: COL.text, 'font-size': 12 }, g).textContent = label;
      });

      // stage text
      var msg;
      if (state.step === 0) {
        msg = 'Step 0. Compare every pair. n is how many points dominate each one; S lists the points it dominates. Points with n = 0 form front 1.';
      } else if (state.step <= F) {
        var fi = state.step - 1;
        msg = 'Front ' + state.step + ': {' + s.fronts[fi].map(function (i) { return pts[i][0]; }).join(', ') + '}. ' +
              'Each member lowers the count of every point in its S; points whose count reaches 0 form the next front.';
      } else if (state.step === F + 1) {
        msg = 'Crowding distance within each front, the sum over both objectives of the neighbours’ gap divided by the front’s range. ' +
              'Dashed boxes: the cuboids of the ' + (sel.split >= 0 ? 'front that will be split' : 'first front') + '.';
      } else {
        var admitted = [];
        for (var q = 0; q < F; q++) { if (sel.split >= 0 ? q < sel.split : s.fronts[q].every(function (i) { return sel.chosen.indexOf(i) >= 0; })) admitted.push(q + 1); }
        msg = 'Survivors for N = ' + state.N + ': ' + sel.chosen.map(function (i) { return pts[i][0]; }).sort().join(', ') + '. ' +
              (sel.split >= 0 ? 'Front ' + (sel.split + 1) + ' did not fit, so its members with the largest crowding distance fill the remaining places. ' :
               'Whole fronts filled the population exactly. ') + 'Hollow markers are rejected.';
      }
      stageText.textContent = msg;

      // table
      while (table.firstChild) table.removeChild(table.firstChild);
      var head = ['pt', 'f', 'n', 'S'];
      if (state.step >= 1) head.push(state.step <= F ? 'n now' : 'front');
      if (showCd) head.push('crowding');
      if (showSel) head.push('kept');
      var tr = document.createElement('tr');
      head.forEach(function (h) {
        var th = document.createElement('th');
        th.textContent = h; th.style.textAlign = 'left'; th.style.padding = '2px 6px';
        th.style.borderBottom = '1px solid ' + COL.grid; tr.appendChild(th);
      });
      table.appendChild(tr);
      pts.forEach(function (p, i) {
        var row = document.createElement('tr');
        var cells = [p[0], '(' + p[1] + ', ' + p[2] + ')', String(s.counts[i]),
                     '{' + s.S[i].map(function (j) { return pts[j][0]; }).join(',') + '}'];
        if (state.step >= 1) {
          if (state.step <= F) {
            var placed = frontOf[i] < state.step;
            cells.push(placed ? 'front ' + (frontOf[i] + 1) : String(s.after[state.step - 1][i]));
          } else cells.push(String(frontOf[i] + 1));
        }
        if (showCd) cells.push(fmt(sel.cd[i]));
        if (showSel) cells.push(sel.chosen.indexOf(i) >= 0 ? 'yes' : 'no');
        cells.forEach(function (c) {
          var td = document.createElement('td');
          td.textContent = c; td.style.padding = '1px 6px'; td.style.whiteSpace = 'nowrap'; row.appendChild(td);
        });
        table.appendChild(row);
      });
    }

    function movePoint(i, xy) {
      var x = Math.max(LO, Math.min(HI, xy[0])), y = Math.max(LO, Math.min(HI, xy[1]));
      if (x === pts[i][1] && y === pts[i][2]) return;
      pts[i][1] = x; pts[i][2] = y;
      render();
    }
    function startDrag(ev, i) {
      ev.preventDefault();
      state.sel = i;
      var rect = svg.getBoundingClientRect();
      function onMove(e) {
        var px = (e.clientX - rect.left) / rect.width * W, py = (e.clientY - rect.top) / rect.height * H;
        movePoint(i, inv(px, py));
      }
      function onUp() {
        window.removeEventListener('pointermove', onMove);
        window.removeEventListener('pointerup', onUp);
        render();
      }
      window.addEventListener('pointermove', onMove);
      window.addEventListener('pointerup', onUp);
    }
    function keyMove(ev, i) {
      var dx = { ArrowLeft: -1, ArrowRight: 1 }[ev.key] || 0, dy = { ArrowDown: -1, ArrowUp: 1 }[ev.key] || 0;
      if (!dx && !dy) return;
      ev.preventDefault();
      state.sel = i;
      movePoint(i, [pts[i][1] + dx, pts[i][2] + dy]);
      var again = svg.querySelectorAll('[role="button"]')[i];
      if (again) again.focus();
    }

    render();

    if (location.search.indexOf('demotest') >= 0) {
      // Step through the example to the end, check its numbers, then move G and change N.
      for (var t = 0; t < 10; t++) stepBtn.click();
      var A = analyse();
      var want = { B: 0.9464, C: 0.9286, D: 1.0536, G: 2 };
      Object.keys(want).forEach(function (nm) {
        var i = EXAMPLE.map(function (p) { return p[0]; }).indexOf(nm);
        if (Math.abs(A.sel.cd[i] - want[nm]) > 5e-5) console.error('crowding mismatch for ' + nm, A.sel.cd[i]);
      });
      if (A.sel.chosen.map(function (i) { return pts[i][0]; }).sort().join('') !== 'ABCDEFH') console.error('survivors mismatch');
      movePoint(6, [5, 3]);
      slider.value = 6; slider.dispatchEvent(new Event('input'));
    }
  }

  function init() {
    var nodes = document.querySelectorAll('.demo[data-demo="nsga2-sorting"]');
    for (var i = 0; i < nodes.length; i++) mount(nodes[i]);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
