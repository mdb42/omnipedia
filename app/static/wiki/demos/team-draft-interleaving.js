/* Team-draft interleaving, stepped (Radlinski, Kurup, and Joachims 2008; Algorithm 2 of
   Chapelle, Joachims, Radlinski, and Yue 2012). In each round a coin decides which ranking picks
   first; each then adds its highest-ranked result not yet shown, and that result joins its team.
   Clicks are credited to the team of the clicked result. The same procedure, and the exact
   outcomes quoted in the article, are in tools/experiments/online/online_examples.py. */
(function () {
  'use strict';
  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', s1: '#16161e', s2: '#1e1e2a',
    accent: '#7c8cf8', A: '#3987e5', B: '#d95926' };

  var PRESETS = {
    chapelle: {
      name: 'Example from the article',
      A: ['a', 'b', 'c', 'd'], B: ['b', 'e', 'a', 'f'],
      user: 'random', note: 'Simulated users click one of the top four results at random.'
    },
    same: {
      name: 'Two identical rankings',
      A: ['a', 'b', 'c', 'd'], B: ['a', 'b', 'c', 'd'],
      user: 'random', note: 'Simulated users click one of the top four results at random.'
    },
    ambiguous: {
      name: 'Ambiguous query (49% / 49% / 2%)',
      A: ['a', 'b', 'x', 'y'], B: ['b', 'c', 'z', 'w'],
      user: 'intent',
      note: 'Simulated users want a (49%), b (49%) or c (2%) and click the first result they want.'
    }
  };

  /* ---- pure computation ---- */

  // One pick at a time. coins[r] is 'A' or 'B', the ranking that picks first in round r.
  // Returns the list of picks [{doc, team}] in order, up to the point where both lists are spent.
  function teamDraft(A, B, coins) {
    var shown = {}, out = [], r = 0;
    function next(src) {
      for (var i = 0; i < src.length; i++) if (!shown[src[i]]) return src[i];
      return null;
    }
    while (next(A) !== null || next(B) !== null) {
      var first = coins[r] || 'A';
      var order = first === 'A' ? ['A', 'B'] : ['B', 'A'];
      for (var k = 0; k < 2; k++) {
        var d = next(order[k] === 'A' ? A : B);
        if (d !== null) { shown[d] = true; out.push({ doc: d, team: order[k], round: r }); }
      }
      r++;
    }
    return out;
  }

  function credit(picks, clicked) {
    var ha = 0, hb = 0;
    picks.forEach(function (p) { if (clicked[p.doc]) { if (p.team === 'A') ha++; else hb++; } });
    return { ha: ha, hb: hb, winner: ha > hb ? 'A' : hb > ha ? 'B' : (ha + hb ? 'tie' : 'no clicks') };
  }

  // Exact outcome probabilities over all coin sequences for a preset's simulated user.
  function exactOutcome(pre) {
    var rounds = Math.max(pre.A.length, pre.B.length);
    var res = { A: 0, B: 0, tie: 0 }, total = Math.pow(2, rounds);
    for (var m = 0; m < total; m++) {
      var coins = [];
      for (var r = 0; r < rounds; r++) coins.push((m >> r) & 1 ? 'B' : 'A');
      var picks = teamDraft(pre.A, pre.B, coins);
      userOutcomes(pre, picks).forEach(function (o) { res[o.winner] += o.p / total; });
    }
    return res;
  }

  // The simulated user's possible outcomes on one interleaved list, with probabilities.
  function userOutcomes(pre, picks) {
    var outs = [];
    if (pre.user === 'random') {
      var k = Math.min(4, picks.length);
      for (var i = 0; i < k; i++) outs.push({ winner: picks[i].team, p: 1 / k });
    } else {
      var want = { a: 0.49, b: 0.49, c: 0.02 };
      Object.keys(want).forEach(function (d) {
        var hit = picks.filter(function (p) { return p.doc === d; })[0];
        outs.push({ winner: hit ? hit.team : 'tie', p: want[d] });
      });
    }
    return outs;
  }

  function simulate(pre, n, rand) {
    var rounds = Math.max(pre.A.length, pre.B.length), res = { A: 0, B: 0, tie: 0 };
    for (var t = 0; t < n; t++) {
      var coins = [];
      for (var r = 0; r < rounds; r++) coins.push(rand() < 0.5 ? 'A' : 'B');
      var outs = userOutcomes(pre, teamDraft(pre.A, pre.B, coins));
      var u = rand(), acc = 0;
      for (var i = 0; i < outs.length; i++) {
        acc += outs[i].p;
        if (u < acc || i === outs.length - 1) { res[outs[i].winner]++; break; }
      }
    }
    return res;
  }

  function mulberry32(seed) {
    return function () {
      seed |= 0; seed = seed + 0x6D2B79F5 | 0;
      var t = Math.imul(seed ^ seed >>> 15, 1 | seed);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }

  /* ---- drawing ---- */

  function h(tag, style, text) {
    var e = document.createElement(tag);
    if (style) e.setAttribute('style', style);
    if (text !== undefined) e.textContent = text;
    return e;
  }

  function mount(root) {
    while (root.firstChild) root.removeChild(root.firstChild);
    var state = { preset: 'chapelle', mode: 'coin', coins: [], step: 0, clicked: {}, rand: Math.random };

    var controls = h('div'); controls.className = 'demo-controls';
    var sel = h('select'); sel.setAttribute('aria-label', 'Example rankings');
    Object.keys(PRESETS).forEach(function (k) { var o = h('option', '', PRESETS[k].name); o.value = k; sel.appendChild(o); });
    var mode = h('select'); mode.setAttribute('aria-label', 'Who picks first in each round');
    [['coin', 'coin flip each round'], ['A', 'A always first'], ['B', 'B always first']].forEach(function (m) {
      var o = h('option', '', m[1]); o.value = m[0]; mode.appendChild(o);
    });
    var bStep = h('button', '', 'Next pick'); bStep.type = 'button';
    var bAll = h('button', '', 'All picks'); bAll.type = 'button';
    var bReset = h('button', '', 'Reset'); bReset.type = 'button';
    var bSim = h('button', '', 'Simulate 1,000 users'); bSim.type = 'button';
    [sel, mode, bStep, bAll, bReset, bSim].forEach(function (c) { controls.appendChild(c); });
    root.appendChild(controls);

    var grid = h('div', 'display:grid;grid-template-columns:1fr 1.3fr 1fr;gap:0.5rem;align-items:start;');
    root.appendChild(grid);
    var msg = h('div'); msg.className = 'demo-readout'; msg.setAttribute('aria-live', 'polite');
    msg.style.marginTop = '0.6rem';
    var score = h('div'); score.className = 'demo-readout';
    var sim = h('div'); sim.className = 'demo-readout';
    root.appendChild(msg); root.appendChild(score); root.appendChild(sim);

    function preset() { return PRESETS[state.preset]; }
    function rounds() { return Math.max(preset().A.length, preset().B.length); }
    function coinsFor() {
      var c = [];
      for (var r = 0; r < rounds(); r++) {
        if (state.mode !== 'coin') c.push(state.mode);
        else { if (state.coins[r] === undefined) state.coins[r] = state.rand() < 0.5 ? 'A' : 'B'; c.push(state.coins[r]); }
      }
      return c;
    }
    function picks() { return teamDraft(preset().A, preset().B, coinsFor()); }

    function column(title, items, color) {
      var col = h('div', 'min-width:0;');
      col.appendChild(h('div', 'font-size:0.85rem;color:' + color + ';margin-bottom:0.3rem;', title));
      items.forEach(function (it) { col.appendChild(it); });
      return col;
    }

    function chip(label, opts) {
      var s = 'display:flex;align-items:center;gap:0.35rem;padding:0.25rem 0.45rem;margin-bottom:0.3rem;' +
        'border:1px solid ' + (opts.border || COL.grid) + ';border-radius:4px;background:' + (opts.bg || COL.s2) +
        ';color:' + (opts.dim ? COL.muted : COL.text) + ';font-family:var(--font-mono, monospace);font-size:0.9rem;' +
        (opts.dim ? 'opacity:0.55;text-decoration:line-through;' : '');
      var e = h(opts.button ? 'button' : 'div', s);
      if (opts.button) { e.type = 'button'; e.style.width = '100%'; e.style.textAlign = 'left'; }
      e.appendChild(h('span', 'color:' + COL.muted + ';min-width:1.1rem;', opts.rank));
      e.appendChild(h('span', 'flex:1;white-space:nowrap;', label));
      if (opts.badge) e.appendChild(h('span', 'white-space:nowrap;flex-shrink:0;font-size:0.75rem;padding:0 0.3rem;border-radius:3px;background:' +
        opts.badgeColor + ';color:#0f0f13;', opts.badge));
      return e;
    }

    function render() {
      var pre = preset(), all = picks(), shownList = all.slice(0, state.step);
      var shown = {};
      shownList.forEach(function (p) { shown[p.doc] = p.team; });
      while (grid.firstChild) grid.removeChild(grid.firstChild);
      var colA = pre.A.map(function (d, i) { return chip(d, { rank: String(i + 1), dim: !!shown[d] }); });
      var colB = pre.B.map(function (d, i) { return chip(d, { rank: String(i + 1), dim: !!shown[d] }); });
      var colI = shownList.map(function (p, i) {
        var clicked = !!state.clicked[p.doc];
        var c = chip(p.doc + (clicked ? ' \u2713' : ''), {
          rank: String(i + 1), button: true, badge: (p.team === 'A' ? '● A' : '■ B'),
          badgeColor: p.team === 'A' ? COL.A : COL.B, border: clicked ? COL.accent : COL.grid,
          bg: clicked ? '#25253a' : COL.s2
        });
        c.setAttribute('aria-pressed', clicked ? 'true' : 'false');
        c.setAttribute('aria-label', 'Result ' + (i + 1) + ', ' + p.doc + ', team ' + p.team + (clicked ? ', clicked' : ''));
        c.addEventListener('click', function () { state.clicked[p.doc] = !state.clicked[p.doc]; render(); });
        return c;
      });
      if (!colI.length) colI = [h('div', 'color:' + COL.muted + ';font-size:0.85rem;', '(empty: press Next pick)')];
      grid.appendChild(column('Ranking A', colA, COL.A));
      grid.appendChild(column('Shown to the user', colI, COL.text));
      grid.appendChild(column('Ranking B', colB, COL.B));

      if (state.step === 0) {
        msg.textContent = 'Round 1: ' + (state.mode === 'coin' ? 'the coin decides who picks first.' : state.mode + ' picks first.');
      } else {
        var last = all[state.step - 1];
        var src = last.team === 'A' ? pre.A : pre.B;
        // results passed over on this pick: those between the team's previous pick and this one in
        // its own list, which the other ranking has already placed
        var prevIdx = -1;
        all.slice(0, state.step - 1).forEach(function (p) { if (p.team === last.team) prevIdx = src.indexOf(p.doc); });
        var skipped = src.slice(prevIdx + 1, src.indexOf(last.doc)).filter(function (d) { return shown[d] && shown[d] !== last.team; });
        var firstOfRound = state.step === 1 || all[state.step - 2].round !== last.round;
        msg.textContent = 'Round ' + (last.round + 1) + ': ' + last.team + (firstOfRound ? ' picks first' : ' picks second') +
          ' and adds ' + last.doc + (skipped.length ? ' (skipping ' + skipped.join(', ') + ', already placed by ' + (last.team === 'A' ? 'B' : 'A') + ')' : '') + '.' +
          (state.step === all.length ? ' Both rankings are used up.' : '');
      }
      var cr = credit(shownList, state.clicked);
      score.textContent = 'Click results in the middle list. Clicks on team A: ' + cr.ha + ', team B: ' + cr.hb +
        ' → ' + (cr.winner === 'A' || cr.winner === 'B' ? cr.winner + ' wins this impression' : cr.winner) + '.';
      bStep.disabled = state.step >= all.length;
      bAll.disabled = state.step >= all.length;
    }

    function reset() { state.coins = []; state.step = 0; state.clicked = {}; sim.textContent = ''; render(); }
    sel.addEventListener('change', function () { state.preset = sel.value; reset(); });
    mode.addEventListener('change', function () { state.mode = mode.value; reset(); });
    bStep.addEventListener('click', function () { state.step = Math.min(state.step + 1, picks().length); render(); });
    bAll.addEventListener('click', function () { state.step = picks().length; render(); });
    bReset.addEventListener('click', reset);
    bSim.addEventListener('click', function () {
      var pre = preset(), r = simulate(pre, 1000, state.rand), ex = exactOutcome(pre);
      function pc(x) { return (100 * x).toFixed(1) + '%'; }
      sim.textContent = pre.note + ' Over 1,000 impressions with random coins: A wins ' + r.A + ', B wins ' + r.B +
        ', ties ' + r.tie + '. Exact: A ' + pc(ex.A) + ', B ' + pc(ex.B) + ', ties ' + pc(ex.tie) + '.';
    });

    if (/demotest/.test(location.search)) {
      state.rand = mulberry32(7);
      state.preset = 'chapelle'; sel.value = 'chapelle';
      for (var i = 0; i < 6; i++) bStep.click();
      state.clicked = { b: true, e: true };
      render();
      bSim.click();
    } else {
      render();
    }
  }

  function init() {
    var roots = document.querySelectorAll('.demo[data-demo="team-draft-interleaving"]');
    for (var i = 0; i < roots.length; i++) mount(roots[i]);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
