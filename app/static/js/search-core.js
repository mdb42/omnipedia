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

  // Latin letters that NFKD leaves whole, spelled in ASCII as app/search.py
  // _LETTERS does (Straße -> strasse, łódź -> lodz).
  var LETTERS = {'ß': 'ss', 'ẞ': 'ss', 'æ': 'ae', 'Æ': 'ae', 'œ': 'oe', 'Œ': 'oe',
                 'ø': 'o', 'Ø': 'o', 'ł': 'l', 'Ł': 'l', 'đ': 'd', 'Đ': 'd',
                 'ð': 'd', 'Ð': 'd', 'þ': 'th', 'Þ': 'th', 'ı': 'i'};

  function fold(text) {
    return text.normalize('NFKD').replace(/[ßẞæÆœŒøØłŁđĐðÐþÞı]/g, function (c) { return LETTERS[c]; })
      .replace(/\p{M}/gu, '').toLowerCase();
  }

  // Greek letters become their names, as the server does (app/query.py GREEK);
  // the map comes with the exported index.
  var greek = {};

  // A possessive 's is dropped, as app/query.py strip_possessive does.
  function tokens(text) {
    var t = fold(text).replace(/(?<=[\p{L}\p{N}])['\u2019]s(?![\p{L}\p{N}])/gu, '');
    t = t.replace(/[\u0370-\u03ff]/g, function (c) {
      return greek[c] ? ' ' + greek[c] + ' ' : c;
    });
    return t.match(/[0-9]+(?:\.[0-9]+)+|[a-z0-9]+/g) || [];   // a decimal (4.5) is one token, as in app/search.py
  }

  function Index(data) {
    if (data.greek) greek = data.greek;
    this.titleBonus = data.titleBonus || 0;
    this.titleSets = data.titleTerms.map(function (ts) { return new Set(ts); });
    this.docs = data.docs;
    this.postings = data.postings;
    this.words = data.words;                       // sorted [word, termId, freq]
    this.stop = new Set(data.stop);
    this.wordTerm = new Map(data.words.map(function (w) { return [w[0], w[1]]; }));
    this.members = {};                             // landing page -> Set of listed pages
    Object.keys(data.members || {}).forEach(function (c) { this.members[c] = new Set(data.members[c]); }, this);
    this.titleKeys =data.titleTerms.map(function (ts) { return ts.slice().sort(function (a, b) { return a - b; }).join(','); });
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
    // Still typing the last word (a Greek letter is a whole symbol, not a prefix).
    var open = toks.length && /[\p{L}\p{N}]$/u.test(text) && !/[\u0370-\u03ff]$/.test(fold(text));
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
    var docs = this.docs, titleKeys = this.titleKeys, titleSets = this.titleSets, bonus = this.titleBonus;
    // SearchIndex.title_bonus: a title holding every query term, scaled by coverage.
    function titleBonus(d) {
      var T = titleSets[d];
      if (!terms.length || !T.size) return 0;
      for (var i = 0; i < terms.length; i++) if (!T.has(terms[i])) return 0;
      return bonus * terms.length / T.size;
    }
    var ranked = Array.from(scores.entries()).map(function (e) {
      var b = titleBonus(e[0]);
      return { doc: e[0], score: e[1] + b, exact: titleKeys[e[0]] === key, titleMatch: b > 0 };
    });
    ranked.sort(function (a, b) {
      if (a.exact !== b.exact) return a.exact ? -1 : 1;
      if (b.score !== a.score) return b.score - a.score;
      var ta = docs[a.doc][1].toLowerCase(), tb = docs[b.doc][1].toLowerCase();
      return ta < tb ? -1 : ta > tb ? 1 : 0;
    });
    return ranked.slice(0, limit || 8).map(function (r) {
      var d = docs[r.doc];
      return { doc: r.doc, slug: d[0], title: d[1], type: d[2], summary: d[3], url: d[4] || '/library/' + d[0],
               score: r.score, titleMatch: r.titleMatch };
    });
  };

  // Results as displayed, as app/search.py group_hits: a topic landing page
  // with at least one of its listed pages among these hits is attached to the
  // first of them ({hit, more}) instead of being shown on its own, unless its
  // title holds every query term (h.titleMatch). The ranking is unchanged.
  // Returns [{hit, in: [{hit, more}]}] in rank order.
  Index.prototype.group = function (hits) {
    var members = this.members, attached = new Map(), folded = new Set();
    hits.forEach(function (h) {
      var listed = members[h.doc];
      if (!listed || !listed.size || h.titleMatch) return;
      var here = hits.filter(function (x) { return listed.has(x.doc); });
      if (!here.length) return;
      if (!attached.has(here[0].doc)) attached.set(here[0].doc, []);
      attached.get(here[0].doc).push({ hit: h, more: here.length - 1 });
      folded.add(h.doc);
    });
    return hits.filter(function (h) { return !folded.has(h.doc); })
      .map(function (h) { return { hit: h, in: attached.get(h.doc) || [] }; });
  };

  var api = { Index: Index, fold: fold, tokens: tokens };
  if (typeof module !== 'undefined' && module.exports) module.exports = api;
  else root.SiteSearch = api;
})(this);
