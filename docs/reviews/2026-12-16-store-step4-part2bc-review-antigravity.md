# Review of store step 4, parts 2b and 2c (dense vectors in the builder; the warehouse per publication): Antigravity

Reviewer: Antigravity CLI (Google; Gemini 4 Neon), `--sandbox --effort high`, reading only an isolated folder with
`dense.py`, `passages.py`, `chunker.py` and its shim, `builder.py`, `hybrid.py`, `warehouse_load.py`, `reconcile.py`,
`blob_provider.py`, `publish.py`, `publish.yml`, the diff and design sections 10 and 14. Date: 2026-12-16. Response,
all in the same PR:

- 1.1: `SCRUB`, run in the load's transaction before APPLY for each suppressed hash: whatever an earlier load derived
  from the text goes (page text blanked; sections, passages, links, tags, citations, locators, note sources deleted;
  works nothing else cites lose their text and authors and URLs), whether the page is still in the source or a fix
  commit removed it. Tested on a local SQL Server (`tools/db/test_load.py`, `Redaction`: still present, removed by a
  fix commit, and a redaction reloading the same commit at startup; the three fail without `SCRUB`).
- 1.2: `without_redacted` keeps only the works the remaining citations cite (`stage.work*`).
- 1.3: with a store, the startup load is deferred to reconciliation, which hands a snapshot over only while the blob
  record is known (read, or found absent, with no failed read since); the site's suppression callable raises
  `SuppressionUnknown` otherwise, which `autoload` reports as `waiting` (retried). A raised floor re-hands the
  snapshot (the key holds the suppression version).
- 1.4: `load.py` reads the record relative to `--repo`, unites it with the blob record when STORE_SAS_URL or
  STORE_DIR is set, takes `--suppressed FILE`, and records `keyed(pv, version)`; `suppressed_hashes` uses
  `suppression.load` (format, lowercase hashes) and returns the version too.
- 1.5: snapshots leave redacted text out (`load.py --snapshot` applies `without_redacted` with the union the publisher
  passes; the header's counts are recomputed); APPLY refuses it again. Not adopted: dropping `page_alias` rows (they
  are routes from `SLUG_ALIASES`, not page text) and blanking other pages' `anchor_text` (it comes from the linking
  page's own `[[slug|text]]`, never from the target's title).
- 2.1: one place chooses: reconciliation hands over the newer by commit depth of the published and the deployed
  snapshot (ties: the published), never older than one it handed before in the process, one load at a time; the
  startup thread runs only without a store.
- 2.2: `_state` counts failures per parser version too.
- 2.3: `configure` records the settings whether or not a snapshot was shipped.
- 2.4: a failed published load backs off per key (30 s, doubling to an hour); an unreadable snapshot is final.
- 2.5: snapshot files are pruned except the one to load and the one a load is still reading (`busy_with`); temporary
  names are unique per process.
- 2.6: the publisher skips the parse when the pointer already has a snapshot for the commit and content; `publish`
  republishes the same content to add a missing snapshot and carries the commit's snapshot forward when a run has
  none; a run that publishes without one exits 6 and the job opens an issue.
- 2.7: the install step is not fatal (publishing needs only the standard library).
- 3.1: the dense step has its own budget inside the watchdog's: half the time left (checked between chunks of 64
  passages) and room for the encoder under 90% of the memory budget (checked before it loads); past either the
  generation gets BM25F alone. The encoder is freed after the step; vectors are written into one preallocated array.
  A child process was not needed for that.
- 3.2: vectors are reused from the deploy's (first; built by this code) and from a previous generation only when the
  same build identity made it; the deploy's encoding cache is keyed by `app/dense.py` as well as the recipe.
- 3.3: the encoder cache is locked, inference runs one at a time per encoder, and the warm-up runs once per encoder.
- 3.4: unreadable sources (`BadZipFile`, `zlib.error`, `EOFError`) and misshapen ones are skipped.
- 4.1: the shim runs `app/chunker.py` in its own namespace (one set of globals; reload works).
- Tests: the above, plus the warehouse's page hash equal to the manifest's definition (a sample of pages at the
  snapshot's commit), the snapshot without redacted text, `load.py`'s keyed version and blob union, the publisher's
  missing and carried snapshots, the builder's dense sources and budget, corrupt and misshapen vector sources.

The review as received:

## Review: Step 4, Parts 2b and 2c

Severity levels: **Critical** (redacted text leaks to SQL or blocks all updates permanently), **High** (data rollback, silent disablement, infinite loops, stale vectors, or lost snapshots), **Medium** (races, edge-case failures, or broken tooling).

---

### 1. Redacted Page Text Reaching or Staying in the Warehouse

#### 1.1 Retired redacted pages are never scrubbed from Azure SQL — **Critical**
* **Where:** [warehouse_load.py](warehouse_load.py#L150-L155), [L191-L198](warehouse_load.py#L191-L198), [L262-L283](warehouse_load.py#L262-L283), [L435-L472](warehouse_load.py#L435-L472), [L894-L909](warehouse_load.py#L894-L909)
* **Scenario:** Commit `C1` (containing page `P` with hash `H`) is already loaded into the warehouse. An emergency redaction adds `H` to `visibility/suppressed.json` and commits a fix commit `C2` that **removes/retires** `P` from `main` (explicitly part of the procedure in [design-10-12.md](design-10-12.md#L23) and [L60](design-10-12.md#L60)). When `C2` loads (whether via published snapshot or `tools/db/load.py` on `HEAD`), `P` is absent from `stage.page`. `without_redacted()` only inspects `rows['stage.page']`, so `gone` is empty. In `APPLY`, `content.page` marks `P` as `publication_status = 'retired'` without blanking `title`/`summary`/`authors_text`/`source_url`, and every child `DELETE` (`content.passage`, `content.section`, `content.link`, `content.page_tag`, `bib.citation`, `bib.citation_locator`, `bib.note_source`) does `JOIN stage.page`—so **every passage, section, link, citation, and page text column of the redacted page remains in Azure SQL permanently**.
* **Fix:** In `APPLY` (inside the reconcile transaction in `run()`), also scrub any existing `content.page` row whose `content_sha256` is in `suppressed` (even if absent from `stage.page`): blank its text columns (`title = REDACTED_TITLE`, `summary = NULL`, `authors_text = NULL`, `source_url = NULL`, `word_count = 0`) and delete its rows from `content.passage`, `content.link`, `content.section`, `content.page_tag`, `bib.citation_locator`, `bib.citation`, and `bib.note_source`.

#### 1.2 Redacted page's bibliography works (`bib.work*`) are not dropped or scrubbed — **High**
* **Where:** [warehouse_load.py](warehouse_load.py#L308-L391), [L890-L909](warehouse_load.py#L890-L909)
* **Scenario:** `tools/db/load.py` builds `stage.work`, `stage.work_author`, `stage.work_url`, and `stage.work_alias` from all pages' References sections. `without_redacted()` drops `stage.citation` for a redacted page, but leaves all four `stage.work*` tables untouched. Works introduced exclusively by the redacted page (containing its citation titles, author strings, or URLs—e.g. spam or PII) are still inserted/updated as `active` in `bib.work`, `bib.work_author`, `bib.work_url`, and `bib.work_alias`. Additionally, if a work from an already-loaded redacted page is later dropped from `stage.work`, `APPLY` only retires `bib.work` and never deletes `bib.work_author`/`bib.work_url` (`delete removed work authors/URLs` joins `stage.work`).
* **Fix:** After dropping redacted pages' `stage.citation` rows in `without_redacted()`, compute `kept_works = {r[work_key_col] for r in out['stage.citation'] if r[work_key_col] is not None}` and filter `stage.work`, `stage.work_author`, `stage.work_url`, and `stage.work_alias` to `work_key in kept_works`. For previously loaded works that are now uncited only because of redaction, delete/blank or scrub their retired `bib.work*` text if required.

#### 1.3 Startup warehouse load races ahead of the blob suppression record — **High**
* **Where:** `app/routes.py` ([changes.diff](changes.diff#L286-L290)), [warehouse_load.py](warehouse_load.py#L1022), [L1128-L1130](warehouse_load.py#L1128-L1130)
* **Scenario:** `routes.py` starts `warehouse_load.start_from_settings(..., suppression=_suppression_floor)` at import time, before `reconcile` has fetched the authoritative `visibility/suppressed.json` from blob storage. If a redaction was added to blob storage after the deploy package was built, the startup thread reads the stale local floor (`0` or older mirror) and loads the redacted page's full text into SQL. If the store pointer is currently `'behind'` (typical right after a deploy) or absent, `_warehouse()` does not run, so the redacted text stays in SQL until a newer publication arrives.
* **Fix:** When a blob store is configured, read the blob suppression record (fail-closed if unreadable) before running `autoload()` at startup—or defer the startup load until `reconcile`'s initial `read_record()` succeeds. Also re-trigger a warehouse scrub if `poll_record()` raises the floor while serving a deploy snapshot.

#### 1.4 `tools/db/load.py` ignores the blob suppression record, hardcodes `REPO`, and drops the suppression version from `parser_version` — **High**
* **Where:** `tools/db/load.py` ([changes.diff](changes.diff#L529-L536)), [warehouse_load.py](warehouse_load.py#L912-L921)
* **Scenario:**
  1. `_locked_run` only reads `REPO / 'app' / 'content' / 'suppressed.json'`, never the authoritative blob record (even when `STORE_SAS_URL`/`STORE_DIR` is set), and ignores the `repo` argument passed to `load(eng, repo=...)`. Running `load.py` from a slightly stale checkout re-inserts text that was already redacted in blob storage.
  2. `WL.suppressed_hashes()` discards `rec['version']`, so `_locked_run` records raw `pv` (without `s<version>`) in `meta.[load]`. When `tools/redact.py` or an operator runs `load.py` to apply redaction version `v`, App Service instances checking `keyed(pv, v)` still see `done == 0` and redundantly re-run the entire load.
  3. `suppressed_hashes()` does not lowercase hashes (uppercase hex silently fails to match `bytes.hex()`).
* **Fix:** Read `(version, hashes)` (normalizing to lowercase and checking `format == 1`), union with the blob record when a store is configured, resolve `suppressed.json` relative to `repo` rather than hardcoded `REPO`, and pass `WL.keyed(pv, version)` to `WL.run()`.

#### 1.5 Published warehouse snapshot blobs contain unredacted text + minor residual columns — **Medium**
* **Where:** [publish.py](publish.py#L49-L63), [L141](publish.py#L141); [warehouse_load.py](warehouse_load.py#L890-L909)
* **Scenario:** When a redaction updates `visibility/suppressed.json` before a fix commit lands, `publish.py` republishes `HEAD` and invokes `load.py --snapshot`, which does not call `without_redacted()`. The full text of the redacted page is written into a new `objects/<wdigest>` blob in storage (contrary to the goal of removing redacted text from storage objects). Additionally, `without_redacted()` does not drop `stage.page_alias` for redacted pages or sanitize `stage.link.anchor_text` on *other* pages if the parser filled `anchor_text` from the redacted page's title.
* **Fix:** Apply `without_redacted()` during `load.py --snapshot` using the merged suppression record (and keep `without_redacted()` at apply time as defense in depth). Also drop `stage.page_alias` rows for `gone` pages (and check whether `stage.link.anchor_text` resolves target titles; if so, blank `anchor_text` on links targeting redacted pages' slugs).

---

### 2. Warehouse Loading Races, Infinite Retries, Never-Happening Loads, and Lost Snapshots

#### 2.1 Startup load vs. published load race can roll the warehouse backwards permanently — **High**
* **Where:** [warehouse_load.py](warehouse_load.py#L996-L1006), [L1035-L1048](warehouse_load.py#L1035-L1048), [L1128-L1166](warehouse_load.py#L1128-L1166)
* **Scenario:** Deploy ships commit `C1` (not yet loaded in SQL because the DB was paused/unreachable, so `warehouse-load` is sleeping in `RETRY_DELAYS`). Meanwhile commit `C2` is already published in the store. `reconcile` activates `C2` and calls `apply_published()`, which only checks `_published['thread']` (not the startup thread), acquires `applock`, loads `C2`, and sets `_published['done'] = (W2, v)`. Next, the startup thread wakes up, calls `_state(eng, C1, pv)`, gets `done == 0` (because `_state` only checks if `C1` itself succeeded—not whether a newer commit is already loaded), acquires `applock`, and **overwrites the warehouse backwards from `C2` to `C1`**. Because both `_published['done']` and `meta.[load]` already record `C2` as succeeded, **neither thread nor any other instance will ever restore `C2`** until a new commit `C3` is published. The same rollback can happen across two instances applying `C1` and `C2` out of order.
* **Fix:**
  1. Cancel or gate the startup load once a newer published snapshot exists (and serialize startup and published threads in the same process).
  2. Enforce monotonicity in SQL/snapshot metadata: record `commit_depth` (or `state_version` / git ancestry) in the snapshot header and `meta.[load]`, and refuse to apply a snapshot older than the latest succeeded load (allowing only the same commit with a higher suppression/parser version).

#### 2.2 `_state()` counts failures across all `parser_version`s, permanently blocking redaction reloads — **High**
* **Where:** [warehouse_load.py](warehouse_load.py#L1002-L1005), [L1037-L1040](warehouse_load.py#L1037-L1040)
* **Scenario:** Commit `sha` suffered 3 failed/abandoned loads previously (e.g., worker restarts or DB hiccups) and was eventually loaded under `pv`. Later, an emergency redaction bumps the suppression version, producing `pv_new = keyed(pv, 1)`. `_state(eng, sha, pv_new)` filters `done` by `parser_version = :pv`, **but counts `bad` across all rows for `git_sha = :sha` regardless of `parser_version`**. `autoload()` sees `bad >= MAX_ATTEMPTS`, returns `'gave up'`, `apply_published()` marks `_published['done'] = key`, and **the redaction load never runs**. (Same bug if a new deploy fixes a parser bug for the same commit.)
* **Fix:** Apply the same `AND (:pv IS NULL OR parser_version = :pv)` filter to the `bad` count in `_state()`.

#### 2.3 Published warehouse loads silently never happen if no startup snapshot was shipped — **High**
* **Where:** [warehouse_load.py](warehouse_load.py#L1121-L1127), [L1145](warehouse_load.py#L1145); [reconcile.py](reconcile.py#L195)
* **Scenario:** `start_from_settings()` returns `None` on line 1121 if `not Path(path).is_file()`—**before** executing `_settings.update(url=url, ...)` on line 1127. If any deploy omits `.warehouse-snapshot.json.gz` (or if future deploys stop shipping a snapshot because the store provides it), `_settings['url']` stays `None` for the entire process lifetime and `_warehouse()` silently skips every published snapshot with no log output.
* **Fix:** Populate `_settings.update(...)` whenever `url and enabled(environ)` is true, before checking `Path(path).is_file()` for the startup thread.

#### 2.4 `apply_published()` retries forever every 30 s on pre-DB failures or an unreachable DB — **High**
* **Where:** [warehouse_load.py](warehouse_load.py#L1052-L1055), [L1137](warehouse_load.py#L1137), [L1151-L1162](warehouse_load.py#L1151-L1162); [reconcile.py](reconcile.py#L79), [L198-L213](reconcile.py#L198-L213)
* **Scenario:**
  1. If a published snapshot fails `read_header(path)` (corrupt gzip, bad JSON, unsupported snapshot format) or `make_engine()` fails, `autoload()` returns `'failed'` without inserting a row into `meta.[load]`. Because `'failed'` is not in `FINAL` and `bad` in `meta.[load]` never reaches `MAX_ATTEMPTS`, `reconcile` spawns a failing thread every 30 s indefinitely.
  2. If Azure SQL is unreachable (firewalled/paused/down), `apply_published()` has no backoff (unlike `_background()`'s `RETRY_DELAYS`), so it spawns a new thread every 30 s forever, each blocking up to 15 s on `CONNECT_TIMEOUT`.
* **Fix:** Track per-`key` failure count and exponential backoff in `warehouse_load` (mirroring `_backoff` in `reconcile.py`), and treat local snapshot-format errors (`read_header`/`read_snapshot` `LoadError`, `BadGzipFile`, `JSONDecodeError`) as terminal for that `key` (or cap retries at `MAX_ATTEMPTS` in memory).

#### 2.5 `_warehouse()` deletes the previous snapshot file while its load thread is still running — **High**
* **Where:** [reconcile.py](reconcile.py#L207-L213); [warehouse_load.py](warehouse_load.py#L1020), [L1047](warehouse_load.py#L1047)
* **Scenario:** Snapshot `A` is handed to `apply_published()` and its thread calls `read_header(path_A)` (line 1020), then waits on `_state` / `applock` / `close_abandoned` / `INSERT INTO meta.[load]`. Before line 1047 calls `read_snapshot(path_A)`, a new commit `B` is activated and `_warehouse()` runs: it downloads `path_B` and **unlinks `path_A` at line 212 before checking whether `WL._published['thread']` is alive**. Thread `A`'s `read_snapshot(path_A)` crashes with `FileNotFoundError` after creating a `'running'` row in `meta.[load]`, recording a bogus `'failed'` load. Also, line 207 uses a fixed `.tmp` filename without a PID/random suffix, so multiple processes sharing `WORK` race on `tmp.write_bytes`/`tmp.replace`.
* **Fix:** Only prune `warehouse-*.json.gz` files when no `warehouse-published` thread is alive (keep the currently-loading path), and give the temp file a unique `f'.tmp-{os.getpid()}-{os.urandom(4).hex()}'` suffix.

#### 2.6 Transient snapshot failure permanently loses the commit's snapshot + silent green CI + wasted hourly builds — **High**
* **Where:** [blob_provider.py](blob_provider.py#L305-L309), [L348](blob_provider.py#L348); [publish.py](publish.py#L49-L63), [L141-L145](publish.py#L141-L145)
* **Scenario:**
  1. `tools/db/load.py --snapshot` fails transiently during a push publish. `warehouse_snapshot()` logs to stderr, returns `None`, `publish()` writes `'warehouse_sha256': None`, and `publish.py` exits `0` (green workflow, no issue opened).
  2. On the next hourly run, `publish.py:141` rebuilds the snapshot successfully, **but `BP.publish()` line 308 checks only `git_commit` and `content_state`**, returns `'unchanged'`, and never updates `warehouse_sha256`—permanently losing that commit's warehouse snapshot until a later commit lands.
  3. Similarly, if a redaction republishes the *same* commit while `warehouse_snapshot()` happens to fail, `new_ptr` overwrites the existing valid `warehouse_sha256` with `None`, preventing instances from applying the redaction to the warehouse.
  4. Because `publish.py:141` runs `warehouse_snapshot()` before checking whether the pointer is already at `head` with a snapshot, every hourly cron run on an unchanged `main` needlessly runs a full `git log --follow` parse of the entire repo just to discard the result.
* **Fix:** Check the current pointer before building the warehouse snapshot (skip building when `git_commit` and `content_state` match *and* `ptr.get('warehouse_sha256')` is already set). In `BP.publish()`, do not return `'unchanged'` when `ptr.get('warehouse_sha256') is None and warehouse is not None`; and if `ptr['git_commit'] == git_commit` and `warehouse is None`, carry forward `ptr.get('warehouse_sha256')`. Surface persistent snapshot build failures (e.g. non-zero exit or warning issue after publishing content).

#### 2.7 `publish.yml` hard-depends on `pip install -r requirements.txt` for an optional step — **High**
* **Where:** [publish.yml](publish.yml#L38-L48)
* **Scenario:** `publish.py` itself is stdlib-only and explicitly treats the warehouse snapshot as optional ("without it the content is published anyway"). Adding `pip install -r requirements.txt` as an unconditional, fatal step pulls in the entire production stack (including heavy/native packages like `onnxruntime`, `numpy`, `pyodbc`, `gunicorn`) on every hourly run (even when `STORE_SAS_URL` is unset). A PyPI outage or native build/wheel regression in `requirements.txt` now blocks **all content publishing and emergency redaction publishes**, without even triggering the issue-creation block on lines 54–65.
* **Fix:** Gate the install on `STORE_SAS_URL` being set, install only the minimal parse requirements (or use `continue-on-error: true` on the install step when only `load.py --snapshot` needs it), so `publish.py` can still publish content and redactions if package installation fails.

---

### 3. Dense Vectors, Builder Watchdog / B1 Resources, and Shared Encoder

#### 3.1 `_dense()` watchdog kills bypass `except Exception` and permanently block all content updates — **Critical**
* **Where:** [builder.py](builder.py#L112-L122), [L144-L160](builder.py#L144-L160), [L175-L191](builder.py#L175-L191), [L266-L272](builder.py#L266-L272); [dense.py](dense.py#L185-L196), [L284-L295](dense.py#L284-L295); [reconcile.py](reconcile.py#L96-L98)
* **Scenario:** `_dense()` wraps `dense.build_vectors()` in `except Exception` with the comment `# never fail a build for its dense half`, intending to degrade to BM25F. However, `Watchdog` calls `guard.fail()` -> **`os._exit(70/71)`**, which writes `OUT.failed.json` and kills the process immediately—bypassing `except Exception`. On Azure B1 (1 CPU, 1.75 GB RAM shared with the running gunicorn server that already holds its own ~90+ MB ONNX session):
  1. **Memory blowup:** `_dense()` runs while `wiki`, `articles`, and all passages remain in RAM, copies every matched vector from `z['vectors']` into individual `np.array` dict entries (`known`) before `np.stack` (~2–3× vector matrix RAM), and loads a second ~90–150 MB `onnxruntime` session via `shared_encoder`—which then stays pinned in `_encoders` through `S.provenance`, `S.apply`, and the second `M.for_tree` scan. Exceeding 850 MB triggers `EXIT_MEMORY` (or combined server + builder RSS exceeds 1.75 GB and OOMs the host).
  2. **Time blowup:** `build_vectors` has no cap on `len(need)` and encodes with `batch_size=1, threads=1`. After a `RECIPE` bump, missing `dense.VECTORS_PATH`, or a bulk edit affecting hundreds of pages (thousands of passages), encoding at ~50–150 ms/passage on B1's shared vCPU can peg CPU for 15–30+ minutes and hit `EXIT_TIME` (1800 s).
  3. Because `reconcile.py:96-98` never retries a `(content_state, build_identity)` with a `.failed.json` record, a resource failure in the optional dense step **permanently blocks that content state (including redaction fix commits) until the next deploy**.
* **Fix:**
  * Enforce a per-step time budget and/or `max_encode` cap (and RSS headroom check) inside `_dense()` so it gracefully aborts and returns `None` (BM25F fallback) well before approaching the 850 MB / 1800 s watchdog—or run dense vector building in a separate child process with its own tighter memory/time budget whose failure never writes `OUT.failed.json`.
  * Free `dense._encoders.clear()` after `_dense()` finishes, and pre-allocate the output `(len(keys), DIM)` array in `build_vectors` instead of building a dict of per-row `np.array` copies.

#### 3.2 Tokenizer / encoder / chunker changes can silently reuse stale vectors — **High**
* **Where:** [dense.py](dense.py#L48), [L200-L209](dense.py#L200-L209), [L281-L287](dense.py#L281-L287); [builder.py](builder.py#L183); `tools/search/dense_build.py` ([changes.diff](changes.diff#L699))
* **Scenario:**
  1. `RECIPE` is a manually versioned string (`... sitedense passages 1`). If a deploy fixes a bug in `app/dense.py`'s pure-Python `WordPiece` tokenizer (`normalize`, `pre_tokenize`, `WordPiece.encode`) or `Encoder.encode_ids` without manually bumping `RECIPE`, both CI's cache (`dense_build.py`) and `build_vectors()` see `str(z['recipe']) == RECIPE` and reuse old passage vectors for identical text keys—serving queries encoded by the new tokenizer against passage vectors encoded by the old one.
  2. In `builder.py:183`, `_dense()` does not gate `Path(cache) / VECTORS` on `reusable(cache, identity)` (unlike the render cache on line 254) and puts `cache / VECTORS` **before** `dense.VECTORS_PATH`. Thus, even if a fresh deploy rebuilt `dense.VECTORS_PATH` without a `RECIPE` bump, a prior generation's `vectors.npz` overrides the new deploy's vectors.
  3. Similarly, if `app/passages.py`, `app/chunker.py`, or `app/search.py` (`plain_text`) changes without bumping `RECIPE`, `page_key(articles)` is unchanged, so a fallback to `dense.VECTORS_PATH` passes `DenseIndex`'s key check and serves vectors cut by the old recipe.
* **Fix:** Derive an encoder digest automatically from `FILES` hashes + tokenizer/encoder code (e.g., hash of `app/dense.py` or explicit encoder-version hash) into `RECIPE`, and include a passage-cutting digest (`app/passages.py`, `app/chunker.py`, `app/search.py`, as `tools/experiments/dense/encode.py` already does) in `page_key()`. In `builder.py:_dense()`, only include `Path(cache) / VECTORS` when `reusable(cache, identity)` succeeds (same `build_identity`), or place `dense.VECTORS_PATH` first when `identity` differs.

#### 3.3 `shared_encoder` is not thread-safe on initialization and allows concurrent `session.run()` on B1 — **Medium**
* **Where:** [dense.py](dense.py#L167-L196), [L233-L234](dense.py#L233-L234), [L257-L266](dense.py#L257-L266)
* **Scenario:**
  1. `_encoders` has a lock-free check-then-set (`if key not in _encoders: _encoders[key] = Encoder(...)`). If startup failed to load `DenseIndex` (leaving `_encoders` empty) and two threads later call `shared_encoder()` concurrently, both load ~90+ MB ONNX sessions simultaneously on B1.
  2. `DenseIndex.__init__` runs `self.encode([''])` on every generation reload inside the `store-reconcile` background thread while live HTTP search requests call `self.encoder.encode([query])` on the request thread(s). While `WordPiece` has no shared mutable state and ONNX Runtime's `InferenceSession.run()` is documented thread-safe for stateless CPU models, running `session.run()` concurrently with `enable_cpu_mem_arena = False` allocates parallel activation buffers and contends on B1's single CPU.
* **Fix:** Protect `_encoders` lookup/creation with a module-level `threading.Lock`, move the one-time `self.encode([''])` warmup into `Encoder.__init__` (so generation reloads don't re-run inference), and guard `self.session.run()` with a per-`Encoder` `threading.Lock`.

#### 3.4 Corrupt previous-generation `vectors.npz` prevents fallback to `dense.VECTORS_PATH` — **Medium**
* **Where:** [dense.py](dense.py#L280-L289)
* **Scenario:** `build_vectors()` catches `(OSError, ValueError, KeyError)` when reading each source `.npz`. On a truncated or corrupt zip/npz archive, `np.load` raises `zipfile.BadZipFile` (inherits directly from `Exception`), `zlib.error`, or `EOFError`—none of which are caught. A corrupt first source (`cache / VECTORS`) aborts `build_vectors` instead of continuing to the intact `dense.VECTORS_PATH`, unnecessarily degrading the generation to BM25F. Also, `zip(z['keys'], z['vectors'])` does not verify `len(z['keys']) == len(z['vectors'])` or `z['vectors'].shape[1] == DIM`.
* **Fix:** Catch `(OSError, ValueError, KeyError, EOFError, zipfile.BadZipFile, zlib.error)` and validate `z['vectors'].ndim == 2 and z['vectors'].shape == (len(z['keys']), DIM)` before reusing rows.

---

### 4. `tools/db/chunker.py` Shim Breakages

#### 4.1 Shim creates split globals, skips `sys.modules`, breaks `reload`, and drops `__main__` — **Medium**
* **Where:** [chunker.py](chunker.py#L7-L11) (`tools/db/chunker.py`)
* **Scenario:**
  1. **Broken monkeypatching / `mock.patch`:** Line 10 copies attributes from `_module.__dict__` into the shim's `globals()`, so functions like `chunker.chunk` still have `__globals__` bound to `_module.__dict__`, not the shim's module dict. Any test or tool patching constants or helpers on `chunker` silently has no effect.
  2. **Missing `sys.modules` registration:** `_spec.loader.exec_module(_module)` executes `_app_chunker` without setting `sys.modules[_spec.name] = _module`. This breaks `inspect.getmodule(chunker.chunk)` (returns `None`), `pickle`, and Python 3.11 `@dataclass` / `typing.get_type_hints()` if used in `app/chunker.py`.
  3. **Broken `importlib.reload(chunker)` and path assumptions:** Line 11 overwrites `__file__` to `.../app/chunker.py` (depth 1), while line 7 computes `_Path(__file__).resolve().parents[2]` (assuming `.../tools/db/chunker.py`, depth 2). Reloading `chunker` resolves one directory above the repo root and raises `FileNotFoundError`. Any tool using `Path(chunker.__file__).parent` expecting `tools/db` now gets `app`.
  4. **CLI entry point skipped:** Running `python tools/db/chunker.py` executes `_module` with `__name__ == '_app_chunker'`, silently skipping any `if __name__ == '__main__':` block.
* **Fix:** Compute the target path from `(__spec__.origin if __spec__ else __file__)` and execute `app/chunker.py` directly in the shim's own `globals()` (`exec(compile(_real.read_text(encoding='utf-8'), str(_real), 'exec'), globals())`) after setting `__file__ = str(_real)` (while keeping `parents[2]` derived from `__spec__.origin`). That preserves a single globals dict, valid `sys.modules`, working `reload`, working `__main__`, and real-file `__file__`—without importing the `app` package.

---

### 5. Test Gaps

1. **No verification that `stage.page.content_sha256` matches `manifest.py`'s `source_sha256`** (`tools/db/test_snapshot.py`, [changes.diff](changes.diff#L548-L555)): the test extracts `content_sha256` from `stage.page` and feeds it back to `without_redacted()`. Add a test asserting that `manifest.for_tree()`'s `source_sha256` equals `stage.page.content_sha256` for the same `.md` file (including CRLF vs LF) so redaction hashes are guaranteed to match end-to-end.
2. **No SQL / `APPLY` test of redaction** (`tools/db/test_snapshot.py`): `without_redacted` is only unit-tested on in-memory dicts. Add tests covering both an active redacted page *and* a **retired** redacted page (deleted by a fix commit) plus a work cited only by the redacted page.
3. **No unit tests for `WL.apply_published()` or `_state()` SQL filtering** (`tools/test_reconcile.py`, [changes.diff](changes.diff#L862-L875); `tools/db/test_snapshot.py`, [changes.diff](changes.diff#L580)): `test_reconcile.py` replaces `WL.apply_published` with a fake, and `test_snapshot.py` mocks `_state`. Add tests for: `start_from_settings` without a shipped snapshot, non-DB `'failed'` backoff/termination, startup-vs-published ordering, snapshot file retention while a load thread is alive, and `_state()` counting `bad` per `parser_version`.
4. **No tests for `publish.py` snapshot failure + recovery** (`tools/test_blob_provider.py`, [changes.diff](changes.diff#L823-L833)): nothing tests publishing with `warehouse=None` followed by republishing the same commit with a valid snapshot, or redaction-republishing when `warehouse_snapshot` fails.
5. **No tests for `build_vectors` edge cases, `shared_encoder` concurrency, or builder `_dense()` fallback** (`tools/search/test_hybrid.py`, [changes.diff](changes.diff#L720-L743); `tools/test_blob_provider.py`, [changes.diff](changes.diff#L838-L844)): add tests for corrupt source `.npz` fallback to the second source, `RECIPE`/code-change invalidation, concurrent `shared_encoder()` / `encode()` calls, and `_dense()` failure/fallback in `builder.py`.
6. **No tests for `tools/db/chunker.py` shim or `tools/db/load.py` redaction path**: test importing/patching/reloading `tools/db/chunker.py` and verifying `_locked_run` passes both `suppressed` and `keyed(pv, version)`.

---

### 6. What Is Fine

* **`app/passages.py` and `sitedense.py` deduplication:** Moving `passages_of` and `text_key` into [passages.py](passages.py) and delegating from `sitedense.py` and `dense_build.py` cleanly prevents drift between offline evaluation and live dense retrieval.
* **Normal vector-to-page matching and atomic writes:** For matching code/recipes, `DenseIndex` verifies `z['key'] == page_key(articles)` and validates slugs before serving; `routes.py` + `hybrid.py` load a generation's own `vectors.npz` when present and safely degrade to BM25F if missing/mismatched; `build_vectors()` deduplicates identical passage texts cleanly and writes via `os.replace`.
* **Content-addressed snapshot upload and hash verification:** Uploading `objects/<wdigest>` with read-back verification before updating `current.json` ([blob_provider.py](blob_provider.py#L326-L333)) and validating the digest format and SHA-256 on download ([reconcile.py](reconcile.py#L195-L205)) are solid.
* **`WL.keyed()` formatting:** [warehouse_load.py](warehouse_load.py#L924-L930) cleanly preserves `varchar(64)` bounds while keeping the ` s<version>` tag intact and leaving version 0 unchanged.
* **Active-page child cleanup for the 7 listed tables in `without_redacted`:** Keeping a blanked `stage.page` row so `APPLY` deletes `page_tag`, `section`, `link`, `passage`, `citation`, `citation_locator`, and `note_source` works cleanly *when the redacted page is still present in `stage.page`* (aside from `bib.work*` and retired pages noted above).
* **Live-site redaction trigger on `'current'`:** Keying `_warehouse()` by `(digest, site_mod.floor()[0])` and calling it on `'current'` ([reconcile.py](reconcile.py#L79), [L197](reconcile.py#L197)) properly re-triggers a load when the blob suppression floor rises before a new commit is published (provided defects 2.2 and 2.3 are fixed).
