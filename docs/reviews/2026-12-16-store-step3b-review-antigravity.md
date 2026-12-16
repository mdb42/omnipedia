# Review of store step 3b (the builder program): Antigravity

Reviewer: Antigravity CLI 1.5.32 (Google; Gemini 4 Neon), `--sandbox --effort high`, reading only an isolated folder with
`builder.py`, `routes.py` and its diff, `render_cache.py`, `manifest.py`, `test_builder.py` and design section 9.
Date: 2026-12-16. Response, all in the same PR (#355):

- 1 (commit window): the watchdog and the commit share a lock (`Guard`): a failure cannot interrupt the replacement,
  a failed rename restores the old directory, and leftovers of crashed runs are removed first (one builder per OUT;
  the caller's lock is step 3c). The torn-read case is answered by the server reading a generation once, at startup;
  the reviewer's pointer to immutable generation directories is adopted for step 3c, when a generation is read
  while another is written.
- 2, 6: `read_meta` validates the record; the server decides before it touches any cache.
- 3: a previous generation lends rendered pages only to the same build identity; the server ignores a generation built
  by other code (it never stamps new identities on old artifacts).
- 4, 5: the failure record carries the content state and build identity; OUT is resolved once; the record is written
  atomically; the message goes to the descriptor, not `sys.stderr`.
- 7: `build_site(strict=True)` raises `GenerationRefused` instead of building in the worker (for step 3c's startup).
- 8: the temporary directory is removed on any exception; leftovers are pruned at the start.
- 9: the manifest is taken again after the build; a change abandons the run (exit 73).
- 10: the builder warns when the memory budget cannot be enforced; the watchdog is stopped and joined in `finally`.
  (Found while fixing: the watchdog's `_stop` attribute shadowed `threading.Thread._stop`, which `join` calls.)
- 11: `slug_aliases` accepts an annotated assignment and raises if the name is missing.
- 12: render-cache writing is billed to `pages_s`.
- Test gaps 1-4: a real in-place rebuild in a subprocess (no site or Flask imported, leftovers cleared, failure record
  removed); refusal tests for unreadable, other-code and other-content generations; the identity rule for `--cache`;
  the commit guard. Gap 5 (the CLI's printed JSON) not added.

The review follows verbatim (links point into the review folder).

---

## Findings

### High Severity

#### 1. Non-atomic directory replacement with missing-directory, torn-read, and watchdog-kill windows
- **Where:** [builder.py](review-folder/builder.py#L174-L179), [builder.py](review-folder/builder.py#L202-L208)
- **Concrete failure scenarios:**
  1. **Watchdog kills mid-swap or post-swap:** `dog.stop()` runs in `main()` *after* `build()` returns and never calls `dog.join()`. If the watchdog fires between `out.rename(old)` (L176) and `tmp.rename(out)` (L177), `os._exit()` leaves `OUT` deleted (moved to `OUT.old-<pid>`), destroying the previous valid generation. If it fires right after L177 (or has already entered `_fail()` before `dog.stop()` sets the event), `OUT` is replaced with the new generation while the process writes `OUT.failed.json` and exits 70/71.
  2. **Reader sees missing `OUT` or torn generation:** Between L176 and L177, `OUT` does not exist; a server calling `build_site(generation=OUT)` gets `FileNotFoundError` and falls back to an in-process rebuild. Even without hitting the gap, `routes.py` opens four files in sequence (`generation.json`, `RENDER`, `SEARCH`, `BIBPARSE`), so an in-place swap lets it read `generation.json` from generation N and caches from generation N+1.
  3. **No rollback on rename failure & PID-reuse collision:** If `tmp.rename(out)` fails after `out.rename(old)` (e.g., concurrent builder or permission error), `old` is never restored. Unlike `tmp` (cleaned at L153), `old` is never cleaned before L176; in containers with fast PID reuse, a leftover `OUT.old-<pid>` from a crashed run makes `out.rename(old)` fail with `ENOTEMPTY` / `FileExistsError`.
  4. **Windows locking:** If any process holds an open handle inside `OUT`, `out.rename(old)` fails with `PermissionError`, and `shutil.rmtree(old, ignore_errors=True)` silently leaks `old` on locked files.
- **Fix:**
  - Prefer immutable generation directories (e.g., `generations/<id>-<pid>/`) switched by an atomic pointer file (`os.replace(tmp_ptr, current.json)`) or atomic symlink swap (`os.replace(tmp_link, current)` on Linux). Readers resolve the pointer once and read a single immutable directory.
  - Stop and `join()` the watchdog (or acquire a shared lock + `committed` flag checked by `_fail`) *before* committing. If keeping directory rename temporarily, clean `old` first and restore `old.rename(out)` in an `except` block if `tmp.rename(out)` fails.

#### 2. Rejected generation (`meta is None`) still loads its cache files into the server
- **Where:** [routes.py](review-folder/routes.py#L134-L139), [routes.py](review-folder/routes.py#L146-L157)
- **Concrete failure scenario:** `cache, search_cache, parse_cache` are reassigned to `gen / RENDER`, `gen / SEARCH`, `gen / BIBPARSE` on L136 *before* `meta = builder.read_meta(gen)` is checked on L138. If `generation.json` is missing, corrupt, or has an incompatible `format` (e.g. `format: 2`), `routes.py` prints `"not a readable generation; building from the working tree"` and then **still passes the rejected generation's cache paths** to `Wiki`, `SearchIndex` (which calls `pickle.load` in [render_cache.py](review-folder/render_cache.py#L157)), and `bib.build`. This bypasses the `FORMAT` check entirely.
- **Fix:** Only assign `cache, search_cache, parse_cache` from `gen` when `meta is not None`; when `meta is None`, explicitly set them to `None` (or raise, depending on whether strict loading is requested).

#### 3. Stale artifacts are silently reused across `build_identity` changes (cache laundering)
- **Where:** [builder.py](review-folder/builder.py#L158), [routes.py](review-folder/routes.py#L136-L169), [routes.py](review-folder/routes.py#L186-L188), vs [design-section9.md](review-folder/design-section9.md#L53-L59)
- **Concrete failure scenarios:**
  1. **In `builder.py --cache PREV`:** `manifest.build_identity()` ([manifest.py](review-folder/manifest.py#L43-L45), [L139-L144](review-folder/manifest.py#L139-L144)) hashes everything under `app/` (minus `content`/`static`) plus `requirements.txt`, whereas `render_cache.renderer_version()` ([render_cache.py](review-folder/render_cache.py#L54-L60)) hashes only four files (`wiki.py`, `static_media.py`, `render_cache.py`, `MANIFEST`) and `markdown.__version__`. Because `builder.py` L158 passes `Path(cache) / RENDER` without checking `read_meta(cache)['build_identity'] == M.build_identity()`, a change to any other module under `app/` or to a rendering/sanitizing dependency in `requirements.txt` will reuse `PREV`'s stale HTML and stamp it with the **new** `build_identity` in `OUT/generation.json`.
  2. **In `routes.py`:** `build_site(generation=...)` loads all three caches *before* checking `meta['build_identity'] != manifest.build_identity()` at L166. When `build_identity` differs in a way `renderer_version()` or `search_key()` ([render_cache.py](review-folder/render_cache.py#L143-L150)) doesn't hash, stale artifacts are silently loaded, the warning falsely claims `"unmatched parts were rebuilt here"`, and L187 stamps the returned `Site` with the *new* `build_identity`.
  - This directly contradicts [design-section9.md](review-folder/design-section9.md#L53-L59) ("One conservative build digest ... Any change to any of them is a new build identity ... so a parser change can never reuse an old extraction").
- **Fix:** In `builder.py`, read `prev_meta = read_meta(cache)` and only pass `Path(cache) / RENDER` to `Wiki` when `prev_meta` is valid and `prev_meta.get('build_identity') == M.build_identity()` (or key `render_cache` by `build_identity()`). In `routes.py`, check `meta['build_identity']` *before* deciding whether to trust the generation's caches, and if an older build's generation is intentionally served (section 9.3/9.4), record `meta['build_identity']` honestly rather than stamping the new code's identity onto old artifacts.

---

### Medium Severity

#### 4. `OUT.failed.json` omits `content_state` and `build_identity` (contradicts section 9.1)
- **Where:** [builder.py](review-folder/builder.py#L118-L126) vs [design-section9.md](review-folder/design-section9.md#L23-L24)
- **Concrete failure scenario:** Section 9.1 (and `builder.py`'s own docstring at L15-L17) requires that a resource failure is *"not retried for the same content state and build identity"*. `_fail()` writes only `{'format', 'reason', 'exit_code', 'detail', 'at'}` — neither `content_state` nor `build_identity` is recorded. A caller reading `OUT.failed.json` cannot tell whether the content or code has changed since the failure.
- **Fix:** Compute `build_identity` before starting the watchdog and populate `content_state` into a shared dict as soon as `build_manifest()` finishes (L147), then include both fields (with `content_state: None` if failure occurred during manifest building) in `OUT.failed.json`.

#### 5. `_fail()` breaks on trailing slashes, missing parent directories, and `sys.stderr` lock contention
- **Where:** [builder.py](review-folder/builder.py#L118-L126), [builder.py](review-folder/builder.py#L145-L154), [builder.py](review-folder/builder.py#L179), [builder.py](review-folder/builder.py#L202)
- **Concrete failure scenarios:**
  1. **Trailing slash mismatch:** `main()` L202 passes raw string `args.out` to `_fail()`, whereas `build()` L145 normalizes `out = Path(out)`. If invoked as `python app/builder.py /cache/gen/`, `_fail()` writes `/cache/gen/.failed.json` (inside `gen/`, or fails silently with `FileNotFoundError` if `gen/` doesn't exist), while a later successful `build()` unlinks `/cache/gen.failed.json` (beside `gen`). Also `out = Path('.')` crashes `out.with_name(...)` at L152 with `ValueError`.
  2. **Missing parent dir:** `dog.start()` runs before `tmp.mkdir(parents=True)` (L154). If the watchdog fires during `build_manifest()` (L147) and `out.parent` doesn't exist yet, `_fail()` hits `FileNotFoundError`, swallows it at L123, and exits 70/71 with no `.failed.json`.
  3. **Stderr lock / non-atomic write:** `_fail()` calls `print(..., file=sys.stderr, flush=True)`. If the main thread holds `sys.stderr`'s internal lock (e.g., blocked writing to a full stderr pipe or printing a warning), `_fail()` blocks instead of exiting immediately. Writing `.failed.json` via `write_text` is also non-atomic.
- **Fix:** Normalize `out = Path(out).resolve()` once in `main()` and `build()`, derive the failure path as `out.with_name(out.name + '.failed.json')`, create `out.parent.mkdir(parents=True, exist_ok=True)` before `dog.start()`, write `.failed.json` via temp file + `os.replace`, and emit the stderr message via `os.write(2, ...)` before `os._exit(code)`.

#### 6. Malformed `generation.json` crashes `read_meta()` and `build_site()`
- **Where:** [builder.py](review-folder/builder.py#L183-L189), [routes.py](review-folder/routes.py#L165-L169)
- **Concrete failure scenarios:**
  1. If `generation.json` contains valid non-object JSON (e.g., `null` or `[]`), `meta.get('format')` at `builder.py` L189 raises `AttributeError`, which is not caught by `except (OSError, ValueError)`.
  2. If `generation.json` has `{"format": 1}` but is missing `'content_state'` or `'build_identity'` (or either is `None`/non-string), `routes.py` L166-L168 crashes with `KeyError` or `TypeError: 'NoneType' object is not subscriptable` instead of treating the generation as unreadable.
- **Fix:** In `read_meta()`, validate `isinstance(meta, dict)`, `meta.get('format') == FORMAT`, and that `content_state` and `build_identity` are non-empty strings (returning `None` otherwise).

#### 7. `routes.build_site(generation=...)` silently falls back to in-process rebuilding (contradicts section 9.4)
- **Where:** [routes.py](review-folder/routes.py#L134-L172) vs [design-section9.md](review-folder/design-section9.md#L72-L76)
- **Concrete failure scenario:** If startup passes a `generation=` that is missing, unreadable, or stale (e.g., an older build's generation under section 9.4 level 3, or content changed since the build), `build_site()` silently re-renders unmatched pages and rebuilds the entire search index *inside the gunicorn worker*. On the 1.75 GB box (where a rebuild peaks ~700 MB), this reintroduces the exact OOM / startup timeout that the separate builder is meant to eliminate. Callers have no strict mode or error return to prevent it (only stderr logs).
- **Fix:** Add an explicit `strict=False` (or `allow_rebuild=False` when `generation` is given) parameter so startup callers can refuse an unreadable/mismatched generation instead of silently triggering a full in-process rebuild. (Severity is Medium today because startup wiring is in the next step, and becomes High as soon as startup calls `build_site(generation=...)`.)

#### 8. Orphaned `OUT.tmp-<pid>` directories on watchdog exit or build exception
- **Where:** [builder.py](review-folder/builder.py#L126), [builder.py](review-folder/builder.py#L152-L180)
- **Concrete failure scenario:** When the watchdog calls `os._exit(code)` or `build()` raises an exception after `tmp.mkdir()` (L154), `OUT.tmp-<pid>` (holding partial `.gz`/`.tmp` files) is left on disk. Subsequent runs have a different PID, so `shutil.rmtree(tmp)` at L153 never reclaims it. Repeated failures slowly fill disk space.
- **Fix:** Clean up `tmp` in an `except:` block for normal exceptions, and prune stale `f'{out.name}.tmp-*'` / `f'{out.name}.old-*'` directories whose PIDs are no longer running (or older than a threshold) at the start of `build()`.

#### 9. Working-tree TOCTOU drift between manifest and rendered artifacts
- **Where:** [builder.py](review-folder/builder.py#L147), [builder.py](review-folder/builder.py#L158-L173)
- **Concrete failure scenario:** `build_manifest()` hashes all pages at L147, then `Wiki()` re-reads all pages from the working tree at L158. If a Markdown file is edited, added, or deleted on disk during the build, `generation.json` stamps L147's `content_state` onto caches built from modified/mixed content.
- **Fix:** Recompute `M.content_state(M.build_manifest(...))` after `Wiki()` (and verify `len(wiki.articles) == len(manifest['pages'])`) before committing; abort/retry if the tree changed mid-build.

---

### Low Severity

#### 10. Memory watchdog and peak RSS are silently disabled on Windows / macOS, and in-process thread has GIL blind spots
- **Where:** [builder.py](review-folder/builder.py#L51-L74), [builder.py](review-folder/builder.py#L94-L113)
- **Concrete failure scenarios:**
  1. On Windows and macOS, `/proc/self/status` does not exist, so `rss_mb()` returns `None` and the memory budget is silently unenforced even when `--budget-mb` is passed. In `_peak_mb()` (L69-L74), the comment says `# Windows and macOS`, but `resource` does not exist on Windows (`ImportError`), so `peak_rss_mb` is always `None` on Windows.
  2. On Linux, because `Watchdog` is a Python thread inside the builder process polling every 0.25s, a GIL-holding C call or a sharp allocation spike within 250ms can exceed the container limit before the thread wakes up (this is inherent to the in-process thread specified by section 9.1, mitigated partly by `oom_score_adj=1000`, though worth keeping in mind when wiring the parent supervisor in the next step).
  3. In `main()` (L203-L205), `dog.stop()` is not in a `try/finally`; if `main(argv)` is ever called in-process and `build()` raises, the daemon thread keeps running and will later `os._exit(71)` the caller's process.
- **Fix:** Warn on stderr when `rss_mb()` returns `None` at startup (or read `GetProcessMemoryInfo` via `ctypes` on Windows), and wrap `build()` in `try: ... finally: dog.stop(); dog.join(timeout=1)` in `main()`.

#### 11. `slug_aliases()` silently returns `{}` if `SLUG_ALIASES` is annotated or moved
- **Where:** [builder.py](review-folder/builder.py#L129-L134)
- **Concrete failure scenario:** Adding a type annotation (`SLUG_ALIASES: dict[str, str] = ...`) turns the AST node into `ast.AnnAssign` instead of `ast.Assign`, causing `slug_aliases()` to silently return `{}` and silently diverge `content_state` between builder and server. (Caught by `test_aliases_match_the_sites` if tests are run, but fails silently at runtime.)
- **Fix:** Also match `ast.AnnAssign` where `getattr(node.target, 'id', None) == 'SLUG_ALIASES'`, and raise `RuntimeError` if `SLUG_ALIASES` is not found instead of returning `{}`.

#### 12. `timings['search_s']` includes `render_cache.write_pages()`
- **Where:** [builder.py](review-folder/builder.py#L159-L165)
- **Concrete failure scenario:** `t = time.perf_counter()` is reset before `render_cache.write_pages(wiki, tmp / RENDER)` (L162), so gzipping and writing the entire render cache is billed to `timings['search_s']` instead of `pages_s`, skewing step-0/telemetry measurements.
- **Fix:** Record `timings['pages_s']` after `write_pages()`, or track `write_pages_s` separately.

---

### Test Gaps (`test_builder.py`)

1. **`test_the_builder_does_not_load_the_site` never runs `build()` (High):** [test_builder.py](review-folder/test_builder.py#L137-L142) passes `["builder.py", "--help"]`, which exits in `argparse` before `build()` executes any of its imports (`app.bibliography`, `app.manifest`, `app.render_cache`, `app.search`, `app.wiki`). A transitive import of `app.routes` or `flask` from any of those modules would pass this test. **Fix:** Run an actual `build()` (e.g., with `--cache` against `self.gen` so it is fast) in the isolated subprocess, and assert `'app.routes' not in sys.modules`, `'flask' not in sys.modules`, and `not hasattr(sys.modules['app'], 'app')`.
2. **Replacing an existing `OUT` directory is completely untested (High):** `test_a_second_build_reuses_every_page` ([L60-L66](review-folder/test_builder.py#L60-L66)) writes to a brand-new `gen2`. The entire replacement path (`if out.exists(): out.rename(old)`, `shutil.rmtree(old)`, unlinking stale `.failed.json`) at [builder.py](review-folder/builder.py#L175-L179) has zero coverage. **Fix:** Add a test that rebuilds into an existing `OUT` (including `--cache OUT` in-place) after a `.failed.json` exists, verifying `OUT` is updated, no `.old-*`/`.tmp-*` directories remain, and `.failed.json` is removed.
3. **No negative/mismatch tests for `routes.build_site(generation=...)` (High):** [test_the_server_loads_it_without_building](review-folder/test_builder.py#L68-L82) only tests the happy path. Missing tests for: missing directory, `format: 999`, corrupt/non-dict/missing-key `generation.json`, and mismatched `content_state` or `build_identity`. These tests would have caught Findings #2, #3, and #6 immediately.
4. **No test for `build_identity` invalidating `--cache PREV`, nor for `BIBPARSE` cache usage (Medium):** There is no test verifying that a `build_identity` mismatch prevents `--cache PREV` from reusing stale HTML (Finding #3). Also `test_the_server_loads_it_without_building` checks `wiki.cache_hits` and `search_index.from_cache`, but never verifies `gen / BIBPARSE` was actually used, and its `fresh` baseline at L76 omits `parse_cache` (so it may still read the default `bib.PARSE_CACHE`).
5. **Untested CLI contract & shared fixture mutation (Low):** `--commit` and the stdout JSON printed by `main()` ([builder.py](review-folder/builder.py#L199-L208)) are never asserted. Also `test_over_budget_is_a_resource_failure_and_keeps_the_old_generation` ([L85-L92](review-folder/test_builder.py#L85-L92)) targets the shared `cls.gen` fixture; copying it to a per-test dir avoids cascading failures if that test breaks.

---

### What Is Fine

- **Bare `app` package stub ([builder.py](review-folder/builder.py#L35-L39)):** Registering a bare `types.ModuleType('app')` with `__path__` when invoked as `python app/builder.py` cleanly prevents `app/__init__.py` from loading the Flask app while letting `app.*` relative imports resolve.
- **Priority and OOM score adjustment ([builder.py](review-folder/builder.py#L77-L88)):** `lower_priority()` properly catches `OSError`/`AttributeError` on non-Linux or restricted containers, and raising `oom_score_adj` to `1000` works unprivileged on Linux.
- **`os._exit()` during the build phase ([builder.py](review-folder/builder.py#L154-L173)):** While `build()` is writing inside `OUT.tmp-<pid>`, an immediate `os._exit()` does not corrupt `OUT`, and both Linux and Windows release open file descriptors on process exit. (The hazard is limited to the commit window in Finding #1, leaked temp dirs in Finding #8, and the `sys.stderr` lock in Finding #5.)
- **Compatibility refusal in the builder ([builder.py](review-folder/builder.py#L148-L151)):** Checking `manifest['compatibility_version'] > M.SUPPORTED_COMPATIBILITY` before creating temp dirs or rendering and exiting with code `72` is clean and matches the spec.
- **Happy-path generation loading ([routes.py](review-folder/routes.py#L134-L189)):** When `generation` matches the working tree and `build_identity`, loading `RENDER`, `SEARCH`, and `BIBPARSE` reproduces the same `Site.generation`, `index_version`, HTML, and bibliography counts without re-rendering or re-indexing.
- **Watchdog threshold unit tests & alias parity test ([test_builder.py](review-folder/test_builder.py#L112-L135)):** Injecting `measure` and `interval` keeps the watchdog threshold tests fast and deterministic, and `test_aliases_match_the_sites` reliably checks AST-parsed aliases against `routes.SLUG_ALIASES`.
