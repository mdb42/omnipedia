/* A small CPPN rendered as an image, for /wiki/cppns-and-hyperneat.
   Inputs x, y, d (distance from the centre) and a bias of 1; two hidden nodes H1 and H2 and one
   output node, each applying a chosen function to the weighted sum of its inputs (H2 may also take
   H1, so functions can be composed). The pattern is computed on the same 96 x 96 grid over
   x, y in [-1, 1] as tools/experiments/evolution/cppn_patterns.py (row 0 is y = +1), with
   gauss(z) = exp(-z^2) and the signed sigmoid 2 / (1 + exp(-z)) - 1, and drawn with grey level
   (v + 1) * 127.5 clipped to 0..255, as the script writes its PNGs. The mirror error is
   max |f(x, y) - f(-x, y)| over the grid, the script's measure. Preset 1 is the article's first
   CPPN, sigmoid(3 gauss(2.5 x) + 2 y - 1), whose mirror error is exactly 0. */
(function () {
  'use strict';

  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', surface: '#16161e', surface2: '#1e1e2a',
              accent: '#7c8cf8', s: ['#3987e5', '#d95926', '#199e70', '#c98500', '#d55181'] };
  var SVGNS = 'http://www.w3.org/2000/svg';
  var RES = 96;
  var FUNCS = {
    gauss: function (z) { return Math.exp(-z * z); },
    sin: function (z) { return Math.sin(z); },
    sigmoid: function (z) { return 2 / (1 + Math.exp(-z)) - 1; },
    abs: function (z) { return Math.abs(z); },
    linear: function (z) { return z; }
  };
  var SOURCES = { h1: ['x', 'y', 'd', 'bias'], h2: ['x', 'y', 'd', 'bias', 'h1'], out: ['h1', 'h2', 'x', 'y', 'd', 'bias'] };
  var NAMES = { x: 'x', y: 'y', d: 'd', bias: 'bias', h1: 'H1', h2: 'H2', out: 'out' };

  function blank() {
    var n = { h1: { f: 'linear', w: {} }, h2: { f: 'linear', w: {} }, out: { f: 'sigmoid', w: {} } };
    Object.keys(SOURCES).forEach(function (k) { SOURCES[k].forEach(function (s) { n[k].w[s] = 0; }); });
    return n;
  }
  function preset(i) {
    var n = blank();
    if (i === 0) {        // the article's CPPN 1: sigmoid(3 gauss(2.5 x) + 2 y - 1)
      n.h1.f = 'gauss'; n.h1.w.x = 2.5;
      n.out.f = 'sigmoid'; n.out.w.h1 = 3; n.out.w.y = 2; n.out.w.bias = -1;
    } else if (i === 1) { // symmetry, then repetition: sin(6 pi |x|), shaded by y
      n.h1.f = 'abs'; n.h1.w.x = 1;
      n.h2.f = 'sin'; n.h2.w.h1 = 18.85;
      n.out.f = 'sigmoid'; n.out.w.h2 = 2; n.out.w.y = 1.5;
    } else if (i === 2) { // radial rings fading outward
      n.h1.f = 'sin'; n.h1.w.d = 15.7;
      n.h2.f = 'gauss'; n.h2.w.d = 1.5;
      n.out.f = 'sigmoid'; n.out.w.h1 = 2; n.out.w.h2 = 2; n.out.w.bias = -1.5;
    } else {              // imperfect symmetry: a symmetric band tilted by an asymmetric gradient
      n.h1.f = 'gauss'; n.h1.w.x = 2.5; n.h1.w.y = 1.2;
      n.out.f = 'sigmoid'; n.out.w.h1 = 3; n.out.w.y = 2; n.out.w.bias = -1;
    }
    return n;
  }
  var PRESETS = ['1. symmetry (article CPPN 1)', '2. symmetry, then repetition', '3. radial rings', '4. imperfect symmetry'];

  /* ---------------- pure computation ---------------- */

  function evalAt(net, x, y) {
    var v = { x: x, y: y, d: Math.sqrt(x * x + y * y), bias: 1 };
    ['h1', 'h2', 'out'].forEach(function (k) {
      var z = 0;
      SOURCES[k].forEach(function (s) { z += net[k].w[s] * v[s]; });
      v[k] = FUNCS[net[k].f](z);
    });
    return v.out;
  }

  function render(net) {
    var img = new Float64Array(RES * RES), xs = [];
    for (var i = 0; i < RES; i++) xs.push(-1 + 2 * i / (RES - 1));
    for (var r = 0; r < RES; r++) {
      for (var c = 0; c < RES; c++) img[r * RES + c] = evalAt(net, xs[c], -xs[r]);
    }
    return img;
  }

  function mirrorError(img) {
    var m = 0;
    for (var r = 0; r < RES; r++) for (var c = 0; c < RES; c++) {
      m = Math.max(m, Math.abs(img[r * RES + c] - img[r * RES + (RES - 1 - c)]));
    }
    return m;
  }

  function fmt(w) { return (w < 0 ? '− ' : '+ ') + Math.abs(w).toFixed(2); }
  function formula(net, k) {
    var terms = [];
    SOURCES[k].forEach(function (s) {
      var w = net[k].w[s];
      if (w === 0) return;
      terms.push(s === 'bias' ? fmt(w) : fmt(w) + '·' + NAMES[s]);
    });
    var body = terms.length ? terms.join(' ').replace(/^\+ /, '').replace(/^− /, '−') : '0';
    return NAMES[k] + ' = ' + net[k].f + '(' + body + ')';
  }

  /* ---------------- drawing ---------------- */

  function el(tag, attrs, parent) {
    var e = document.createElementNS(SVGNS, tag);
    Object.keys(attrs || {}).forEach(function (k) { e.setAttribute(k, attrs[k]); });
    if (parent) parent.appendChild(e);
    return e;
  }

  var POS = { x: [30, 30], y: [30, 80], d: [30, 130], bias: [30, 180], h1: [130, 60], h2: [130, 150], out: [225, 105] };

  function drawNet(svg, net, selected) {
    while (svg.firstChild) svg.removeChild(svg.firstChild);
    Object.keys(SOURCES).forEach(function (k) {
      SOURCES[k].forEach(function (s) {
        var w = net[k].w[s];
        if (w === 0) return;
        var a = POS[s], b = POS[k];
        el('line', { x1: a[0] + 14, y1: a[1], x2: b[0] - 16, y2: b[1], stroke: w > 0 ? COL.s[0] : COL.s[1],
          'stroke-width': Math.min(5, 0.8 + 0.25 * Math.abs(w)), 'stroke-dasharray': w > 0 ? '' : '4 3',
          opacity: k === selected ? 1 : 0.65 }, svg);
      });
    });
    Object.keys(POS).forEach(function (k) {
      var p = POS[k], hid = !!net[k];
      el('circle', { cx: p[0], cy: p[1], r: hid ? 16 : 13, fill: COL.surface2,
        stroke: k === selected ? COL.accent : (hid ? (k === 'out' ? COL.s[1] : COL.s[2]) : COL.s[0]),
        'stroke-width': k === selected ? 3 : 2 }, svg);
      var t = el('text', { x: p[0], y: p[1] + 4, 'text-anchor': 'middle', fill: COL.text, 'font-size': 11 }, svg);
      t.textContent = NAMES[k];
      if (hid) {
        var t2 = el('text', { x: p[0], y: p[1] + 29, 'text-anchor': 'middle', fill: COL.muted, 'font-size': 9.5 }, svg);
        t2.textContent = net[k].f;
      }
    });
  }

  function mount(root) {
    root.innerHTML = '';
    var net = preset(0), selected = 'h1';

    var controls = document.createElement('div');
    controls.className = 'demo-controls';
    root.appendChild(controls);
    function select(label, options, onchange) {
      var lab = document.createElement('label');
      lab.textContent = label + ' ';
      var s = document.createElement('select');
      options.forEach(function (o) { var op = document.createElement('option'); op.value = o[0]; op.textContent = o[1]; s.appendChild(op); });
      s.addEventListener('change', onchange);
      lab.appendChild(s);
      controls.appendChild(lab);
      return s;
    }
    var sPreset = select('Preset:', PRESETS.map(function (p, i) { return [String(i), p]; }), function () {
      net = preset(+sPreset.value); sync(); draw();
    });
    var sNode = select('Edit node:', [['h1', 'H1'], ['h2', 'H2'], ['out', 'output']], function () {
      selected = sNode.value; sync(); draw();
    });
    var sFunc = select('Function:', Object.keys(FUNCS).map(function (f) { return [f, f]; }), function () {
      net[selected].f = sFunc.value; draw();
    });

    var wrap = document.createElement('div');
    wrap.style.display = 'flex'; wrap.style.flexWrap = 'wrap'; wrap.style.gap = '0.75rem'; wrap.style.alignItems = 'flex-start';
    root.appendChild(wrap);
    var canvas = document.createElement('canvas');
    canvas.width = RES; canvas.height = RES;
    canvas.style.width = '200px'; canvas.style.height = '200px'; canvas.style.imageRendering = 'pixelated';
    canvas.style.border = '1px solid ' + COL.grid;
    canvas.setAttribute('role', 'img');
    wrap.appendChild(canvas);
    var svg = el('svg', { viewBox: '0 0 250 200', width: 250, role: 'img', 'aria-label': 'The CPPN as a network' });
    svg.style.maxWidth = '100%';
    wrap.appendChild(svg);

    var sliders = document.createElement('div');
    sliders.className = 'demo-controls';
    sliders.style.marginTop = '0.5rem';
    root.appendChild(sliders);
    var readout = document.createElement('div');
    readout.className = 'demo-readout';
    readout.setAttribute('aria-live', 'polite');
    root.appendChild(readout);
    var inputs = {};

    function sync() {
      sNode.value = selected;
      sFunc.value = net[selected].f;
      sliders.innerHTML = '';
      inputs = {};
      SOURCES[selected].forEach(function (s) {
        var lab = document.createElement('label');
        lab.style.display = 'flex'; lab.style.alignItems = 'center'; lab.style.gap = '0.35rem';
        var name = document.createElement('span');
        name.textContent = 'from ' + NAMES[s];
        name.style.minWidth = '4.2rem';
        var r = document.createElement('input');
        r.type = 'range'; r.min = -20; r.max = 20; r.step = 0.05; r.value = net[selected].w[s];
        r.setAttribute('aria-label', 'weight from ' + NAMES[s] + ' into ' + NAMES[selected]);
        var val = document.createElement('span');
        val.className = 'demo-readout';
        val.style.minWidth = '3rem';
        val.textContent = (+r.value).toFixed(2);
        r.addEventListener('input', function () {
          net[selected].w[s] = Math.round(parseFloat(r.value) * 100) / 100;
          val.textContent = net[selected].w[s].toFixed(2);
          draw();
        });
        lab.appendChild(name); lab.appendChild(r); lab.appendChild(val);
        sliders.appendChild(lab);
        inputs[s] = r;
      });
    }

    function draw() {
      var img = render(net), ctx = canvas.getContext('2d'), data = ctx.createImageData(RES, RES);
      for (var i = 0; i < RES * RES; i++) {
        var g = Math.max(0, Math.min(255, Math.round((img[i] + 1) * 127.5)));
        data.data[4 * i] = data.data[4 * i + 1] = data.data[4 * i + 2] = g;
        data.data[4 * i + 3] = 255;
      }
      ctx.putImageData(data, 0, 0);
      drawNet(svg, net, selected);
      var me = mirrorError(img);
      canvas.setAttribute('aria-label', 'Pattern; left-right mirror error ' + me.toFixed(3));
      readout.textContent = formula(net, 'h1') + ';  ' + formula(net, 'h2') + ';  ' + formula(net, 'out') +
        '.  Left-right mirror error: ' + me.toFixed(3) + (me < 5e-4 ? ' (exactly symmetric).' : '.');
    }

    sync();
    draw();

    if (location.search.indexOf('demotest') >= 0) {
      sPreset.value = '1'; sPreset.dispatchEvent(new Event('change'));
      sNode.value = 'h1'; sNode.dispatchEvent(new Event('change'));
      sFunc.value = 'linear'; sFunc.dispatchEvent(new Event('change'));
      if (inputs.y) { inputs.y.value = 0.6; inputs.y.dispatchEvent(new Event('input')); }
      sPreset.value = '3'; sPreset.dispatchEvent(new Event('change'));
      sNode.value = 'out'; sNode.dispatchEvent(new Event('change'));
      if (inputs.d) { inputs.d.value = -1.5; inputs.d.dispatchEvent(new Event('input')); }
    }
  }

  function init() {
    document.querySelectorAll('.demo[data-demo="cppn-editor"]').forEach(mount);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
