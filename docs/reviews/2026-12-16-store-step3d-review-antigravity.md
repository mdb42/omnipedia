# Review of store step 3d (suppression with provenance): Antigravity

Reviewer: Antigravity CLI 1.5.32 (Google; Gemini 4 Neon), `--sandbox --effort high`, reading only an isolated folder with
`suppression.py`, its tests, `routes.py`, the diff and design section 10, asked to find every path by which redacted text
could still reach a client. Date: 2026-12-16. Response, all in the same PR (#357):

- 1: instant search is off while suppression is active (no index version in pages), the index itself answers 503 in
  conservative mode, and its long-lived caching is `private` (a browser's own cache, never a shared one).
- 2, 5.3, 5.4: provenance now covers every page whose title, slug or summary a page shows: links, backlinks, topic
  ancestors (breadcrumb, API `parent`) and members (topic and collection lists); `provenance.json` is complete, and
  withheld is simply "provenance includes a suppressed hash". Links through aliases render as plain text, not titles.
- 3: `/mcp` is a Flask route (`app/mcp.py`), so the hook covers it; a test posts to it.
- 4: a missing Suppression fails closed (only static and fixed pages); test builds carry an explicit empty one.
- 5.1: a page without a source hash raises. 5.2: duplicate slugs already fail the wiki's load.
- 6.1: the record is read once per build and passed to the manifest. 6.2: the working tree's record governs what a
  loaded generation withholds; a generation built under another record has another content state (strict refuses).
- 7: checked: the bibliography's link text is "record · n pages", nothing from other pages.
- 8: weak ETags over the body, the generation and the suppression version (one content, two encodings); 301, 308 and
  410 are `no-cache`; 503 is `no-store`.
- 9: only a plain absence of the record means nothing suppressed (a link to a missing file raises); booleans are
  refused where integers are required.
- 10: a page path with a trailing slash is not a page (conservative 503).
- Test gaps: topic hierarchy, missing hashes, fail-closed decisions, symlinked record, booleans, `/mcp`, the search
  index (503, private caching, absent from pages), 410/503 caching headers, ETags across generations and encodings,
  HEAD, and an unaffected page that does not link to the redacted one.

The review follows verbatim (links point into the review folder).

---

## Findings

### Critical

#### 1. `/search-index.json?v=<etag>` is cached for 1 year (`public, immutable`) and bypasses redaction
- **Where:** [routes.py](review-folder/routes.py#L172-L195), [routes.py](review-folder/routes.py#L324-L345), [changes.diff](review-folder/changes.diff#L90-L93) (`app/responses.py:_revalidate`), violating [design-10.md](review-folder/design-10.md#L53-L55)
- **Scenario:**
  1. Before a redaction, any browser or shared proxy/CDN loads a page, reads `search_index_version`, and fetches `/search-index.json?v=<etag>`. `search_index_json()` returns `Cache-Control: public, max-age=31536000, immutable` (`routes.py:337`), and `_revalidate()` skips it because `Cache-Control` and `ETag` are already set.
  2. A page is redacted and conservative mode activates. `index_json` is still built from all articles and `index_version` does not include `suppression.version` (`routes.py:172, 194`), so `_search_version()` (`routes.py:345`) keeps emitting the **same** `search_index_version` on every unaffected page, `/privacy`, `/contact`, and even `error.html` (which takes `q=''`, `routes.py:242`).
  3. Any browser or shared proxy holding `/search-index.json?v=<etag>` serves the redacted page's title, summary, tags, and search tokens straight from cache for up to a year without ever revalidating at the origin—both during conservative mode and even after a fix commit ships a new `v=`.
- **Fix:**
  - Serve `/search-index.json` with `Cache-Control: no-cache` unconditionally (never `public, max-age=31536000, immutable`; per `design-10.md`, only versioned static files keep immutable caching).
  - Include `suppression.version` (or `generation`) in `index_version`/ETag, and have `_search_version()` return `''` while `s.suppression` is active so client-side search does not request or reuse the index during conservative mode.

#### 2. Breadcrumbs (`_trail`), API `parent`, and topic/collection child lists leak redacted titles, slugs, and summaries
- **Where:** [suppression.py](review-folder/suppression.py#L80-L100), [routes.py](review-folder/routes.py#L361), [routes.py](review-folder/routes.py#L367-L368), [routes.py](review-folder/routes.py#L382), [routes.py](review-folder/routes.py#L590-L592), [routes.py](review-folder/routes.py#L890-L909)
- **Scenario:** `provenance()` and `apply()` only track 1-hop `a['links']` (body `[[wikilinks]]`), ignoring the `topic:` hierarchy and reverse parent–child listings:
  1. **Multi-hop and 1-hop breadcrumbs:** Redact a library collection `C` (or topic/unit `T`). An article `A` has `A['topic'] = T` and `T['topic'] = C`. `A` does not `[[link]]` to `C` (2 hops away) and `C` does not `[[link]]` to `A`. `A` is neither redacted nor withheld. `GET /library/A` returns `200`, and `_trail(A)` (`routes.py:897-902`) walks the full `topic` chain and renders `(C['title'], C['url'])` in `A`'s breadcrumb. The same 1-hop leak occurs whenever `A['topic'] = T` without a body `[[link]]` between them.
  2. **API `outline=1` / `outline=true`:** On the same unaffected `A` whose `topic` is redacted `T`, `GET /api/page/A?outline=1` (`routes.py:590-592`) returns `200` with `'parent': gen.guide.parent(a)`, exposing `T`'s slug, title, URL, and (if a `Brief`) summary.
  3. **Topic/collection pages listing children:** Per `routes.py:367-368`, a unit or article names its parent collection/topic in `topic:` and is listed on that collection's/topic's page. If child `R` is redacted and neither `R` nor parent `T` has a body `[[link]]` to the other, `T` is not withheld and `GET /library/T` (or `/wiki/T`) returns `200` showing `R`'s title/slug/summary.
  4. **Other template cross-references (verify in `wiki/article.html` and `wiki.py`):** If `wiki/article.html` also renders sibling/reading-order prev–next links or "related" lists by shared tags/topic, any unaffected page sharing a topic or tag with a redacted page will leak its title/slug.
- **Fix:**
  - Extend `provenance(articles, hashes)` to include the source hashes of: (a) every ancestor reached by walking `a['topic']`, (b) every child page whose `topic` (directly or transitively, matching what topic/collection templates render) is `slug`, (c) every page in `a['backlinks']`, and (d) any pages shown in template-rendered related/sibling/prev–next lists.
  - Because topic/collection pages (`a['type'] == 'topic'`) are multi-page listing pages by nature, consider also withholding them during conservative mode (or ensuring their full child tree is in their provenance).

#### 3. Potential total bypass of `/mcp` (and direct Python callers) if `/mcp` is not a Flask route on `app`
- **Where:** [routes.py](review-folder/routes.py#L196), [routes.py](review-folder/routes.py#L221-L243), [routes.py](review-folder/routes.py#L552-L564), [routes.py](review-folder/routes.py#L650-L668)
- **Scenario:** `/mcp` is not defined in `routes.py`, and `test_suppression.py` never calls `/mcp` through `app.test_client()`. Suppression is enforced **only** inside Flask's `@app.before_request` hook `_suppressed()`.
  - If `/mcp` is mounted outside Flask's request lifecycle (e.g., via Werkzeug `DispatcherMiddleware` or an `app.wsgi_app` wrapper, which is standard for MCP streamable-HTTP servers), `@app.before_request` never runs for `/mcp`, and every MCP tool (`search`, `readPage`, `browse`, `work`, calling `routes.search_results()`, `routes.work_detail()`, `site().guide.*`) serves redacted text, titles, passages, and bibliography entries with `200 OK`.
  - Even if `/mcp` is a Flask route, `search_results()` and `work_detail()` have no internal guard if called from any non-hooked path.
- **Fix:**
  - Verify how `/mcp` is mounted; if it wraps `wsgi_app`, move suppression checks into WSGI middleware (or guard `/mcp` explicitly) before dispatching to MCP.
  - Add an integration test in `test_suppression.py` hitting `POST /mcp` and `GET /mcp` via the full WSGI app during active suppression.

---

### High

#### 4. `decide()` fails open when `suppression is None`, and `build_site(content_dir=...)` disables suppression
- **Where:** [suppression.py](review-folder/suppression.py#L52), [suppression.py](review-folder/suppression.py#L114), [routes.py](review-folder/routes.py#L141), [routes.py](review-folder/routes.py#L209-L211)
- **Scenario:**
  1. `decide()` starts with `if sup is None or not sup.active ...: return None`. If any `Site` is constructed with `suppression=None` (a caller bug, a future refactor, or a deployment passing `content_dir` explicitly), **every** page, search result, and bibliography entry is served unfiltered (fail-open), even though `suppression.NONE` already exists to represent an intentionally empty suppression state.
  2. `build_site(content_dir=...)` sets `test = content_dir is not None` and skips `suppression.load()` completely (`suppression=None`), so passing a custom `content_dir` silently bypasses both `content_dir / 'suppressed.json'` and `RECORD`.
- **Fix:**
  - Make `decide()` fail closed on `sup is None`: after the `endpoint == 'static' or path in ALWAYS_SERVED` check, `if sup is None: return 503, 'limited'`.
  - Never set `Site.suppression = None`; use `suppression.NONE` only for an explicitly empty test build, or have `build_site(content_dir=...)` load `Path(content_dir) / 'suppressed.json'` and compute real provenance/suppression from `content_dir`'s files.

#### 5. `provenance()` and `apply()` fail open on missing hashes, duplicate slugs, unresolved aliases, and `backlinks` divergence
- **Where:** [suppression.py](review-folder/suppression.py#L80-L100), [routes.py](review-folder/routes.py#L145), [routes.py](review-folder/routes.py#L170), [routes.py](review-folder/routes.py#L209-L211), [changes.diff](review-folder/changes.diff#L25-L28) (`app/builder.py`)
- **Scenarios:**
  1. **Silent fail-open on missing hash:** `provenance()` uses `hashes.get(slug)` + `drawn.discard(None)` (`suppression.py:84-85`) and `apply()` uses `hashes.get(s) in suppressed` (`suppression.py:95`). If `wiki.articles` contains any slug not present in `man['pages']` (e.g., a file added between `build_manifest()` on `routes.py:145` and `Wiki()` on `routes.py:170`, or a discovery mismatch between `manifest.page_sources()` and `Wiki`), that page's hash is `None` and it is silently served as unredacted.
  2. **Duplicate slug across sections:** `{p['slug']: p['source_sha256'] for p in man['pages']}` (`routes.py:211`, `builder.py:25`) silently overwrites one file's hash if two sections share a slug, potentially matching the wrong hash against `suppressed`.
  3. **Unresolved `SLUG_ALIASES` and ignored `a['backlinks']`:** `decide()` resolves `SLUG_ALIASES`, but `provenance()` and `apply()` do not receive `aliases` and do not inspect `a['backlinks']`. If page `X` links to `[[old-slug]]` where `SLUG_ALIASES['old-slug'] == R` (or redacted `R` links to `[[old-x]]`) and `a['links']` stores raw targets, `t in articles` is `False`, so `X` is not withheld. Likewise, if `a['backlinks']` (used by `article.html` and `guide.links(a)`) contains any source not present in `articles[s]['links']`, `apply()` misses it.
  4. **Incomplete `provenance.json` written by `builder.py`:** `provenance()` omits backlink-source hashes (even though `apply()` adds backlink targets to `withheld` separately at `suppression.py:98-99`). As a result, `provenance.json` written at `builder.py:27` does not record that page `B` draws on page `A`'s title via `B`'s backlinks. Any future consumer (step 4) that computes withheld pages from `provenance.json` alone will serve `B` with `A`'s redacted title.
- **Fix:**
  - Raise `ValueError` in `provenance()`/`apply()` if `set(articles) - set(hashes)` is non-empty or if `man['pages']` has duplicate slugs.
  - Pass `aliases` into `provenance()`/`apply()`, resolve link targets through `aliases`, and union `a.get('backlinks', ())` (as well as `topic` ancestors/children) directly into `provenance()` so `provenance.json` is complete and `apply()` needs no separate backlink special case.

#### 6. `build_site()` ignores bundle suppression metadata and loads `suppressed.json` twice (TOCTOU)
- **Where:** [routes.py](review-folder/routes.py#L145-L163), [routes.py](review-folder/routes.py#L209-L211), [changes.diff](review-folder/changes.diff#L25-L38) (`app/builder.py`), [design-10.md](review-folder/design-10.md#L47-L48)
- **Scenarios:**
  1. **Double `suppression.load()`:** `manifest.build_manifest()` (`routes.py:145`) loads `suppressed.json` once to compute `content_state`, then `build_site()` runs `Wiki`, `SearchIndex`, `hybrid`, and `bib.build`, and calls `suppression.load()` a second time at `routes.py:210` (and `builder.py:28`). Unlike `builder.py`, `routes.py` never re-checks `content_state`, so `Site.identities['content_state']` and `Site.suppression` can reflect different suppression versions—and `wiki.articles` could have been read from a mutated working tree while `man['pages']` holds earlier hashes.
  2. **Bundle suppression ignored on `strict=False`:** `builder.py:35-36` writes `meta['suppression']` (without the hash list) into `generation.json`, and `build_site(generation=gen, strict=False)` never reads it. If a bundle built with active redactions is loaded in a working tree where `app/content/suppressed.json` is absent, `build_site()` reuses the bundle's caches and serves the redacted pages at `200 OK`.
- **Fix:**
  - Load the suppression record once at the start of `build_site()` / `builder.build()` and pass that `(version, hashes)` tuple into `manifest.build_manifest()` and `suppression.apply()`.
  - Include the suppression record (or union its hashes) in the bundle and, when loading a generation bundle, never serve a lower suppression set than what the bundle itself recorded.

#### 7. Bibliography cross-page injection into unaffected pages' References sections (verify `bibliography.py`)
- **Where:** [routes.py](review-folder/routes.py#L176-L181), [suppression.py](review-folder/suppression.py#L80-L87)
- **Scenario:** `routes.py:176-177` notes that `bib.build(wiki.articles)` adds links into pages' References sections. While `/bibliography*` and `/api/work/*` are blocked with `503` during conservative mode, if `bib.build` injects any text derived from the merged work record (e.g., canonical title, authors, URL, or tooltip taken from a redacted page's References entry) into another citing page's HTML, that unaffected page will serve redacted References text at `200 OK` because `provenance()` has no bibliography dependency.
- **Fix:** Confirm `bib.build` only wraps each page's own unchanged References text in `<a href="/bibliography/<wid>">` (no cross-page text/attributes); if it injects any merged work metadata, add co-citing pages' hashes to `provenance()`.

---

### Medium

#### 8. ETag / compression / caching flaws in `_revalidate()` and non-200 responses
- **Where:** [changes.diff](review-folder/changes.diff#L86-L108) (`app/responses.py:_revalidate`, `_finish`), [routes.py](review-folder/routes.py#L221-L243), [routes.py](review-folder/routes.py#L359), [routes.py](review-folder/routes.py#L380), [routes.py](review-folder/routes.py#L397), [routes.py](review-folder/routes.py#L471), [routes.py](review-folder/routes.py#L499), [routes.py](review-folder/routes.py#L644), [design-10.md](review-folder/design-10.md#L53-L55)
- **Scenarios:**
  1. **Strong ETag shared between uncompressed and gzip representations:** `_revalidate(resp)` calls `resp.add_etag()` (strong ETag of uncompressed body) and `make_conditional(request)`, and then `_compress(resp)` compresses the body and sets `Content-Encoding: gzip` without changing the ETag (`changes.diff:106-107`). This violates RFC 9110 §8.8.3.3 (two different encoded representations cannot share a strong ETag); intermediary caches/CDNs may coalesce variants or rewrite/strip the ETag.
  2. **ETag does not actually incorporate generation or suppression version:** Contrary to the docstring (`changes.diff:87-88`) and `design-10.md:53-55`, `resp.add_etag()` only hashes the response body. For any page whose body did not change (e.g., an unaffected page or a page that leaked via a missed provenance edge), `ETag` is identical across generations and suppression versions, so `If-None-Match` returns `304` even though `X-Content-Generation` and `suppression.version` changed.
  3. **No `Cache-Control` on `301`, `410`, and `503` responses:** `_revalidate()` returns early whenever `resp.status_code != 200`. Under RFC 9110, both **`301`** and **`410`** are heuristically cacheable by default:
     - A cached `301` from `/wiki/<old-alias>`, `/research/<redacted-slug>`, or `/bibliography/<old-wid>` continues exposing a redacted slug (or work ID) in its `Location` header from browser/proxy cache after redaction without hitting the origin.
     - A cached `410` can linger in caches if a slug is later republished with clean text after a fix commit (or if a redaction is corrected).
  4. **Other routes with custom `Cache-Control` in `responses.py`:** `_revalidate()` skips any response with `'Cache-Control' in resp.headers`. Verify that `/sitemap.xml`, `/llms.txt`, and any other routes in `responses.py` do not set `max-age` caching.
- **Fix:**
  - Derive the ETag from `(body_hash, site().generation, site().suppression.version, content_encoding)` (or compress before computing ETag, and keep ETag distinct per `Content-Encoding` with `Vary: Accept-Encoding`).
  - Set `Cache-Control: no-cache` on `301` and `410` responses, and `Cache-Control: no-store` on `503` responses (including inside `_suppressed()`).

#### 9. `load()` fail-open edge cases: `path.exists()` on broken symlinks/permission errors and `bool` accepted as `int`
- **Where:** [suppression.py](review-folder/suppression.py#L60-L77)
- **Scenarios:**
  1. `if not path.exists(): return 0, frozenset()` (`suppression.py:63-64`): If `suppressed.json` is a broken symlink (e.g., pointing to an unmounted volume/mirror), `path.exists()` returns `False` and `load()` silently treats the record as version 0 / empty (fail-open). On older Python runtimes, `exists()` also returns `False` on `PermissionError`/`OSError` when stat'ing the parent directory.
  2. `rec.get('format') == FORMAT` and `isinstance(rec.get('version'), int)` (`suppression.py:69`): In Python `bool` subclasses `int` (`True == 1`, `False == 0`), so `{"format": true, "version": false, "hashes": []}` or `{"format": 1, "version": true, "hashes": [...]}` passes validation instead of raising `ValueError`.
- **Fix:**
  - Remove the `path.exists()` pre-check: check `if path.is_symlink() and not path.exists(): raise ValueError(...)`, then call `path.read_text(encoding='utf-8')`, returning `(0, frozenset())` **only** on `FileNotFoundError` (when not a symlink) and raising `ValueError` on all other `OSError`s.
  - Reject booleans explicitly: `type(rec.get('format')) is int` and `type(rec.get('version')) is int`.

---

### Low

#### 10. `page_slug()` strips slashes, letting `/wiki/<clean>/` hit 404 instead of conservative `503`
- **Where:** [suppression.py](review-folder/suppression.py#L103-L109)
- **Scenario:** `rest = path[len(prefix):].strip('/')` turns `/wiki/<clean>/` or `/api/page/<clean>///` into `<clean>`, so `decide()` returns `None` and Flask dispatches to the 404 error handler (strict slashes) rather than returning `(503, 'limited')`. Not a leak unless the 404 page renders dynamic multi-page content (or the cached search index via `search_index_version`).
- **Fix:** Only strip a single trailing slash if routes accept it (they don't: `@app.route('/wiki/<slug>')`), or require `not rest.startswith('/') and not rest.endswith('/')` in `page_slug()` (while still matching `<redacted>/` as `410` if desired).

---

### Test Gaps

In [test_suppression.py](review-folder/test_suppression.py) and [changes.diff](review-folder/changes.diff#L338-L351) (`tools/test_builder.py`):

1. **No 304-after-redaction test:** `Revalidation` (`test_suppression.py:157-165`) only tests `GET /privacy` with no suppression active. Add tests that fetch a page (and `/search`, `/search-index.json`, `/bibliography`), capture `ETag`, activate a redaction, and re-fetch with `If-None-Match`—asserting `410` (redacted), `503` (withheld and conservative-mode routes), and changed ETag on unaffected pages.
2. **No `/search-index.json` or `?v=` caching test:** Neither `Served` nor `Revalidation` requests `/search-index.json` or `/search-index.json?v=<version>`, which missed Finding 1 entirely.
3. **No compression + ETag test:** `Revalidation` never sends `Accept-Encoding: gzip`, nor checks distinct ETags / `Vary: Accept-Encoding` between gzip and identity responses.
4. **No topic/collection redaction test:** `Served.setUpClass` filters `a['type'] == 'article'` (`test_suppression.py:116`), missing `_trail()` breadcrumbs, `/api/page/<child>?outline=1` (`parent`), and topic/collection child listings (Finding 2).
5. **No body-content leak assertions and missing HTTP route coverage:** `Served` (`test_suppression.py:135-151`) only checks status codes—never asserting that `410`/`503` HTML/JSON bodies and unaffected pages (`/wiki/<clean>`, `/api/page/<clean>?outline=1`) do not contain the redacted page's title, summary, or slug, nor checking `Retry-After: 300`, `Cache-Control`, or JSON error shapes. It also never exercises `/mcp` (`GET`/`POST`), `/wiki/<linker>`, `/wiki/<linked>`, `/library/<slug>`, `/research/<slug>`, `SLUG_ALIASES` redirects, `/api/browse`, `/api/bibliography`, `/api/work/<wid>`, `/bibliography/<wid>`, `/bibliography.bib`, `/academics/<slug>`, `/stats`, `HEAD`, or `OPTIONS`.
6. **No fail-closed startup/builder integration test:** `Record` only unit-tests `X.load()`, never testing that `routes.build_site()` / `startup.initial()` / `builder.build()` refuse to serve when `suppressed.json` is malformed, unreadable, or a broken symlink, nor testing `bool` values (`{"format": true, "version": false, "hashes": []}`).
7. **No `provenance.json` content verification:** `test_builder.py` (`changes.diff:347-348`) only checks `len(prov) == meta['pages']`, not that a page's recorded provenance actually includes its linked pages, backlink sources, and topic hierarchy.

---

### What Is Fine

- **Default-deny conservative mode in `decide()`** ([suppression.py](review-folder/suppression.py#L112-L125)): Returning `(503, 'limited')` for anything not in `ALWAYS_SERVED`, `static`, or an unaffected `PAGE_PREFIXES` slug cleanly blocks `/`, `/stats`, `/academics`, `/academics/<slug>`, `/search`, `/api/search`, `/api/browse`, `/api/browse/<slug>`, `/bibliography`, `/bibliography/<wid>`, `/bibliography/<wid>.bib`, `/bibliography.bib`, `/api/bibliography`, `/api/work/<wid>`, `/wiki/`, `/library`, `/research`, `/sitemap.xml`, `/llms.txt`, and nonexistent routes during active suppression without needing a per-route denylist.
- **Direct page routes and aliases across all `PAGE_PREFIXES`:** Redacted slugs and their `SLUG_ALIASES` are intercepted before any redirect or handler runs on `/wiki/<slug>`, `/library/<slug>`, `/research/<slug>`, and `/api/page/<slug>` (including cross-section URLs), returning `410` for redacted and `503` for withheld.
- **`HEAD` and `OPTIONS` on Flask routes:** Flask runs `@app.before_request` for both `HEAD` and automatic `OPTIONS`, so `_suppressed()` intercepts them with `410`/`503`.
- **Origin revalidation after redaction for no-cache routes:** Because `_suppressed()` short-circuits with `410`/`503` in `before_request` and `_revalidate()` only runs on `200`, a client revalidating a previously `no-cache` redacted, withheld, or conservative-mode URL with `If-None-Match` gets `410`/`503` at the origin rather than `304`.
- **`ALWAYS_SERVED` handlers:** `/api/version` reports only the integer suppression version (no hashes or slugs); `/openapi.json` is static; `/contact`, `/privacy`, `/robots.txt`, and `/robots933456.txt` expose no page text directly (once Finding 1's `search_index_version` / cached index is fixed).
- **Immutability and generation identity:** `Suppression` is immutable (`__slots__`, `frozenset`, `__setattr__` guard), `Site.generation` incorporates `suppression.state()`, and `manifest.build_manifest()` records the suppression version and marks redacted pages so `content_state` changes.
- **Deactivation after a fix commit:** When `suppressed.json` only lists hashes no longer present in `articles`, `sup.active` is `False` and conservative mode ends cleanly while keeping `version` intact.
