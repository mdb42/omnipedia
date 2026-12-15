# Review: content store design, draft 8, and the planning documents around it

**Reviewer.** Claude (Opus 5.5), 2026-12-14.

**Documents read.** `docs/content-store-design.md` (draft 8), `docs/content-store-and-review-design.md`
(draft 2), `docs/db-schema-draft.md` (draft 2, as built), `docs/site-roadmap.md` (revised Nov 15),
`docs/content-plan.md` (draft, Nov 23), `docs/intake-plan.md` (draft 1).

**Verdict.** The core of draft 8 holds: one authority, reconciliation against a manifest, memoized keys,
bundles as the cache, suppression before rebuild, and the manifest provider as the seam for a gradual
migration. The problems are of two kinds. First, the surrounding documents have drifted from draft 8 and
now disagree with it, or with each other, on points that matter once building starts (section 1). Second,
draft 8 has a few real defects, mostly at the boundary with the existing warehouse and at the bridge
(section 2). None of them changes the architecture.

Claims about Azure SQL, GitHub Actions or Linux behaviour below are marked with how to verify them,
following the design's own rule.

---

## 1. Where the documents disagree

### 1.1 The content hold may not be needed for the reason given

`content-plan.md` (Progress, wave 3) holds new content until migration step 4 "so pages are imported
once". But step 5 imports from git history, so a page written now is imported exactly as a page written
before the hold. `content-store-and-review-design.md` 2.7 says so directly: new content added before the
changeover "costs the same as existing content to migrate, so it need not wait for this".

What the hold actually protects is the cost of each publication (25 to 40 minutes and Actions minutes)
and memory headroom. On memory: at about 0.45 MB per page, the ~350 planned articles add about 160 MB.
From the appendix's 765 MB (local) that is about 920 MB; from the content plan's "about 1 GB" (presumably
production) about 1.16 GB. Both are under the 1.4 GB stop line.

**Recommendation.** Decide which of the two the hold is about. If it is cost, an interim cheap path
could end it long before step 4:
- a content-only CI path (page checks, links, title search, locks; no full app suite), as
  `content-store-and-review-design.md` open question 3 already proposes;
- reusing cached passage vectors at deploy by passage key, encoding only new passages (the same
  mechanism draft 8 builds in 8 and 9.2, available early).

### 1.2 When the tree migration happens

`site-roadmap.md` ("After the paper", item 2) says the one-library tree "reshapes the same tables as step
1, so the two are designed together and migrated one after the other", and
`content-store-and-review-design.md` 1.6 says to do it before the tabs are built "so URLs move once".
Draft 8 puts the tree in step 8, after the SQL import.

Because hierarchy lives in frontmatter (draft 8, section 5, invariant 6), changing `topic:` to `parent:`
after import is about 890 new revisions, a new `source_sha256` for every page, and every ledger review
pinned to the old hash. `body_sha256` preserves body reviews, but only if review status compares body
hashes; the warehouse's `review.page_review_status` compares whole-file hashes today.

**Recommendation.** Make the order an explicit decision. Doing the tree migration in git before step 5
(while git is the only authority) avoids the mass revision and the review-status question entirely. If it
stays at step 8, state that review status compares `body_sha256` for metadata-only revisions and test it.

### 1.3 Two different tables named `content.page_revision`

| | Warehouse (`db-schema-draft.md`, as built) | Store (draft 8, section 5) |
|---|---|---|
| Grain | one row per git commit touching a page | one row per distinct text of a page |
| Uniqueness | `UNIQUE (page_id, git_commit_sha)` | `UNIQUE (page_id, source_sha256)` |
| Text | none (hashes and commit metadata) | `source_gz` |
| Authority | derived, reconciled by the deploy-time loader | authoritative after cutover |

Draft 8 says it "extends the existing warehouse schema". The two tables have different grain, so this
cannot be an extension of the same table. See 2.1 and 2.2.

### 1.4 Part 1 of `content-store-and-review-design.md` is the superseded design

It still describes base and delta segments, a nightly git export from the start, and a publish tool run
from the owner's machine. A note says draft 8 supersedes it, but the full text remains, and an agent that
reads Part 1 first will build the wrong system.

**Recommendation.** Replace Part 1 with a short stub pointing to `docs/content-store-design.md`, and keep
the old text in git history only.

### 1.5 Review records have two authorities

`content-store-and-review-design.md` 2.2 ("Storage") keeps claims, review events and findings as files in
git, loaded into the warehouse as *imported* tables. Draft 8's authority table makes review records
SQL-authoritative after cutover, with only the ledger bridged in phase A.

**Recommendation.** Define the path for claim-level records: in phase A, the same bridge that carries
ledger rows; later, the reviews endpoint. Make the manifest's per-page review hash cover claim events, so
the `state_token` moves when one changes.

### 1.6 Stale facts in the roadmap

- Page counts: 650 (`db-schema-draft.md`), 610 (roadmap, Nov 15), about 810 (`intake-plan.md` 1.1), about
  890 (draft 8).
- Memory: "about 1 GB" (`content-plan.md`, capacity checks) against "~765 MB" (draft 8, appendix A, local).
- The roadmap's database section says Markdown in git stays the source of truth for writing.
- Phase 2 lists dense retrieval as future work; hybrid RRF with MiniLM ships today.
- "Automatic load after each deploy" is listed as to do; it was built on Nov 15.
- The paper has been submitted, so the `paper-submitted-<date>` tag and the snapshot in `articles` are due,
  if not yet done. The submission is also what unfreezes the library.

**Recommendation.** Refresh the roadmap's status and order, and stop copying numbers into documents:
generate a small facts file from `/stats` or the warehouse (page counts, memory, review coverage) and
have documents point to it.

---

## 2. Findings on draft 8

### 2.1 Reverts collide with `UNIQUE (page_id, source_sha256)` (section 5)

A page whose text goes A, then B, then A again cannot insert the second A. This breaks:
- the history import at step 5 (git very likely contains reverts);
- the bridge's "submit the difference" (section 11) whenever a commit restores earlier text;
- rollback by republishing a previous revision.

**Change.** Specify that a submission whose `source_sha256` already exists as a revision of the same page
reuses that revision: the publication transaction moves `current_revision_id`, writes a
`publication_event`, and records the credit for the reverting change on the event (since
`revision_credit` is per revision, not per publication). Add the A, B, A case to the property-based tests
and to import test 15.

### 2.2 Two writers on the same tables during shadow mode (sections 12 and 14, step 5)

From step 5 the bridge writes the store's `content.page` and `content.page_revision`, while the
deploy-time warehouse loader still reconciles the same tables as derived data, with its own soft-retire
rules and per-commit grain.

**Change.** Give the store its own tables (for example a `store` schema, or new names), or rename the
warehouse's per-commit table (for example `content.git_revision`) before step 5. Flip `meta.table_class`
to *authoritative* at cutover; the loader already refuses to touch authoritative tables, so that flip is
the right lock.

### 2.3 The bridge can publish content before the code that accepts it (section 11)

"Run after the deploy job when the push also changes code" is a rule per workflow run, but the bridge
reconciles against HEAD. Sequence: push 1 changes code and content and starts a 25 to 40 minute deploy;
push 2 is content only; push 2's bridge run reconciles HEAD, which includes push 1's content, before push
1's deploy finishes. Validation at the door may refuse that content, but a 4xx stops the bridge and opens
an issue, which is the wrong outcome for an ordinary race.

**Change.** Before submitting, the bridge compares the deployed code commit (from `/api/version`) with
the latest code-changing commit in `expected_checkpoint..HEAD`. If the deploy is behind, it exits cleanly
without submitting; the deploy job's own bridge step reconciles afterwards. Add this case to test 9.

### 2.4 The redaction touch list misses three places (section 10)

- the step 4 blob provider's private container of changed sources;
- the CC BY bulk download in the `datasets` container (roadmap, "Now" item 2);
- article snapshots in the `articles` container (roadmap, "At submission" and "Database layer" item 3).

Startup level 4 (section 9.4: the git working tree in the deploy package) also has no suppression copy.
Content-only pushes do not redeploy, so that tree can predate a redaction, and level 3's bundle can too.

**Change.** Add the three locations to "Everything a redaction touches". Ship the current suppression set
inside the deploy package, and at level 4 fail closed for any page whose text cannot be checked against a
suppression set.

### 2.5 Production versions hash module source, but not the data the module reads (section 9.3)

If the renderer or analyzer reads files outside its module (KaTeX macros, the shortcode registry, the
stop list, stemmer data, sanitizer allowlists, templates that affect the cached body), a change to those
files leaves the production version unchanged and stale artifacts are reused.

**Change.** Derive each production version from the module source, the pinned dependency versions, and
the hashes of every data or configuration file the module reads. A CI check can enforce that each
artifact kind declares its files.

### 2.6 The out-of-memory victim (section 9.1; answers part of question 2)

The server and the builder share one cgroup memory limit. When the cgroup runs out, the kernel kills the
task with the highest badness score in it, which is driven mainly by resident size, so the likely victim
is the ~765 MB server, not the builder.

**Change.** The builder writes `1000` to `/proc/self/oom_score_adj` at startup, so it is always the
victim. Raising one's own `oom_score_adj` needs no privilege (lowering it does); likewise raising
niceness (`nice -n 10`) needs no privilege (lowering it does). Optionally cap the builder's memory as
well (`RLIMIT_AS` or a child cgroup, if B1 allows it). **Verify on B1 in step 2:** read back
`/proc/<pid>/oom_score_adj` and the builder's nice value; run a deliberate over-allocation in the builder
with the server under query load and confirm the server survives.

### 2.7 Phase A acceptance is undefined (section 5, invariant 3)

Invariant 3 requires the current revision to be *accepted*, but in phase A bridge changesets "publish
directly" (section 6) and no `moderation_decision` row is described.

**Change.** State that a changeset from the bridge principal is accepted by policy, recorded either as a
decision row by the bridge or as a rule on `origin`, so the invariant can be checked.

---

## 3. Answers to the questions in section 16

1. **Memoized keys.** Complete and cheap, with the exception of 2.5: keys must cover configuration the
   renderer and analyzer read, through the production versions.
2. **The builder as a separate process.** Sound. See 2.6 for the OOM victim, `oom_score_adj` and `nice`.
   Measure both processes' memory from the cgroup's `memory.stat`, as section 8 already plans.
3. **Code deploys.** The format and production split with the deploy gate is enough to keep startup
   within the limit, once 2.5 is fixed.
4. **Suppression first.** The remaining window is acceptable once 2.4 is fixed (deploy-package copy of
   the suppression set, fail closed at level 4).
5. **The reconciling bridge.** Three cases lose or duplicate work today: a revert (2.1), content racing
   its code (2.3), and a force push after the phase A redaction runbook. In the last, the stored checkpoint
   is no longer an ancestor of HEAD, so `expected_checkpoint..HEAD` is not a valid credit range. The
   bridge should detect a non-ancestor checkpoint and stop with an issue rather than compute credits from
   a rewritten range; the runbook's checkpoint reset then lets it continue.
6. **The blob provider.** Sound enough to end the content hold, provided its source container is in the
   redaction touch list (2.4).
7. **Simplicity.** In phase A the bridge is the only writer and its compare-and-swap already makes retries
   safe, so these can wait for phase B: `api.idempotency`, `content.moderation_decision`, the publish and
   reject endpoints, and the export. Opening GitHub issues from the instance needs a repository token
   stored on App Service; `ops.apply_failure` plus an email alert may be enough until phase B.
8. **Two state values.** A point-in-time restore creates a new database, so `store_epoch` can be derived
   from the database's own identity instead of a runbook step: for example a hash of the server name, the
   database name and `sys.databases.create_date` for `DB_NAME()`. Then `(store_epoch, state_version)` is
   one ordered value that a restore cannot make look old, and the random `state_token` is no longer
   needed. **Verify with the quarterly test restore:** confirm the restored database's `create_date` is the
   restore time and differs from the source's.

---

## 4. Smaller notes

- **Intake and the content plan.** `intake-plan.md` keeps its own "write it" list (section 7). Feed it into
  `content-plan.md` so the content plan stays the one master queue. Intake phases 1 and 2 are a good use of
  the time while the store is built, since they write nothing to the site.
- **Intake reading the site's vectors.** Once vectors live in bundles, intake should read them from the
  current bundle or the warehouse, keyed by the same encoder version, rather than from the running site.
- **Claim ids** (`content-store-and-review-design.md` 2.2) include the section anchor, so renaming a heading
  churns every claim id in that section. Worth measuring in pilot 1.

---

## 5. Recommended order

1. **Housekeeping.** Tag the paper-submission commit and store the snapshot; replace Part 1 of
   `content-store-and-review-design.md` with a stub; refresh the roadmap; add the generated facts file.
2. **Three decisions for the owner.** Keep the content hold, or add the interim cheap-publish path (1.1);
   the tree migration before or after import (1.2); the store's table names (2.2).
3. **Draft 9.** Findings 2.1 to 2.7 and the change in answer 8. Small enough for one review round.
4. **Build step 1** (the `Site` object) **with step 2's measurements on B1**: `/tmp` filesystem type,
   cgroup `memory.stat` with both processes running, `oom_score_adj` and `nice`, byte determinism. Several
   choices in draft 9 depend on those numbers.

## Claims in this review to verify before relying on them

| Claim | How to verify |
|---|---|
| A cgroup OOM kills the task with the highest badness, driven by resident size and `oom_score_adj` | over-allocate in the builder on B1 with the server under load; see which process dies with and without `oom_score_adj=1000` |
| Raising `oom_score_adj` and niceness needs no privilege | read back both values from `/proc` in the builder on B1 |
| A point-in-time restore gets a new `create_date` | quarterly test restore: compare `sys.databases.create_date` on source and restored database |
| Git history contains reverts (A, B, A) | scan `content_sha256` per page in `content.page_revision` for a hash that reappears after a different one |