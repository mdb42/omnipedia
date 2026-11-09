/* Hypervolume, GD and IGD of a point set you edit, for /wiki/hypervolume-and-generational-distance.
   Click or tap empty space to add a point; drag a point or the reference point to move it; select a
   point (or press Select next) and use the arrow keys to move it, Delete to remove it. The presets are the fronts of the
   article, and the numbers match tools/experiments/evolution/indicators.py for the same points:
   GD and IGD use p = 1 and a reference set of 101 evenly spaced points on f1 + f2 = 1. */
(function () {
  'use strict';

  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', surface: '#16161e', surface2: '#1e1e2a',
              accent: '#7c8cf8',
              s: ['#3987e5', '#d95926', '#199e70', '#c98500', '#d55181', '#008300', '#9085e9', '#e66767'] };
  var SVGNS = 'http://www.w3.org/2000/svg';
  var LO = 0, HI = 1.5;

  function line(xs) { return xs.map(function (x) { return [x, 1 - x]; }); }
  function range(a, b, n) { var o = []; for (var i = 0; i < n; i++) o.push(a + (b - a) * i / (n - 1)); return o; }
  var PRESETS = {
    'A, even': { pts: line(range(0, 1, 6)), r: 1.1 },
    'B, clustered': { pts: line(range(0.4, 0.6, 6)), r: 1.1 },
    'C, shifted': { pts: line(range(0, 1, 6)).map(function (p) { return [p[0] + 0.1, p[1] + 0.1]; }), r: 1.1 },
    'D, uneven': { pts: line([0, 0.05, 0.1, 0.15, 0.2, 1]), r: 1.1 },
    'P, with end points': { pts: line([0, 1 / 3, 2 / 3, 1]), r: 1.0 },
    'Q, no end points': { pts: line([0.125, 0.375, 0.625, 0.875]), r: 1.0 },
    'Empty': { pts: [], r: 1.1 }
  };
  var REF_SET = line(range(0, 1, 101));

  /* ---- computation (pure functions) ---- */

  function dominates(p, q) {
    return p[0] <= q[0] && p[1] <= q[1] && (p[0] < q[0] || p[1] < q[1]);
  }

  // Indices of the points no other point dominates (exact duplicates are kept once).
  function nondominated(pts) {
    var out = [];
    for (var i = 0; i < pts.length; i++) {
      var dom = false;
      for (var j = 0; j < pts.length && !dom; j++) {
        if (j !== i && (dominates(pts[j], pts[i]) ||
            (j < i && pts[j][0] === pts[i][0] && pts[j][1] === pts[i][1]))) dom = true;
      }
      if (!dom) out.push(i);
    }
    return out;
  }

  // Exact 2-D hypervolume, as hypervolume_2d in indicators.py: points that do not strictly
  // dominate the reference point contribute nothing; sweep in order of f1 adding strips.
  function staircase(pts, r) {
    var p = pts.filter(function (a) { return a[0] < r[0] && a[1] < r[1]; })
               .sort(function (a, b) { return a[0] - b[0] || a[1] - b[1]; });
    var prev = r[1], steps = [], area = 0;
    p.forEach(function (a) {
      if (a[1] < prev) { area += (r[0] - a[0]) * (prev - a[1]); steps.push(a); prev = a[1]; }
    });
    return { area: area, steps: steps };
  }

  // Exclusive contribution of each staircase point: the rectangle between it and its neighbours.
  function exclusive(steps, r) {
    return steps.map(function (a, i) {
      var right = i + 1 < steps.length ? steps[i + 1][0] : r[0];
      var up = i > 0 ? steps[i - 1][1] : r[1];
      return { x0: a[0], y0: a[1], x1: right, y1: up, area: (right - a[0]) * (up - a[1]) };
    });
  }

  function dist(a, b) { return Math.sqrt((a[0] - b[0]) * (a[0] - b[0]) + (a[1] - b[1]) * (a[1] - b[1])); }
  function meanMin(from, to) {
    if (!from.length || !to.length) return NaN;
    var s = 0;
    from.forEach(function (a) {
      var m = Infinity;
      to.forEach(function (b) { m = Math.min(m, dist(a, b)); });
      s += m;
    });
    return s / from.length;
  }
  function gd(pts) { return meanMin(pts, REF_SET); }
  function igd(pts) { return meanMin(REF_SET, pts); }

  function indicators(pts, r) {
    var nd = nondominated(pts).map(function (i) { return pts[i]; });
    var st = staircase(nd, r);
    return { nd: nd, hv: st.area, steps: st.steps, excl: exclusive(st.steps, r), gd: gd(nd), igd: igd(nd) };
  }

  /* ---- drawing ---- */

  function el(name, attrs, parent) {
    var e = document.createElementNS(SVGNS, name);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }
  function h(tag, attrs, parent, text) {
    var e = document.createElement(tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text !== undefined) e.textContent = text;
    if (parent) parent.appendChild(e);
    return e;
  }
  function fmt(v, d) { return isNaN(v) ? '–' : v.toFixed(d); }
  function round2(v) { return Math.round(v * 100) / 100; }

  function mount(root) {
    while (root.firstChild) root.removeChild(root.firstChild);
    var state = { pts: PRESETS['A, even'].pts.map(function (p) { return p.slice(); }),
                  r: [1.1, 1.1], sel: -1, drag: null, excl: false };

    var ctr = h('div', { 'class': 'demo-controls' }, root);
    var lab = h('label', {}, ctr, 'Preset ');
    var sel = h('select', { 'aria-label': 'Preset point set' }, lab);
    Object.keys(PRESETS).forEach(function (k) { h('option', { value: k }, sel, k); });
    var lr1 = h('label', {}, ctr, 'r₁ ');
    var r1 = h('input', { type: 'range', min: '0.5', max: '1.5', step: '0.01', value: '1.1',
                          'aria-label': 'Reference point, first objective' }, lr1);
    var lr2 = h('label', {}, ctr, 'r₂ ');
    var r2 = h('input', { type: 'range', min: '0.5', max: '1.5', step: '0.01', value: '1.1',
                          'aria-label': 'Reference point, second objective' }, lr2);
    var nxt = h('button', { type: 'button' }, ctr, 'Select next');
    var del = h('button', { type: 'button' }, ctr, 'Remove selected');
    var lex = h('label', {}, ctr);
    var ex = h('input', { type: 'checkbox' }, lex);
    lex.appendChild(document.createTextNode(' exclusive contributions'));

    var W = 340, H = 330, ML = 50, MR = 12, MT = 12, MB = 44;
    var PW = W - ML - MR, PH = H - MT - MB;
    function sx(v) { return ML + (v - LO) / (HI - LO) * PW; }
    function sy(v) { return MT + (1 - (v - LO) / (HI - LO)) * PH; }
    function ix(px) { return LO + (px - ML) / PW * (HI - LO); }
    function iy(py) { return LO + (1 - (py - MT) / PH) * (HI - LO); }

    var svg = el('svg', { viewBox: '0 0 ' + W + ' ' + H, tabindex: '0',
                          role: 'img', 'aria-label': 'Objective space with editable points' }, root);
    svg.style.touchAction = 'none';
    svg.style.width = '100%';
    svg.style.maxWidth = '480px';
    svg.style.outline = 'none';
    var layer = el('g', {}, svg);
    var out = h('div', { 'class': 'demo-readout', 'aria-live': 'polite' }, root);

    function clampPt(v) { return Math.max(0, Math.min(HI, round2(v))); }

    function render() {
      while (layer.firstChild) layer.removeChild(layer.firstChild);
      var r = state.r, res = indicators(state.pts, r);
      // grid and axes
      for (var t = 0; t <= 1.5001; t += 0.25) {
        el('line', { x1: sx(t), x2: sx(t), y1: sy(LO), y2: sy(HI), stroke: COL.grid }, layer);
        el('line', { x1: sx(LO), x2: sx(HI), y1: sy(t), y2: sy(t), stroke: COL.grid }, layer);
        if (Math.abs(t * 2 - Math.round(t * 2)) < 1e-9) {
          el('text', { x: sx(t), y: H - MB + 20, fill: COL.muted, 'font-size': 16, 'text-anchor': 'middle' }, layer)
            .textContent = t.toFixed(1);
          el('text', { x: ML - 6, y: sy(t) + 5, fill: COL.muted, 'font-size': 16, 'text-anchor': 'end' }, layer)
            .textContent = t.toFixed(1);
        }
      }
      el('text', { x: ML + PW / 2, y: H - 6, fill: COL.text, 'font-size': 18, 'text-anchor': 'middle' }, layer)
        .textContent = 'f₁';
      el('text', { x: 12, y: MT + PH / 2, fill: COL.text, 'font-size': 18, 'text-anchor': 'middle',
                   transform: 'rotate(-90 12 ' + (MT + PH / 2) + ')' }, layer).textContent = 'f₂';
      // dominated region
      if (res.steps.length) {
        var d = 'M' + sx(res.steps[0][0]) + ',' + sy(r[1]);
        var prev = r[1];
        res.steps.forEach(function (a) {
          d += 'L' + sx(a[0]) + ',' + sy(prev) + 'L' + sx(a[0]) + ',' + sy(a[1]);
          prev = a[1];
        });
        d += 'L' + sx(r[0]) + ',' + sy(prev) + 'L' + sx(r[0]) + ',' + sy(r[1]) + 'Z';
        el('path', { d: d, fill: COL.s[0], 'fill-opacity': 0.22, stroke: COL.s[0], 'stroke-width': 1.2 }, layer);
      }
      if (state.excl) {
        res.excl.forEach(function (e) {
          if (e.area <= 0) return;
          el('rect', { x: sx(e.x0), y: sy(e.y1), width: sx(e.x1) - sx(e.x0), height: sy(e.y0) - sy(e.y1),
                       fill: COL.s[3], 'fill-opacity': 0.45, stroke: COL.s[3], 'stroke-width': 1 }, layer);
        });
      }
      // reference front f1 + f2 = 1
      el('line', { x1: sx(0), y1: sy(1), x2: sx(1), y2: sy(0), stroke: COL.muted, 'stroke-dasharray': '5 4' }, layer);
      // points
      var ndSet = nondominated(state.pts);
      state.pts.forEach(function (p, i) {
        var isNd = ndSet.indexOf(i) >= 0, selc = i === state.sel;
        el('circle', { cx: sx(p[0]), cy: sy(p[1]), r: selc ? 7.5 : 6,
                       fill: isNd ? COL.s[1] : 'none', stroke: selc ? COL.text : (isNd ? COL.s[1] : COL.muted),
                       'stroke-width': selc ? 2.5 : 1.8 }, layer);
      });
      // reference point
      var rx = sx(r[0]), ry = sy(r[1]);
      el('path', { d: 'M' + (rx - 6) + ',' + (ry - 6) + 'L' + (rx + 6) + ',' + (ry + 6) +
                      'M' + (rx - 6) + ',' + (ry + 6) + 'L' + (rx + 6) + ',' + (ry - 6),
                   stroke: COL.text, 'stroke-width': 2.5 }, layer);
      el('text', { x: rx - 9, y: ry < 30 ? ry + 22 : ry - 9, fill: COL.text, 'font-size': 16, 'text-anchor': 'end' }, layer)
        .textContent = 'r = (' + r[0].toFixed(2) + ', ' + r[1].toFixed(2) + ')';

      var exSum = res.excl.reduce(function (s, e) { return s + e.area; }, 0);
      var selTxt = state.sel >= 0 ? ' | selected (' + state.pts[state.sel][0].toFixed(2) + ', ' +
                   state.pts[state.sel][1].toFixed(2) + ')' : '';
      out.textContent = 'points ' + state.pts.length + ', non-dominated ' + res.nd.length +
        ' | HV ' + fmt(res.hv, 4) + (state.excl ? ' (exclusive ' + fmt(exSum, 4) + ')' : '') +
        ' | GD ' + fmt(res.gd, 3) + ' | IGD ' + fmt(res.igd, 3) + selTxt;
      return res;
    }

    function setRef(a, b) {
      state.r = [Math.max(0.5, Math.min(1.5, round2(a))), Math.max(0.5, Math.min(1.5, round2(b)))];
      r1.value = state.r[0]; r2.value = state.r[1];
    }
    function loadPreset(k) {
      state.pts = PRESETS[k].pts.map(function (p) { return p.slice(); });
      setRef(PRESETS[k].r, PRESETS[k].r);
      state.sel = -1;
      render();
    }

    function toData(evt) {
      var pt = svg.createSVGPoint();
      pt.x = evt.clientX; pt.y = evt.clientY;
      var m = svg.getScreenCTM();
      var q = m ? pt.matrixTransform(m.inverse()) : pt;
      return [ix(q.x), iy(q.y), q.x, q.y];
    }
    svg.addEventListener('pointerdown', function (evt) {
      var q = toData(evt);
      if (q[2] < ML || q[2] > W - MR || q[3] < MT || q[3] > H - MB) return;
      svg.focus();
      if (Math.hypot(sx(state.r[0]) - q[2], sy(state.r[1]) - q[3]) < 12) {
        state.drag = 'ref';
      } else {
        var best = -1, bd = 14;
        state.pts.forEach(function (p, i) {
          var dd = Math.hypot(sx(p[0]) - q[2], sy(p[1]) - q[3]);
          if (dd < bd) { bd = dd; best = i; }
        });
        if (best < 0) {
          state.pts.push([clampPt(q[0]), clampPt(q[1])]);
          best = state.pts.length - 1;
        }
        state.sel = best;
        state.drag = best;
      }
      if (svg.setPointerCapture) svg.setPointerCapture(evt.pointerId);
      evt.preventDefault();
      render();
    });
    svg.addEventListener('pointermove', function (evt) {
      if (state.drag === null) return;
      var q = toData(evt);
      if (state.drag === 'ref') setRef(q[0], q[1]);
      else state.pts[state.drag] = [clampPt(q[0]), clampPt(q[1])];
      render();
    });
    function endDrag() { state.drag = null; }
    svg.addEventListener('pointerup', endDrag);
    svg.addEventListener('pointercancel', endDrag);
    svg.addEventListener('keydown', function (evt) {
      if (state.sel < 0 || state.sel >= state.pts.length) return;
      var p = state.pts[state.sel], step = evt.shiftKey ? 0.1 : 0.01, used = true;
      if (evt.key === 'ArrowLeft') p[0] = clampPt(p[0] - step);
      else if (evt.key === 'ArrowRight') p[0] = clampPt(p[0] + step);
      else if (evt.key === 'ArrowUp') p[1] = clampPt(p[1] + step);
      else if (evt.key === 'ArrowDown') p[1] = clampPt(p[1] - step);
      else if (evt.key === 'Delete' || evt.key === 'Backspace') removeSel();
      else used = false;
      if (used) { evt.preventDefault(); render(); }
    });
    function removeSel() {
      if (state.sel < 0) return;
      state.pts.splice(state.sel, 1);
      state.sel = -1;
      render();
    }
    sel.addEventListener('change', function () { loadPreset(sel.value); });
    r1.addEventListener('input', function () { setRef(+r1.value, state.r[1]); render(); });
    r2.addEventListener('input', function () { setRef(state.r[0], +r2.value); render(); });
    del.addEventListener('click', removeSel);
    nxt.addEventListener('click', function () {
      if (!state.pts.length) return;
      state.sel = (state.sel + 1) % state.pts.length;
      render();
      svg.focus();
    });
    ex.addEventListener('change', function () { state.excl = ex.checked; render(); });
    svg.addEventListener('focus', function () {
      if (state.sel < 0 && state.pts.length) { state.sel = 0; render(); }
    });

    var res = render();

    if (/demotest/.test(location.search)) {
      // Check the article's numbers, then exercise the controls and leave a non-default state.
      var expect = [['A, even', 0.610, 0, 0.070], ['B, clustered', 0.466, 0, 0.232],
                    ['C, shifted', 0.400, 0.141, 0.162], ['D, uneven', 0.385, 0, 0.227]];
      expect.forEach(function (e) {
        var v = indicators(PRESETS[e[0]].pts, [1.1, 1.1]);
        if (Math.abs(v.hv - e[1]) > 6e-4 || Math.abs(v.gd - e[2]) > 6e-4 || Math.abs(v.igd - e[3]) > 6e-4) {
          console.error('hypervolume-explorer: mismatch for ' + e[0], v.hv, v.gd, v.igd);
        }
      });
      [[1.0, 0.3333, 0.3906], [1.3, 1.0233, 1.0056]].forEach(function (e) {
        var hp = indicators(PRESETS['P, with end points'].pts, [e[0], e[0]]).hv;
        var hq = indicators(PRESETS['Q, no end points'].pts, [e[0], e[0]]).hv;
        if (Math.abs(hp - e[1]) > 6e-5 || Math.abs(hq - e[2]) > 6e-5) {
          console.error('hypervolume-explorer: P/Q mismatch at r = ' + e[0], hp, hq);
        }
      });
      sel.value = 'P, with end points'; loadPreset(sel.value);
      r1.value = '1.3'; r1.dispatchEvent(new Event('input'));
      r2.value = '1.3'; r2.dispatchEvent(new Event('input'));
      ex.checked = true; ex.dispatchEvent(new Event('change'));
      state.pts.push([0.6, 0.6]);           // a dominated point: drawn hollow, changes nothing
      state.sel = 1; state.pts[1] = [0.3, 0.6]; // move an interior point toward the origin
      svg.dispatchEvent(new KeyboardEvent('keydown', { key: 'ArrowDown' }));
      res = render();
      if (!(res.nd.length === 4 && res.hv > 1.0233)) console.error('hypervolume-explorer: test state wrong', res);
    }
  }

  function init() {
    document.querySelectorAll('.demo[data-demo="hypervolume-explorer"]').forEach(mount);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
