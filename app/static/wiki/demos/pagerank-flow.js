/* PageRank power iteration on the five-page example of /wiki/pagerank.
   Step the iteration, change the damping factor, add or remove links.
   The numbers match tools/experiments/crawling/pagerank_math.py for the same inputs. */
(function () {
  'use strict';

  var NAMES = ['A', 'B', 'C', 'D', 'E'];
  var N = NAMES.length;
  var EXAMPLE = [[0, 1], [0, 2], [1, 2], [1, 4], [2, 0], [3, 2]]; // A->B, A->C, B->C, B->E, C->A, D->C
  var POS = [[60, 125], [210, 50], [210, 200], [360, 200], [360, 50]];
  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', surface: '#16161e', surface2: '#1e1e2a',
              accent: '#7c8cf8', node: '#3987e5', flow: '#c98500' };
  var SVGNS = 'http://www.w3.org/2000/svg';

  /* ---- computation (pure functions) ---- */

  function outLinks(links) {
    var out = [];
    for (var i = 0; i < N; i++) out.push([]);
    links.forEach(function (l) { out[l[0]].push(l[1]); });
    return out;
  }

  // One step of pi <- pi G with G = d S + (1-d)/N 1 1^T, computed sparsely from the links.
  function step(pi, links, d) {
    var out = outLinks(links), next = [], i, j, dangling = 0;
    for (i = 0; i < N; i++) next.push((1 - d) / N);
    for (i = 0; i < N; i++) {
      if (out[i].length === 0) { dangling += pi[i]; continue; }
      for (j = 0; j < out[i].length; j++) next[out[i][j]] += d * pi[i] / out[i].length;
    }
    for (i = 0; i < N; i++) next[i] += d * dangling / N;
    return next;
  }

  // Exact PageRank: solve pi (I - d S) = (1-d)/N 1^T by Gaussian elimination.
  function exact(links, d) {
    var out = outLinks(links), M = [], i, j, k;
    for (i = 0; i < N; i++) { // row i: column i of (I - d S), i.e. the equation for page i
      var row = [];
      for (j = 0; j < N; j++) {
        var s = out[j].length === 0 ? 1 / N : (out[j].indexOf(i) >= 0 ? 1 / out[j].length : 0);
        row.push((i === j ? 1 : 0) - d * s);
      }
      row.push((1 - d) / N);
      M.push(row);
    }
    for (k = 0; k < N; k++) {
      var p = k;
      for (i = k + 1; i < N; i++) if (Math.abs(M[i][k]) > Math.abs(M[p][k])) p = i;
      var t = M[k]; M[k] = M[p]; M[p] = t;
      for (i = 0; i < N; i++) {
        if (i === k) continue;
        var f = M[i][k] / M[k][k];
        for (j = k; j <= N; j++) M[i][j] -= f * M[k][j];
      }
    }
    var x = [];
    for (i = 0; i < N; i++) x.push(M[i][N] / M[i][i]);
    return x;
  }

  function l1(a, b) {
    var s = 0;
    for (var i = 0; i < N; i++) s += Math.abs(a[i] - b[i]);
    return s;
  }

  function uniform() {
    var u = [];
    for (var i = 0; i < N; i++) u.push(1 / N);
    return u;
  }

  /* ---- drawing ---- */

  function el(name, attrs, parent) {
    var e = document.createElementNS(SVGNS, name);
    for (var a in attrs) e.setAttribute(a, attrs[a]);
    if (parent) parent.appendChild(e);
    return e;
  }

  function html(tag, attrs, parent, text) {
    var e = document.createElement(tag);
    for (var a in attrs) e.setAttribute(a, attrs[a]);
    if (text !== undefined) e.textContent = text;
    if (parent) parent.appendChild(e);
    return e;
  }

  function radius(p) { return 13 + 42 * Math.sqrt(p); }

  function mount(root) {
    while (root.firstChild) root.removeChild(root.firstChild);
    var st = { links: EXAMPLE.map(function (l) { return l.slice(); }), d: 0.85, pi: uniform(), k: 0,
               last: null, base: 0, e0: 0 };

    var controls = html('div', { 'class': 'demo-controls' }, root);
    var bStep = html('button', { type: 'button' }, controls, 'Step');
    var bTen = html('button', { type: 'button' }, controls, 'Step ×10');
    var bReset = html('button', { type: 'button' }, controls, 'Reset to uniform');
    var lab = html('label', {}, controls);
    lab.appendChild(document.createTextNode('d '));
    var slider = html('input', { type: 'range', min: '0', max: '0.99', step: '0.01', value: '0.85',
                                 'aria-label': 'damping factor d' }, lab);
    var dOut = html('span', { 'class': 'demo-readout' }, lab, ' 0.85');

    var controls2 = html('div', { 'class': 'demo-controls' }, root);
    var sel = html('select', { 'aria-label': 'link to add or remove' }, controls2);
    var bToggle = html('button', { type: 'button' }, controls2, 'Add / remove link');
    var bExample = html('button', { type: 'button' }, controls2, 'Restore example');

    var svg = el('svg', { viewBox: '0 0 420 260', role: 'img',
                          'aria-label': 'Link graph; node size shows current rank, arrow width shows rank sent along each link',
                          style: 'max-width: 560px; margin: 0 auto' }, root);
    var gEdges = el('g', {}, svg), gNodes = el('g', {}, svg);

    var readout = html('div', { 'class': 'demo-readout' }, root);
    var table = html('div', { 'class': 'demo-readout' }, root);
    html('div', { 'class': 'demo-readout' }, root,
         'Node size: current probability. Arrow width: rank sent along the link in the next step (d × rank / out-links). ' +
         'Dashed node: dangling, its rank is spread over all pages.');

    function hasLink(q, p) {
      return st.links.some(function (l) { return l[0] === q && l[1] === p; });
    }

    function fillSelect() {
      var keep = sel.value;
      while (sel.firstChild) sel.removeChild(sel.firstChild);
      for (var q = 0; q < N; q++) for (var p = 0; p < N; p++) {
        if (q === p) continue;
        html('option', { value: q + ',' + p }, sel,
             NAMES[q] + ' → ' + NAMES[p] + (hasLink(q, p) ? '  (remove)' : '  (add)'));
      }
      if (keep) sel.value = keep;
    }

    function rebase() { // the d^k bound restarts from the current vector after any change
      st.base = st.k;
      st.e0 = l1(st.pi, exact(st.links, st.d));
    }

    function draw() {
      while (gEdges.firstChild) gEdges.removeChild(gEdges.firstChild);
      while (gNodes.firstChild) gNodes.removeChild(gNodes.firstChild);
      var out = outLinks(st.links);
      st.links.forEach(function (l) {
        var q = l[0], p = l[1];
        var a = POS[q], b = POS[p];
        var dx = b[0] - a[0], dy = b[1] - a[1], len = Math.sqrt(dx * dx + dy * dy);
        var ux = dx / len, uy = dy / len;
        var bend = hasLink(p, q) ? 22 : 0; // curve the two directions of a pair apart
        var cx = (a[0] + b[0]) / 2 + bend * uy, cy = (a[1] + b[1]) / 2 - bend * ux;
        var ra = radius(st.pi[q]), rb = radius(st.pi[p]) + 2;
        var sx = cx - a[0], sy = cy - a[1], sl = Math.sqrt(sx * sx + sy * sy);
        var ex = b[0] - cx, ey = b[1] - cy, elen = Math.sqrt(ex * ex + ey * ey);
        var x0 = a[0] + ra * sx / sl, y0 = a[1] + ra * sy / sl;
        var x1 = b[0] - rb * ex / elen, y1 = b[1] - rb * ey / elen;
        var flow = st.d * st.pi[q] / out[q].length;
        var w = 1 + 30 * flow;
        // Arrowhead drawn as its own triangle, sized to the line but not by its square,
        // so thick links do not get oversized heads. The line stops where the head begins.
        var tx = ex / elen, ty = ey / elen, hl = 6 + 1.2 * w, hw = Math.max(3.5, 0.5 * w + 2.5);
        var bx = x1 - hl * tx, by = y1 - hl * ty;
        el('path', { d: 'M' + x0.toFixed(1) + ',' + y0.toFixed(1) + ' Q' + cx.toFixed(1) + ',' + cy.toFixed(1) +
                        ' ' + bx.toFixed(1) + ',' + by.toFixed(1),
                     fill: 'none', stroke: COL.flow, 'stroke-opacity': '0.85', 'stroke-width': w.toFixed(2) }, gEdges);
        el('path', { d: 'M' + x1.toFixed(1) + ',' + y1.toFixed(1) +
                        ' L' + (bx - hw * ty).toFixed(1) + ',' + (by + hw * tx).toFixed(1) +
                        ' L' + (bx + hw * ty).toFixed(1) + ',' + (by - hw * tx).toFixed(1) + ' z',
                     fill: COL.flow, 'fill-opacity': '0.85' }, gEdges);
      });
      for (var i = 0; i < N; i++) {
        var r = radius(st.pi[i]);
        el('circle', { cx: POS[i][0], cy: POS[i][1], r: r.toFixed(1), fill: COL.node, 'fill-opacity': '0.35',
                       stroke: COL.accent, 'stroke-width': '1.5',
                       'stroke-dasharray': out[i].length === 0 ? '4 3' : 'none' }, gNodes);
        var t = el('text', { x: POS[i][0], y: POS[i][1] - 2, 'text-anchor': 'middle', fill: COL.text,
                             'font-size': '15', 'font-family': 'sans-serif' }, gNodes);
        t.textContent = NAMES[i];
        var v = el('text', { x: POS[i][0], y: POS[i][1] + 13, 'text-anchor': 'middle', fill: COL.text,
                             'font-size': '11', 'font-family': 'monospace' }, gNodes);
        v.textContent = st.pi[i].toFixed(3);
      }
      var pr = exact(st.links, st.d);
      var dist = l1(st.pi, pr);
      readout.textContent = 'k = ' + st.k + '   d = ' + st.d.toFixed(2) +
        '   change in last step = ' + (st.last === null ? '-' : st.last.toExponential(2)) +
        '   distance to PageRank = ' + dist.toExponential(2) +
        '   bound d^j × distance at last reset or change = ' + (st.e0 * Math.pow(st.d, st.k - st.base)).toExponential(2) +
        ' (j = ' + (st.k - st.base) + ' steps since)';
      table.textContent = 'current:  ' + NAMES.map(function (n, i) { return n + ' ' + st.pi[i].toFixed(4); }).join('  ') +
        '\nPageRank: ' + NAMES.map(function (n, i) { return n + ' ' + pr[i].toFixed(4); }).join('  ');
      table.style.whiteSpace = 'pre-wrap';
    }

    function doStep(times) {
      for (var t = 0; t < times; t++) {
        var next = step(st.pi, st.links, st.d);
        st.last = l1(next, st.pi);
        st.pi = next;
        st.k += 1;
      }
      draw();
    }

    function reset() { st.pi = uniform(); st.k = 0; st.last = null; rebase(); draw(); }

    function setD(v) { st.d = v; dOut.textContent = ' ' + v.toFixed(2); rebase(); draw(); }

    function toggle(value) {
      var qp = value.split(',').map(Number);
      if (hasLink(qp[0], qp[1])) {
        st.links = st.links.filter(function (l) { return !(l[0] === qp[0] && l[1] === qp[1]); });
      } else {
        st.links.push(qp);
      }
      fillSelect(); rebase(); draw();
    }

    bStep.addEventListener('click', function () { doStep(1); });
    bTen.addEventListener('click', function () { doStep(10); });
    bReset.addEventListener('click', reset);
    slider.addEventListener('input', function () { setD(parseFloat(slider.value)); });
    bToggle.addEventListener('click', function () { toggle(sel.value); });
    bExample.addEventListener('click', function () {
      st.links = EXAMPLE.map(function (l) { return l.slice(); });
      fillSelect(); rebase(); draw();
    });

    fillSelect();
    reset();

    if (location.search.indexOf('demotest') >= 0) {
      doStep(3);
      toggle('2,0');           // remove C -> A: C becomes dangling
      doStep(2);
      slider.value = '0.5';
      setD(0.5);
      doStep(10);
    }
  }

  function init() {
    var roots = document.querySelectorAll('.demo[data-demo="pagerank-flow"]');
    for (var i = 0; i < roots.length; i++) mount(roots[i]);
  }

  if (typeof document !== 'undefined') {
    if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
    else init();
  }

  if (typeof module !== 'undefined') module.exports = { step: step, exact: exact, EXAMPLE: EXAMPLE };
})();
