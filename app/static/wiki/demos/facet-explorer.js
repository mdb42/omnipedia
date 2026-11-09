/* Faceted product search on the twelve-item catalog of /wiki/enterprise-personal-and-product-search.
   Text matching, OR within a facet, AND across facets, and facet counts computed with every
   selection except the facet's own, exactly as tools/experiments/foundations/product_search.py.
   A second counting rule (count over the current results only) shows why that rule is used. */
(function () {
  'use strict';
  var COL = { text: '#c9d1d9', muted: '#8b949e', grid: '#2a2a3a', s1: '#16161e', s2: '#1e1e2a',
    accent: '#7c8cf8', blue: '#3987e5', orange: '#d95926' };

  var CATALOG = [
    ['P1', 'Brooks Ghost 15 running shoe', 'Brooks', 140, 4.6, [9, 10, 11]],
    ['P2', 'Brooks Adrenaline GTS running shoe', 'Brooks', 140, 4.5, [10, 11]],
    ['P3', 'Brooks trail running shoe Cascadia', 'Brooks', 130, 4.2, [9]],
    ['P4', 'Asics Gel-Kayano running shoe', 'Asics', 160, 4.7, [9, 10]],
    ['P5', 'Asics Novablast running shoe', 'Asics', 140, 4.4, [11]],
    ['P6', 'Asics running socks, 3 pack', 'Asics', 20, 4.3, [9, 10, 11]],
    ['P7', 'Saucony Ride running shoe', 'Saucony', 140, 4.5, [10]],
    ['P8', 'Saucony Kinvara lightweight running shoe', 'Saucony', 120, 4.1, [9, 10, 11]],
    ['P9', 'Saucony Peregrine trail shoe', 'Saucony', 135, 4.4, [10, 11]],
    ['P10', 'Nike Pegasus running shoe', 'Nike', 130, 4.3, [9, 10, 11]],
    ['P11', 'Nike Vaporfly racing shoe for running', 'Nike', 250, 4.6, [10]],
    ['P12', 'Nike basketball shoe', 'Nike', 120, 4.4, [10, 11]]
  ];
  var FACETS = ['brand', 'size', 'price', 'rating'];
  var FACET_NAMES = { brand: 'Brand', size: 'Size in stock', price: 'Price (USD)', rating: 'Rating' };
  var VALUE_ORDER = {
    brand: ['Asics', 'Brooks', 'Nike', 'Saucony'], size: ['9', '10', '11'],
    price: ['under 125', '125 to 149', '150 and up'], rating: ['4.5 and up']
  };

  /* ---- pure computation ---- */
  function priceBand(p) { return p < 125 ? 'under 125' : p < 150 ? '125 to 149' : '150 and up'; }
  function values(item, f) {
    if (f === 'brand') return [item[2]];
    if (f === 'size') return item[5].map(String);
    if (f === 'price') return [priceBand(item[3])];
    if (f === 'rating') return item[4] >= 4.5 ? ['4.5 and up'] : [];
    return [];
  }
  function stem(w) { return /s$/.test(w) && !/ss$/.test(w) ? w.slice(0, -1) : w; }
  function textMatch(item, query) {
    var words = {};
    (item[1].toLowerCase().match(/[a-z0-9]+/g) || []).forEach(function (w) { words[stem(w)] = true; });
    var q = query.toLowerCase().match(/[a-z0-9]+/g) || [];
    return q.length > 0 && q.every(function (w) { return words[stem(w)]; });
  }
  function passes(item, sel, skip) {
    return FACETS.every(function (f) {
      if (f === skip || !sel[f] || !sel[f].length) return true;
      var v = values(item, f);
      return sel[f].some(function (x) { return v.indexOf(x) >= 0; });
    });
  }
  function counts(items, sel, rule) {
    var out = {};
    FACETS.forEach(function (f) {
      var c = {};
      items.forEach(function (it) {
        if (passes(it, sel, rule === 'own' ? f : null)) values(it, f).forEach(function (v) { c[v] = (c[v] || 0) + 1; });
      });
      out[f] = c;
    });
    return out;
  }
  function search(query, sel, rule) {
    var matches = CATALOG.filter(function (it) { return textMatch(it, query); });
    var hits = matches.filter(function (it) { return passes(it, sel); });
    return { matches: matches, hits: hits, counts: counts(matches, sel, rule) };
  }

  /* ---- drawing ---- */
  function el(tag, attrs, text) {
    var e = document.createElement(tag);
    if (attrs) Object.keys(attrs).forEach(function (k) {
      if (k === 'style') e.style.cssText = attrs[k]; else e.setAttribute(k, attrs[k]);
    });
    if (text !== undefined) e.textContent = text;
    return e;
  }

  function mount(root) {
    while (root.firstChild) root.removeChild(root.firstChild);
    var state = { query: 'running shoes', sel: { brand: [], size: [], price: [], rating: [] }, rule: 'own' };

    var controls = el('div', { 'class': 'demo-controls' });
    var qlab = el('label', null, 'Query ');
    var qin = el('input', { type: 'text', value: state.query, 'aria-label': 'query', style: 'width:11em' });
    qlab.appendChild(qin);
    var rlab = el('label', null, 'Counts ');
    var rsel = el('select', { 'aria-label': 'counting rule' });
    rsel.appendChild(el('option', { value: 'own' }, 'ignore the facet\'s own selection'));
    rsel.appendChild(el('option', { value: 'results' }, 'count the current results only'));
    rlab.appendChild(rsel);
    var clear = el('button', { type: 'button' }, 'Clear selections');
    controls.appendChild(qlab); controls.appendChild(rlab); controls.appendChild(clear);
    root.appendChild(controls);

    var body = el('div', { style: 'display:flex;flex-wrap:wrap;gap:0.75rem 1.5rem;align-items:flex-start' });
    var facetsDiv = el('div', { style: 'flex:1 1 14rem;min-width:12rem' });
    var resultsDiv = el('div', { style: 'flex:2 1 16rem;min-width:14rem' });
    body.appendChild(facetsDiv); body.appendChild(resultsDiv);
    root.appendChild(body);
    var readout = el('div', { 'class': 'demo-readout', style: 'margin-top:0.6rem' });
    root.appendChild(readout);

    function toggle(f, v, on) {
      var a = state.sel[f], i = a.indexOf(v);
      if (on && i < 0) a.push(v);
      if (!on && i >= 0) a.splice(i, 1);
      render();
    }

    function render() {
      var r = search(state.query, state.sel, state.rule);
      facetsDiv.textContent = '';
      FACETS.forEach(function (f) {
        var box = el('fieldset', { style: 'border:1px solid ' + COL.grid + ';border-radius:6px;margin:0 0 0.5rem;padding:0.3rem 0.6rem' });
        box.appendChild(el('legend', { style: 'color:' + COL.text + ';font-size:0.9rem;padding:0 0.3rem' }, FACET_NAMES[f]));
        VALUE_ORDER[f].forEach(function (v) {
          var n = r.counts[f][v] || 0;
          var checked = state.sel[f].indexOf(v) >= 0;
          var lab = el('label', { style: 'display:block;font-size:0.9rem;color:' + (n || checked ? COL.text : COL.muted) });
          var cb = el('input', { type: 'checkbox', 'data-facet': f, 'data-value': v });
          cb.checked = checked;
          cb.addEventListener('change', function () { toggle(f, v, cb.checked); });
          lab.appendChild(cb);
          lab.appendChild(document.createTextNode(' ' + v + ' (' + n + ')'));
          box.appendChild(lab);
        });
        facetsDiv.appendChild(box);
      });
      resultsDiv.textContent = '';
      resultsDiv.appendChild(el('div', { style: 'color:' + COL.text + ';font-size:0.95rem;margin-bottom:0.3rem' },
        r.hits.length + ' of ' + r.matches.length + ' text matches'));
      var ul = el('ul', { style: 'margin:0;padding-left:1.1rem;font-size:0.9rem' });
      r.hits.forEach(function (it) {
        ul.appendChild(el('li', { style: 'color:' + COL.text },
          it[0] + ' ' + it[1] + ', ' + it[3] + ' USD' + ', ' + it[4].toFixed(1) + ', sizes ' + it[5].join('/')));
      });
      resultsDiv.appendChild(ul);
      var excluded = CATALOG.filter(function (it) { return r.matches.indexOf(it) < 0; }).map(function (it) { return it[0]; });
      readout.textContent = 'Not matching the query text: ' + (excluded.join(', ') || 'none') +
        '. Within a facet, ticked values are joined by OR; across facets, by AND.';
    }

    qin.addEventListener('input', function () { state.query = qin.value; render(); });
    rsel.addEventListener('change', function () { state.rule = rsel.value; render(); });
    clear.addEventListener('click', function () {
      FACETS.forEach(function (f) { state.sel[f] = []; });
      render();
    });
    render();

    if (/demotest/.test(location.search)) {
      toggle('brand', 'Brooks', true);
      toggle('brand', 'Saucony', true);
      toggle('size', '10', true);
      var r = search(state.query, state.sel, 'own');
      var ids = r.hits.map(function (it) { return it[0]; }).join(',');
      if (ids !== 'P1,P2,P7,P8' || r.counts.brand.Asics !== 1 || r.counts.size['10'] !== 4) {
        throw new Error('facet-explorer: unexpected result ' + ids);
      }
      var naive = search(state.query, { brand: ['Brooks'], size: [], price: [], rating: [] }, 'results');
      if (naive.counts.brand.Brooks !== 3 || naive.counts.brand.Saucony) {
        throw new Error('facet-explorer: unexpected naive counts');
      }
      render();
    }
  }

  function init() {
    document.querySelectorAll('.demo[data-demo="facet-explorer"]').forEach(mount);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', init);
  else init();
})();
