# Review: content store design, draft 9

**Reviewer.** Codex (gpt-6.3-astra, reasoning effort high), 2026-12-15, run with `codex exec` in a read-only sandbox in a
folder holding only `content-store.md` (draft 9), `schema.md`, `warehouse-schema.md` and `tools/db/migrations/*.sql`.
The prompt asked for an independent review and the answers to section 16; it did not include the earlier reviews
except as recorded in section 18. Kept verbatim below.

---

# 1. Verdict

I would approve the direction and the first three migration steps. I would not approve the SQL cutover as designed. Reconciliation, immutable serving generations, content-addressed artifacts and the independent search oracle are sound choices for this site. Draft 9 fixes several real problems, but its strongest guarantees still fail under ordinary combinations of events. Redaction can be undone, the warehouse and store still have conflicting writers, a successful code deploy can leave the old artifacts in service indefinitely, and the bridge can silently lose history. Most of these problems can be fixed by making the boundaries between systems more explicit. A few are good reasons to build less.

# 2. Findings, most severe first

## 1. Critical — Redaction can be lost between SQL, blob storage and recovery

**Sections 5, 7.2, 9.4, 10, 12, 15**

The redaction transaction commits in SQL. The suppression blob and backup are written afterwards. These are three separate operations, with no recovery protocol connecting them. The recovery table promises zero loss.

**Failure scenario.** The owner redacts A. SQL commits, but the process dies before writing the blob. A restarting instance reads the older, perfectly readable blob in preference to SQL and serves A. Restore SQL to yesterday and all three surviving copies can now agree that A is public.

There is another race. Two redactions commit in order, but their blob writes finish in reverse order. The older suppression set overwrites the newer one.

**Change.** Treat suppression as a small, durable, monotonically growing record with its own version and recovery procedure.

- Record pending replication in the SQL transaction.
- Update the external copy using conditional writes and a union of known suppressions.
- Retry incomplete replication independently of the original request.
- Reconcile suppression from all available sources before serving or accepting submissions after a restore.
- Make the redaction response distinguish locally committed, externally durable and applied to serving instances.

If zero loss is required even when SQL is restored immediately after a redaction, establish an independent durable record before acknowledging success. Otherwise state the actual loss window.

The current export-to-backups sentence does not establish that guarantee.

## 2. Critical — Filtering the redacted page does not suppress its text elsewhere

**Sections 7.3, 7.4, 10, 17**

A rendered body includes titles of linked pages. Token records and passages include resolved link text. The suppression procedure filters affected pages, but the derived information has already crossed page boundaries.

**Failure scenario.** Page A has a title containing personal information. Page B links to A using `[[a]]`. A is redacted while the builder is failing. A returns 410, but B still displays the title, its snippet contains it, and spelling suggestions may expose its distinctive terms. A bibliography entry derived from A may also remain available.

The phase A procedure makes this worse. The owner first replaces A and then redacts its previous hash. The suppression set's list of affected *current* page UIDs can now be empty while an older serving generation still contains A.

**Change.** Define suppression against the actual generation being served. Check its source hashes against the suppression set. Keep enough provenance to identify bodies and projections containing resolved information from suppressed sources.

For a site this size, temporarily disabling search, suggestions and affected aggregate views while producing a clean generation is reasonable. An emergency visibility operation can afford to be conservative.

Include the visibility version in response validators. A generation-only `ETag` can otherwise produce a 304 for a representation that should have disappeared after suppression.

Also define the guarantee precisely. A whole-file hash prevents exact republication. Adding a newline or changing frontmatter produces another hash while retaining the offending material. The owner needs a separate procedure for identifying and removing substantive copies.

## 3. Critical — The shared `content.page` insert cannot work as described

**Sections 5, 12, 14 and `schema.md`, option A**

The existing table is much more than an identity registry.

Migration `0002_content_core.sql`, lines 71–103, requires all of the following on insertion:

- `section`, `slug`, `type`, `title` and `word_count`
- `content_sha256`
- `first_load_id` and `last_load_id`, both referencing `meta.[load]`

It also enforces global slug uniqueness. Both active and retired rows participate.

**Failure scenario.** A new page arrives through the bridge before the next warehouse load. The bridge cannot insert its identity alone. It must manufacture a warehouse load or populate warehouse-owned descriptive fields. A concurrent loader can have a different description or slug for the same UID. A renamed page can also leave an old warehouse slug occupied when the store tries to insert a new page.

`UNIQUE(page_uid)` prevents duplicate identities. It does not make competing inserts idempotent or resolve the other constraints.

**Change.** I would choose option B, with a small independent `store.page` keyed by `page_uid`, and map warehouse rows to it by UID. The existing warehouse can then lag, fail or be rebuilt independently.

If retaining option A matters, extract an actual identity table first. Give it one insertion procedure, with explicit concurrency handling, and make both descriptions reference it. That is a larger migration than the proposed rename.

The revision-table split itself is correct. The shared page table defeats much of its purpose.

## 4. Critical — The bibliography still has the two-writer problem draft 9 claims to remove

**Sections 4, 5, 11, 12 and `schema.md`**

`bib.work_alias` already exists. Migration `0004_bibliography.sql`, lines 90–96 and 280, makes it a derived table referencing the warehouse's `bib.work` through `work_id`. The loader also stages it.

Section 12 proposes importing authoritative aliases into that same table. `schema.md` omits both proposed authoritative bibliography tables from its store inventory.

**Failure scenario.** The store records a work merge. The next warehouse refresh reconciles aliases from an older lock file and removes it. Alternatively, marking the table authoritative stops that part of the loader. A new work created by the publication transaction also needs an identity before its warehouse row exists.

There is a related omission. The bridge reads the page lock and ledger, but its specified input does not include bibliography identity changes. Phase A therefore cannot reliably reproduce those decisions from git.

**Change.** Give authoritative work identities and aliases their own tables, with stable public keys independent of warehouse surrogate IDs. Make the warehouse project them. Include the bibliography lock and overrides in the bridge and rollback protocol, or explicitly keep those files authoritative throughout phase A.

## 5. High — A code-only deploy can leave old artifacts in service indefinitely

**Sections 7.2, 7.3, 9.2–9.4, 15, 17**

Reconciliation stops when the store state is unchanged. Bundle promotion requires a higher `state_version` in the same epoch. Neither condition accounts for a change to the code producing the artifacts.

**Failure scenario.** State 42 is live. A deploy changes the analyzer. CI builds an excellent replacement bundle for state 42. The existing pointer cannot advance under the stated rule. Startup chooses the format-compatible old bundle. The instance polls SQL, sees state 42 and stops. No content change arrives for a month.

For a sanitizer fix, serving the old format-compatible rendered bodies could also preserve the defect the deploy was intended to remove.

**Change.** Distinguish three identities:

| Identity | Purpose |
|---|---|
| Authority state | Detect content and visibility changes |
| Build identity | Identify the code and inputs that should produce the artifacts |
| Generation digest | Identify the artifacts actually served |

Reconcile when either desired content or desired build identity differs. Scope bundle pointers by deployment or build identity, or promote them through a separate deployment-controlled operation. Allow a deploy to declare older artifacts unsafe to serve even when their format remains readable.

Make `/api/version` report all three values. Section 6 currently equates the generation identifier with the manifest hash, contradicting section 7.3.

## 6. High — The bridge's code check can still submit too early or never submit

**Sections 6, 9.3, 11, 15**

The new wait rule handles the simple case of one content push following one unfinished deploy. It does not define a sufficient ordering protocol.

**Failure scenarios.**

- Code commit C is followed by content commit D. The deployed package reports D. Comparing C and D for equality waits forever even though D contains C.
- The checkpoint already includes C. Production rolls back to code preceding C. The next content-only range contains no code change, so the check misses the rollback.
- The bridge checks `/api/version`, then a deployment replaces the responding process before the changeset arrives.
- The bridge exits successfully because code is missing. The deploy fails, is cancelled, or finishes without executing its bridge step. No subsequent push occurs.
- Two runs read the same checkpoint. One advances it. The other receives a checkpoint conflict, which section 11 variously describes as a reason to reread and as a terminal 4xx.

**Change.** Make code compatibility an explicit requirement of the desired tree, independent of the checkpoint range. Check it again at submission. For this site, an application/content compatibility version raised when necessary may be enough.

Have a scheduled reconciliation retry outstanding work and alert on the age of the gap between `main` and the checkpoint. Distinguish stale checkpoint, incompatible deployment, validation refusal and transient failure.

The ancestry check is worth keeping. Fetch sufficient history, distinguish missing history from rewritten history, and compare the actual current `main` tip. After a rewrite, reconcile the tree and repair credit provenance before advancing the checkpoint. Blindly setting it to HEAD can discard unpublished changes.

## 7. High — Reconciliation of current trees loses the history the store promises to keep

**Sections 0, 2, 5, 11, 17**

Reusing a distinct text revision is correct. Collapsing all intervening commits into the final tree is a separate decision that contradicts the stated history and review requirements.

**Failure scenario.** The checkpoint contains A. Two commits publish B and then A before the bridge runs. The final tree is identical to the checkpoint. The bridge finds no page difference, records no publication events and may never import B. A ledger row reviewing B can arrive in the same range.

The import test expects two revisions and three events for A, B, A. The incremental bridge can produce one revision and one event for the same history.

Credits from all intervening commits do not repair this. They may attribute a final text to someone whose entire contribution was removed.

**Change.** Decide which history SQL promises.

My preference is to reconcile current state for serving while importing the missing git revision history separately, idempotently, by commit and page. Preserve the distinction between a commit, a submitted text and a public activation. Only create publication events for the things the product defines as publications.

If intermediate commits deliberately do not count, narrow the goals and explain how reviews of intermediate texts are resolved.

## 8. High — Acceptance belongs to a submission or publication decision

**Sections 5, 6, 10, 11**

The phase A origin rule resolves the immediate ambiguity for newly imported revisions. It becomes unsafe when combined with revision reuse and phase B.

**Failure scenario.** A contributor submits a previously accepted text through the API. Its existing revision has `origin = git-bridge`. The reuse rule moves the current pointer back to it. The origin rule considers it accepted even if the new submission has not been moderated.

Conversely, a text first submitted and rejected through the API can later arrive through an authorized path. Its original origin and decision are still attached to the reused revision.

A related problem appears during redaction. The latest unredacted revision could be rejected, pending, incompatible with the current hierarchy or nonexistent.

**Change.** Keep text immutable and deduplicated. Record the submitting actor, base, summary, origin, decision and credits on a submission or publication occurrence. In phase A the authorized bridge can approve that occurrence automatically. In phase B require an explicit applicable decision.

On redaction, select a previously published, eligible revision, validate the resulting tree, and retire or suppress the page if no safe replacement exists.

## 9. High — The proposed restore epoch is an assumption, and the bundle protocol cannot change epochs

**Sections 5, 9.2, 9.4, 12, 15**

A hash of database metadata is a useful diagnostic. I would not make correctness depend on undocumented lifecycle properties of that metadata.

There is a deterministic defect even if every platform assumption proves true.

**Failure scenario.** The current bundle pointer names epoch E1, version 500. A restore creates E2, version 470. The writer only advances the pointer within the same epoch. No E2 bundle can replace it under the specified rule. Startup explicitly permits E1 bundles, potentially serving content that the restored authority no longer recognizes.

A database rename also changes `DB_NAME()` if the reported name follows the rename. That creates a new epoch without a restore.

**Change.** Issue an explicit random incarnation ID as part of activating a recovered database. Make the recovery procedure refuse traffic until suppression is reconciled, the incarnation is established and the bundle namespace is selected. Fence writers from the previous incarnation.

Keep the incrementing version within an incarnation. Retaining a random change token is inexpensive insurance if recovery cannot reliably enforce that procedure.

The epoch is also missing from the bridge's compare-and-swap condition. A restored checkpoint can have the same SHA as an earlier incarnation.

## 10. High — The manifest does not contain or identify all the inputs the builder needs

**Sections 7.1–7.3, 9.1, 11, 14**

The manifest contains hashes of reviews and bibliography identities, but reconciliation fetches only missing page sources. The builder is supposed to be a pure function of the manifest, sources and cache.

**Failure scenario.** A review changes at state 40. The instance reads its manifest. A second review changes at state 41 before the builder fetches review rows. The builder now combines state 40's declared hash with state 41's records. An empty-cache build cannot reproduce the result from the specified inputs.

Asset references, asset hashes, bibliography overrides and identity data have similar gaps. The blob provider needs a complete solution before SQL exists.

**Change.** Specify a complete, immutable input snapshot. At this scale, include review records and bibliography mappings directly or publish them as content-addressed auxiliary files. Verify each fetched object against its declared digest. Publish the manifest last, after every referenced object is available.

Define the authenticated API used by the bridge, deploy gate and export to obtain that snapshot and the checkpoint. Section 6 currently lists a state endpoint returning only a hash.

## 11. High — Step 4 needs its own publication concurrency and rollback protocol

**Sections 4, 9.2, 14**

The blob provider is the first production publishing system. The detailed bridge protocol arrives later.

**Failure scenario.** A push for commit A starts uploading. A newer push B finishes first. A then reads the current blob ETag, increments the version and publishes its older tree. The version increased while the content regressed.

A conditional write alone detects conflicting writes against the same observed version. It does not establish git ancestry.

After SQL cutover, switching back to the blob provider also assumes someone has kept its manifest and sources current.

**Change.** Use one reconciliation algorithm for both publishing jobs. Select the current `main` tip, record its SHA in the manifest, verify ancestry, upload immutable inputs, conditionally advance the pointer and reread HEAD on a conflict.

Before switching providers, demonstrate that both represent the same accepted state. For rollback, either keep the blob provider current or rebuild and verify its manifest before switching. Include suppression and bibliography identities.

Step 4 also needs a concrete emergency redaction procedure before the SQL API exists.

## 12. High — The tree migration changes review hashes and historical compatibility

**Sections 5, 14, 17; migration 0005**

Moving the tree migration into git is sensible. The claim that no review is pinned to a pre-tree hash is false. The statement that no content pages need rewriting also directly contradicts step 4a.

**Failure scenario.** A reviewed page changes `topic:` to `parent:`. Its whole-file hash changes. Its existing review remains pinned to the old text, as it should. The warehouse's `review.page_review_status` compares the last reviewed whole-file hash with the current one and reports it outdated.

Migration `0005_review_ledger.sql` also documents 685 earlier rows without recorded hashes. Its schema permits inferred and unmatched revisions. The proposed store record loses that distinction. The actual number remaining in today's ledger requires inspection.

A historical revert can restore a page with the old frontmatter schema and routes.

**Change.** Preserve original source bytes and review provenance, including recorded, inferred and unknown matches. Define which review kinds apply to an unchanged body after a metadata change. Report whole-file review status separately where needed. Never silently upgrade an inferred match to an exact one.

Version the interpretation of historical frontmatter. Require old texts to pass current publication validation before they can become current again.

Reconcile the warehouse's `type`, `topic_page_id`, `course`, route representation and staging columns with the new tree. `content.page_alias.old_route` stores full paths, whereas `content.route.slug` alone cannot distinguish all historic URL prefixes.

## 13. High — The builder has no reliable memory isolation

**Sections 3, 8, 9.1, 15, 17**

Raising `oom_score_adj` is a useful mitigation on Linux. It is not a guarantee that the server survives memory exhaustion. The actual outcome depends on the memory controller, process eligibility, group-kill settings and hosting supervisor. My confidence in the general Linux distinction is high. The behavior of this particular B1 environment is unverified.

**Failure scenario.** A large rebuild and simultaneous queries exhaust the container's memory allowance. The hosting environment terminates the process group, or the server spends long enough under memory pressure that requests time out before a victim is selected. Automatic retries reproduce the outage.

**Change.** Introduce a measured admission threshold, a builder memory budget, bounded encoder batches and a watchdog that aborts the builder before the observed danger point. Limit numerical-library thread pools explicitly. Stop repeated builds of the same state after a resource failure and alert.

Run deliberate exhaustion tests on a disposable instance with the same configuration, never on the serving site.

Also correct the statement that metadata edits never load the encoder. Changing a popular page's title changes resolved link text in other pages and can invalidate many passage vectors.

## 14. Medium — Production-version hashing still misses important inputs

**Sections 7.3, 9.3, 17**

Adding data files to production hashes is a good correction. The claim that an input can now never be forgotten goes too far.

**Failure scenario.** A code change alters link extraction or frontmatter parsing. The cached extraction is keyed only by `source_sha256`. A warm build reuses the old extraction and misses a new dependency, while an empty-cache build produces the correct result.

Other examples include imported helper modules, model weights, tokenizer files, environment settings, chunking rules and native libraries opening files outside Python's ordinary file APIs.

**Change.** Version extraction explicitly. Start with a conservative build digest covering application source, dependency lock, model artifacts and configuration. Optimize invalidation granularity only when measurements justify it.

Use a restricted build environment in CI, with an audit hook as a diagnostic aid. Compare warm and empty-cache builds after changing representative inputs, including helper code and extraction rules.

A CI check can establish coverage for the paths it exercises. It cannot prove that no untested path reads another input.

## 15. Medium — The proposed test oracles disagree with the model

**Sections 8, 9.2, 14, 17**

Several acceptance tests are impossible as written.

**Failure scenarios.**

- `publication_event` records publish, retire, restore and rename. A review or bibliography merge changes the manifest without producing any of those events. Folding the events cannot reproduce the manifest.
- Blob and SQL providers have different epochs and independently assigned versions. Their complete generation hashes cannot generally match byte for byte.
- Vector equality within a tolerance permits distinct bytes. Deterministic archive metadata cannot make those bytes identical.
- Two instances on different code versions during a deployment can correctly produce different generations from the same manifest.

**Change.** Define canonical comparisons separately for authority content, public projections, search behavior and archive bytes. Fold publication events against the projection they actually describe. Compare providers after excluding transport and incarnation metadata. Require byte equality for a pinned, reproducible build environment and numerical tolerances where the runtime requires them.

Add tests for every failure scenario above, especially warm-cache reuse after a code-only deploy and redaction during a successful but already-running older build.

## 16. Medium — Warehouse refresh and recovery need a real migration plan

**Sections 5, 10, 12, 14; migrations 0002–0006**

The existing loader cannot simply change its source to the current SQL manifest.

`warehouse-schema.md`, lines 196–209, describes a git-dependent parse, a packaged staging snapshot and loads keyed by commit. Migration 0002 requires a git SHA for `meta.[load]` and a head commit for `stage.page`. Migration 0006 ties authoritative search runs to loads and page identities.

**Failure scenario.** A nightly refresh stages an old snapshot. A redaction removes derived passages. The refresh then finishes and writes them back. Separately, a phase B publication has no corresponding git commit to populate the existing provenance columns.

There is also a migration dependency beyond those named in section 5. Both `review.ledger.reviewed_revision_id` and `search.judgment.judged_revision_id` reference the warehouse revision table (`0005:62`, `0006:143`). They must retain that meaning after the rename.

**Change.** Specify the warehouse's snapshot identity, staging format, publication check and redaction coordination. Preserve historical run provenance. Audit foreign keys, named constraints, views, staging tables, authority registry entries and permissions during migration 0009.

`meta.table_class` is a classification table. Its DDL supplies no database-level write protection. Verify the loader guard and permissions independently.

Add authoritative `search.run*` data to the recovery inventory. Budget SQL space for the entire database, including staging, indexes, warehouse text, history and operational growth. The compressed source estimate alone cannot establish that Basic will fit.

## 17. Medium — Phase B export can overwrite an unprocessed contribution

**Sections 4, 11**

The proposed export reconciles SQL into the same branch that receives submissions. A successful git rebase does not establish agreement about the meaning of those submissions.

**Failure scenario.** A PR merges an edit to page A. SQL has not accepted or even received it. The nightly export observes SQL's older A and commits that version over the merge. The next bridge run sees a tree that agrees with SQL. The submission survives only in git history.

A rename or retirement also requires removing old paths and updating identity files. The export currently specifies writing changed pages.

**Change.** Prefer a dedicated export branch or repository for the SQL projection. If `main` must serve both purposes, require an acknowledged submission watermark, stop on unprocessed changes, and reconcile additions, removals, renames, aliases and lock files together.

Defer implementation until phase B. Resolve the direction of authority before implementing it.

# 3. Answers to the section 16 questions

1. **Two page tables.** The conceptual split is good. The actual shared table makes it unsafe. Migration 0002 requires warehouse-owned values and load IDs. I recommend option B. If choosing A, extract identity into its own table first.

2. **Reverts.** Yes, reuse the stored text. Preserve the complete occurrence separately, including the actor, base, decision, credits and time. Exact-text reviews can apply again under an explicit review policy. The existing warehouse view chooses the latest review across all texts, so it will not automatically implement that policy. Export the current text normally.

3. **Derived epoch.** I would not rely on it. A name change can change the digest, and the supplied material establishes no guarantee about creation dates across every recovery operation. Use an explicit incarnation established during recovery. Test metadata as an additional safeguard.

4. **Bridge wait.** Yes, it can publish too early or stall. Code rollback, descendant deployment SHAs, deployment replacement between check and write, failed deployment and lost follow-up execution all need coverage. Enforce compatibility at submission and periodically retry reconciliation.

5. **Startup level 4.** Yes. A temporary unavailable response is appropriate when visibility cannot be established. Apply the same reasoning to levels 1–3. The distinction between an old bundle and an old git tree does not make the former safer. State explicitly whether availability or suppression takes precedence during a prolonged outage.

6. **Declared files.** Use a restricted filesystem for enforcement and an audit hook for useful error messages. Include native dependencies and subprocesses in the restriction. Prefer one conservative build digest initially. An audit hook alone cannot establish complete input coverage.

7. **Tree before import.** Keep it in git. It is easier to review and reverse there. The costs are changed source hashes, historical compatibility, redirects and warehouse migration. Produce a before-and-after report covering UIDs, aliases, body hashes, review statuses and search results. Specify how a page merger preserves history and redirects.

8. **Simplicity.** Defer general contributor identities, broad API scope machinery, moderation, public history endpoints, external contribution export and fine-grained build invalidation. Keep authenticated bridge and owner operations, durable suppression, review provenance, recovery tests and publication conflict detection.

# 4. What could be simplified or dropped

### Make the blob provider a deliberate stopping point

Step 4 addresses the highest-priority operational goal. It may provide everything the owner needs for closed authoring for some time.

Run it long enough to measure actual publication latency, memory, reliability and maintenance cost. SQL authority becomes more compelling when submissions originate outside git. The owner can retain that destination without making the transition an immediate obligation.

### Separate the publishing decision from the search rewrite

The current migration requires the compact search implementation before publishing without a deploy. That couples the end of the content hold to one of the most technically demanding parts of the project.

Measure whether the existing search engine can support a temporary reconciliation path at today's corpus size. If it cannot fit safely, keep the current ordering. Either way, measure before committing to the dependency.

### Drop startup level 4

The deploy package already contains a verified bundle built by the gate. Maintaining another serving implementation from the raw working tree adds complexity precisely when dependencies are unavailable.

If the package bundle and stored bundles are all unreadable, serve a small unavailable page, retain diagnostic endpoints and repair the deployment. Test that path.

### Use fewer authoritative tables in phase A

The draft 9 deferral of moderation, general idempotency and export is sound. The bridge checkpoint is sufficient for atomic bridge retries once its conflict semantics are fixed. Redaction still needs idempotent retries because SQL commit and external replication can finish separately.

A bridge identity and an owner identity are sufficient initially. Preserve attribution as immutable data without building a general account system.

### Keep the publication lock and full array rebuild

Both are appropriate simplifications at this scale. I would retain the deferred segment design as a note and spend no implementation effort on it until measured rebuild latency requires it.

### Simplify alerting

Email alerts from the application are a reasonable replacement for giving it a GitHub token. Verify delivery and cost before relying on the mechanism. Monitor the age of the last successful reconciliation as well as explicit error logs. A bridge that exits cleanly forever emits no failure to alert on.

### Avoid maintaining two credit models

A single occurrence record with credits works for first publication and republication. Keep authored-by information on the immutable text where it belongs, and record who submitted or restored it on the occurrence. Separate `revision_credit` and `event_credit` tables are manageable, but the present division makes it unnecessarily easy to omit the details of a revert.

# 5. Claims in this review to verify before relying on them

The DDL findings above come directly from the supplied migrations. I did not inspect the live database, application source, workflows or hosting configuration. The platform assessments below are offline judgments. The confidence labels distinguish general behavior from the particular deployment.

| Claim | How to verify |
|---|---|
| **High confidence.** The current `content.page` cannot accept an identity-only insert. Concurrent uniqueness violations require explicit handling. | Apply 0001–0008 to a disposable database. Attempt an identity-only insert, then race two complete inserts for one UID and for conflicting slugs. Inspect transaction outcomes. |
| **High confidence.** `meta.table_class` alone does not enforce SQL permissions. The loader's actual enforcement is unverified. | Inspect effective grants under the loader login. Attempt writes to an authoritative test table through both the loader and a direct connection. |
| **High confidence.** Renaming a table does not by itself prove that dependent application queries and view definitions remain correct. | Rehearse migration 0009. Inspect `sys.foreign_keys`, `sys.sql_expression_dependencies`, `sys.objects` and the authority registry. Execute the old and new loader paths and both review and judgment queries. |
| **Medium confidence.** The proposed Azure SQL metadata digest changes on ordinary restores. **Low confidence** that it uniquely identifies every incarnation and remains stable across all other operations. | Record `@@SERVERNAME`, `DB_NAME()`, `database_id` and `create_date` before and after point-in-time restore, database copy, rename, scale change and geo-restore where available. Run the query under the application identity. |
| **Medium confidence.** Azure SQL Basic has the recovery window and isolation defaults assumed in the draft. Actual configuration is unverified. | Inspect the recovery policy and earliest restore time in Azure. Query `sys.databases` for `is_read_committed_snapshot_on` and `snapshot_isolation_state_desc`. Perform a timed restore and measure actual recoverable loss. |
| **High confidence.** SQL application locks and row-versioned reads require correct transaction boundaries to provide the intended guarantees. | Run two publishers and a manifest reader with deliberate pauses between statements. Test successful waits, timeouts, rollback, stale checkpoints and a manifest assembled during publication. Verify actual `sp_getapplock` return codes. |
| **High confidence.** Conditional blob writes alone do not order git commits or protect a multi-object publication. | Run two publishers against a disposable container. Reverse completion order, force ETag conflicts, interrupt uploads and verify that every published manifest references available, verified objects. |
| **High confidence.** Linux `oom_score_adj` influences victim selection without establishing unconditional process survival. **Low confidence** about the actual B1 supervisor and memory-controller configuration. | On a disposable equivalent plan, inspect `/proc/self/cgroup`, `/proc/self/oom_score_adj`, cgroup memory limits, `memory.events` and group-kill settings where available. Repeat controlled pressure tests under query load and record process and container restarts. |
| **High confidence.** Lower scheduling priority does not reserve the CPU for the server. **Medium confidence** about which priority controls App Service permits. | Read back process priorities and thread counts. Benchmark request latency during lexical rebuilds and dense encoding with explicit numerical-library thread limits. |
| **Low confidence.** The draft's exact `/tmp`, `/home`, restart persistence and startup-time assumptions hold for this App Service configuration. | Inspect `findmnt`, `df`, cgroup memory accounting and configured startup limits. Test cold start, restart, redeploy and replacement on a disposable instance. Measure bundle download and unpack time. |
| **Medium confidence.** GitHub Actions concurrency and token-trigger behavior broadly match the draft, but they cannot guarantee that an outstanding publication eventually runs. | In a test repository, queue rapid pushes and overlapping deploys, cancel pending and running jobs, fail a deploy and push with each intended token. Record the actual run order, checked-out SHA, subsequent triggers and final checkpoint. |
| **High confidence.** A Python-level file-open audit alone cannot establish complete input coverage across native code and subprocesses. | Build with a deliberately undeclared file read through Python, a native dependency and a subprocess. Compare audit records with a restricted build environment and confirm which reads CI actually rejects. |
| **High confidence.** The source-size estimate is insufficient to establish database capacity. Actual compression and growth are unknown. | Import representative history and a projected 5,000-page corpus. Measure allocated pages by table and index, peak staging space, free database space and publication latency during warehouse refresh. |
| **Low confidence.** The proposed email alert path is available and affordable under the existing Azure configuration. | Configure a disposable alert, emit a synthetic failure, verify delivery and inspect estimated ingestion and alert costs. Also test a silent reconciliation stall. |