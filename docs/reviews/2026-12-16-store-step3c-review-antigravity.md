# Review of store step 3c (deploy gate and startup): Antigravity

Reviewer: Antigravity CLI 1.5.32 (Google; Gemini 4 Neon), `--sandbox --effort high`, reading only an isolated folder with
`startup.py`, `builder.py`, `site.py`, the head of `manifest.py`, the tests, the diff of `routes.py`, `crawlers.py` and the
workflow, and design sections 9.3-9.4. Date: 2026-12-16. Response, all in the same PR (#356):

- 1: App Service's warm-up probe `/robots933456.txt` answers 200 while unavailable, so a long rebuild is not killed.
- 2: a cross-process flock (in the local temporary directory) serializes rebuilds; the builder inherits the locked
  descriptor, so an orphaned builder of a restarted worker still holds it, and the next worker first loads what another
  process finished. The builder runs with a timeout. `--preload` is not used (App Service's default command; noted in
  the module); the thread starts in the worker.
- 3: a kill by signal (-9/137) is a memory failure: recorded for the content state and build identity, not retried,
  also after a restart.
- 4: rebuilds go to the container's local temporary directory, not the package directory (which may be read-only) or
  the /home share; the shipped generation is never modified.
- 5.1: `_digest_tree` skips every path with a dot-directory part. 5.2: the deploy prunes only `tools/` and `.git`, both
  outside the identities. 5.3: neither `load.py` nor `dense_build.py` reads the old cache files (checked).
- 6: static files are served while unavailable; `/mcp/...` gets JSON.
- 7: retries run without `--cache`; any error reading a generation at startup counts as a refusal, not a crash.
- 8: the hook uses `site()`; status distinguishes `rebuilding` from `failed` (no `Retry-After`, a different message);
  `/api/version` reports it. The torn read across activation on `/api/version` is accepted (a diagnostic endpoint).
- 9: the builder's output is inherited, not captured: it reaches the log live.
- Test gaps: an end-to-end subprocess test as on App Service with no generation (503, background build, then 200 with
  the sitemap and llms.txt); a generation finished by another process; refusal after a build; kills, timeouts and
  corrupt records; probe, static, `/mcp` and failed-state responses; `startup.state` restored between tests.

The review follows verbatim (links point into the review folder).

---

# Review: Step 3c Startup & Deploy Change

Files reviewed: [changes.diff](review-folder/changes.diff), [startup.py](review-folder/startup.py), [test_startup.py](review-folder/test_startup.py), [builder.py](review-folder/builder.py), [site.py](review-folder/site.py), [manifest-head.py](review-folder/manifest-head.py), [design-9.3-9.4.md](review-folder/design-9.3-9.4.md).

---

## Real Defects

### 1. Azure App Service startup probe (`/robots933456.txt`) gets 503 → container kill/restart loop
- **Location:** [startup.py](review-folder/startup.py#L34), [startup.py](review-folder/startup.py#L153-L162)
- **Severity:** High (can prevent recovery and take `/api/version` down)
- **Failure scenario:** When an Azure App Service Linux container starts, the platform probes `GET /robots933456.txt` and expects an HTTP status `< 500` within `WEBSITES_CONTAINER_START_TIME_LIMIT` (default 230 s) before marking the container started. Because `ALWAYS_SERVED = ('/api/version',)` only exempts `/api/version`, `/robots933456.txt` receives `503`. If the shipped generation is refused and the background rebuild takes longer than 230 s (builder limit is 1800 s) or stops permanently on a resource failure (exit 70/71), App Service treats startup as failed, kills the container mid-build, and restarts it in a loop—neither the rebuild completes nor are the 503 page and `/api/version` reachable. The same restart loop happens if App Service Health Check is configured on `/` or any path other than `/api/version`.
- **Fix:** Short-circuit `/robots933456.txt` in `unavailable_response()` with a `< 500` response (e.g. `return '', 204` or `404` directly, without invoking error handlers or templates). Ensure any App Service Health Check targets `/api/version`.

---

### 2. In-process lock + untracked builder subprocess → orphaned builders, concurrent builders wiping each other's `.tmp-*`, OOM crash loop, and `--preload` deadlock
- **Location:** [startup.py](review-folder/startup.py#L38), [startup.py](review-folder/startup.py#L100-L115), [startup.py](review-folder/startup.py#L129-L140), [changes.diff](review-folder/changes.diff#L87-L89) (interacting with [builder.py](review-folder/builder.py#L195-L199), [builder.py](review-folder/builder.py#L223))
- **Severity:** High (production outage / OOM crash loop / permanent 503)
- **Failure scenarios:**
  1. **Worker restart leaves an orphan builder and spawns a second builder:** `start_background_rebuild` runs `subprocess.run()` in a `daemon=True` thread with no `SIGTERM`/`atexit` child cleanup and no parent-death signal. If gunicorn restarts the worker (timeout, `SIGHUP`, `SIGTERM`, `--max-requests`, or OOM), the worker exits while `builder.py` stays alive as an orphan consuming up to 850 MB. The replacement worker imports `app.routes`, sees `.generation` still refused, acquires its own fresh `threading.Lock()`, and launches a **second** `builder.py`.
  2. **Builder #2 deletes Builder #1's live work:** `builder.py` explicitly relies on step 3c for single-writer exclusion ([builder.py](review-folder/builder.py#L23-L24)). On startup, Builder #2 calls `_remove_leftovers(out)` ([builder.py](review-folder/builder.py#L223)), which `shutil.rmtree`s **every** `.generation.tmp-*` directory—deleting Builder #1's active build directory mid-run. Simultaneously, two 850 MB builders + the gunicorn worker exceed B1's 1.75 GB RAM, causing kernel OOM kills and another worker restart.
  3. **Shared `/home` collisions:** Because `WEBSITE_SITE_NAME` is set container-wide on App Service, any one-off SSH/Kudu command that imports `app` (or a second instance sharing `/home` during a deployment overlap/slot swap) also executes `startup.initial()` at import time and spawns a competing `builder.py` against the same `/home/site/wwwroot/app/content/.generation`.
  4. **Gunicorn `--preload` leaves the worker permanently stuck at 503:** Because `startup.initial()` runs at import time of `app/routes.py`, under `--preload` the `generation-rebuild` thread starts in the master before `fork()`. `fork()` drops background threads in the worker (and leaves `_lock` locked if held during `fork()`). The master's thread activates `Site` in the master process, while the worker's `_current` stays `None` forever.
  5. **No subprocess timeout:** `subprocess.run(cmd, ...)` has no `timeout=`, so a wedged builder (e.g. hung on `/home` SMB I/O or a dead watchdog) blocks `_lock` forever.
- **Fix:**
  - Use a cross-process lock (`fcntl.flock` on a local file such as `/tmp/omnipedia-builder.lock`—not on the `/home` SMB mount where `flock` can be unreliable) before launching `builder.py`.
  - Track the child via `subprocess.Popen` (with a hard timeout of `builder.DEFAULT_TIME_LIMIT_S + 60`), terminate/kill it on worker `SIGTERM`/`atexit`, and have `builder.py` itself set Linux `PR_SET_PDEATHSIG(SIGTERM)` when given `--parent-pid` (do not use `preexec_fn` in a multithreaded process).
  - Do not spawn threads/subprocesses during `import app.routes`: kick off background recovery from a gunicorn `post_fork` hook (or lazily on the first request in `unavailable_response()`), which eliminates both the `--preload` bug and accidental rebuilds from SSH/CLI imports.

---

### 3. Kernel OOM-kill (`SIGKILL` / `-9`) of `builder.py` bypasses resource-failure protection and retries 3x
- **Location:** [startup.py](review-folder/startup.py#L72-L81), [startup.py](review-folder/startup.py#L100-L115) (interacting with [builder.py](review-folder/builder.py#L55), [builder.py](review-folder/builder.py#L92), [builder.py](review-folder/builder.py#L142-L158))
- **Severity:** High (memory exhaustion / repeated OOM kills on 1.75 GB B1)
- **Failure scenario:** `startup.py` invokes `builder.py` without `--budget-mb`, using the default 850 MB budget, while `builder.py` sets `oom_score_adj = 1000` so the kernel kills it first under container memory pressure. On a 1.75 GB B1 container (OS + gunicorn master + Flask worker + any concurrent startup work such as `warehouse_load` + builder watchdog 0.25 s polling overshoot—or even tighter if `rebuild()` is ever called while a previous `Site` is still resident), total RSS can hit 1.75 GB before the watchdog fires exit 70. The kernel kills `builder.py` with `SIGKILL` (`returncode == -9`): `Guard.fail()` never runs, no `.generation.failed.json` is written, and `startup.py:110` only stops retrying on `(70, 71, 72)`. `startup.py` immediately retries twice more (3 OOM events back-to-back), risking OOM-killing the worker itself—and on restart, with no `.failed.json`, it repeats the 3-attempt OOM loop.
- **Fix:**
  - Treat `r.returncode in (-signal.SIGKILL, 137)` as a non-retryable memory failure in `startup.py:110`, and write `.generation.failed.json` from `startup.py` for `(content_state, build_identity)` so restarts do not repeat it.
  - Pass an explicit `--budget-mb` sized for B1 minus the worker's current RSS (or configurable via env var) so the watchdog exits with 70 reliably below the 1.75 GB container ceiling.

---

### 4. Mutating `app/content/.generation` in place breaks on read-only deploys (`WEBSITE_RUN_FROM_PACKAGE=1`) and risks SMB/CIFS rename failures on `/home`
- **Location:** [startup.py](review-folder/startup.py#L33), [startup.py](review-folder/startup.py#L100) (interacting with [builder.py](review-folder/builder.py#L184-L192), [builder.py](review-folder/builder.py#L253-L262))
- **Severity:** High (if `WEBSITE_RUN_FROM_PACKAGE=1` is enabled) / Medium (on writable `/home` SMB)
- **Failure scenarios:**
  1. If `WEBSITE_RUN_FROM_PACKAGE=1` is set on App Service, `/home/site/wwwroot` is mounted read-only. If the shipped generation is ever refused, `builder.py` fails on `tmp.mkdir()` with `EROFS`, fails to write `.failed.json`, retries twice, and leaves the site stuck at 503 permanently.
  2. When `/home/site/wwwroot` is writable on Azure Files (SMB/CIFS), `builder.py`'s `_rename()` only retries `PermissionError` when `os.name == 'nt'` ([builder.py](review-folder/builder.py#L190)). On a Linux SMB mount, directory renames (`out -> old`, `tmp -> out`) can fail with `PermissionError`/`EBUSY`, and a container/worker kill between lines 255 and 257 leaves `.generation` absent altogether.
- **Fix:** Keep the shipped generation read-only and write background-rebuilt generations to a writable local container directory (e.g. `/tmp/omnipedia-generation`)—or fall back to `/tmp` whenever `generation.parent` is not writable. (Note: if `/tmp` is used, also pass `--cache <shipped_generation>` only on attempt 0; see defect #7.)

---

### 5. Build-identity / content-state mismatch hazards between CI and App Service
- **Location:** [manifest-head.py](review-folder/manifest-head.py#L36-L46), [manifest-head.py](review-folder/manifest-head.py#L71-L80), [changes.diff](review-folder/changes.diff#L24-L25), [changes.diff](review-folder/changes.diff#L35-L50)
- **Severity:** Medium (causes every deploy to refuse the shipped generation and boot into 503 + background rebuild)
- **Failure scenarios:**
  1. **Hidden subdirectories under `app/` are hashed ([manifest-head.py](review-folder/manifest-head.py#L77)):** `_digest_tree` checks `p.name.startswith('.')`, which only skips hidden files—not non-dot files inside dot-directories (e.g. `app/.cache/...`, `app/.mypy_cache/...`). Any dot-directory created under `app/` on either CI or App Service breaks `build_identity`.
  2. **Post-builder cleanup / packaging in the deploy workflow (outside this diff):** [changes.diff](review-folder/changes.diff#L25) mentions removing `tools/` and `.git/` after the build step. Removing those two is safe, but if the subsequent step strips `docs/` (`manifest-head.py:36` hashes `docs/review-ledger.tsv` and `docs/review-passes.tsv` into `content_state`), modifies `requirements.txt`, or omits dot-directories (`app/content/.generation`, `app/content/.dense`) during zip/upload, every deploy will mismatch and refuse the shipped generation. Likewise, if a deploy method ever leaves deleted files behind under `/home/site/wwwroot/app/`, `build_identity` will mismatch.
  3. **Removed `render_cache.build()` before `load.py` and `dense_build.py` ([changes.diff](review-folder/changes.diff#L37-L46)):** Previously `render_cache.build()` produced `app/content/.render-cache.json.gz` and `.search-cache.pickle.gz` *before* `tools/db/load.py` and `tools/search/dense_build.py` ran. Now `builder.py` runs *after* them and writes inside `app/content/.generation/`. Verify neither `load.py` nor `dense_build.py` reads the old cache paths—otherwise `dense_build.py`'s `|| { ... rm -rf app/content/.dense; }` silently drops hybrid search on every deploy.
- **Fix:** Change `p.name.startswith('.')` to `any(part.startswith('.') for part in p.relative_to(base).parts)` in `_digest_tree`. In the deploy workflow, run `builder.py` *after* any tree pruning (keeping only `git rev-parse HEAD` saved beforehand), or verify the deploy package itself with `build_site(generation=..., strict=True)` as the final CI gate step.

---

### 6. 503 page breaks its own `/static/` assets, and `/mcp/*` subpaths get HTML instead of JSON
- **Location:** [startup.py](review-folder/startup.py#L34), [startup.py](review-folder/startup.py#L153-L162)
- **Severity:** Medium
- **Failure scenario:** Flask executes `@app.before_request` hooks for static files as well. When a browser loads a page during unavailable mode, `unavailable_response()` renders `error.html`, which requests CSS/favicon/assets under `/static/`. Those requests also hit `unavailable_response()` and receive `503` with HTML (`error.html`), rendering the 503 page unstyled. In addition, line 158 checks `request.path == '/mcp'` only, so `/mcp/` or `/mcp/...` subpaths receive HTML rather than JSON.
- **Fix:** Allow `request.path.startswith('/static/')` (or `request.endpoint == 'static'`) in `unavailable_response()`, and check `request.path == '/mcp' or request.path.startswith('/mcp/')` for the JSON 503 branch.

---

### 7. Corrupt existing `.generation` poisons every retry via `--cache`, and unwrapped load errors crash at import time
- **Location:** [startup.py](review-folder/startup.py#L51-L56), [startup.py](review-folder/startup.py#L100-L115) (and [builder.py](review-folder/builder.py#L173-L181))
- **Severity:** Medium
- **Failure scenarios:**
  1. `startup.py:100` passes `--cache str(generation)` on every attempt. If `generation.json` is intact and matches `build_identity` (so `builder.reusable()` returns `render-cache.json.gz`), but `render-cache.json.gz` is corrupt/truncated and `Wiki(cache=...)` fails on it, all 3 retry attempts hit the exact same corrupt cache and fail instead of rebuilding cleanly.
  2. `initial()` catches only `refused` (`GenerationRefused`), whereas `rebuild()` at line 118 catches `Exception`. If `build_site(generation=..., strict=True)` lets a corrupt-file or SMB I/O error (`gzip.BadGzipFile`, `EOFError`, `pickle.UnpicklingError`, `OSError`) escape unwrapped instead of raising `GenerationRefused`, `import app.routes` crashes gunicorn completely (HTTP 502) instead of serving 503 and rebuilding. (Cannot verify `build_site` internals from this folder.)
- **Fix:** Omit `--cache` on retries (`attempt > 0`), and verify `build_site(..., strict=True)` wraps all generation-read/deserialize errors in `GenerationRefused`.

---

### 8. Hooks ordering, torn read on `/api/version`, and opaque `unavailable` status
- **Location:** [site.py](review-folder/site.py#L150-L164), [startup.py](review-folder/startup.py#L63), [startup.py](review-folder/startup.py#L93-L120), [startup.py](review-folder/startup.py#L153-L162), [changes.diff](review-folder/changes.diff#L85-L89)
- **Severity:** Low–Medium
- **Failure scenarios:**
  1. **Torn read across `None -> Site` activation:** `capture()` sets `request.environ[ENVIRON_KEY] = None`, but `site()` treats `s is None` as uncaptured and re-reads `_current` ([site.py](review-folder/site.py#L155-L157)), while `unavailable_response()` checks `current()` instead of `site()`. If `activate(new)` runs between `/api/version` reading `site()` and `@app.after_request` reading `site()`, the JSON payload reports `generation: null` while `X-Content-Generation` reports `new.generation`.
  2. **Audit items outside this folder:** `unavailable_response` is registered at line 208 of `app/routes.py` ([changes.diff](review-folder/changes.diff#L88)). Any `before_request` hook registered earlier (in `app/__init__.py` or lines 1–204 of `routes.py`), or any module imported after `routes.py` (such as `app/warehouse_load.py` noted in [changes.diff](review-folder/changes.diff#L24)), will crash if it calls `site()` while `None`.
  3. **No HTTP visibility into permanent failure vs active rebuild:** `startup.state['status']` is `'unavailable'` both while the builder is running and after it has permanently given up, and `/api/version` is not updated to expose `startup.state`. Operators cannot distinguish "rebuilding" from "stuck permanently" via HTTP, and callers still receive `"Starting up"` with `Retry-After: 120` indefinitely.
- **Fix:** Use `if ENVIRON_KEY not in env:` in `site.py` and check `site() is not None` in `unavailable_response()`. Distinguish `'rebuilding'` vs `'failed'` in `startup.state['status']` and include `startup.state` in `/api/version`.

---

### 9. `capture_output=True` buffers unbounded builder output in worker RAM and suppresses live logs
- **Location:** [startup.py](review-folder/startup.py#L105), [startup.py](review-folder/startup.py#L109)
- **Severity:** Low
- **Failure scenario:** `subprocess.run(..., capture_output=True)` holds all builder stdout/stderr in the worker's memory until `builder.py` exits (up to 30 min), giving zero live visibility in App Service log streams during a slow/failing build and adding memory pressure if a failing build logs heavily.
- **Fix:** Stream `builder.py`'s stderr directly to `sys.stderr` (or write to a bounded buffer / temp file) rather than unboundedly buffering in memory.

---

## Test Gaps ([test_startup.py](review-folder/test_startup.py))

1. **Import-time `site() is None` is never tested ([test_startup.py](review-folder/test_startup.py#L16-L19), [test_startup.py](review-folder/test_startup.py#L137-L159)):** `from app import app` runs without `WEBSITE_SITE_NAME`, so `S._current` is already built during import; `Unavailable` only sets `S._current = None` afterward. Add a subprocess test that imports `app` with `WEBSITE_SITE_NAME=test` and a missing `OMNIPEDIA_GENERATION` to prove no module (`routes.py`, `crawlers.py`, `warehouse_load.py`, etc.) crashes at import time when `site()` is `None`, and that `/sitemap.xml` and `/llms.txt` work after subsequent activation.
2. **`start_background_rebuild()` is completely untested ([test_startup.py](review-folder/test_startup.py#L54-L79)):** Every `Initial` test injects `start_rebuild=c.start_rebuild`. The background thread, lock deduplication, exception handler ([startup.py](review-folder/startup.py#L135-L137)), and live 503 → 200 transition are never exercised.
3. **No real `builder.py` + `build_site(strict=True)` integration test ([test_startup.py](review-folder/test_startup.py#L81-L135)):** All `Rebuild` tests mock `run`, `build_site`, and `identities`. The real `identities` computation (`from app import manifest`, `from app.routes import SLUG_ALIASES`), `.commit` reading, subprocess invocation, and strict load of the built generation are never tested end-to-end.
4. **Rebuilt-generation-refused path untested ([startup.py](review-folder/startup.py#L118-L121)):** `Calls.__init__` even has an unused `refuse_after=None` argument ([test_startup.py](review-folder/test_startup.py#L33)). Add a test where `builder.py` exits 0 but `build_site(strict=True)` raises.
5. **Unavailable route coverage:** Add tests for `/robots933456.txt`, `/static/...`, `/mcp`, `/sitemap.xml`, `/llms.txt`, non-GET requests, and unknown 404 paths while `S._current is None`.
6. **`failed_before` / resource failures & test isolation:** Cover `EXIT_TIME`, `build_identity` mismatch, corrupt `.failed.json`, and `SIGKILL` (`-9`). Restore `startup.state` in `setUp`/`tearDown` so tests do not leak global state into each other.

---

## What Is Fine

- **Process separation of build and load ([startup.py](review-folder/startup.py#L105), [startup.py](review-folder/startup.py#L117)):** `builder.py` exits completely before `build_site(generation=..., strict=True)` loads the generation into the worker, so builder memory and loaded `Site` memory do not overlap during initial recovery.
- **Post-swap memory release ([startup.py](review-folder/startup.py#L143-L150)):** `gc.collect()` followed by best-effort `libc.so.6` `malloc_trim(0)` handles reference cycles and safely no-ops off glibc.
- **Immutable `Site`, atomic `activate()`, and thread-safe `memo()` ([site.py](review-folder/site.py#L86-L144)):** `Site` immutability, single-reference swap, and `RLock`-guarded `memo()` (preventing races on lazy `sitemap`/`llms` computation after activation) are solid.
- **`crawlers.py` import guard ([changes.diff](review-folder/changes.diff#L61-L72)):** Guarding the two import-time `site().memo(...)` calls with `if site() is not None:` cleanly avoids import crashes while preserving eager precomputation when the shipped generation loads.
- **CRLF, permissions, `__pycache__`, and Oryx root files ([manifest-head.py](review-folder/manifest-head.py#L43-L56), [manifest-head.py](review-folder/manifest-head.py#L71-L80)):** File permissions and mtimes are not hashed, text files normalize CRLF→LF (and both CI and App Service are Linux), `__pycache__` is skipped (so deleting it after `builder.py` at [changes.diff](review-folder/changes.diff#L50) does not affect `build_identity`), and Oryx's `antenv`/`oryx-manifest.toml` live at the repo root outside `app/`.
- **CI ordering of `dense_build.py` before `builder.py` ([changes.diff](review-folder/changes.diff#L42-L46)):** Running `dense_build.py` (and removing `.dense` on failure) before `builder.py` keeps `DENSE_MODEL` identical between CI and App Service.
- **Local vs App Service branching ([startup.py](review-folder/startup.py#L45-L65)):** Gating on `WEBSITE_SITE_NAME` cleanly keeps in-process builds for local development while preventing in-worker builds on App Service.
- **Watchdog resource/compatibility non-retry logic ([startup.py](review-folder/startup.py#L72-L94), [startup.py](review-folder/startup.py#L110-L112)):** Recording and honoring exit 70/71 per `(content_state, build_identity)` and not retrying exit 72 work as designed (once `SIGKILL` is also handled per defect #3).
