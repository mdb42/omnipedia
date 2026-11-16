/* Instant results under every search box (form.search-form). The index is
 * fetched the first time a box gets focus. Without JavaScript, or before the
 * index arrives, the form simply submits to /search. */
(function () {
  'use strict';
  var script = document.currentScript;
  var indexUrl = script.getAttribute('data-index');
  var loading = null, index = null;

  function load() {
    if (!loading) {
      loading = fetch(indexUrl)
        .then(function (r) { if (!r.ok) throw new Error(r.status); return r.json(); })
        .then(function (data) { index = new window.SiteSearch.Index(data); return index; })
        .catch(function () { loading = null; return null; });
    }
    return loading;
  }

  function el(tag, cls, text) {
    var e = document.createElement(tag);
    if (cls) e.className = cls;
    if (text) e.textContent = text;
    return e;
  }

  document.querySelectorAll('form.search-form').forEach(function (form) {
    var input = form.querySelector('input[name=q]');
    // The results page's form carries its section filter; instant results keep to it.
    var sectionInput = form.querySelector('input[name=section]');
    var section = sectionInput ? sectionInput.value : '';
    var box = el('div', 'search-suggest');
    box.id = 'search-suggest-' + Math.random().toString(36).slice(2, 8);
    box.setAttribute('role', 'listbox');
    box.hidden = true;
    form.classList.add('search-form-live');
    form.appendChild(box);
    input.setAttribute('role', 'combobox');
    input.setAttribute('aria-autocomplete', 'list');
    input.setAttribute('aria-controls', box.id);
    input.setAttribute('aria-expanded', 'false');
    var items = [], active = -1;

    function close() {
      box.hidden = true; active = -1;
      input.setAttribute('aria-expanded', 'false');
      input.removeAttribute('aria-activedescendant');
    }

    function setActive(i) {
      items.forEach(function (it, j) { it.classList.toggle('active', j === i); it.setAttribute('aria-selected', j === i); });
      active = i;
      if (i >= 0) input.setAttribute('aria-activedescendant', items[i].id);
      else input.removeAttribute('aria-activedescendant');
    }

    function render() {
      var q = input.value;
      if (!index || !q.trim() || /["()]|\b(AND|OR|NOT)\b|(^|\s)[+-]|\w:|\*/.test(q)) { close(); return; }
      var hits = index.search(q, section ? 60 : 8);
      if (section) hits = hits.filter(function (h) { return h.url.indexOf('/' + section + '/') === 0; }).slice(0, 8);
      box.textContent = '';
      items = [];
      function add(a) {
        a.id = box.id + '-' + items.length;
        a.setAttribute('role', 'option');
        box.appendChild(a);
        items.push(a);
      }
      // A landing page listed with its pages follows the first of them, as its
      // own option (so arrow keys reach it right after that article).
      index.group(hits).forEach(function (g) {
        var h = g.hit, a = el('a', 'search-suggest-item');
        a.href = h.url;
        var title = el('span', 'search-suggest-title', h.title);
        if (h.type === 'topic') title.appendChild(el('span', 'tag tag-accent', 'topic'));
        a.appendChild(title);
        a.appendChild(el('span', 'search-suggest-summary', h.summary));
        add(a);
        g.in.forEach(function (c) {
          var line = el('a', 'search-suggest-in', 'in: ');
          line.href = c.hit.url;
          line.appendChild(el('span', 'search-suggest-in-title', c.hit.title));
          if (c.more) line.appendChild(document.createTextNode(' · +' + c.more + ' more from this collection below'));
          add(line);
        });
      });
      var all = el('a', 'search-suggest-all', hits.length ? 'All results for “' + q.trim() + '”' : 'Search for “' + q.trim() + '”');
      all.href = '/search?q=' + encodeURIComponent(q.trim()) + (section ? '&section=' + encodeURIComponent(section) : '');
      all.id = box.id + '-all';
      all.setAttribute('role', 'option');
      box.appendChild(all);
      items.push(all);
      setActive(-1);
      box.hidden = false;
      input.setAttribute('aria-expanded', 'true');
    }

    input.addEventListener('focus', function () { load().then(function () { if (document.activeElement === input) render(); }); });
    input.addEventListener('input', function () { if (index) render(); else load().then(render); });
    input.addEventListener('keydown', function (e) {
      if (box.hidden) return;
      if (e.key === 'ArrowDown') { e.preventDefault(); setActive((active + 1) % items.length); }
      else if (e.key === 'ArrowUp') { e.preventDefault(); setActive(active <= 0 ? items.length - 1 : active - 1); }
      else if (e.key === 'Escape') { close(); }
      else if (e.key === 'Enter' && active >= 0) { e.preventDefault(); window.location.href = items[active].href; }
    });
    input.addEventListener('blur', function () { setTimeout(close, 150); });
  });
})();
