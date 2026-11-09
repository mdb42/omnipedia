/* Collapsed Gibbs sampling for LDA on the six-document example of the Latent Dirichlet
   Allocation article (ship, boat, ocean, voyage, trip; K = 2). Same sampler, generator
   (mulberry32) and token order as tools/experiments/topics/lda_gibbs_toy.py: with seed 18,
   alpha 0.1 and beta 0.05 the first token's conditional is (0.0015, 0.3528), the chain first
   reaches the sea/travel split after sweep 5, and the exact posterior probability of that
   split is 0.2473. */
(function () {
  'use strict';
  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', s1: '#16161e', s2: '#1e1e2a',
    accent: '#7c8cf8', t1: '#3987e5', t2: '#d95926', hi: '#c98500' };
  var TERMS = ['ship', 'boat', 'ocean', 'voyage', 'trip'];
  var DOCS = [['ship', 'ocean', 'voyage'], ['boat', 'ocean'], ['ship'], ['voyage', 'trip'], ['voyage'], ['trip']];
  var K = 2, V = TERMS.length;
  var TOKENS = [];
  DOCS.forEach(function (doc, d) { doc.forEach(function (w) { TOKENS.push([d, TERMS.indexOf(w)]); }); });
  var BURN = 100;

  /* ---- pure computation ---- */
  function mulberry32(a) {
    return function () {
      a |= 0; a = a + 0x6D2B79F5 | 0;
      var t = Math.imul(a ^ a >>> 15, 1 | a);
      t = t + Math.imul(t ^ t >>> 7, 61 | t) ^ t;
      return ((t ^ t >>> 14) >>> 0) / 4294967296;
    };
  }
  function lgamma(x) {   // Lanczos approximation, accurate to about 1e-13 for x > 0
    var g = 7, c = [0.99999999999980993, 676.5203681218851, -1259.1392167224028, 771.32342877765313,
      -176.61502916214059, 12.507343278686905, -0.13857109526572012, 9.9843695780195716e-6, 1.5056327351493116e-7];
    if (x < 0.5) return Math.log(Math.PI / Math.abs(Math.sin(Math.PI * x))) - lgamma(1 - x);
    x -= 1;
    var a = c[0], t = x + g + 0.5;
    for (var i = 1; i < g + 2; i++) a += c[i] / (x + i);
    return 0.5 * Math.log(2 * Math.PI) + (x + 0.5) * Math.log(t) - t + Math.log(a);
  }
  function counts(z) {
    var ndk = DOCS.map(function () { return [0, 0]; });
    var nkw = [[0, 0, 0, 0, 0], [0, 0, 0, 0, 0]], nk = [0, 0];
    TOKENS.forEach(function (tk, i) { ndk[tk[0]][z[i]]++; nkw[z[i]][tk[1]]++; nk[z[i]]++; });
    return { ndk: ndk, nkw: nkw, nk: nk };
  }
  function logJoint(z, alpha, beta) {   // log p(w, z), theta and phi integrated out
    var c = counts(z), lp = 0, k, w;
    c.ndk.forEach(function (row) {
      lp += lgamma(K * alpha) - K * lgamma(alpha) - lgamma(row[0] + row[1] + K * alpha);
      for (k = 0; k < K; k++) lp += lgamma(row[k] + alpha);
    });
    for (k = 0; k < K; k++) {
      lp += lgamma(V * beta) - V * lgamma(beta) - lgamma(c.nk[k] + V * beta);
      for (w = 0; w < V; w++) lp += lgamma(c.nkw[k][w] + beta);
    }
    return lp;
  }
  function isSplit(z) {
    var sea = {}, tra = {}, ns = 0, nt = 0;
    TOKENS.forEach(function (tk, i) {
      if (tk[1] < 3) { if (!sea[z[i]]) { sea[z[i]] = 1; ns++; } } else if (!tra[z[i]]) { tra[z[i]] = 1; nt++; }
    });
    return ns === 1 && nt === 1 && Object.keys(sea)[0] !== Object.keys(tra)[0];
  }
  function exactSplit(alpha, beta) {   // enumerate all 2^10 assignments
    var n = TOKENS.length, lps = [], mx = -Infinity, s, tot = 0, sp = 0;
    for (s = 0; s < (1 << n); s++) {
      var z = [];
      for (var i = 0; i < n; i++) z.push((s >> (n - 1 - i)) & 1);
      var lp = logJoint(z, alpha, beta);
      lps.push([lp, isSplit(z)]); if (lp > mx) mx = lp;
    }
    lps.forEach(function (e) { var p = Math.exp(e[0] - mx); tot += p; if (e[1]) sp += p; });
    return sp / tot;
  }
  function Chain(seed, alpha, beta) {
    this.rng = mulberry32(seed); this.alpha = alpha; this.beta = beta;
    var self = this;
    this.z = TOKENS.map(function () { return Math.floor(self.rng() * K); });
    var c = counts(this.z); this.ndk = c.ndk; this.nkw = c.nkw; this.nk = c.nk;
    this.pos = 0; this.sweeps = 0; this.kept = 0; this.splitHits = 0; this.last = null;
  }
  Chain.prototype.step = function () {
    var i = this.pos, d = TOKENS[i][0], w = TOKENS[i][1], old = this.z[i], k;
    this.ndk[d][old]--; this.nkw[old][w]--; this.nk[old]--;
    var p = [], tot = 0;
    for (k = 0; k < K; k++) {
      p.push((this.ndk[d][k] + this.alpha) * (this.nkw[k][w] + this.beta) / (this.nk[k] + V * this.beta));
      tot += p[k];
    }
    var info = { i: i, d: d, w: w, old: old, ndk: this.ndk[d].slice(), nkw: [this.nkw[0][w], this.nkw[1][w]], nk: this.nk.slice(), p: p };
    var u = this.rng(), target = u * tot, acc = 0, nw = K - 1;
    for (k = 0; k < K; k++) { acc += p[k]; if (target < acc) { nw = k; break; } }
    this.z[i] = nw; this.ndk[d][nw]++; this.nkw[nw][w]++; this.nk[nw]++;
    info.u = u; info.nw = nw; this.last = info;
    this.pos = (i + 1) % TOKENS.length;
    if (this.pos === 0) {
      this.sweeps++;
      if (this.sweeps > BURN) { this.kept++; if (isSplit(this.z)) this.splitHits++; }
    }
    return info;
  };
  Chain.prototype.phi = function () {
    var self = this;
    return this.nkw.map(function (row, k) {
      return row.map(function (n) { return (n + self.beta) / (self.nk[k] + V * self.beta); });
    });
  };
  Chain.prototype.theta = function () {
    var self = this;
    return this.ndk.map(function (row) {
      var n = row[0] + row[1];
      return row.map(function (c) { return (c + self.alpha) / (n + K * self.alpha); });
    });
  };

  /* ---- drawing ---- */
  function h(tag, attrs, parent, text) {
    var e = document.createElement(tag);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (text !== undefined) e.textContent = text;
    if (parent) parent.appendChild(e);
    return e;
  }
  function f(x, n) { return x.toFixed(n === undefined ? 3 : n); }

  function mount(root) {
    while (root.firstChild) root.removeChild(root.firstChild);
    var state = { seed: 18, alpha: 0.1, beta: 0.05 };
    var chain, exact;

    var c1 = h('div', { 'class': 'demo-controls' }, root);
    var bStep = h('button', { type: 'button' }, c1, 'Step one word');
    var bSweep = h('button', { type: 'button' }, c1, 'Sweep');
    var bRun = h('button', { type: 'button' }, c1, 'Run 1,000 sweeps');
    var bReset = h('button', { type: 'button' }, c1, 'Reset');
    var c2 = h('div', { 'class': 'demo-controls' }, root);
    var lSeed = h('label', {}, c2, 'Seed ');
    var sSeed = h('select', { 'aria-label': 'Random seed' }, lSeed);
    for (var s = 1; s <= 30; s++) h('option', { value: s }, sSeed, String(s));
    sSeed.value = '18';
    function slider(label, key, min, max, step) {
      var l = h('label', {}, c2, label + ' ');
      var r = h('input', { type: 'range', min: min, max: max, step: step, value: state[key], 'aria-label': label }, l);
      var o = h('span', {}, l, ' ' + state[key]);
      r.addEventListener('input', function () { state[key] = parseFloat(r.value); o.textContent = ' ' + r.value; reset(); });
      return r;
    }
    var rA = slider('α', 'alpha', 0.05, 2, 0.05);
    var rB = slider('β', 'beta', 0.01, 1, 0.01);

    var docsBox = h('div', { style: 'display:flex;flex-wrap:wrap;gap:0.5rem;margin:0.5rem 0' }, root);
    var phiBox = h('div', { style: 'display:flex;flex-wrap:wrap;gap:1rem;margin:0.5rem 0' }, root);
    var readout = h('div', { 'class': 'demo-readout', 'aria-live': 'polite' }, root);

    function reset() {
      chain = new Chain(state.seed, state.alpha, state.beta);
      exact = exactSplit(state.alpha, state.beta);
      render();
    }
    function chip(i) {
      var k = chain.z[i], w = TERMS[TOKENS[i][1]];
      var cur = chain.last && chain.last.i === i;
      var next = chain.pos === i;
      var e = h('span', { style: 'display:inline-block;padding:0.15rem 0.4rem;margin:0.1rem;border-radius:4px;font-size:0.85rem;' +
        'color:#ffffff;background:' + (k === 0 ? COL.t1 : COL.t2) + ';' +
        'outline:' + (cur ? '2px solid ' + COL.hi : next ? '1px dashed ' + COL.muted : 'none') + ';outline-offset:1px' }, null,
        w + ' ' + (k + 1));
      e.setAttribute('title', 'topic ' + (k + 1));
      return e;
    }
    function render() {
      while (docsBox.firstChild) docsBox.removeChild(docsBox.firstChild);
      var th = chain.theta();
      DOCS.forEach(function (doc, d) {
        var box = h('div', { style: 'border:1px solid ' + COL.grid + ';border-radius:6px;padding:0.3rem 0.4rem;background:' + COL.s2 + ';min-width:6.5rem' }, docsBox);
        h('div', { style: 'font-size:0.8rem;color:' + COL.muted }, box, 'd' + (d + 1) + '  θ̂ = (' + f(th[d][0], 2) + ', ' + f(th[d][1], 2) + ')');
        TOKENS.forEach(function (tk, i) { if (tk[0] === d) box.appendChild(chip(i)); });
      });
      while (phiBox.firstChild) phiBox.removeChild(phiBox.firstChild);
      var ph = chain.phi();
      for (var k = 0; k < K; k++) {
        var tb = h('div', { style: 'flex:1 1 9rem;min-width:9rem' }, phiBox);
        h('div', { style: 'font-size:0.85rem;color:' + (k === 0 ? COL.t1 : COL.t2) }, tb, 'topic ' + (k + 1) + ': φ̂ (n = ' + chain.nk[k] + ' words)');
        for (var w = 0; w < V; w++) {
          var row = h('div', { style: 'display:flex;align-items:center;gap:0.3rem;font-size:0.8rem;color:' + COL.text }, tb);
          h('span', { style: 'width:3.6rem;text-align:right' }, row, TERMS[w]);
          var bar = h('span', { style: 'flex:1;height:0.7rem;background:' + COL.s1 + ';border:1px solid ' + COL.grid + ';position:relative' }, row);
          h('span', { style: 'position:absolute;left:0;top:0;bottom:0;width:' + (100 * ph[k][w]).toFixed(1) + '%;background:' + (k === 0 ? COL.t1 : COL.t2) }, bar);
          h('span', { style: 'width:2.6rem;font-family:var(--font-mono)' }, row, f(ph[k][w], 2));
        }
      }
      while (readout.firstChild) readout.removeChild(readout.firstChild);
      var L = chain.last;
      var line1 = 'sweeps completed ' + chain.sweeps + (chain.pos ? ' (+' + chain.pos + ' words)' : '') +
        '; log p(w, z) = ' + f(logJoint(chain.z, state.alpha, state.beta), 2) + (isSplit(chain.z) ? '; at the sea/travel split' : '');
      h('div', {}, readout, line1);
      if (L) {
        var tot = L.p[0] + L.p[1];
        h('div', {}, readout, 'last word: ' + TERMS[L.w] + ' in d' + (L.d + 1) + ', was topic ' + (L.old + 1) +
          '. Without it: n(d,k) = (' + L.ndk.join(', ') + '), n(k,' + TERMS[L.w] + ') = (' + L.nkw.join(', ') + '), n(k) = (' + L.nk.join(', ') + ').');
        h('div', {}, readout, 'weights (n(d,k)+α)(n(k,w)+β)/(n(k)+Vβ) = (' + f(L.p[0], 4) + ', ' + f(L.p[1], 4) +
          ') → P(topic 1) = ' + f(L.p[0] / tot) + '; u = ' + f(L.u) + ' → topic ' + (L.nw + 1) + '.');
      } else {
        h('div', {}, readout, 'Press Step to resample the first word (dashed outline).');
      }
      h('div', {}, readout, 'share of sweeps after the first ' + BURN + ' at the split: ' +
        (chain.kept ? f(chain.splitHits / chain.kept) + ' of ' + chain.kept : 'n/a yet') + '; exact posterior: ' + f(exact, 4));
    }

    bStep.addEventListener('click', function () { chain.step(); render(); });
    bSweep.addEventListener('click', function () {
      do { chain.step(); } while (chain.pos !== 0);
      render();
    });
    bRun.addEventListener('click', function () {
      for (var n = 0; n < 1000; n++) { do { chain.step(); } while (chain.pos !== 0); }
      render();
    });
    bReset.addEventListener('click', reset);
    sSeed.addEventListener('change', function () { state.seed = parseInt(sSeed.value, 10); reset(); });
    reset();

    if (location.search.indexOf('demotest') >= 0) {
      for (var t = 0; t < 3; t++) bStep.click();
      for (t = 0; t < 4; t++) bSweep.click();
      rA.value = '0.5'; rA.dispatchEvent(new Event('input'));
      rB.value = '0.1'; rB.dispatchEvent(new Event('input'));
      rA.value = '0.1'; rA.dispatchEvent(new Event('input'));
      rB.value = '0.05'; rB.dispatchEvent(new Event('input'));
      bRun.click(); bRun.click();
      bStep.click();
    }
  }

  // exposed for checking against the Python script
  if (typeof module !== 'undefined') module.exports = { Chain: Chain, logJoint: logJoint, exactSplit: exactSplit, isSplit: isSplit, mulberry32: mulberry32 };
  if (typeof document !== 'undefined') document.querySelectorAll('.demo[data-demo="lda-gibbs"]').forEach(mount);
})();
