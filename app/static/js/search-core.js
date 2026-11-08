/* Instant search over the index exported by app/search.py (SearchIndex.export).
 *
 * Ranking is the server's BM25F: the export holds each (term, article) weight,
 * and a query's score for an article is the sum over its terms, exactly as
 * SearchIndex._bm25f computes it. The text being typed is treated like the
 * server query `words prefix*`: finished words are matched exactly, and the
 * last, unfinished word matches every word that starts with it.
 *
 * Shared by the browser (window.SiteSearch) and the parity test in
 * tools/search/parity.js (require), so both run this exact code.
 */
(function (root) {
  'use strict';

  function fold(text) {
    return text.normalize('NFKD').replace(/\p{M}/gu, '').toLowerCase();
  }

  function tokens(text) {
    return fold(text).match(/[a-z0-9]+/g) || [];
  }

  function Index(data) {
    this.docs = data.docs;
    this.postings = data.postings;
    this.words = data.words;                       // sorted [word, termId, freq]
    this.stop = new Set(data.stop);
    this.wordTerm = new Map(data.words.map(function (w) { return [w[0], w[1]]; }));
    this.titleKeys = data.titleTerms.map(function (ts) { return ts.slice().sort(function (a, b) { return a - b; }).join(','); });
  }

  // Index terms for words starting with prefix, most frequent first (ties in
  // alphabetical order), at most `limit` distinct terms: SearchIndex.expand_prefix.
  Index.prototype.expandPrefix = function (prefix, limit) {
    var lo = 0, hi = this.words.length;
    while (lo < hi) {
      var mid = (lo + hi) >> 1;
      if (this.words[mid][0] < prefix) lo = mid + 1; else hi = mid;
    }
    var found = [];
    for (var i = lo; i < this.words.length && this.words[i][0].startsWith(prefix); i++) found.push(this.words[i]);
    found.sort(function (a, b) { return b[2] - a[2]; });   // stable: ties stay alphabetical
    var terms = [];
    for (var j = 0; j < found.length && terms.length < limit; j++) {
      var w = found[j][0], t = found[j][1];
      if (this.stop.has(w) || t < 0 || terms.indexOf(t) >= 0) continue;
      terms.push(t);
    }
    return terms;
  };

  // The query's index terms, in order, without repeats.
  Index.prototype.queryTerms = function (text) {
    var toks = tokens(text);
    var open = toks.length && /[\p{L}\p{N}]$/u.test(text);    // still typing the last word
    var terms = [], self = this;
    function add(t) { if (terms.indexOf(t) < 0) terms.push(t); }
    toks.forEach(function (tok, i) {
      if (open && i === toks.length - 1 && tok.length >= 2) {
        self.expandPrefix(tok, 16).forEach(add);
      } else if (!self.stop.has(tok)) {
        var t = self.wordTerm.get(tok);
        add(t === undefined ? -1 : t);                // unknown word: matches nothing
      }
    });
    return terms;
  };

  Index.prototype.search = function (text, limit) {
    var terms = this.queryTerms(text);
    var scores = new Map();
    terms.forEach(function (t) {
      if (t < 0) return;
      var p = this.postings[t];
      for (var k = 0; k < p.length; k += 2) scores.set(p[k], (scores.get(p[k]) || 0) + p[k + 1]);
    }, this);
    var key = terms.slice().sort(function (a, b) { return a - b; }).join(',');
    var docs = this.docs, titleKeys = this.titleKeys;
    var ranked = Array.from(scores.entries()).map(function (e) {
      return { doc: e[0], score: e[1], exact: titleKeys[e[0]] === key };
    });
    ranked.sort(function (a, b) {
      if (a.exact !== b.exact) return a.exact ? -1 : 1;
      if (b.score !== a.score) return b.score - a.score;
      var ta = docs[a.doc][1].toLowerCase(), tb = docs[b.doc][1].toLowerCase();
      return ta < tb ? -1 : ta > tb ? 1 : 0;
    });
    return ranked.slice(0, limit || 8).map(function (r) {
      var d = docs[r.doc];
      return { slug: d[0], title: d[1], type: d[2], summary: d[3], score: r.score };
    });
  };

  var api = { Index: Index, fold: fold, tokens: tokens };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.SiteSearch = api;
})(this);
