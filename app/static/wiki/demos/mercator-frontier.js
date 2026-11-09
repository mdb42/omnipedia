/* A Mercator-style URL frontier stepped on the example of /wiki/crawler-architecture:
   two front queues (priority), three back queues (one host each), a heap of the times at
   which each back queue's host may next be contacted, and one crawler thread.
   The rules and numbers match tools/experiments/crawling/frontier_sim.py. */
(function () {
  'use strict';

  var FETCH = { 'a.com': 0.2, 'b.org': 0.5, 'c.net': 0.1, 'd.edu': 0.3 };
  var FRONT = { 1: ['a.com/1', 'b.org/1', 'a.com/2', 'c.net/1', 'a.com/3'],
                2: ['d.edu/1', 'b.org/2', 'c.net/2', 'd.edu/2'] };
  var PATTERN = [1, 1, 2];
  var NBACK = 3;
  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', surface: '#16161e', surface2: '#1e1e2a',
              accent: '#7c8cf8', front: '#3987e5', back: '#d95926', heap: '#199e70' };

  /* ---- computation (pure functions on a plain state object) ---- */

  function r6(x) { return Math.round(x * 1e6) / 1e6; }

  function newState(factor) {
    var s = { front: { 1: FRONT[1].slice(), 2: FRONT[2].slice() }, back: [], hostOf: [], heap: [],
              sel: 0, now: 0, hostNext: {}, log: [], factor: factor };
    for (var q = 0; q < NBACK; q++) { s.back.push([]); s.hostOf.push(null); }
    for (q = 0; q < NBACK; q++) refill(s, q);
    return s;
  }

  // Next URL from the front queues, in the pattern 1, 1, 2, skipping an empty queue.
  function selectFront(s) {
    for (var i = 0; i < PATTERN.length; i++) {
      var k = PATTERN[s.sel % PATTERN.length];
      s.sel++;
      if (s.front[k].length) return s.front[k].shift();
    }
    return null;
  }

  // Give empty back queue q a new host: URLs of hosts that already have a queue go there.
  function refill(s, q) {
    s.hostOf[q] = null;
    for (;;) {
      var url = selectFront(s);
      if (url === null) return;
      var host = url.split('/')[0];
      var owner = s.hostOf.indexOf(host);
      if (owner >= 0) { s.back[owner].push(url); continue; }
      s.hostOf[q] = host;
      s.back[q].push(url);
      var t = Math.max(s.now, s.hostNext[host] || 0);
      s.heap.push([r6(t), q]);
      return;
    }
  }

  function popHeap(s) {
    var best = 0;
    for (var i = 1; i < s.heap.length; i++) {
      var a = s.heap[i], b = s.heap[best];
      if (a[0] < b[0] || (a[0] === b[0] && a[1] < b[1])) best = i;
    }
    return s.heap.splice(best, 1)[0];
  }

  function step(s) {
    if (!s.heap.length) return null;
    var top = popHeap(s), t = top[0], q = top[1];
    var start = Math.max(s.now, t), idle = start - s.now;
    var url = s.back[q].shift(), host = s.hostOf[q], d = FETCH[host];
    s.now = start + d;
    var nxt = r6(s.now + s.factor * d);
    s.hostNext[host] = nxt;
    var rec = { start: r6(start), end: r6(s.now), queue: q, host: host, url: url, idle: r6(idle), next: nxt, refill: null };
    if (s.back[q].length) s.heap.push([nxt, q]);
    else { refill(s, q); rec.refill = s.hostOf[q] || '(none left)'; }
    s.log.push(rec);
    return rec;
  }

  function runAll(factor) {
    var s = newState(factor);
    while (step(s)) {}
    return s.log;
  }

  if (typeof module !== 'undefined' && module.exports) { module.exports = { runAll: runAll }; }
  if (typeof document === 'undefined') return;

  /* ---- drawing ---- */

  function el(tag, attrs, text) {
    var e = document.createElement(tag);
    if (attrs) for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text !== undefined) e.textContent = text;
    return e;
  }

  function chip(text, color, faded) {
    return el('span', { style: 'display:inline-block;margin:2px 4px 2px 0;padding:2px 6px;border:1px solid ' + color +
      ';border-radius:4px;background:' + COL.surface2 + ';font-family:var(--font-mono);font-size:0.85rem;color:' +
      (faded ? COL.muted : COL.text) }, text);
  }

  function row(label, color, items, note) {
    var r = el('div', { style: 'margin:4px 0;display:flex;flex-wrap:wrap;align-items:center;gap:2px' });
    r.appendChild(el('span', { style: 'min-width:9.5em;color:' + color + ';font-size:0.9rem' }, label));
    if (!items.length) r.appendChild(el('span', { style: 'color:' + COL.muted + ';font-size:0.85rem' }, 'empty'));
    items.forEach(function (u) { r.appendChild(chip(u, color)); });
    if (note) r.appendChild(el('span', { style: 'color:' + COL.muted + ';font-size:0.85rem;margin-left:4px' }, note));
    return r;
  }

  function fmt(x) { return x.toFixed(1); }

  function mount(root) {
    while (root.firstChild) root.removeChild(root.firstChild);
    var controls = el('div', { 'class': 'demo-controls' });
    var bStep = el('button', { type: 'button' }, 'Step');
    var bRun = el('button', { type: 'button' }, 'Run to end');
    var bReset = el('button', { type: 'button' }, 'Reset');
    var lab = el('label', null, 'Wait after a fetch: ');
    var sel = el('select', { 'aria-label': 'politeness delay factor' });
    [[10, '10 × fetch time'], [2, '2 × fetch time'], [0, 'none']].forEach(function (o) {
      var opt = el('option', { value: String(o[0]) }, o[1]); sel.appendChild(opt);
    });
    lab.appendChild(sel);
    [bStep, bRun, bReset, lab].forEach(function (c) { controls.appendChild(c); });
    var readout = el('div', { 'class': 'demo-readout', 'aria-live': 'polite' });
    var state = el('div');
    var logWrap = el('div', { style: 'overflow-x:auto;margin-top:0.5rem' });
    [controls, readout, state, logWrap].forEach(function (c) { root.appendChild(c); });

    var s;
    function reset() { s = newState(Number(sel.value)); render(null); }

    function render(last) {
      while (state.firstChild) state.removeChild(state.firstChild);
      state.appendChild(row('front queue 1 (high)', COL.front, s.front[1]));
      state.appendChild(row('front queue 2 (low)', COL.front, s.front[2]));
      for (var q = 0; q < NBACK; q++) {
        var h = s.hostOf[q];
        var entry = null;
        s.heap.forEach(function (e) { if (e[1] === q) entry = e; });
        var note = h ? (entry ? 'host ' + h + ', next contact at ' + fmt(entry[0]) + ' s' : 'host ' + h) : 'idle';
        state.appendChild(row('back queue ' + (q + 1), COL.back, s.back[q], note));
      }
      var order = s.heap.slice().sort(function (a, b) { return a[0] - b[0] || a[1] - b[1]; });
      state.appendChild(row('heap (earliest first)', COL.heap,
        order.map(function (e) { return 'q' + (e[1] + 1) + ' @ ' + fmt(e[0]) + ' s'; })));
      if (last) {
        readout.textContent = 'Step ' + s.log.length + ': waited ' + fmt(last.idle) + ' s, fetched ' + last.url +
          ' from ' + fmt(last.start) + ' to ' + fmt(last.end) + ' s; ' + last.host + ' may be contacted again at ' +
          fmt(last.next) + ' s.' + (last.refill ? ' Queue ' + (last.queue + 1) + ' emptied and was refilled: ' + last.refill + '.' : '');
      } else if (!s.heap.length) {
        readout.textContent = 'Done.';
      } else {
        readout.textContent = 'Time 0.0 s. The back queues were filled from the front queues; press Step.';
      }
      if (!s.heap.length && s.log.length) {
        var busy = 0;
        s.log.forEach(function (r) { busy += r.end - r.start; });
        var end = s.log[s.log.length - 1].end;
        readout.textContent += ' All ' + s.log.length + ' URLs fetched by ' + fmt(end) + ' s; the thread was busy ' +
          Math.round(100 * busy / end) + '% of the time.';
      }
      // log table
      while (logWrap.firstChild) logWrap.removeChild(logWrap.firstChild);
      if (!s.log.length) return;
      var t = el('table', { style: 'font-size:0.85rem' });
      var hr = el('tr');
      ['step', 'start', 'end', 'queue', 'URL', 'next contact'].forEach(function (c) { hr.appendChild(el('th', null, c)); });
      t.appendChild(hr);
      s.log.forEach(function (r, i) {
        var tr = el('tr');
        [String(i + 1), fmt(r.start), fmt(r.end), String(r.queue + 1), r.url, fmt(r.next)].forEach(function (c) {
          tr.appendChild(el('td', null, c));
        });
        t.appendChild(tr);
      });
      logWrap.appendChild(t);
    }

    bStep.addEventListener('click', function () { var r = step(s); render(r); });
    bRun.addEventListener('click', function () { var r = null, x; while ((x = step(s))) r = x; render(r); });
    bReset.addEventListener('click', reset);
    sel.addEventListener('change', reset);
    reset();

    if (/demotest/.test(location.search)) {
      sel.value = '2'; reset();
      for (var i = 0; i < 3; i++) bStep.click();
      sel.value = '10'; reset();
      for (i = 0; i < 6; i++) bStep.click();
    }
  }

  function init() {
    var nodes = document.querySelectorAll('.demo[data-demo="mercator-frontier"]');
    for (var i = 0; i < nodes.length; i++) mount(nodes[i]);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
