# Review of store step 4, part 1 (the blob provider): Antigravity

Reviewer: Antigravity CLI 1.5.32 (Google; Gemini 4 Neon), `--sandbox --effort high`, reading only an isolated folder with
`blob_provider.py`, `reconcile.py`, `tree.py`, `startup.py`, `builder.py`, `publish.py`, `publish.yml`,
`deploy_needed.py`, the two test files, the diff of the other changed modules and design sections 7.1-7.2 and 11.
Date: 2026-12-16. Response, all in the same PR (#358):

- 1: the SAS URL is stripped and validated (https, a container path and a query) with messages that never show it;
  every transport error is re-raised as `OSError` naming only the method, blob and error kind, with no chained cause;
  rewritten history raises its own `HistoryRewritten`, so no other `ValueError` reaches the issue the job opens; a
  malformed store setting on an instance is logged and the deployed generation serves.
- 2: never backwards. The publisher writes the commit's first-parent depth into the pointer and the deploy writes its
  own to `app/content/.commit-depth`; a pointer behind the deployed commit, behind the last activated state, without
  a depth when the deploy has one, or with an older suppression version than the one serving is not built (`behind`).
- 3: the pointer names the manifest record by the sha256 of its bytes (`manifest_sha256`), which covers `files`;
  `manifest.for_tree` rebuilds the manifest of a materialized tree and compares pages (with uids and publication
  status), reviews, bibliography, compatibility and suppression.
- 4: one build lock (`startup.build_lock()`) for startup's recovery and reconciliation, taken before materializing.
- 5: not a defect for `enrichment.json` (it is in the `bibliography` digest, so in the content state). Reverts: records
  are now named by their hash, so a revert gets its own record with its own commit, dates and state version.
- 6: content-only changes keep deploying until part 2 (`SKIP_PUBLISHED_CONTENT = False`): the warehouse is loaded
  only by a deploy, and the staleness alert does not exist yet.
- 7: `is_ancestor` fetches `origin main` once when a commit is missing.
- 8: a 401 with the managed identity drops the cached token and retries once.
- 9: `materialize` removes its temporary directory on any failure; a tree whose build failed is deleted (materialized
  again next time); pruning runs before every build, under the lock, keeping the active and previous tree and
  generation, the state about to be built and the 20 newest failure records.
- 10: startup records a timeout of its own as a `time` failure (not retried); reconciliation checks the record before
  scheduling a retry.
- 11: tree paths must match a strict relative pattern (no backslash, drive, empty or dot parts, not `manifest.json`)
  and resolve inside the tree; digests must be 64 hex characters before any fetch.
- 12: an incompatible state is not downloaded again. 13: a content parse error is a refusal (exit 4, an issue).
  14: `DirStore` temp names are unique; its docstring no longer claims a lock.
- Tests added for each (managed identity token and 401 refresh against a fake endpoint, transport and malformed-URL
  errors, bad paths and digests, tampered records and tree files, reverts, `behind`, pruning, the timeout record).

The review as received:


## High Severity Defects

### 1. SAS token can leak into logs and a GitHub issue body on malformed `STORE_SAS_URL` or non-HTTP transport errors
* **Where:** [blob_provider.py](blob_provider.py#L98-L101), [blob_provider.py](blob_provider.py#L120-L132), [publish.py](publish.py#L99-L101), [publish.yml](publish.yml#L44-L58), [reconcile.py](reconcile.py#L139-L144)
* **Scenario:**
  1. `HttpStore._url` splices `/{name}` between `self.base` and `?{self.query}`. Because the resulting URL (`https://.../store/current.json?sv=...&sig=...`) no longer matches `secrets.STORE_SAS_URL` verbatim, **GitHub Actions' secret masker will not redact it**.
  2. `HttpStore.__init__` does not `.strip()` or validate `sas_url`, and `_request` only catches `urllib.error.HTTPError`:
     * If `STORE_SAS_URL` has a trailing newline or space (common when pasting into GitHub Secrets), `http.client.HTTPConnection.putrequest` raises `http.client.InvalidURL: URL can't contain control characters. '/store/current.json?sv=...&sig=...\n' ...`, dumping the unmasked SAS to stderr and Actions logs (and into `reconcile.state['detail']` if `STORE_SAS_URL` is used on an instance).
     * If `STORE_SAS_URL` is missing its scheme (e.g., `omnipediastorage0.blob.core.windows.net/store?sv=...`), `urllib.request.Request(self._url(name))` raises `ValueError: unknown url type: '://.../current.json?sv=...&sig=...'`. `publish.py:99` catches **any** `ValueError` (intended only for rewritten history), prints it to `publish.err`, and exits `3`. `publish.yml:48-57` then runs `gh issue create` with `$(tail -20 publish.err)`, **posting the unmasked SAS into a GitHub issue**.
* **Fix:**
  * In `HttpStore.__init__`, `.strip()` `sas_url`, validate `parts.scheme in ('http', 'https')`, `parts.netloc`, and non-empty `parts.query`, and raise a message that never echoes `sas_url`.
  * In `HttpStore._request`, catch `(urllib.error.URLError, http.client.HTTPException, ValueError)` and re-raise a sanitized `OSError(f'blob {method} {name}: {type(e).__name__}')` with `from None` (suppressing chained exception text).
  * Raise a dedicated exception (e.g. `HistoryRewritten`) for rewritten git history in `BP.publish` instead of catching bare `ValueError` in `publish.py`.

---

### 2. Reconciliation can roll the live site backwards to an older content state — and revert suppression/redactions
* **Where:** [reconcile.py](reconcile.py#L58-L96), [reconcile.py](reconcile.py#L100-L106), [other-changes.diff](other-changes.diff#L144-L153)
* **Scenario:** `reconcile.once()` only checks `site.identities.get('content_state') == ptr['content_state']`. It never checks whether `ptr` is older than the deployed generation or whether `pub['manifest']['suppression']` is older than the active site's suppression version.
  1. `C1` is live and published (`current.json` points to `C1`, `suppression=1`).
  2. `C2` changes code + content (or adds a redaction, `suppression=2`) and deploys before `publish.yml` updates `current.json` (e.g., `publish.yml` is queued, stopped with exit 3/4, or failing on an expired SAS).
  3. The newly deployed site boots cleanly on `C2`. Within 30 seconds, `reconcile.once()` sees `S2 != S1`, materializes `C1`, builds it, and **activates `C1` over `C2`** — rolling the site backwards, re-exposing any content redacted in `C2`, and flipping `/api/version` to `store.status = 'current'` (which then also tricks `deploy_needed.py` into skipping subsequent content deploys).
* **Fix:**
  * Enforce a strict suppression monotonicity guard in `reconcile.once()` before activating: refuse any manifest with `pub['manifest'].get('suppression', 0) < site.suppression.version` (per [design-7-11.md](design-7-11.md#L48)).
  * Prevent regressing behind the deployed commit: record the shipped commit's recent ancestor hashes (or monotonic commit count / publish `state_version`) in the shipped `generation.json` at deploy time, and treat a pointer whose `git_commit` is an ancestor of the deployed commit as stale (do not activate it, and do not report `store.status == 'current'`).

---

### 3. Non-page files in `pub['files']` are not verified against the manifest or pointer
* **Where:** [blob_provider.py](blob_provider.py#L194-L203), [other-changes.diff](other-changes.diff#L12-L28), [other-changes.diff](other-changes.diff#L138), [builder.py](builder.py#L249)
* **Scenario:**
  * `read_published()` only checks `M.content_state(pub['manifest']) == ptr['content_state']`. `pub['files']` is outside `pub['manifest']`, and `current.json` does not store a digest of the `manifests/<state>.json` blob.
  * `manifest.for_tree()` only verifies page `source_sha256`s and (when `suppression_record` is passed) the integer `suppression` version — and `builder.py:249` omits `suppression_record` on its end-of-build re-check.
  * None of `docs/review-ledger.tsv`, `docs/review-passes.tsv`, `app/content/bibliography/{ids.lock,overrides,enrichment}.json`, `app/content/pages.lock.json`, `app/content/COMPATIBILITY`, `app/content/suppressed.json` contents, `.lastmod.json`, or `.revisions.json` are verified against `pub['manifest']`. Notably, `routes.py` (`other-changes.diff:138`) reads `manifest.compatibility_version(tree.root)` from disk rather than `manifest.json`.
  * A corrupted, tampered, or stale `manifests/<state>.json` can point `overrides.json`, `review-ledger.tsv`, or `suppressed.json` (with the same version number) at arbitrary objects or omit them, and the server will build and serve them unverified.
* **Fix:**
  * Store `manifest_sha256` (hash of the serialized `{"manifest", "files"}` bytes) in `current.json` and verify it in `read_published()`.
  * In `manifest.for_tree()`, recompute and verify the tree-local manifest sections (`reviews`, `bibliography`, `compatibility_version`, `pages`, `suppression`) against `man`, and pass `suppression_record` in `builder.py:249`.

---

### 4. Two separate cross-process lock files allow two builders to run concurrently (and `materialize` runs outside any lock)
* **Where:** [startup.py](startup.py#L41), [startup.py](startup.py#L200), [reconcile.py](reconcile.py#L32), [reconcile.py](reconcile.py#L56-L57), [reconcile.py](reconcile.py#L86-L95)
* **Scenario:**
  * `startup.py:200` locks `/tmp/omnipedia-generation.lock`; `reconcile.py:90` locks `/tmp/omnipedia-store/build.lock`. They rely only on the in-process `startup.state['status'] == 'rebuilding'` check.
  * If Worker 1's reconcile thread spawns a builder (holding `/tmp/omnipedia-store/build.lock`) and gunicorn restarts/recycles Worker 1 while that builder is still running, Worker 2's startup recovery acquires `/tmp/omnipedia-generation.lock` uncontested and spawns a **second** builder at the same time (and vice versa if an orphaned startup builder holds `omnipedia-generation.lock` while Worker 2 reconciles). On B1 (1.75 GB RAM, 850 MB budget per builder), two builders at once OOM-kill the container.
  * Additionally, `BP.materialize(store, pub, tree)` runs on `reconcile.py:88` **before** acquiring `build.lock`; if two workers overlap on the same `/tmp` (e.g. during a worker recycle), one can run `shutil.rmtree(directory)` ([blob_provider.py](blob_provider.py#L273)) while the other's builder is reading `tree`.
* **Fix:**
  * Share one lock file (e.g. `startup.BUILD_LOCK = Path(tempfile.gettempdir()) / 'omnipedia-build.lock'`) between `startup.start_background_rebuild` and `reconcile.once`.
  * Acquire the lock before checking/materializing `tree` in `reconcile.once`.

---

### 5. Reusing `manifests/<content_state>.json` breaks reverts and can cause an `enrichment.json`-only change to never go live
* **Where:** [blob_provider.py](blob_provider.py#L234-L242), [deploy_needed.py](deploy_needed.py#L32-L40), [reconcile.py](reconcile.py#L64), [design-7-11.md](design-7-11.md#L11)
* **Scenario:**
  * `blob_provider.py:239` skips writing `manifests/{state}.json` if it already exists.
  * **Content change never goes live:** `deploy_needed.py:33` matches `app/content/bibliography/enrichment.json` in `_PUBLISHED`, so once `store.status == 'current'`, an `enrichment.json`-only push skips deploy (`deploy=no`). However, [design-7-11.md](design-7-11.md#L11) specifies `bibliography: digest of the lock and overrides files` (omitting `enrichment.json`). If `app/manifest.py` (not in full in this folder) matches the design doc and omits `enrichment.json` from `content_state`, then an `enrichment.json`-only commit leaves `content_state` unchanged, `publish()` skips updating `manifests/{state}.json`, and `reconcile.py:64` never rebuilds — the change **never goes live** via deploy or store. (The same occurs if `suppressed.json` is edited without bumping its integer `version`.)
  * **Stale metadata & dates on revert:** Publishing `C1` (`S1`), then `C2` (`S2`), then reverting `C2` in `C3` (back to `S1`) leaves `manifests/S1.json` untouched with `C1`'s `git_commit`, `state_version=1`, and old `.lastmod.json` / `.revisions.json`, even though `current.json` points to `C3` / `state_version=3`.
* **Fix:**
  * Verify that **every** file matched by `deploy_needed._PUBLISHED` (especially `enrichment.json`, `pages.lock.json`, and the full digest of `suppressed.json`) is hashed into `content_state`; remove any unhashed file from `_PUBLISHED`.
  * Key manifest blobs by `manifests/{state_version}-{state}.json` (or by the SHA-256 of the full `{"manifest", "files"}` payload) so each published state keeps its own `git_commit`, `state_version`, and `files` map.

---

## Medium Severity Defects

### 6. `deploy_needed.py` skips deploy for `docs/review-ledger.tsv`, starving the warehouse load
* **Where:** [deploy_needed.py](deploy_needed.py#L13-L15), [deploy_needed.py](deploy_needed.py#L29-L40)
* **Scenario:** Lines 13–15 state that the deploy job builds/loads the warehouse snapshot (which imports `docs/review-ledger.tsv`), so ledger changes must deploy. When `store_live=True`, `not (store_live and _PUBLISHED.match(f))` overrides `f in IMPORTED` and returns `deploy=no`. Page footers update via the blob store, but the warehouse never receives ledger (or content) updates until an unrelated code deploy.
* **Fix:** Keep `docs/review-ledger.tsv` (and any other file imported only by the deploy job's warehouse load) out of `_PUBLISHED` until warehouse loading is triggered independently of deploy.
* *(Note also: `live_version()` only checks `store.status == 'current'`. If `STORE_SAS_URL` later expires or `publish.yml` stops, the live site continues reporting `'current'` against the old pointer, so `deploy_needed.py` keeps skipping deploys for content commits until the staleness alert is built and acted on.)*

---

### 7. `publish.py` conflict retry crashes (`exit 128` -> `RuntimeError`) when another publisher advanced `main`
* **Where:** [publish.py](publish.py#L35-L39), [publish.py](publish.py#L92-L102), [blob_provider.py](blob_provider.py#L218-L223)
* **Scenario:** Publisher A checks out `C1`; Publisher B checks out and publishes `C2` (child of `C1`). Publisher A loses the CAS (`BP.Conflict`), retries in the loop, reads `ptr['git_commit'] == C2`, and calls `is_ancestor(C1, C2)`. Because `C2` is not in Publisher A's git checkout, `git merge-base --is-ancestor C1 C2` exits `128` (`fatal: Not a valid commit name`) and raises `RuntimeError`, failing the job instead of returning `'newer'` (violating [design-7-11.md](design-7-11.md#L74) & [design-7-11.md](design-7-11.md#L81)). The same happens whenever an older checkout runs after a newer commit was already published.
* **Fix:** In `is_ancestor`, if `git merge-base` exits outside `(0, 1)`, run `git fetch origin main` (once) and retry `merge-base` before raising `RuntimeError`.

---

### 8. Managed identity token is never invalidated on HTTP 401
* **Where:** [blob_provider.py](blob_provider.py#L106-L119), [blob_provider.py](blob_provider.py#L124-L131)
* **Scenario:** App Service managed identity tokens commonly have a 24-hour lifetime. `_auth()` caches `self._token` until `expires_on - 300`. If Azure Blob returns `401` (clock skew, key/token invalidation), `_request()` returns `(401, None, None)` and never clears `self._token`. Every poll reuses the rejected token and fails for up to 24 hours.
* **Fix:** In `_request()`, when `status == 401` and `not self.query`, set `self._token = None` and retry the request once with a fresh token.

---

### 9. Disk leaks on failed materializations/builds and faulty `_prune()` accounting
* **Where:** [blob_provider.py](blob_provider.py#L258-L274), [reconcile.py](reconcile.py#L86-L88), [reconcile.py](reconcile.py#L105), [reconcile.py](reconcile.py#L117-L122), [startup.py](startup.py#L166-L170)
* **Scenario:**
  1. `materialize()` has no `try/except` cleanup: any network error, corrupt object, or bad path leaves `tree-<key>.tmp-<pid>` on disk. Repeated failures leak temp directories indefinitely.
  2. `_prune()` is only called when `ok` is `True`. Repeated failing states leave every `tree-<key>` (and any refused `gen-<key>` from `startup.py:166`) in `/tmp/omnipedia-store` with no bound.
  3. `_prune()` sorts `tree-*`, `gen-*`, `tree-*.tmp-*`, and `gen-*.failed.json` in **one** list and keeps `entries[:2]`. A single failed state (`tree-B` + `gen-B.failed.json`) is newer than the previous working generation (`tree-A` + `gen-A`), so on the next success `_prune()` deletes the previous working generation while keeping the broken tree — and two successes later deletes `gen-B.failed.json`, losing the resource-failure record.
  4. If a materialized `tree-<key>` is ever corrupted on disk while `manifest.json` remains, `reconcile.py:87` never re-materializes it, causing permanent retries until the content state changes.
* **Fix:**
  * Clean up `tmp` in `materialize()` on `except BaseException`.
  * Call `_prune()` on failure paths too, and prune `tree-*` directories, `gen-*` directories, `*.tmp-*` leftovers, and `*.failed.json` files as separate categories (deleting `.tmp-*` immediately, keeping the previous good `tree` + `gen`, and retaining recent `*.failed.json` files separately).
  * Re-materialize `tree` if `rebuild` fails with a tree-verification error (or delete `tree` on failure).

---

### 10. `startup.rebuild` fails to record `.failed.json` on `subprocess.TimeoutExpired`, retrying 32-minute hangs repeatedly
* **Where:** [startup.py](startup.py#L150-L162), [reconcile.py](reconcile.py#L72-L74), [reconcile.py](reconcile.py#L110-L114)
* **Scenario:** If `builder.py` hangs without its watchdog writing `OUT.failed.json` and `subprocess.run` hits `BUILD_TIMEOUT_S` (1920 s), `startup.py:153` sets `code = builder.EXIT_TIME`, but line 158 only calls `_record_kill` when `code in KILLED` (`-9, 137`). No `.failed.json` is written, so `failed_before()` returns `None` and `reconcile.py` keeps retrying the hung build on its backoff schedule (and immediately on restart), violating the no-retry rule for time failures. (Similarly, when `.failed.json` *is* written for `EXIT_MEMORY`, `reconcile.py:111-113` still sets `_backoff` and misleadingly logs `"next attempt in 10 min"`.)
* **Fix:** Write `.failed.json` in the `except subprocess.TimeoutExpired:` branch in `startup.py`, and in `reconcile.py` check `failed_before()` before scheduling `_backoff` / logging a retry.

---

### 11. Incomplete path-traversal and digest validation in `materialize()`
* **Where:** [blob_provider.py](blob_provider.py#L261-L270)
* **Scenario:**
  * Checking only `rel.is_absolute() or '..' in rel.parts` misses Windows rooted/drive-relative paths (`Path('\\escape').is_absolute()` and `Path('C:escape').is_absolute()` are both `False`, yet `tmp / rel` writes outside `tmp` — relevant on Windows dev/test machines), and lets `path == ''` or `path == '.'` reach `out.write_bytes(data)` and crash with `IsADirectoryError` (leaking `tmp`).
  * `digest` is passed unvalidated into `store.get(f'objects/{digest}')` (and `urllib.parse.quote` leaves `/` unescaped), allowing a malformed digest like `../current.json` to issue an arbitrary blob GET before the hash check rejects it.
* **Fix:** Reject backslashes in `path`, check `out = (tmp / rel).resolve(); if tmp.resolve() not in out.parents: raise ValueError(...)` (matching `DirStore._path`), and require `re.fullmatch(r'[0-9a-f]{64}', digest)` before fetching.

---

## Low Severity Defects

### 12. Incompatible manifests re-download the full manifest blob every 30 seconds
* **Where:** [reconcile.py](reconcile.py#L75-L83)
* **Scenario:** `_skipped` only suppresses duplicate log lines; it does not short-circuit before `BP.read_published(store, ptr)`. While waiting hours/days for a deploy, the worker downloads and parses the full `manifests/<state>.json` blob every 30 seconds.
* **Fix:** Check `if ptr['content_state'] in _skipped:` before `BP.read_published(store, ptr)` and return `'incompatible'` immediately.

### 13. `publish.py` exits `1` (skipping GitHub issue creation) on unreadable suppression record or manifest build errors
* **Where:** [publish.py](publish.py#L74-L75), [publish.yml](publish.yml#L48)
* **Scenario:** A malformed `suppressed.json` or bad page frontmatter raises an uncaught exception (exit `1`), so `publish.yml` (which only creates issues on exit `3` or `4`) never opens the issue described in [design-7-11.md](design-7-11.md#L86).
* **Fix:** Catch validation/parse errors from `suppression.load` and `M.build_manifest`, print a concise refusal message to stderr, and return `4`.

### 14. `DirStore.put()` omits the lock file its docstring claims
* **Where:** [blob_provider.py](blob_provider.py#L52), [blob_provider.py](blob_provider.py#L74-L85)
* **Scenario:** `DirStore.put()` performs a lockless check-then-replace and writes to `.tmp-{os.getpid()}` (not thread-safe or multiprocess-safe for CAS, only affects local tests/trials).
* **Fix:** Use a lock file (or thread lock + flock) around the check-and-replace and a unique temp name (e.g. `tempfile.NamedTemporaryFile(dir=p.parent, delete=False)`).

---

## Test Gaps

* **Managed identity auth ([test_blob_provider.py](test_blob_provider.py#L216-L226)):** Only the missing-env-var `RuntimeError` is tested. Token fetch against a fake MSI endpoint (`X-IDENTITY-HEADER`, query params, `Authorization: Bearer ...`), caching, expiry refresh, and `401` token invalidation are untested.
* **SAS leak paths ([test_blob_provider.py](test_blob_provider.py#L210-L214)):** Only HTTP 403 is tested. Trailing newline/space (`InvalidURL`), missing scheme (`ValueError`), and connection failure (`URLError`) are untested.
* **`publish.py` CLI failure & retry paths ([test_blob_provider.py](test_blob_provider.py#L99-L101)):** Only the happy path with `--skip-dates` is tested. Validation refusals (exit 4), rewritten history (exit 3), CAS conflict retries (including when the winning commit isn't in the checkout), and unchanged-`content_state` / revert publishes are untested.
* **Materialize & `for_tree` integrity ([test_blob_provider.py](test_blob_provider.py#L77-L90), [test_blob_provider.py](test_blob_provider.py#L115-L126)):** Only `../escape` and a modified markdown page are tested. Absolute/rooted/dot paths, bad digests, `.tmp-*` cleanup on failure, and tampered non-page files (`overrides.json`, `review-ledger.tsv`, `suppressed.json`, `COMPATIBILITY`) are untested.
* **Reconciliation edge cases ([test_reconcile.py](test_reconcile.py)):** `_prune()` (including `.failed.json` interaction and failure-path disk cleanup), stale pointer rollback / suppression downgrade after a deploy, cross-process lock coordination with `startup.py`, `TimeoutExpired` recording, and `reconcile.start()`'s backoff loop are all untested.
* **End-to-end suppression via the store** and **`deploy_needed.py` with `store_live=True/False`** (including `enrichment.json`, `review-ledger.tsv`, `COMPATIBILITY`, and non-`current` store statuses) are not covered in the tests in this folder.

---

## What Is Fine

* **Upload ordering and pointer CAS in `HttpStore` / `BP.publish`:** Objects are written and verified by read-back SHA-256 before the manifest is written, and `current.json` is written last with `If-Match` / `If-None-Match: *` handling both Azure's `409` and `412`. No reader can follow a pointer to missing objects, and two concurrent publishers cannot both advance the pointer.
* **No code change can skip deploy in `deploy_needed.py`:** `_PUBLISHED` and `_DOCS` are strictly anchored; `COMPATIBILITY`, figures, demos, templates, Python code, and `tools/` all require deploy, and all uncertainty/error branches (`live is None`, non-ancestor, `git diff` error, store status other than `'current'`) fail safe to `deploy=yes`.
* **Tree/code separation and cache isolation (`tree.py`, `builder.py`, `other-changes.diff`):** `Tree` cleanly separates content inputs from deployed code (templates, outlines, shortcodes stay on the deploy package); `Wiki` and `build_site` avoid leaking the repo's default caches into another tree; `builder.py` runs in an isolated process with single-threaded BLAS, lowered priority, OOM-score adjustment, and a guarded commit window.
* **Worker availability during reconciliation (`reconcile.py`):** Reconciliation runs in a daemon thread, catches exceptions without crashing the worker, caps immediate `'moved'` loops at 3, backs off exponentially up to 1 hour on errors, keeps serving the active generation during builds, and omits raw error `detail` from `/api/version`.
* **Compatibility version gating:** Checking `compatibility_version <= SUPPORTED_COMPATIBILITY` at publish, reconcile, and build time cleanly prevents older code from activating content that requires newer features.
* **Azure Blob REST protocol basics:** `x-ms-version: 2021-08-06`, `x-ms-blob-type: BlockBlob`, `If-Match` / `If-None-Match: *`, and App Service MSI `api-version=2019-08-01` + `X-IDENTITY-HEADER` + `resource=https://storage.azure.com/` match Azure's API contracts.
