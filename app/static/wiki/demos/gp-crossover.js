/* Subtree crossover by hand, for /wiki/gp-initialization-and-variation.
   Click (or focus and press Enter on) a node in each parent to choose the crossover points.
   The child is P1 with the chosen subtree replaced by a copy of P2's chosen subtree; the
   complementary child swaps the roles. Defaults are the article's parents
   P1 = (+ (* x x) (- x 1)) and P2 = (* (+ x 0.5) (% x 2)); choosing point 4 in P1 and point 1
   in P2 gives (+ (* x x) (+ x 0.5)) and (* (- x 1) (% x 2)), as in the article and
   tools/experiments/evolution/gp_init.py (Part 3). Nodes are numbered in preorder from 0,
   as in tools/experiments/evolution/gp.py. "Random points" uses Koza's 90/10 rule. */
(function () {
  'use strict';

  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', surface: '#16161e', surface2: '#1e1e2a',
              accent: '#7c8cf8', a: '#3987e5', b: '#d95926' };
  var SVGNS = 'http://www.w3.org/2000/svg';
  var ARITY = { '+': 2, '-': 2, '*': 2, '%': 2 };
  var SHOW = { '*': '×', '-': '−' };

  /* ---------------- trees (pure functions) ---------------- */

  function parse(text) {
    var toks = text.replace(/\(/g, ' ( ').replace(/\)/g, ' ) ').trim().split(/\s+/), pos = 0;
    function expr() {
      var t = toks[pos++];
      if (t === '(') {
        var node = { op: toks[pos++], kids: [] };
        while (toks[pos] !== ')') node.kids.push(expr());
        pos++;
        return node;
      }
      return { op: t, kids: [] };
    }
    return expr();
  }

  function prefix(t) {
    return t.kids.length ? '(' + [t.op].concat(t.kids.map(prefix)).join(' ') + ')' : t.op;
  }

  function nodes(t) { // preorder list
    var out = [];
    (function walk(n) { out.push(n); n.kids.forEach(walk); })(t);
    return out;
  }

  function size(t) { return nodes(t).length; }
  function depth(t) { return t.kids.length ? 1 + Math.max.apply(null, t.kids.map(depth)) : 0; }
  function copy(t) { return { op: t.op, kids: t.kids.map(copy) }; }

  function replaceAt(t, i, sub) {
    if (i === 0) return copy(sub);
    var root = copy(t), k = 0, done = false;
    (function walk(n) {
      for (var c = 0; c < n.kids.length && !done; c++) {
        k++;
        if (k === i) { n.kids[c] = copy(sub); done = true; return; }
        walk(n.kids[c]);
      }
    })(root);
    return root;
  }

  function crossover(p1, p2, i, j) { return replaceAt(p1, i, nodes(p2)[j]); }

  function subtreeIndices(t, i) { // preorder indices covered by the subtree at i
    var s = size(nodes(t)[i]), out = [];
    for (var k = i; k < i + s; k++) out.push(k);
    return out;
  }

  // seeded generator (mulberry32) for reproducible random parents and points
  function rng(seed) {
    return function () {
      seed |= 0; seed = seed + 0x6D2B79F5 | 0;
      var t = Math.imul(seed ^ seed >>> 15, 1 | seed);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }

  function grow(r, d) { // terminal with probability |T|/(|T|+|F|) = 2/6 above the limit
    if (d === 0 || r() < 2 / 6) {
      if (r() < 0.5) return { op: 'x', kids: [] };
      var v = Math.round((r() * 2 - 1) * 10) / 10;
      return { op: String(v === 0 ? 0.1 : v), kids: [] };
    }
    var ops = ['+', '-', '*', '%'], op = ops[Math.floor(r() * 4)];
    return { op: op, kids: [grow(r, d - 1), grow(r, d - 1)] };
  }

  function pick9010(t, r) {
    var ns = nodes(t), inner = [], leaves = [];
    if (ns.length === 1) return 0;
    ns.forEach(function (n, i) { (n.kids.length ? inner : leaves).push(i); });
    var pool = r() < 0.9 ? inner : leaves;
    return pool[Math.floor(r() * pool.length)];
  }

  /* ---------------- drawing ---------------- */

  function el(name, attrs, parent) {
    var e = document.createElementNS(SVGNS, name);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }

  function layout(t) {
    var slot = 0, out = [];
    (function walk(n, d, parent) {
      var rec = { n: n, d: d, parent: parent, idx: out.length };
      out.push(rec);
      if (!n.kids.length) { rec.x = slot++; }
      else {
        var kids = n.kids.map(function (c) { return walk(c, d + 1, rec); });
        rec.x = (kids[0].x + kids[kids.length - 1].x) / 2;
      }
      return rec;
    })(t, 0, null);
    return { recs: out, width: slot, depth: depth(t) };
  }

  // draw tree t in the box (x0, y0, w, h); highlight: set of indices; col: highlight colour
  function drawTree(g, t, x0, y0, w, h, hi, col, hatch, onClick, label) {
    var L = layout(t);
    var dx = Math.min(44, (w - 20) / Math.max(L.width, 1));
    var dy = Math.min(50, (h - 50) / Math.max(L.depth, 1));
    var r = Math.max(9, Math.min(15, dx * 0.36, dy * 0.32));
    var ox = x0 + (w - dx * (L.width - 1)) / 2;
    var pos = function (rec) { return [ox + rec.x * dx, y0 + 40 + rec.d * dy]; };
    el('text', { x: x0 + w / 2, y: y0 + 12, 'text-anchor': 'middle', fill: COL.text, 'font-size': 13 }, g)
      .textContent = label;
    L.recs.forEach(function (rec) {
      if (!rec.parent) return;
      var a = pos(rec.parent), b = pos(rec);
      var on = hi.indexOf(rec.idx) >= 0 && hi.indexOf(rec.parent.idx) >= 0;
      el('line', { x1: a[0], y1: a[1], x2: b[0], y2: b[1], stroke: on ? col : COL.muted,
                   'stroke-width': on ? 2.5 : 1.2 }, g);
    });
    L.recs.forEach(function (rec) {
      var p = pos(rec), on = hi.indexOf(rec.idx) >= 0;
      var node = el('g', {}, g);
      if (onClick) {
        node.setAttribute('tabindex', '0');
        node.setAttribute('role', 'button');
        node.setAttribute('aria-label', label + ' node ' + rec.idx + ' ' + rec.n.op);
        node.style.cursor = 'pointer';
        node.addEventListener('click', function () { onClick(rec.idx); });
        node.addEventListener('keydown', function (e) {
          if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); onClick(rec.idx); }
        });
      }
      el('circle', { cx: p[0], cy: p[1], r: r, fill: on && hatch ? 'url(#gpx-hatch)' : COL.surface2,
                     stroke: on ? col : COL.muted, 'stroke-width': on ? 2.6 : 1.2 }, node);
      var lab = SHOW[rec.n.op] || rec.n.op;
      el('text', { x: p[0], y: p[1] + 4.5, 'text-anchor': 'middle', fill: COL.text,
                   'font-size': lab.length > 3 ? 10 : 13 }, node).textContent = lab;
      if (onClick) {
        el('text', { x: p[0] + r + 1, y: p[1] - r + 2, fill: COL.muted, 'font-size': 10 }, node)
          .textContent = rec.idx;
      }
    });
  }

  /* ---------------- the demo ---------------- */

  var DEFAULT = ['(+ (* x x) (- x 1))', '(* (+ x 0.5) (% x 2))'];

  function mount(root) {
    while (root.firstChild) root.removeChild(root.firstChild);
    var state = { p1: parse(DEFAULT[0]), p2: parse(DEFAULT[1]), i: null, j: null, seed: 1 };
    var r = rng(742);

    var controls = document.createElement('div');
    controls.className = 'demo-controls';
    function button(text, fn) {
      var b = document.createElement('button');
      b.type = 'button';
      b.textContent = text;
      b.addEventListener('click', fn);
      controls.appendChild(b);
      return b;
    }
    var bRand = button('Random points (90/10)', function () {
      state.i = pick9010(state.p1, r); state.j = pick9010(state.p2, r); render();
    });
    var bNew = button('New random parents', function () {
      state.p1 = grow(r, 3); state.p2 = grow(r, 3);
      while (size(state.p1) < 3) state.p1 = grow(r, 3);
      while (size(state.p2) < 3) state.p2 = grow(r, 3);
      state.i = state.j = null; render();
    });
    var bReset = button('Article parents', function () {
      state.p1 = parse(DEFAULT[0]); state.p2 = parse(DEFAULT[1]); state.i = state.j = null; render();
    });
    root.appendChild(controls);

    var svg = el('svg', { viewBox: '0 0 720 520', width: '100%', role: 'img',
                          'aria-label': 'Two parent trees and the children of subtree crossover' });
    root.appendChild(svg);
    var readout = document.createElement('div');
    readout.className = 'demo-readout';
    root.appendChild(readout);

    // Side by side when there is room; one tree per row on a phone, so that nodes stay legible
    // and large enough to tap.
    var narrow = false;
    function boxes() {
      narrow = root.clientWidth > 0 && root.clientWidth < 560;
      svg.setAttribute('viewBox', narrow ? '0 0 360 1010' : '0 0 720 520');
      return narrow
        ? { p1: [0, 0, 360, 230], p2: [0, 235, 360, 230], rule: 475, c1: [0, 485, 360, 260],
            c2: [0, 750, 360, 260], msg: [180, 640] }
        : { p1: [0, 0, 360, 230], p2: [360, 0, 360, 230], rule: 240, c1: [0, 250, 360, 270],
            c2: [360, 250, 360, 270], msg: [360, 380] };
    }
    window.addEventListener('resize', function () {
      if ((root.clientWidth > 0 && root.clientWidth < 560) !== narrow) render();
    });

    function render() {
      var B = boxes();
      while (svg.firstChild) svg.removeChild(svg.firstChild);
      var defs = el('defs', {}, svg);
      var pat = el('pattern', { id: 'gpx-hatch', width: 6, height: 6, patternUnits: 'userSpaceOnUse',
                                patternTransform: 'rotate(45)' }, defs);
      el('rect', { width: 6, height: 6, fill: COL.surface2 }, pat);
      el('line', { x1: 0, y1: 0, x2: 0, y2: 6, stroke: COL.b, 'stroke-width': 2 }, pat);
      var h1 = state.i === null ? [] : subtreeIndices(state.p1, state.i);
      var h2 = state.j === null ? [] : subtreeIndices(state.p2, state.j);
      drawTree(svg, state.p1, B.p1[0], B.p1[1], B.p1[2], B.p1[3], h1, COL.a, false,
               function (k) { state.i = k; render(); }, 'P1 (click a node)');
      drawTree(svg, state.p2, B.p2[0], B.p2[1], B.p2[2], B.p2[3], h2, COL.b, true,
               function (k) { state.j = k; render(); }, 'P2 (click a node)');
      el('line', { x1: 10, y1: B.rule, x2: narrow ? 350 : 710, y2: B.rule, stroke: COL.grid }, svg);
      var lines = [];
      if (state.i !== null && state.j !== null) {
        var c1 = crossover(state.p1, state.p2, state.i, state.j);
        var c2 = crossover(state.p2, state.p1, state.j, state.i);
        var ins1 = subtreeIndices(c1, state.i), ins2 = subtreeIndices(c2, state.j);
        drawTree(svg, c1, B.c1[0], B.c1[1], B.c1[2], B.c1[3], ins1, COL.b, true, null, 'child');
        drawTree(svg, c2, B.c2[0], B.c2[1], B.c2[2], B.c2[3], ins2, COL.a, false, null, 'complementary child');
        var s1 = size(state.p1), r1 = size(nodes(state.p1)[state.i]), s2 = size(state.p2),
            r2 = size(nodes(state.p2)[state.j]);
        lines.push('P1 = ' + prefix(state.p1) + '   P2 = ' + prefix(state.p2));
        lines.push('Points: ' + state.i + ' in P1, ' + state.j + ' in P2.');
        lines.push('child = ' + prefix(c1) + '   size ' + s1 + ' − ' + r1 + ' + ' + r2 + ' = ' + size(c1) +
                   ', depth ' + depth(c1));
        lines.push('complementary child = ' + prefix(c2) + '   size ' + s2 + ' − ' + r2 + ' + ' + r1 + ' = ' +
                   size(c2) + ', depth ' + depth(c2));
        if (prefix(c1) === prefix(state.p1)) lines.push('The child is identical to P1: the exchanged subtrees are equal.');
      } else {
        el('text', { x: B.msg[0], y: B.msg[1], 'text-anchor': 'middle', fill: COL.muted, 'font-size': 14 }, svg)
          .textContent = 'Choose a node in each parent to see the children.';
        lines.push('P1 = ' + prefix(state.p1) + '   P2 = ' + prefix(state.p2));
        lines.push('Point in P1: ' + (state.i === null ? 'none' : state.i) +
                   '; point in P2: ' + (state.j === null ? 'none' : state.j) + '.');
      }
      readout.innerHTML = '';
      lines.forEach(function (s) { var d = document.createElement('div'); d.textContent = s; readout.appendChild(d); });
    }
    render();

    if (/demotest/.test(location.search)) {
      bNew.click(); bRand.click(); bRand.click();
      bReset.click();
      state.i = 4; state.j = 1; render();
      var c = prefix(crossover(state.p1, state.p2, 4, 1)), d = prefix(crossover(state.p2, state.p1, 1, 4));
      if (c !== '(+ (* x x) (+ x 0.5))' || d !== '(* (- x 1) (% x 2))') console.error('gp-crossover: unexpected child ' + c + ' / ' + d);
    }
  }

  function init() {
    document.querySelectorAll('.demo[data-demo="gp-crossover"]').forEach(mount);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
