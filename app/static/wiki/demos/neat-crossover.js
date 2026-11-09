/* NEAT genomes aligned by innovation number, for /wiki/neat-augmenting-topologies.
   Starts from the parents of Stanley and Miikkulainen (2002, Figure 4) with every weight 0.5,
   as in tools/experiments/evolution/neat_xor.py (Part 1), so the readout reproduces the article:
   5 matching, 3 disjoint, 2 excess genes and delta = 5.000 with c1 = c2 = 1.0, c3 = 0.4, N = 1.
   Mutations, crossover and the distance follow tools/experiments/evolution/neat.py:
   add connection (random absent feed-forward link, weight uniform in [-2, 2]); add node (split a
   random enabled gene: old gene disabled, in-link weight 1, out-link the old weight); weights
   (each perturbed uniformly in [-0.5, 0.5]); crossover (matching genes from either parent at
   random, unmatched genes from the fitter parent, or each with probability 0.5 if fitness is
   equal; a gene disabled in either parent is disabled with probability 0.75; an enabled gene
   that would close a cycle is inherited disabled). All mutations count as one generation, so
   an identical structural mutation in both parents receives the same innovation number. */
(function () {
  'use strict';

  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', surface: '#16161e', surface2: '#1e1e2a',
              accent: '#7c8cf8', s: ['#3987e5', '#d95926', '#199e70', '#c98500', '#d55181'] };
  var KIND_COL = { input: COL.s[0], output: COL.s[1], hidden: COL.s[2] };
  var CLASS_COL = { matching: COL.s[0], disjoint: COL.s[3], excess: COL.s[4] };
  var SVGNS = 'http://www.w3.org/2000/svg';
  var C1 = 1.0, C2 = 1.0, C3 = 0.4, DT = 3.0, SMALL = 20;
  var instance = 0;

  /* ---------------- pure computation ---------------- */

  function mulberry32(a) {
    return function () {
      a |= 0; a = (a + 0x6D2B79F5) | 0;
      var t = Math.imul(a ^ (a >>> 15), 1 | a);
      t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }

  function gene(innov, src, dst, w, en) { return { innov: innov, src: src, dst: dst, w: w, en: en }; }

  function figure4() {
    var p1 = {}, p2 = {};
    [[1, 1, 4, 1], [2, 2, 4, 0], [3, 3, 4, 1], [4, 2, 5, 1], [5, 5, 4, 1], [8, 1, 5, 1]].forEach(function (g) {
      p1[g[0]] = gene(g[0], g[1], g[2], 0.5, !!g[3]);
    });
    [[1, 1, 4, 1], [2, 2, 4, 0], [3, 3, 4, 1], [4, 2, 5, 1], [5, 5, 4, 0], [6, 5, 6, 1], [7, 6, 4, 1],
     [9, 3, 5, 1], [10, 1, 6, 1]].forEach(function (g) {
      p2[g[0]] = gene(g[0], g[1], g[2], 0.5, !!g[3]);
    });
    var table = { conn: {}, split: {} };
    [p1, p2].forEach(function (p) {
      Object.keys(p).forEach(function (k) { table.conn[p[k].src + '>' + p[k].dst] = +k; });
    });
    table.split[2] = { node: 5, a: 4, b: 5 };
    table.split[5] = { node: 6, a: 6, b: 7 };
    return { p1: p1, p2: p2, table: table, nextInnov: 11, nextNode: 7,
             kinds: { 1: 'input', 2: 'input', 3: 'input', 4: 'output', 5: 'hidden', 6: 'hidden' } };
  }

  function keys(g) { return Object.keys(g).map(Number).sort(function (a, b) { return a - b; }); }
  function maxInnov(g) { var k = keys(g); return k.length ? k[k.length - 1] : -1; }
  function copy(g) { var o = {}; keys(g).forEach(function (k) { var x = g[k]; o[k] = gene(x.innov, x.src, x.dst, x.w, x.en); }); return o; }

  function reaches(edges, start, goal) {
    var stack = [start], seen = {};
    while (stack.length) {
      var n = stack.pop();
      if (n === goal) return true;
      if (seen[n]) continue;
      seen[n] = true;
      edges.forEach(function (e) { if (e[0] === n) stack.push(e[1]); });
    }
    return false;
  }

  function enabledEdges(g) { return keys(g).filter(function (k) { return g[k].en; }).map(function (k) { return [g[k].src, g[k].dst]; }); }

  function nodesOf(g, st) {
    var s = {};
    Object.keys(st.kinds).forEach(function (n) { if (st.kinds[n] !== 'hidden') s[n] = true; });
    keys(g).forEach(function (k) { s[g[k].src] = true; s[g[k].dst] = true; });
    return Object.keys(s).map(Number).sort(function (a, b) { return a - b; });
  }

  function addConnection(st, g, rnd) {
    var ns = nodesOf(g, st), existing = {}, en = enabledEdges(g), cands = [];
    keys(g).forEach(function (k) { existing[g[k].src + '>' + g[k].dst] = true; });
    ns.forEach(function (s) {
      ns.forEach(function (d) {
        if (s === d || st.kinds[d] === 'input' || existing[s + '>' + d]) return;
        if (st.kinds[s] === 'output') return;
        if (reaches(en, d, s)) return;
        cands.push([s, d]);
      });
    });
    if (!cands.length) return null;
    var c = cands[Math.floor(rnd() * cands.length)], key = c[0] + '>' + c[1];
    var k = st.table.conn[key];
    if (k === undefined || g[k]) { k = st.nextInnov++; st.table.conn[key] = k; }
    g[k] = gene(k, c[0], c[1], Math.round((rnd() * 4 - 2) * 100) / 100, true);
    return k;
  }

  function addNode(st, g, rnd) {
    var en = keys(g).filter(function (k) { return g[k].en; });
    if (!en.length) return null;
    var old = g[en[Math.floor(rnd() * en.length)]];
    var sp = st.table.split[old.innov];
    if (!sp || g[sp.a] || g[sp.b] || nodesOf(g, st).indexOf(sp.node) >= 0) {
      sp = { node: st.nextNode++, a: st.nextInnov++, b: st.nextInnov++ };
      if (!st.table.split[old.innov]) st.table.split[old.innov] = sp;
    }
    st.kinds[sp.node] = 'hidden';
    old.en = false;
    g[sp.a] = gene(sp.a, old.src, sp.node, 1, true);
    g[sp.b] = gene(sp.b, sp.node, old.dst, old.w, true);
    st.table.conn[old.src + '>' + sp.node] = sp.a;
    st.table.conn[sp.node + '>' + old.dst] = sp.b;
    return sp.a;
  }

  function perturb(g, rnd) {
    keys(g).forEach(function (k) { g[k].w = Math.round((g[k].w + rnd() - 0.5) * 100) / 100; });
  }

  // kind of every innovation number in the union of two genomes
  function classify(a, b) {
    var cut = Math.min(maxInnov(a), maxInnov(b)), out = {}, all = {};
    keys(a).concat(keys(b)).forEach(function (k) { all[k] = true; });
    Object.keys(all).map(Number).forEach(function (k) {
      if (a[k] && b[k]) out[k] = 'matching';
      else out[k] = k > cut ? 'excess' : 'disjoint';
    });
    return out;
  }

  function distance(a, b) {
    var cls = classify(a, b), E = 0, D = 0, M = 0, W = 0;
    Object.keys(cls).forEach(function (k) {
      if (cls[k] === 'excess') E++;
      else if (cls[k] === 'disjoint') D++;
      else { M++; W += Math.abs(a[k].w - b[k].w); }
    });
    var Wbar = M ? W / M : 0;
    var Nlarger = Math.max(keys(a).length, keys(b).length);
    var N = Nlarger < SMALL ? 1 : Nlarger;
    return { E: E, D: D, M: M, Wbar: Wbar, Nlarger: Nlarger, N: N, delta: C1 * E / N + C2 * D / N + C3 * Wbar };
  }

  // fitter: 1, 2 or 0 (equal). Returns { genes, from: {innov: '1'|'2'} }
  function crossover(a, b, fitter, rnd) {
    var p1 = a, p2 = b, s1 = '1', s2 = '2';
    if (fitter === 2) { p1 = b; p2 = a; s1 = '2'; s2 = '1'; }
    var equal = fitter === 0, child = {}, from = {}, all = {};
    keys(p1).concat(keys(p2)).forEach(function (k) { all[k] = true; });
    Object.keys(all).map(Number).sort(function (x, y) { return x - y; }).forEach(function (k) {
      var g1 = p1[k], g2 = p2[k], src, dis, who;
      if (g1 && g2) {
        if (rnd() < 0.5) { src = g1; who = s1; } else { src = g2; who = s2; }
        dis = !g1.en || !g2.en;
      } else {
        src = g1 || g2; who = g1 ? s1 : s2;
        if (!g1 && !equal) return;
        if (equal && rnd() >= 0.5) return;
        dis = !src.en;
      }
      var g = gene(k, src.src, src.dst, src.w, src.en);
      if (dis) g.en = !(rnd() < 0.75);
      child[k] = g; from[k] = who;
    });
    var edges = [];
    keys(child).forEach(function (k) {
      var g = child[k];
      if (!g.en) return;
      if (reaches(edges, g.dst, g.src)) g.en = false; else edges.push([g.src, g.dst]);
    });
    return { genes: child, from: from };
  }

  /* ---------------- drawing ---------------- */

  function el(tag, attrs, parent) {
    var e = document.createElementNS(SVGNS, tag);
    Object.keys(attrs || {}).forEach(function (k) { e.setAttribute(k, attrs[k]); });
    if (parent) parent.appendChild(e);
    return e;
  }

  function layout(st, genomes) {
    var edges = [], nodes = {};
    genomes.forEach(function (g) {
      if (!g) return;
      keys(g).forEach(function (k) { edges.push([g[k].src, g[k].dst]); nodes[g[k].src] = true; nodes[g[k].dst] = true; });
    });
    var depth = {};
    Object.keys(st.kinds).forEach(function (n) { if (st.kinds[n] === 'input') depth[n] = 0; });
    for (var it = 0; it < 30; it++) {
      var changed = false;
      edges.forEach(function (e) {
        if (depth[e[0]] !== undefined && st.kinds[e[1]] === 'hidden' && (depth[e[1]] === undefined || depth[e[1]] < depth[e[0]] + 1) && depth[e[0]] < 8) {
          depth[e[1]] = depth[e[0]] + 1; changed = true;
        }
      });
      if (!changed) break;
    }
    var maxD = 0, layers = {};
    Object.keys(nodes).forEach(function (n) {
      if (st.kinds[n] !== 'hidden') return;
      var d = depth[n] || 1;
      maxD = Math.max(maxD, d);
      (layers[d] = layers[d] || []).push(+n);
    });
    var pos = {}, H = 150, top = 22, bottom = 172;
    pos[1] = [40, bottom]; pos[2] = [100, bottom]; pos[3] = [160, bottom]; pos[4] = [100, top];
    Object.keys(layers).forEach(function (d) {
      var ns = layers[d].sort(function (a, b) { return a - b; }), m = ns.length;
      ns.forEach(function (n, i) {
        var x = m === 1 ? 70 + 30 * (d % 2) : 30 + 140 * i / (m - 1);
        pos[n] = [x, bottom - (bottom - top) * d / (maxD + 1)];
      });
    });
    return pos;
  }

  function drawNet(svg, x0, title, g, pos, st, sel, mid) {
    var gr = el('g', { transform: 'translate(' + x0 + ',0)' }, svg);
    var t = el('text', { x: 100, y: 206, 'text-anchor': 'middle', fill: COL.text, 'font-size': 13 }, gr);
    t.textContent = title;
    if (!g) {
      var t2 = el('text', { x: 100, y: 100, 'text-anchor': 'middle', fill: COL.muted, 'font-size': 12 }, gr);
      t2.textContent = 'press Cross';
      return;
    }
    var used = {};
    Object.keys(st.kinds).forEach(function (n) { if (st.kinds[n] !== 'hidden') used[n] = true; });
    keys(g).forEach(function (k) {
      var e = g[k], a = pos[e.src], b = pos[e.dst];
      used[e.src] = used[e.dst] = true;
      if (!a || !b) return;
      var dx = b[0] - a[0], dy = b[1] - a[1], L = Math.sqrt(dx * dx + dy * dy) || 1, r = 12;
      var on = sel === k;
      var line = el('line', { x1: a[0] + dx * r / L, y1: a[1] + dy * r / L, x2: b[0] - dx * (r + 2) / L, y2: b[1] - dy * (r + 2) / L,
        stroke: on ? COL.accent : (e.en ? COL.text : COL.muted), 'stroke-width': on ? 3 : (e.en ? 1.4 : 1),
        'stroke-dasharray': e.en ? '' : '3 3', 'marker-end': e.en || on ? 'url(#' + mid + (on ? 'a' : 'n') + ')' : '' }, gr);
      line.appendChild(el('title', {})).textContent = 'gene ' + k + ': ' + e.src + '→' + e.dst + (e.en ? '' : ' (disabled)');
    });
    Object.keys(used).forEach(function (n) {
      var p = pos[n];
      if (!p) return;
      el('circle', { cx: p[0], cy: p[1], r: 11, fill: COL.surface2, stroke: KIND_COL[st.kinds[n]], 'stroke-width': 2 }, gr);
      var tx = el('text', { x: p[0], y: p[1] + 4, 'text-anchor': 'middle', fill: COL.text, 'font-size': 11 }, gr);
      tx.textContent = n;
    });
  }

  function mount(root) {
    instance++;
    var mid = 'neatx' + instance;
    root.innerHTML = '';
    var st, rnd, child, sel = null;

    var controls = document.createElement('div');
    controls.className = 'demo-controls';
    root.appendChild(controls);
    function button(label, fn) {
      var b = document.createElement('button');
      b.type = 'button'; b.textContent = label;
      b.addEventListener('click', fn);
      controls.appendChild(b);
      return b;
    }
    var svg = el('svg', { viewBox: '0 0 620 214', role: 'img', 'aria-label': 'Parent 1, parent 2 and child networks' });
    var defs = el('defs', {}, svg);
    [['n', COL.text], ['a', COL.accent]].forEach(function (m) {
      var mk = el('marker', { id: mid + m[0], viewBox: '0 0 10 10', refX: 9, refY: 5, markerWidth: 6, markerHeight: 6, orient: 'auto-start-reverse' }, defs);
      el('path', { d: 'M0,0 L10,5 L0,10 z', fill: m[1] }, mk);
    });
    root.appendChild(svg);

    var bP1c = button('Parent 1: add connection', function () { sel = addConnection(st, st.p1, rnd); child = null; draw(); });
    var bP1n = button('Parent 1: add node', function () { sel = addNode(st, st.p1, rnd); child = null; draw(); });
    var bP2c = button('Parent 2: add connection', function () { sel = addConnection(st, st.p2, rnd); child = null; draw(); });
    var bP2n = button('Parent 2: add node', function () { sel = addNode(st, st.p2, rnd); child = null; draw(); });
    var bW = button('Parent 2: perturb weights', function () { perturb(st.p2, rnd); child = null; draw(); });
    var lab = document.createElement('label');
    lab.textContent = 'Fitter: ';
    var fit = document.createElement('select');
    [['0', 'equal'], ['1', 'parent 1'], ['2', 'parent 2']].forEach(function (o) {
      var op = document.createElement('option'); op.value = o[0]; op.textContent = o[1]; fit.appendChild(op);
    });
    fit.addEventListener('change', function () { child = null; draw(); });
    lab.appendChild(fit);
    controls.appendChild(lab);
    var bX = button('Cross', function () { child = crossover(st.p1, st.p2, +fit.value, rnd); draw(); });
    var bR = button('Reset', reset);

    var gridWrap = document.createElement('div');
    gridWrap.style.overflowX = 'auto';
    gridWrap.style.marginTop = '0.5rem';
    root.appendChild(gridWrap);
    var readout = document.createElement('div');
    readout.className = 'demo-readout';
    readout.setAttribute('aria-live', 'polite');
    root.appendChild(readout);

    function reset() {
      st = figure4(); rnd = mulberry32(42); child = null; sel = null; fit.value = '0'; draw();
    }

    function cell(td, g, colr, extra) {
      td.style.border = '1px ' + (g.en ? 'solid ' : 'dashed ') + colr;
      td.style.padding = '2px 4px';
      td.style.textAlign = 'center';
      td.style.minWidth = '2.6rem';
      td.style.background = g.en ? COL.surface : 'transparent';
      td.innerHTML = '<div style="color:' + COL.muted + ';font-size:0.75rem">' + g.innov + '</div>' +
        '<div style="color:' + (g.en ? COL.text : COL.muted) + '">' + g.src + '→' + g.dst + '</div>' +
        '<div style="font-size:0.75rem;color:' + (g.en ? COL.muted : COL.s[1]) + '">' + (g.en ? g.w.toFixed(2) : 'off') + '</div>' +
        (extra ? '<div style="font-size:0.7rem;color:' + COL.muted + '">' + extra + '</div>' : '');
    }

    function draw() {
      while (svg.childNodes.length > 1) svg.removeChild(svg.lastChild);
      var cg = child ? child.genes : null;
      var pos = layout(st, [st.p1, st.p2, cg]);
      drawNet(svg, 0, 'parent 1', st.p1, pos, st, sel, mid);
      drawNet(svg, 210, 'parent 2', st.p2, pos, st, sel, mid);
      drawNet(svg, 420, 'child', cg, pos, st, sel, mid);

      var cls = classify(st.p1, st.p2);
      var all = Object.keys(cls).map(Number).sort(function (a, b) { return a - b; });
      var table = document.createElement('table');
      table.style.borderCollapse = 'separate';
      table.style.borderSpacing = '3px';
      table.style.fontSize = '0.85rem';
      [['parent 1', st.p1], ['parent 2', st.p2], ['kind', null], ['child', cg]].forEach(function (row) {
        var tr = document.createElement('tr');
        var th = document.createElement('th');
        th.textContent = row[0];
        th.style.textAlign = 'right'; th.style.paddingRight = '6px'; th.style.color = COL.muted; th.style.fontWeight = 'normal';
        tr.appendChild(th);
        all.forEach(function (k) {
          var td = document.createElement('td');
          td.style.cursor = 'pointer';
          td.addEventListener('click', function () { sel = sel === k ? null : k; draw(); });
          if (row[0] === 'kind') {
            td.textContent = cls[k];
            td.style.color = CLASS_COL[cls[k]];
            td.style.fontSize = '0.72rem';
            td.style.textAlign = 'center';
          } else if (row[1] && row[1][k]) {
            cell(td, row[1][k], CLASS_COL[cls[k]], row[0] === 'child' ? 'from ' + child.from[k] : '');
          }
          if (sel === k) td.style.outline = '2px solid ' + COL.accent;
          tr.appendChild(td);
        });
        table.appendChild(tr);
      });
      gridWrap.innerHTML = '';
      gridWrap.appendChild(table);

      var d = distance(st.p1, st.p2);
      var same = d.delta < DT;
      var txt = 'Matching ' + d.M + ', disjoint ' + d.D + ', excess ' + d.E + '. Mean |weight difference| of matching genes W̄ = ' +
        d.Wbar.toFixed(3) + '. Larger genome: ' + d.Nlarger + ' genes' + (d.Nlarger < SMALL ? ' (fewer than 20, so N = 1)' : ', N = ' + d.N) +
        '. δ = ' + C1.toFixed(1) + '×' + d.E + '/' + d.N + ' + ' + C2.toFixed(1) + '×' + d.D + '/' + d.N + ' + ' + C3 + '×' + d.Wbar.toFixed(3) +
        ' = ' + d.delta.toFixed(3) + (same ? ' < ' : ' ≥ ') + 'δt = 3.0: ' + (same ? 'same species.' : 'different species.');
      if (child) {
        var n = keys(child.genes).length, off = keys(child.genes).filter(function (k) { return !child.genes[k].en; }).length;
        txt += ' Child: ' + n + ' genes, ' + off + ' disabled' +
          (fit.value === '0' ? '; with equal fitness each disjoint or excess gene was kept with probability 0.5 (the paper\'s figure keeps all of them).' : '; unmatched genes came only from the fitter parent.');
      }
      if (sel !== null) txt += ' Selected: gene ' + sel + ' (click again to clear).';
      readout.textContent = txt;
    }

    reset();

    if (location.search.indexOf('demotest') >= 0) {
      bP1n.click(); bP2n.click(); bP1c.click(); bP2c.click(); bW.click();
      fit.value = '2'; fit.dispatchEvent(new Event('change'));
      bX.click();
      var cells = gridWrap.querySelectorAll('td');
      if (cells.length) cells[cells.length - 1].click();
      void bR;
    }
  }

  function init() {
    document.querySelectorAll('.demo[data-demo="neat-crossover"]').forEach(mount);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
