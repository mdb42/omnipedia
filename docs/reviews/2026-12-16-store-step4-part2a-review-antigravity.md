# Review of store step 4, part 2a (the suppression record in the blob): Antigravity

Reviewer: Antigravity CLI 1.5.32 (Google; Gemini 4 Neon), `--sandbox --effort high`, reading only an isolated folder with
`suppression.py`, `blob_provider.py`, `reconcile.py`, `site.py`, `publish.py`, `suppress.py`, `redact.py`,
`staleness.py`, the three workflows, the diff and design sections 7.2 and 10. Date: 2026-12-16. Response, all in the
same PR:

- 1: the record is polled on its own thread every 30 s (retries at most every 30 s, never backing off with the
  content loop); a built generation is activated only after the record is read again (fail closed if unreadable).
- 2: a suppression floor in `site.activate`: every record read or served is covered, so startup's activation, its
  recovery and reconciliation all serve under it; the record is read at startup before the first activation.
- 3: comparisons cover hashes as well as versions (`suppression.covers`); the floor uses `cover` (highest version,
  every hash), which invents no version; `redact.py` mirrors the blob's whole record (suppress.py prints its hashes).
- 4: the same commit is published again as a new state when its content state differs (a blob-only redaction).
- 5: a generation that cannot re-apply (no page hashes) is activated with no suppression, which serves only fixed
  pages (503); the template context no longer assumes a suppression object.
- 6: the workflow passes the input only through the environment (`--from-env`), split on any whitespace; an empty
  list or an option-like word is refused.
- 7: `redact.py` counts only a run id that did not exist before it started the workflow, requires the run to succeed
  and to report every hash.
- 8: an unreadable SAS expiry gives a fixed message.
- 9, 10: one issue per category, matched by exact title; the job fails only when the check cannot run (no hourly
  failure emails); a missing or null applied version, a stopped thread (no pass or record read for 10 minutes,
  except during a build), git failures, a missing publication time and a missing secret are problems; transient
  statuses are read again after 90 s; problems are printed before an early return.
- 11: `merge_record` refuses to write without an ETag; `union` never yields hashes at version 0.
- Tests for each, including the CLI's environment input, a lagging mirror, same-version different hashes, the floor
  under startup-style activation, fail-closed activation and the staleness rules with a fake site.

The review as received:


## Critical Defects

### 1. Reconciler blocks and backs off `poll_record` for minutes to an hour, and activates rebuilds with a stale suppression record
- **Where:** [reconcile.py](reconcile.py#L118-L121), [reconcile.py](reconcile.py#L214-L227)
- **Severity:** Critical (violates 30 s redaction SLA and [design-7.2-10.md](design-7.2-10.md#L11-L12) step 6)
- **Scenario:**
  1. **Blocked by rebuilds:** `poll_record` and `once` run sequentially on one thread. At `t=0`, `poll_record` reads version 1. At `t=1`, `once` starts `rebuild()`, which runs synchronously for several minutes on B1 (and can loop up to 3 times on `'moved'` at lines 217–219 without re-polling). A redaction written to the blob at `t=10` (version 2) is not polled while `rebuild()` runs. When `rebuild()` finishes, line 118 activates `with_latest_record(new)`, which uses the stale `_record['latest']` (version 1) cached before the build—never re-reading `visibility/suppressed.json`—and the loop then sleeps 30 s before polling again. Redacted text stays live for minutes.
  2. **Punished by exponential backoff:** Line 227 sleeps `min(poll_s * 2 ** min(errors, 7), 3600)` (up to 1 hour) when *anything* in the loop raises. If `once()` hits a persistent error (e.g., malformed `current.json` or missing manifest object), `poll_record` stops running for up to 60 minutes even though `visibility/suppressed.json` is healthy. Even after a transient storage blip on `poll_record` itself, recovery is delayed up to an hour.
- **Fix:**
  - Run `poll_record` on its own cadence (dedicated thread or decoupled error/sleep state) with a fixed/capped short retry interval (e.g., 30 s, never 1 hour), independent of `once()` failures.
  - Before activating any rebuilt generation (design 7.2 step 6), re-read `BP.read_record(store)` (aborting activation if the read fails—fail closed), update `_record['latest']` monotonically, and apply it inside the activation lock (see Defect 2).

### 2. Startup activation and concurrent rebuilds can overwrite a newer suppression with an older one (and startup ignores the blob record)
- **Where:** [site.py](site.py#L139-L146), [reconcile.py](reconcile.py#L69-L70), [reconcile.py](reconcile.py#L168-L176)
- **Severity:** Critical (redacted text resurrected after suppression was already applied)
- **Scenario:**
  1. During startup, `startup.state['status'] == 'rebuilding'` runs startup's recovery build from the deployed tree (mirror at v1). `reconcile.once()` returns `'waiting'` (line 69), but `poll_record` (line 216) still runs, reads blob v2, and calls `activate(site_v2)`. When startup's recovery build finishes, startup calls `site.activate(rebuilt_v1)` directly. Because `site.activate()` has no monotonic suppression guard, `_current` reverts to v1 and serves the redacted text again for up to 30 s.
  2. Similarly, if `poll_record` runs before startup activates its initial `Site` (`current()` is `None`), `poll_record` records `_record['latest'] = v2` and returns `'unavailable'`; startup then activates v1 and serves redacted text until the next poll.
  3. On cold start / restart, startup does not read `visibility/suppressed.json` before serving ([design-7.2-10.md](design-7.2-10.md#L72-L76) was not implemented in `changes.diff`), leaving a window on every deploy/restart with an older git mirror.
- **Fix:**
  - Enforce monotonicity inside `site.activate()` under `_activate_lock`: never replace `_current` with a `Site` whose suppression lacks hashes or has a lower version than `_current.suppression` (or than the newest known record); automatically reapply the stricter suppression inside `_activate_lock` (or fail closed with `suppression=None` if `reapply` returns `None`).
  - Read `visibility/suppressed.json` during startup before initial activation (per design section 10).

### 3. Version-only comparison in `reconcile.py` + incomplete git mirror in `redact.py` + phantom version in `with_latest_record` silently ignore real redactions
- **Where:** [reconcile.py](reconcile.py#L149-L176), [redact.py](redact.py#L76-L80), [redact.py](redact.py#L105-L118), [suppress.py](suppress.py#L53-L62)
- **Severity:** Critical (redacted page stays served indefinitely; `redact.py` and `staleness.py` both report all clear)
- **Scenarios:**
  - **Scenario A (corrupt mirror from `redact.py:mirror`):** Blob has `(1, {h1})`. Owner runs `redact.py slug2` on a checkout whose git mirror is still `(0, {})`. `add_to_record` writes `(2, {h1, h2})` to the blob, but `record_directly` discards `[1]` (the full hash set) and `record_by_workflow` only parses `version` from `suppress.py`. `mirror(2, [h2])` computes `S.union((0, {}), (2, {h2}))` and writes **`(2, {h2})`** to `app/content/suppressed.json`—dropping `h1` while claiming version 2!
    - If that commit is deployed, the instance starts with `(2, {h2})`. `poll_record` reads blob `(2, {h1, h2})`, sees `rec[0] (2) <= site.suppression.version (2)` (line 171), returns `'same'`, and **never suppresses `h1`**. `staleness.py` sees `2 < 2` is false and never alerts.
    - If the blob is ever lost and restored from git, `h1` is permanently lost.
  - **Scenario B (phantom local version from `with_latest_record`):** Active site has `(1, {h1})` (from git/deploy); blob has `(2, {h2})` (missing `h1`). `with_latest_record` (line 155) computes `S.union((2, {h2}), (1, {h1}))` → **`(3, {h1, h2})`**, advancing the site's in-memory version to `3` even though the blob is at `2`. When the next real redaction moves the blob to **`(3, {h2, h3})`**, `poll_record` sees `3 <= 3` and ignores `h3` completely! Meanwhile, `/api/version` reports `suppression: 3`, so `redact.py` falsely confirms `"applied by the site: version 3"` and `staleness.py` reports fine.
  - **Scenario C (regressing `_record['latest']`):** Line 167 does `_record['latest'] = rec` unconditionally instead of merging monotonically, so an older read overwrites `_record['latest']`.
- **Fix:**
  - In `reconcile.py` (`poll_record` and `with_latest_record`): check **both** version and hash coverage—apply whenever `rec[0] > site.suppression.version or not (rec[1] <= site.suppression.hashes)`. Update `_record['latest']` monotonically (union, never regress). Do not bump the reported applied version above `max(rec[0], site.suppression.version)` unless the union was actually written to the blob (keep version at `max(rec[0], site.suppression.version)` while holding the union of hashes, so a future blob version `rec[0] + 1` is always strictly greater).
  - Return the full `(version, hashes)` from `record_directly` and `suppress.py` (hashes are already public in git), and pass `(blob_version, blob_hashes)` to `redact.py:mirror` so the git mirror never drops hashes present in the blob.

### 4. Deadlock between `BP.publish` (`'unchanged'`) and `reconcile.once` (`'behind'`) keeps the site stuck in conservative mode after a fix commit
- **Where:** [blob_provider.py](blob_provider.py#L299-L302), [reconcile.py](reconcile.py#L106-L108)
- **Severity:** High (operational deadlock; stale published bundle suppression record)
- **Scenario:**
  1. Commit `C2` (e.g., a fix commit ending conservative mode from v1, or a content edit) is pushed to `main` and published with `manifest['suppression'] = 1`.
  2. Before the server builds `C2`, another redaction advances `visibility/suppressed.json` to v2.
  3. The server's `poll_record` applies v2 to its active generation (`C1`). Now `site.suppression.version == 2`.
  4. `reconcile.once()` checks `C2`: `pub['manifest'].get('suppression', 0) (1) < sup (2)` → sets status `'behind'` and refuses to build `C2`.
  5. Hourly `publish.yml` runs `publish.py` on `C2`: `publish.py` merges blob v2 and builds a manifest with `suppression = 2`, then calls `BP.publish(...)`—which immediately returns `'unchanged'` at line 301 because `ptr['git_commit'] == git_commit`!
  6. The site stays deadlocked in `'behind'` (and in conservative mode if `C1` held the redacted page) until another commit is pushed to `main`. Likewise, a blob-only redaction without a commit never updates the published bundle's `app/content/suppressed.json` copy.
- **Fix:** In `BP.publish` (line 301), only return `'unchanged'` when `ptr['git_commit'] == git_commit` **and** `ptr['content_state'] == state` (and the manifest's `suppression` version is unchanged). Compute `state` / `man` before the early return, or compare `manifest.get('suppression')` as well.

---

## High Defects

### 5. Fail-open when `site.suppression.sources is None` (conservative mode never engages)
- **Where:** [reconcile.py](reconcile.py#L153-L157), [reconcile.py](reconcile.py#L169-L176), [suppression.py](suppression.py#L114-L118)
- **Severity:** High (fail-open; redacted text stays served)
- **Scenario:** If an active or newly built `Site` has a `Suppression` object whose `.sources` is `None` (e.g., `suppression.NONE` or a prebuilt generation loaded without `sources`), `S.reapply` returns `None`, `with_latest_record` returns `site` unchanged, and `poll_record` returns `'unavailable'`. Because `site.suppression` is not `None` and `.active` is `False`, `suppression.decide()` serves all pages normally—completely bypassing conservative mode and serving the redacted text.
- **Fix:** When a newer/broader suppression record exists and `S.reapply` returns `None`, fail closed by returning `site.replace(suppression=None)` (which triggers 503 `'limited'` in `suppression.decide()` at [suppression.py](suppression.py#L175-L176)) and logging an error.

### 6. Argument/option injection and silent newline truncation in `redact.yml`
- **Where:** [redact.yml](redact.yml#L35-L39), [suppress.py](suppress.py#L40-L50)
- **Severity:** High (fail-open silent drop of redactions; CLI option injection via `workflow_dispatch`)
- **Scenario:**
  1. **Option injection:** Line 39 runs `python tools/storage/suppress.py "${list[@]}"` with no `--` end-of-options separator. Passing `--show <hash>` or `--store-dir /tmp/fake <hash>` via `inputs.hashes` causes `argparse` to treat them as flags: `--show` skips writing completely (`suppress.py:46`) and exits 0; `--store-dir` writes to the runner filesystem instead of Azure Blob Storage and exits 0.
  2. **Newline truncation:** `read -r -a list <<< "$HASHES"` reads only up to the first `\n`. If an operator pastes multiple hashes on separate lines in the GitHub Actions UI, every hash after the first line is silently ignored and the workflow exits 0.
  3. **Whitespace-only input:** `HASHES="   "` passes GitHub's `required: true`, yields an empty `list`, invokes `suppress.py` with zero args, hits `if args.show or not args.hashes:`, prints the existing version, and exits 0.
- **Fix:**
  - In `redact.yml`, pass `--` before positional args (`python tools/storage/suppress.py -- "${list[@]}"`) and split on all whitespace including newlines (e.g., pass `HASHES` via env directly to `suppress.py` or parse `os.environ['HASHES'].split()` in Python), rejecting empty hash lists with exit 2 unless `--show` is explicitly given.

### 7. `redact.py:record_by_workflow` can match a previous run and falsely confirm redaction succeeded
- **Where:** [redact.py](redact.py#L84-L109)
- **Severity:** High (false confirmation of emergency redaction)
- **Scenario:** Owner runs `redact.py hash1` (creates run #100 at `t=0`, completes at `t=20` with version 1). At `t=25`, owner runs `redact.py hash2`. `started - 30` is `t=-5`, so on the first poll (before run #101 appears in `gh run list`), line 96 matches the *already-completed* run #100! `gh run watch` returns immediately, `gh run view --log` parses `record: version 1`, `redact.py` polls `/api/version` (already at version 1 from `hash1`), and exits 0 reporting `hash2` is applied—even if run #101 failed! Additionally, line 103 ignores `gh run watch --exit-status`'s return code.
- **Fix:** Capture the set of existing `databaseId`s before calling `gh workflow run` and match only a run ID not in that set (and/or verify the newly recorded hash appears in the run's output / blob record). Check the return code of `gh run watch --exit-status` and abort on nonzero exit.

### 8. Potential SAS signature leak into workflow logs and public GitHub issues via `staleness.py:sas_expiry`
- **Where:** [staleness.py](staleness.py#L52-L60), [staleness.yml](staleness.yml#L39-L50)
- **Severity:** High (credential leak into public GitHub issue)
- **Scenario:** `sas_expiry()` calls `dt.datetime.fromisoformat(se[0].replace('Z', '+00:00'))` with no `try/except`. If `STORE_SAS_URL` is mis-pasted without `&` between `se` and `sig` (e.g., `...&se=2027-01-01T00:00:00Zsig=SECRET`), `se[0]` contains the SAS signature. Python's uncaught `ValueError: Invalid isoformat string: '2027-01-01T00:00:00Zsig=SECRET'` prints `se[0]` to stderr. Because `se[0]` is a *substring* of `secrets.STORE_SAS_URL`, GitHub Actions secret masking does not mask it. `staleness.yml` captures stderr (`2>&1`), prints it to the workflow log, and posts the entire `staleness.out` into a GitHub Issue.
- **Fix:** Catch `ValueError` in `sas_expiry()` and report a static message (e.g., `"SAS: the store SAS has an unparseable expiry (se)"`) without ever echoing `se[0]` or any query parameter.

### 9. Staleness false negatives: misses missing/null `suppression`, dead/wedged reconciler, missing `STORE_SAS_URL`, and new emergencies masked by an open SAS warning
- **Where:** [staleness.py](staleness.py#L71-L75), [staleness.py](staleness.py#L84-L95), [staleness.py](staleness.py#L129-L133), [staleness.yml](staleness.yml#L37-L50), [publish.yml](publish.yml#L42), [reconcile.py](reconcile.py#L233-L235)
- **Severity:** High (silent failure of the staleness safety net)
- **Scenarios:**
  1. **Missing/null `suppression` ignored (`staleness.py:129`):** `isinstance(version.get('suppression'), int)` is `False` if `/api/version` omits `suppression` or returns `null`. When `record` is non-empty, `staleness.py` skips the redaction check completely and exits 0.
  2. **Open SAS issue silences critical alerts (`staleness.yml:44-50`):** Every problem shares one issue title (`"The content store is stale"`), and later runs do nothing if an issue is open (despite `staleness.py:6-7` claiming it "opens or updates an issue"). Once the 30-day SAS renewal warning opens that issue, a subsequent unapplied redaction or stalled site produces **no new issue and no comment**. Also, `--search "$title in:title"` is unquoted in GitHub search syntax, so any unrelated open issue containing those words silences alerts.
  3. **Dead/wedged reconciler missed (`staleness.py:88`, `reconcile.py:233-235`):** `site_problems` only flags `status in ('error', 'failed', 'incompatible', 'behind')`. It misses `'off'` (reconciler never started), `'polling'`/`'building'` stuck indefinitely, or a dead thread stuck on `'current'` (because `reconcile.status()` does not expose a last-successful-poll timestamp).
  4. **Missing `STORE_SAS_URL` exits 0 (`staleness.yml:37`, `publish.yml:42`):** If the secret is accidentally cleared/renamed, both publishing and staleness monitoring silently succeed (`exit 0`).
  5. **Silent git failures (`staleness.py:71-75`):** If `git rev-list` fails (`first == []`) or `git show` fails (`or now`), `publication_problems` returns `[]` instead of reporting an error.
  6. **Missing `published_at` (`staleness.py:91`):** `ptr.get('published_at', now)` defaults to `now`, silently skipping content-state staleness if `published_at` is absent (and raising `TypeError` if `None`).
- **Fix:**
  - Trigger the redaction check whenever `record is not None and record[0] > 0` and `(type(version.get('suppression')) is not int or version['suppression'] < record[0])`.
  - Use a dedicated label (not unquoted `--search`) and separate alert categories (or post a comment whenever the set of failing categories changes, especially for `redaction:` failures).
  - Expose `last_poll` (timestamp of last completed poll) from `reconcile.status()`, flag `status == 'off'`, and flag `now - last_poll > MAX_AGE_S` (or `> 5 * POLL_S`).
  - Check `git` return codes in `publication_problems`; treat missing/null `published_at` as a problem.
  - Once `STORE_SAS_URL` is configured in production, fail (don't `exit 0`) when it is unset.

---

## Medium Defects

### 10. Alert storms and spurious alerts from `staleness.yml` / `staleness.py`
- **Where:** [staleness.yml](staleness.yml#L52), [staleness.py](staleness.py#L88-L89), [staleness.py](staleness.py#L116-L124)
- **Severity:** Medium (alert fatigue / spurious pages)
- **Scenarios:**
  1. **Hourly failure emails during 30-day SAS window:** `staleness.yml:52` exits 1 whenever there is any problem, including the 30-day SAS renewal notice. GitHub Actions' default notification setting emails the owner on *every* failed scheduled run (24 emails/day for 30 days), contradicting line 49's comment (`One issue (one email) until it is closed`).
  2. **Zero grace period on `'behind'` / `'error'` (`staleness.py:88`):** A normal deploy sets `reconcile` status to `'behind'` for 1–2 minutes until `publish.yml` catches up, and a single transient blob error sets `'error'` for 30 s. If the `:47` cron fires during that window, `staleness.py` immediately opens an issue.
  3. **Expired SAS drops expiry message (`staleness.py:116-124`):** When `days < 0`, `sas_expiry` appends the expiry explanation to `problems`, but `BP.read_pointer` then fails with HTTP 403 and line 124 returns 1 before printing `problems`.
- **Fix:**
  - Re-check transient `'behind'` / `'error'` statuses after `RECHECK_S` (or require them to persist past a threshold using `reconcile.state['since']`).
  - Print `problems` before returning on line 124.
  - Decide whether SAS renewal warnings (or already-reported open issues) should fail the workflow exit code or exit 0 after opening/updating the issue so GitHub doesn't send hourly failure emails.

### 11. `merge_record` does not guard against a missing `etag` and `union` allows invalid `(0, non_empty)`
- **Where:** [blob_provider.py](blob_provider.py#L267-L271), [suppression.py](suppression.py#L105-L111)
- **Severity:** Medium (defense-in-depth against lost update / poisoned blob)
- **Scenario:**
  1. If `store.get(RECORD)` returns `(data, None)` (e.g., an intermediary strips `ETag`), `merge_record` line 270 calls `store.put(..., if_match=None)`, silently downgrading to an unconditional write.
  2. If a caller passes `(0, {h1})` to `S.union((0, set()), (0, {h1}))`, it returns `(0, {h1})`, which `S.parse()` rejects (`lists hashes at version 0`), poisoning the blob if written via `merge_record`.
- **Fix:** Raise `OSError` in `merge_record` if `current is not None and not etag`. In `S.union`, return `max(newer[0], 1)` whenever the resulting hash set is non-empty.

---

## Test Gaps

Reviewing [changes.diff](changes.diff#L314-L494):

1. **`tools/storage/suppress.py` has zero tests**—no coverage of CLI parsing, `--show`, empty args, `--` handling, invalid hashes, or exit codes.
2. **`tools/redact.py` misses multi-redaction and workflow paths**—no test where the blob already holds hashes absent from the local git mirror (would have caught Defect 3A), no test of `record_by_workflow` (would have caught Defect 7), and no test of the `/api/version` polling loop.
3. **`reconcile.once()` + mid-build suppression is untested**—`test_reconcile.py` only calls `with_latest_record(self.site)` directly, never testing a record written to the store while `rebuild()` is running (would have caught Defect 1).
4. **No test for startup/reconciler activation races or monotonic `site.activate()`** (would have caught Defect 2).
5. **No test for fail-open paths in `reconcile.py`**—`site.suppression.sources is None`, `rec[0] <= site.suppression.version` with missing hashes, or `reconcile.start()` backoff when `once()` raises (would have caught Defects 1, 3, and 5).
6. **No end-to-end conservative-mode / ETag test after `poll_record`**—nothing verifies HTTP responses (410 redacted, 503 withheld, 503 search/browse/home, 200 unaffected, changed ETag) after `Site.replace(suppression=new)` without a rebuild.
7. **No test of republishing the same `git_commit` after a blob redaction** (would have caught Defect 4).
8. **`staleness.py:main()` redaction check and edge cases are untested**—no tests for `suppression: None`, `suppression < record[0]` + recheck, expired/malformed `se`, `store.status == 'off'/'polling'`, or git command failures (would have caught Defects 8–10).
9. **No `HttpStore` conditional-write tests for `merge_record`/`add_to_record`**—all suppression record tests use `DirStore`, never verifying `If-None-Match: *` (409/412) and `If-Match` (412) over HTTP.

---

## What Is Fine

- **Blob conditional-write union (`blob_provider.py:add_to_record`, `merge_record`, `suppression.py:union`):** For valid records over Azure Blob Storage with ETags present, concurrent `add_to_record` and `merge_record` calls cannot lose hashes and produce strictly increasing versions on any new hash set; `HttpStore.put` properly treats both HTTP `409` and `412` as `Conflict`.
- **Shell injection protection in `redact.yml`:** Passing `inputs.hashes` through `env:` and using `read -r -a list <<< "$HASHES"` with quoted `"${list[@]}"` prevents shell/command injection (the defects there are CLI option injection and newline truncation, not shell execution).
- **`HttpStore` SAS redaction (`blob_provider.py:109-160`):** Validation errors omit the URL, transport exceptions are re-raised `from None` with only method, blob name, and exception class, and managed identity token errors do not leak `IDENTITY_HEADER` or tokens.
- **`Site.replace(suppression=new)` cache and generation handling (`site.py:57-130`):** Creating a fresh `Site` clears `_memo` and recomputes `generation` using `suppression.state()` (which includes `version`, `redacted`, and `withheld`), so ETags derived from `generation` invalidate on suppression updates without a rebuild.
- **`suppression.parse` and `suppression.load` (`suppression.py:65-96`):** Strictly validates format, integer types (`type(...) is int`, rejecting `bool`), non-negative version, non-empty hashes at version 0, and 64-char lowercase hex hashes; fails closed on malformed JSON, unreadable files, and dangling symlinks.
- **`redact.py` reason isolation (`redact.py:148-152`):** Reasons are written only to the local gitignored TSV and never sent to git, the blob store, or the workflow.
