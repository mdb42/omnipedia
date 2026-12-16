# Review of store step 1 (immutable Site): Antigravity

Reviewer: Antigravity CLI 1.5.32 (Google; the model named itself Gemini 4 Neon), `--sandbox --effort high`, reading only an
isolated folder with the diff, the changed files and design sections 7, 9.4 and 14. Date: 2026-12-16. Verdict: merge after
fixes. Response: all findings fixed in the same PR except finding 9 (backlink cycles: `gc.collect()` after an old generation
drains is for step 3; a test now confirms an old generation is freed) and the raw-bytes part of finding 3 (the digest
hashes parsed page fields; review status compares raw bytes: noted, not changed). The review follows verbatim.

---

# Pull Request Review: Step 1 — Immutable Serving State (`Site`)

*(Note on bundle scope: `app/ratelimit.py` and `app/dense.py` were not included in `files/`, so notes touching them are marked **plausible**; all other findings are **confirmed** directly against the provided code.)*

---

## Findings

### 1. `_sitemap_bytes(s)` and `_llms(s)` ignore their `Site` argument and read `site()` instead
- **Where:** [app_crawlers.py](review-folder/files/app_crawlers.py#L45-L85), [app_crawlers.py](review-folder/files/app_crawlers.py#L112-L168) (`sitemap_entries`, `_sitemap_bytes`, `_count`, `_llms`)
- **Severity:** **bug** — **confirmed**
- **What goes wrong:** `Site.memo(key, compute)` passes `self` as `s` to `compute(s)`, but both `_sitemap_bytes(s)` and `_llms(s)` ignore `s` and call `sitemap_entries()` / `_count()`, which call `site()`. Outside a request context, `site()` returns `_current` on every call; inside a request context, it returns `g.site`.
- **Concrete scenario:**
  1. A reconciliation step (or test/tool) pre-warms `new_site.memo('sitemap', crawlers._sitemap_bytes)` and `new_site.memo('llms', crawlers._llms)` before calling `activate(new_site)` (mirroring lines 85 and 168 at startup). Because `_current` is still `old_site`, `new_site._memo` permanently caches `old_site`'s sitemap and page counts. After `activate(new_site)`, every `/sitemap.xml` and `/llms.txt` response serves the old generation's content alongside `new_site`'s `X-Content-Generation` header.
  2. Outside a request context, if `activate()` runs concurrently during `sitemap_entries()` (4 separate `site()` calls at lines 58, 60, 63, 64) or `_llms()` (2 calls via `_count` at lines 135–136), the computed artifact mixes two generations and permanently memoizes the mixed output.
- **Fix:** Accept `s=None` in `sitemap_entries(s=None)` and `_count(section, kind=None, s=None)`, resolve `s = s or site()` once at the top of each, read `s.wiki` and `s.bibliography` exclusively, and pass `s` from `_sitemap_bytes(s)` and `_llms(s)`.

---

### 2. `_DATES = lastmod.load()` is still pinned at module import time in `app/crawlers.py`
- **Where:** [app_crawlers.py](review-folder/files/app_crawlers.py#L36-L42), [app_routes.py](review-folder/files/app_routes.py#L152-L154)
- **Severity:** **bug** — **confirmed**
- **What goes wrong:** `routes.build_site()` explicitly lists `'lastmod': lastmod.PATH` in `Site.inputs` so that `.lastmod.json` changes advance `Site.generation`, yet `crawlers.py` still loads `_DATES = lastmod.load()` once at import time as a module constant.
- **Concrete scenario:** Pages are edited or added and `.lastmod.json` is updated on disk; `build_site()` produces a new `Site` with a new `generation` digest and `activate()` publishes it. `/sitemap.xml` computes a fresh sitemap for the new `Site`, but `_date()` reads the startup `_DATES` dict—emitting old `<lastmod>` dates for edited pages and no `<lastmod>` at all for newly added pages.
- **Fix:** Load `lastmod.load()` inside `build_site()` and store it as a part on `Site` (e.g. `lastmod`), then read `s.lastmod` in `sitemap_entries(s)`.

---

### 3. `generation_digest()` fails to cover real serving differences, has a TOCTOU re-read, and conflates content inputs with generation artifacts
- **Where:** [app_site.py](review-folder/files/app_site.py#L24-L69), [app_site.py](review-folder/files/app_site.py#L77-L81), [app_routes.py](review-folder/files/app_routes.py#L120-L155)
- **Severity:** **bug** — **confirmed**
- **What goes wrong:**
  1. **Fail-soft and `Site.replace()` keep the same digest when served responses change:** `generation_digest()` hashes `SOURCE_FIELDS`, `inputs` paths, and `index_version`, ignoring whether `bibliography` or `reviews` built (`None` vs populated) or whether `searcher.hybrid` is enabled. (`tools/test_site.py` L149–151 explicitly asserts `s.replace(bibliography=None).generation == s.generation`.) Per [design-section7.md](review-folder/design-section7.md#L23-L30), the **generation digest** is "the hash of the artifacts actually served," not just raw inputs.
  2. **Missing inputs that change served output:**
     - **Dense index / `SEARCH_HYBRID`** ([app_hybrid.py](review-folder/files/app_hybrid.py#L119-L125)): toggling `SEARCH_HYBRID` or updating the dense embeddings changes `/search`, `/api/search`, and MCP `search` rankings with no digest change.
     - **Course outlines** ([app_assistant.py](review-folder/files/app_assistant.py#L19-L41)): `Guide.__init__` parses `app/templates/academics/<slug>.html` into `Guide.outlines`, which drives `/api/browse` and MCP `browse`, but those files are not in `inputs` or the digest.
     - **Raw Markdown bytes vs parsed `SOURCE_FIELDS`** ([app_review_status.py](review-folder/files/app_review_status.py#L186)): `changed_since_review` compares `text_sha256(Path(path).read_bytes())`, whereas `SOURCE_FIELDS` hashes parsed fields; changing frontmatter formatting/order/comments alters served review status without changing `generation`.
     - **Rendered HTML / `media.url()` / templates & code**: `Wiki._render` bakes `media.url(src)` into HTML ([app_wiki.py](review-folder/files/app_wiki.py#L187-L192)); code and template changes are not hashed. While omitting code/templates is an understandable step 1 compromise before step 3 introduces a separate *build identity* (and `/api/version` still reports `commit`), `X-Content-Generation` alone cannot distinguish two code builds serving different HTML for the same content.
  3. **TOCTOU file re-reads:** `Site.__init__()` calls `_file_digest(files[name])` *after* `bib.build()` and `review_status.build()` already read those files (and re-reads them again on every `Site.replace()`). If an input file changes on disk between build and `Site.__init__()` / `replace()`, `Site.generation` hashes bytes that were never used to build its `bibliography` or `reviews`.
  4. `_file_digest(None)` raises `TypeError` instead of returning `None` (only `OSError` is caught at [app_site.py](review-folder/files/app_site.py#L32-L36)).
- **Concrete scenario:** A corrupted `overrides.json` or transient error causes `bib.build()` to fail soft (`bibliography=None`), or `s.replace(bibliography=None)` is activated. `/bibliography` returns 503 and article pages lose bibliography links, yet `X-Content-Generation` and `/api/version` report the identical generation digest as the healthy site.
- **Fix:** Record pre-hashed input digests at read time (or pass `{name: digest}` rather than re-reading paths in `Site.__init__`/`replace`); incorporate actual built-artifact state (`bibliography is not None` + work count/digest or rendered HTML digest, `reviews is not None` + status summary, `searcher.hybrid` + dense index digest, `guide.outlines`); handle `path is None` in `_file_digest`; and clearly document that build identity (code/templates) is added in step 3.

---

### 4. `routes.build_site(content_dir=...)` leaks live repository `reviews` and `inputs` into isolated builds
- **Where:** [app_routes.py](review-folder/files/app_routes.py#L120-L155), [app_review_status.py](review-folder/files/app_review_status.py#L214-L227)
- **Severity:** **bug** — **confirmed**
- **What goes wrong:** When `content_dir` is given (as in tests), `build_site()` isolates `Wiki`, `SearchIndex`, and `bib.build()`, **but**:
  1. Line 150 calls `review_status.build(wiki.articles, aliases=SLUG_ALIASES)` with default `ledger`, `registry`, `revisions`, and `content=APP_DIR / 'content'`.
  2. Lines 152–154 still pass the live repo's `bib.OVERRIDES`, `bib.LOCK`, `bib.ENRICHMENT`, etc. in `inputs`, even though `bib.build()` was called with `None` for all three.
- **Concrete scenario:** A test creates a temp `content_dir` containing a modified `okapi-bm25.md` and calls `routes.build_site(content_dir=tmp, cache=None)`. `review_status.build()` matches `okapi-bm25` against the live repo's `docs/review-ledger.tsv` and hashes the live repo's `app/content/wiki/okapi-bm25.md` instead of `tmp/okapi-bm25.md`. Meanwhile, `small_site(PAGES).generation` changes whenever the live repo's `overrides.json` or `enrichment.json` changes, even though `small_site` ignored them.
- **Fix:** When `content_dir is not None`, pass `reviews=None` (or accept explicit `ledger`/`registry`/`revisions`/`content` arguments) and pass `inputs={}` (only hashing files the build actually read).

---

### 5. Functions calling `site()` multiple times are not generation-consistent outside a request context
- **Where:**
  - [app_routes.py](review-folder/files/app_routes.py#L182-L189) (`review_of`, `_review_line`), [app_routes.py](review-folder/files/app_routes.py#L323-L326) (`_bib_query`), [app_routes.py](review-folder/files/app_routes.py#L455-L466) (`search_results`), [app_routes.py](review-folder/files/app_routes.py#L550-L567) (`work_detail`), [app_routes.py](review-folder/files/app_routes.py#L789-L807) (`_trail`)
  - [app_mcp.py](review-folder/files/app_mcp.py#L171-L232) (`tool_fetch`, `tool_page_outline`, `tool_read_section`, `tool_find_works`, `tool_read_work`)
- **Severity:** **risk** — **confirmed**
- **What goes wrong:** Inside a Flask request, `site()` returns the pinned `g.site`, so multiple `site()` calls are consistent. Outside a request context (e.g., calling `mcp.handle()`, `routes.search_results()`, or `routes.review_of()` directly from a background thread or tool), each `site()` call reads `_current` afresh.
- **Concrete scenario:** A caller outside a request invokes `routes.search_results('bm25', 5)` while a background reconciliation thread calls `activate(gen2)`: `site().searcher.search(...)` returns doc index `h['doc']` from `gen1`, and `site().search_index.passages(h['doc'], ...)` indexes `gen2.search_index.docs[doc]`, either raising `IndexError` or attaching passages from the wrong article. Likewise `review_of()` (`if site().reviews` then `site().reviews.public(...)`) can raise `AttributeError` if `reviews` becomes `None`, and `_bib_query()` can raise `KeyError` on `search_text[w['id']]`.
- **Fix:** Bind `s = site()` once at the start of each helper (and pass `s` or keep it local within the function).

---

### 6. `_search_version()` context processor crashes if `_current` is `None`
- **Where:** [app_routes.py](review-folder/files/app_routes.py#L251-L253) (contrast with `_generation_header` at [app_routes.py](review-folder/files/app_routes.py#L161-L166) and `version` at [app_responses.py](review-folder/files/app_responses.py#L168-L174))
- **Severity:** **risk** — **confirmed**
- **What goes wrong:** `_generation_header` and `/api/version` defensively check `if s is not None` (anticipating [design-section9.4.md](review-folder/design-section9.4.md#L9-L11)'s degraded startup when no generation is loaded), but `_search_version()` unconditionally dereferences `site().index_version`.
- **Concrete scenario:** When step 3 starts with `_current = None` to serve a "temporarily unavailable" or 404/500 template, `render_template()` runs `_search_version()` and fails with `AttributeError: 'NoneType' object has no attribute 'index_version'`.
- **Fix:** `s = site(); return {'search_index_version': s.index_version if s else ''}`.

---

### 7. `Site` API sharp edges: silently ignored kwargs, `replace()` traps, non-reentrant `_memo_lock`, dead `_frozen` slot
- **Where:** [app_site.py](review-folder/files/app_site.py#L56-L89)
- **Severity:** **risk** (and **nit** for `_frozen`) — **confirmed**
- **What goes wrong:**
  1. `Site.__init__` checks `missing = set(PARTS) - set(parts)` (L59) but never rejects unexpected keys. A typo like `s.replace(bib=None)` silently succeeds and keeps the old `bibliography`.
  2. `Site.replace(inputs=...)` crashes with `TypeError: got multiple values for keyword argument 'inputs'` because L81 passes both `inputs=self.inputs` and `**parts`.
  3. `replace()`'s docstring mentions *"later the builder's partial rebuilds"*, but parts hold cross-references: `guide.wiki` ([app_assistant.py](review-folder/files/app_assistant.py#L39)), `bibliography.articles` ([app_bibliography.py](review-folder/files/app_bibliography.py#L1204)), `searcher.index` ([app_hybrid.py](review-folder/files/app_hybrid.py#L76)), and `search_index.docs[*]['passages']`. Calling `s.replace(wiki=new_wiki)` leaves `guide` and `bibliography` pointing at the old `Wiki`—both serving mixed generations and pinning the old `Wiki` in memory indefinitely. Worse, calling `bib.build(s.wiki.articles)` mutates `s.wiki.articles[*]['html']` in place via `link_pages()` ([app_bibliography.py](review-folder/files/app_bibliography.py#L1358)).
  4. `_memo_lock` is a non-reentrant `threading.Lock()` (L68). Any memoized compute function that calls `s.memo(other_key, ...)` will deadlock.
  5. `_frozen` (L56, L69) is set to `True` and never read (nit).
- **Concrete scenario:** A test writes `S.activate(saved.replace(bibliograph=None))` expecting 503s and gets a confusing test failure (or worse, a silent pass on a different assertion); or a future memo `'llms'` calls `s.memo('counts', ...)` and hangs the request thread permanently.
- **Fix:** Check `extra = set(parts) - set(PARTS)` and raise `TypeError`; pop `inputs` in `replace()` (and document `replace()` as shallow / test-only unless cross-referenced parts are rebuilt together); change `_memo_lock` to `threading.RLock()`; remove `_frozen`.

---

### 8. Post-activation mutability: live `defaultdict`s in `SearchIndex` and mutable containers on `Site`
- **Where:** [app_search.py](review-folder/files/app_search.py#L205), [app_search.py](review-folder/files/app_search.py#L253), [app_site.py](review-folder/files/app_site.py#L64), [app_routes.py](review-folder/files/app_routes.py#L139-L142), [app_wiki.py](review-folder/files/app_wiki.py#L205), [app_bibliography.py](review-folder/files/app_bibliography.py#L1235)
- **Severity:** **risk** (for `defaultdict`s) / **nit** (for by-convention dicts in step 1) — **confirmed** (plus **plausible** for `app/dense.py`)
- **What goes wrong:**
  - **Active trap (`defaultdict`):** `SearchIndex.surface` (`defaultdict(Counter)`) and `SearchIndex.gram_index` (`defaultdict(list)`) remain `defaultdict`s after `_build()`. Existing callers happen to guard them (`df > 2` before `self.surface[t]` at L574; `.get(g, ())` on `gram_index` at L613), so nothing mutates today—but any future `[]` lookup on an unknown query term or bigram would silently insert keys into the published `SearchIndex` and grow memory on user traffic.
  - **By-convention immutability:** `Site.inputs`, `counts`, `wiki.articles`, `bibliography.works`, and `reviews.status` are plain mutable dicts/lists. None of the current request handlers mutate them (and `SearchIndex._export_json`/`_export_gz`, `Bibliography.prepare_search`, `Bibliography.link_pages`, and `fingerprint` all run pre-activation), so this is harmless for step 1 as long as no caller mutates them post-activation.
  - **Harmless memoization:** `app/search.py:stem` (`@lru_cache(200_000)` on `str`), `app/bibliography.py:fold` (`@lru_cache(100_000)` on `str`), `app/responses.py:_versions` (bounded by static files), and `Site._memo` (once Finding #1 is fixed) do not retain `Site` objects or threaten correctness.
  - **Plausible (`app/dense.py` not in bundle):** Verify `searcher.dense` does not lazily mutate shared state without locking or load a fresh copy of the MiniLM/ONNX encoder per `Site` generation (which would double encoder RAM during activation on B1).
- **Fix:** At the end of `SearchIndex._build()`, convert `self.surface = dict(self.surface)` and `self.gram_index = dict(self.gram_index)`. Wrap `Site.inputs` in `types.MappingProxyType`.

---

### 9. Memory: reference cycles in `Wiki.articles[*]['backlinks']` delay reclamation of old generations on B1
- **Where:** [app_wiki.py](review-folder/files/app_wiki.py#L231-L234)
- **Severity:** **risk** — **confirmed**
- **What goes wrong:** `a['backlinks']` stores direct references to full article dicts (`b`). Any two pages that mutually `[[link]]` each other form a reference cycle containing rendered HTML, Markdown bodies, and passages. (No module cache, `lru_cache`, or `Site._memo` pins old `Site`s, and `app/*.py` files in the bundle do not import legacy globals via `from app.routes import ...`—though verify `app/ratelimit.py`, which was not in the bundle.)
- **Concrete scenario:** A serving `Site` lives long enough to promote to Python GC generation 2. After `activate(new)` and all in-flight requests finish, refcounting drops `old`'s `Site` shell but **cannot** free its cyclic `articles` dicts (the bulk of `Wiki` memory). They stay resident until a gen-2 cyclic GC runs—on Azure App Service B1's tight memory budget (`docs/plan.md` step 0), an uncollected old generation during a subsequent rebuild risks OOM.
- **Fix:** Either store lightweight backlink records (e.g. `(slug, title, url)` tuples or slugs) instead of full article dicts, or ensure generation retirement (step 3) runs `gc.collect()` after the old generation drains.

---

### 10. Request capture stored on `flask.g` (`AppContext`) and unconditionally overwritten by `capture()`
- **Where:** [app_site.py](review-folder/files/app_site.py#L111-L123), [app___init__.py](review-folder/files/app___init__.py#L21-L27)
- **Severity:** **nit** (low risk) — **confirmed**
- **What goes wrong:** In normal Gunicorn/WSGI serving, `routes` is imported first so `capture()` runs before `_canonical_host` ([app_responses.py](review-folder/files/app_responses.py#L44-L51)) and `ratelimit`, before route dispatch (including 404/405 routing exceptions), and `site()`'s lazy fallback covers cases where `capture()` was skipped. No handler streams a generator, and the `warehouse` thread never touches `Site`. However, `flask.g` is scoped to `AppContext`, not `RequestContext`, and `capture()` unconditionally overwrites `g.site`:
  1. If a test/script holds an outer `with app.app_context():` across requests and enters `test_request_context` without `preprocess_request()`, `site()` returns the stale `g.site` from the earlier request.
  2. If any future `before_request` registered in `create_app()` (before `routes` is imported) calls `site()`, `capture()` running second can overwrite `g.site` with a newer generation mid-request.
- **Concrete scenario:** Adding an early `before_request` hook inside `create_app()` that logs `site().generation` followed by an `activate()` before `capture()` runs causes that request to observe two generations.
- **Fix:** Register `capture` in `create_app()` (or store the captured `Site` on the `Request` object / pop `g.site` in `teardown_request` and have `capture()` only set it when unset).

---

### 11. Test gaps in `tools/test_site.py` (several tests do not prove what they claim, and one codifies a bug)
- **Where:** [tools_test_site.py](review-folder/files/tools_test_site.py#L18), [tools_test_site.py](review-folder/files/tools_test_site.py#L77-L125), [tools_test_site.py](review-folder/files/tools_test_site.py#L149-L151)
- **Severity:** **risk** — **confirmed**
- **What goes wrong:**
  1. `test_concurrent_requests_each_see_one_generation` (L86–104) does **not** run concurrent requests—it runs 40 sequential `GET /api/version` calls on one thread while flipping `activate()`. `/api/version` has a microsecond window between `version()` and `_generation_header` and renders no template or content, so a broken `capture()` could easily pass.
  2. `test_a_request_keeps_its_generation_when_another_is_activated` (L77–84) only checks `S.site()` inside `test_request_context` without executing a view, rendering a template (`search_index_version`), or running `_generation_header`.
  3. `test_memoized_artifacts_belong_to_their_generation` (L106–118) only fetches `/sitemap.xml` and `/llms.txt` *after* activating `self.small`, which is why it missed Finding #1 (pre-activation memoization). (`crawlers` is also imported unused at L18.)
  4. `test_replace_keeps_the_digest_of_the_same_content` (L149–151) asserts that `s.replace(bibliography=None).generation == s.generation`, locking in Finding #3.
  5. `test_legacy_names_follow_the_current_generation` (L120–124) checks only 3 of the 10 `_LEGACY` names and doesn't verify `AttributeError` on unknown attributes.
- **Missing test cases to add:**
  - Pre-activation memoization: `self.small.memo('sitemap', crawlers._sitemap_bytes)` and `self.small.memo('llms', crawlers._llms)` while `self.live` is active must produce `self.small`'s content.
  - Deterministic mid-request swap (using a barrier/hook inside a full route like `/wiki/<slug>` or `/search`) verifying body, rendered `search_index_version`, and `X-Content-Generation` all match the captured generation.
  - Error pages (404, 500) and redirects (`www.omnipedia.tech` -> canonical) carrying the captured `X-Content-Generation` and consistent template context.
  - `/mcp`, `/search-index.json` (ETag + body), and `/stats` switching across activation.
  - Concurrent `Site.memo()` calls verifying `_memo_lock` runs `compute` exactly once.
  - Memory reclamation test (`weakref.ref(old)` + `gc.collect()` after `activate(new)`).
  - `Site(...)` / `replace(...)` rejecting unknown keyword arguments.

---

## Summary by Review Checklist

1. **Request consistency:** Solid for normal HTTP requests, error handlers, and redirects (no streamed responses; `warehouse` thread is independent), **except** Finding #1 (`_sitemap_bytes`/`_llms` ignoring `s`), Finding #5 (multi-`site()` helpers outside requests), Finding #6 (`_search_version` when `_current is None`), and Finding #10 (`g` vs `RequestContext`).
2. **Missed references:** `routes.py`, `mcp.py`, and `responses.py` have no remaining imports of `_LEGACY` globals; **missed** `_DATES = lastmod.load()` in `crawlers.py` (Finding #2). (`app/ratelimit.py` not in bundle.)
3. **Immutability:** `Site` freezes attribute rebinding; reachable dicts/lists are mutable by convention (acceptable for step 1), **except** live `defaultdict`s on `SearchIndex` (Finding #8) and `Site.replace()` cross-reference / `link_pages()` hazards (Finding #7).
4. **The digest:** Needs fixes for fail-soft / `replace()`, dense search, course outlines, TOCTOU file re-reads, and `build_site(content_dir=...)` `inputs` leakage (Findings #3 and #4).
5. **Memory:** No module caches or `lru_cache`s pin old generations, and `Site._memo` stores values not closures, **but** mutual-link cycles in `wiki.articles[*]['backlinks']` defer reclamation to gen-2 GC (Finding #9), and `Site.replace(wiki=...)` would pin the old `Wiki` via `guide`/`bibliography` (Finding #7).
6. **Tests:** Several tests overclaim coverage or codify the digest bug; key scenarios are missing (Finding #11).

---

## Verdict

**Merge after fixes.** The core `Site` / `activate` / `before_request(capture)` / `site()` design is clean, idiomatic, and achieves step 1's request-consistency goal for normal HTTP serving without over-engineering. However, before merging, fix the confirmed bugs in `app/crawlers.py` (`_sitemap_bytes`/`_llms` ignoring `s` and `_DATES` pinned at import time), `app/site.py` (`generation_digest` missing fail-soft/dense/outline state and TOCTOU re-reads, plus validating unknown kwargs and using `RLock` in `memo`), and `app/routes.py` (`build_site(content_dir=...)` leaking live `reviews`/`inputs`, `_search_version` null guard, and binding `s = site()` once in helpers), and strengthen `tools/test_site.py` to test pre-activation memoization and deterministic mid-request generation swaps.
