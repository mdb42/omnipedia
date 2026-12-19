# Design: the tree migration

Status: draft 4 (2026-12-18; the owner's answers, and what building release 1 showed, #373); releases 1 and 2 shipped (#373, #374), release 3 in review with its acceptance run (`docs/reviews/2026-12-18-tree-migration-acceptance.md`); after Codex's review of draft 1 (verdict "block as written"; its findings and what
became of them are in the last section). Row 6 of `docs/plan.md` 3.1, the mechanical part: Academics and the Library
become one Library of flat collections, every page has one parent, URLs move to `/library/<slug>`. No prose changes;
the wording pass waits for the new style guide (`design/library-writing-brief.md`).

## Target

- **One directory, one URL form.** Every page in `app/content/library/<slug>.md` (flat: every glob in the code is
  non-recursive), served at `/library/<slug>`. `section` stays in the code as the physical directory, so after the
  move it is `library` for every page; hashing, history, snapshots and materialization keep using physical paths.
- **One parent.** Frontmatter `parent: <slug>` replaces `topic:` and `course:`. A **collection** is a `type: topic`
  page with no parent, ordered on `/library` by `order:`, exactly as roots are recognized today; no new page type
  (the warehouse's `type` check allows only `article` and `topic`).
- **Collections:**

  | Collection | Contents |
  |---|---|
  | `information-retrieval` | the Library collection; CSC 790's ten topic pages become its first units |
  | `statistics` | the Library collection; MTH 645's twelve topic pages (already listed on it) become its first units |
  | `abstract-algebra` | new page; MTH 532's ten topic pages |
  | `evolutionary-computation` | new page; CSC 742's nine topic pages |
  | `language-models` | new page; `language-models-from-scratch` stays, with its slug, uid and reviews, as its first unit (superseded before merge: see "Landing page" under release 3) |
  | `data-science`, `anthropic-research` | unchanged |
  | `about-this-site` (unlisted) | new page; `how-this-search-works`, `how-the-content-analysis-tools-work`, later pages on how the site works |

  **Unlisted collections** (owner, 2026-12-18): `listed: false` on a collection page keeps it off the collections
  on `/library` and out of the per-collection tables on the home page and `/stats`. Everything else treats it as a
  collection: its pages have a parent and a breadcrumb, are searched, are in the sitemap and `llms.txt`, and
  `/api/browse` lists it with `"listed": false`. Its pages are reached from the site features they describe and from
  the About page. The tree validator allows `listed` only on roots, with the value `false`.

  No slug is renamed, so no new alias is needed; none of the new slugs is in `pages.lock.json` (checked). ENG 684 is
  retired. Course units come first in each merged collection, in the outline's order; ordering by subject is a later
  edit of the collection page.

## Releases

Each release is one PR, merged with a merge commit (never squashed, so commit ids and rename edges survive), and the
next starts only after it is live.

### Release 1: gates (code only)

- **Compatibility before the warehouse.** `reconcile.py` hands a published snapshot to the warehouse (`:75`) before it
  checks the content's compatibility (`:103`). Move the check first; the warehouse loader (`apply_published` and the
  startup thread) also refuses a snapshot whose `compatibility_version` exceeds `SUPPORTED_COMPATIBILITY`.
- **One tree validator** (`app/tree_rules.py`), run by CI (`check_text.py`'s step), the publisher (`publish.py`, before
  writing anything) and the builder: raw frontmatter, before `wiki.py` substitutes defaults. Rules: no duplicate keys;
  not both `topic` and `parent`; every parent exists, is a topic page and is not an alias; no cycles; every page
  reaches a root; roots have distinct integer `order:`; no `course:` without the legacy layout. In release 1 it
  checks today's tree in its legacy form (the two pages without a parent are allowed by name until release 3).
- **Suppression gate.** The publisher refuses to publish a *new* commit while any current file's source hash is in the
  suppression record (blob record united with the git mirror); republishing the commit the pointer already names, as
  step 4 does when only the record changed, stays allowed. While a redaction is unfixed, every hourly publication of
  a newer commit therefore fails and the staleness check opens an issue until the fix commit lands; that is intended.
  The publisher cannot protect the migration itself (after the rewrite the hashes no longer match), so the release-3
  migration script must call `unfixed_redactions(store)` with the blob record before it edits anything, and refuse.

### Release 2: a review hash beside the source hash (code, ledger, warehouse migration)

The source hash (`content_sha256` of the whole file) stays exactly as it is everywhere: it is the suppression key, the
store's object key, the warehouse's redaction key and its revision identity. Review status gets a second hash.

- **Review hash:** SHA-256 of the file (CRLF as LF) with the lines of the keys `topic`, `parent`, `course` and `order`
  removed from the parsed frontmatter block only (between the first two `---` lines; the body untouched; a file with
  duplicate keys or a malformed block has no review hash). `type`, title, summary, tags, dates and the body stay in
  it. It answers one question: has the text a reviewer read changed?
- **Ledger:** a new column `review_sha256` (the ledger's reader already upgrades old headers, `ledger.py` `ensure`).
  `ledger add` writes both hashes. Backfill (`tools/analysis/rehash_ledger.py`): for each row with a
  `content_sha256`, find the blob with that whole-file hash in the page's history (following renames and
  `SLUG_ALIASES`); write its review hash. Unmatched rows keep an empty `review_sha256` and are listed in the PR.
- **Review status** compares the review hash when the latest row has one, else the source hash as today.
- **Warehouse** (migration `0009`, additive; backup first, applied by hand): `content.page.review_sha256`,
  `content.revision.review_sha256` (backfilled by the loader from the blobs it already hashes) and
  `review.ledger.recorded_review_sha256`; the `outdated` view and reviewed-revision matching use the review hash when
  both sides have one. Also `content.revision.mechanical bit` (see release 3, History).
- Acceptance: page by page (not aggregate counts), review status is identical under both hashes on the current tree,
  and identical before and after a test commit that changes only `topic:` lines; title, summary, body and link
  edits all count as changes.

### Release 3: the migration (code and content together)

**Precondition:** release 1 is deployed and running on every instance before release 3 merges; older loaders do
not check compatibility, so the bump protects nothing until then.

Shipping the new code and the new tree in one release avoids code that must serve both trees. The content
compatibility rises to 2 in the same commit (`app/content/COMPATIBILITY` and `SUPPORTED_COMPATIBILITY`): the publishing
job may publish the new tree before the deploy lands, and older workers, and since release 1 their warehouse
loaders, refuse it (`incompatible`) until the new code arrives with its own shipped generation.

**Commits inside the PR**
1. Code: `parent:` read everywhere `topic:` is read (`wiki.py`, `site.SOURCE_FIELDS`, `render_cache` key, `assistant`,
   `search.collection_members` and `search-core.js`, `suppression.neighbours`, `home_stats`, `load.py` staging into
   `topic_slug`, `lint.KNOWN_KEYS`, `tools/analysis`, `facts.py`, `export_dump.py`); breadcrumbs walk `parent` to the
   root; `COURSES`, the `/academics` views and templates, the Academics nav item and the per-course counts go; the
   tree validator switches to the parent layout: `topic:` and `course:` are refused, an empty `parent:` is an error,
   `listed: false` is allowed on roots only, and an unlisted root needs no `order:`.
2. Move only: `git mv app/content/wiki/*.md app/content/library/` (identical bytes, exact rename detection).
3. Structure only, by a script that refuses if the suppression gate fails: `topic:` to `parent:`; course topic pages
   get `parent: <collection>` and lose `course:`; the new collection pages (short, from the outlines' own
   descriptions; uids from `update_page_lock.py`); the two prose links to `/academics/...` pointed at collections.
4. After the review (Codex, #376): `app/content/hash-predecessors.json` records, for each page the structure commit
   rewrote, its new source hash against the previous one (`migrate_tree.py --predecessors 33c99077 7d270b8b`; a
   future run writes it itself), and for the two collection pages edited afterwards in the PR, their newer hash
   against the structure commit's (`--predecessors 7d270b8b 74fd9010`), and the landing-page edits
   (`--predecessors 5e2cefc7 29ad6094`), so every chain reaches the hash before the
   migration. CI checks this (`migrate_tree.py --verify-predecessors`): every page whose text differs between
   `65cd3650` (main before the PR) and `29ad6094` (the PR's last page edits; both fixed in the script) must
   reach its old hash through the map; later edits, of pages or of the map, fall outside that range. A load unites the loaded commit's or snapshot's map with the deployed
   tree's (`warehouse_load.refusal_set`), so a historical commit without the map (the structure commit itself) or an
   older snapshot cannot bypass it. Known limitation: the warehouse hashes the committed bytes while the site
   normalizes CRLF to LF; no page blob at the PR head contains CR, so the two agree today, but a page committed with
   CRLF would make a predecessor-based redaction miss its warehouse row. A page counts as redacted when its own hash or a predecessor is in the record: on
   the site (410/503 and provenance), in the publisher's gate and its recheck, in the builder, and in the warehouse
   loader's refusal and scrub. So a redaction of a page's text as it stood before the migration, recorded after the
   structure commit, still holds. An ordinary edit records no predecessor: a fix commit still ends a redaction.

**Landing page (owner, 2026-12-18, before merge).** Each listed collection's summary is one sentence of about 25 to
35 words (a test fails above 40). The `/library` panels show "N units · M articles" counted from the tree (any depth)
instead of the tags, which stay in the frontmatter; cards keep their own height. A collection may hold articles
directly, units, or both, and a unit may hold units (tested on a fixture tree in `tools/test_tree_depth.py`). The
`language-models` collection page, never published, was removed: `language-models-from-scratch` is Data Science's last
unit until the planned Artificial Intelligence collection takes it, and its lock entry was dropped
(`update_page_lock.py --forget`). The edited pages have predecessor entries like the rest. (2026-12-19, after release 3: Data Science was split by subject and the walkthrough is a unit of the new Artificial Intelligence collection; the edits fall outside the verified range and need no predecessor entries.)

**Operating the merge (release 3).** The warehouse kept no commit-depth watermark (Codex, #376, finding 3) when release 3
merged; plan row 6a adds one (below). Without it, while old and new workers overlap, a redaction raises the suppression version, and an old worker, refused the new snapshot, may
then load its own pre-migration snapshot under the new version after the new worker's load, restoring the old layout.
So no redaction is made from the merge until the steps below are done:
1. Before merging, confirm the suppression version is settled: `/api/version` reports `suppression` 0, unchanged, and
   no redaction is pending in the `redact` workflow.
2. After the merge, wait for the deploy run to complete and for no old worker to remain: `/api/version` reports the
   merged commit on every one of repeated requests over a few minutes.
3. Then check `meta.[load]`: the latest `succeeded` row must be the merged commit (or a later one), not an older
   commit.
4. If it is not, reload the merged commit by hand (`python tools/db/load.py` from a checkout of main at that commit)
   and check `meta.[load]` again. Only then lift the freeze.

**The watermark (plan row 6a, migration 0010).** Each load records its commit's first-parent depth on main in
`meta.[load].commit_depth` (the snapshot header's `commit_depth`, else the published pointer's or the deploy's
`.commit-depth`; unknown for a commit not on main's first-parent line). Under the load lock, before anything is recorded,
and again in the reconciling transaction once the write lock is held, a load of a commit with a smaller depth than the
latest succeeded load that recorded one is refused (`older than loaded` in `/api/version`'s `warehouse.last`), as is
one at the same depth with a different commit or of unknown depth (`not comparable`: on first-parent main every commit
has its own depth, so one of the two is off main or history was rewritten, and the database keeps what it has). A
refusal is final for its key and writes no row, so it is no failed attempt; the same commit under a newer suppression
version still loads. Going back is explicit: `tools/db/load.py --commit <sha> --allow-rollback` (or
`--from-snapshot FILE --allow-rollback`), whose load becomes the watermark. Below 0010 the loader checks and records
nothing, as before, so the code deploys first; `load.py --backfill-depth` fills the depth of earlier loads from git. The
freeze above protects against old workers, which never check: it lifts once every worker runs this code with 0010
applied.

Changes to `app/content/.mechanical-commits` reach the site through the store too (row 6a): the manifest's content
state includes its digest (`mechanical_commits`), the publisher uploads it with the dates and revision counts it shapes
(computed where the history is, `app/lastmod.py`), a materialized tree is checked against it, and a change to it alone
no longer deploys (`tools/deploy_needed.py`).

**Section in the APIs.** `section=wiki`, `library` and `research` are all accepted by `/search`, `/api/search` and MCP
`search` and mean everything. The JSON keeps `section` (always `library`); the OpenAPI enum keeps the old values,
marked deprecated, and MCP's instructions and browse descriptions drop courses. `/api/browse/<course slug>` answers
with the collection it became. Instant search drops its URL-prefix section filter; the search page's tabs go.

**Search grouping** keeps today's rule, flat and one level (`search.collection_members` and `group_hits`, mirrored by
`groupHits` in `search-core.js`); only `topic:` is read as `parent:`. A landing page (`type: topic`) lists the
non-landing pages it `[[links]]` to or that name it as their parent. A landing page that has at least one listed page
on the same results page is not shown as a result of its own: it is attached ("in: <title>") to the highest-ranked of
them, with the number of its other listed pages there. Landing pages are never listed by one another, so none folds
under another and a collection never folds into a unit; a landing page whose title holds every query term stays an
ordinary result. (Draft 4 said "a hit folds under its immediate parent landing page"; that described the intent
loosely, and the rule above, unchanged, is what ships.) Expected-output fixtures (nested landings, cross-links, title
matches) are checked on both the server and `search-core.js`.

**Redirects** (computed from the request's generation, straight to the final URL, query string kept; GET and HEAD
answer 301, and other methods are not routed, as today):
- `/wiki`, `/wiki/` to `/library`; `/wiki/<slug>` and `/research/<slug>` to `/library/<resolved slug>`, aliases
  applied once; `/research`, `/research/` to `/library`.
- `/academics`, `/academics/` to `/library`; `/academics/<course>` to its collection (`csc-790` to
  `information-retrieval`, `mth-645` to `statistics`, `mth-532` to `abstract-algebra`, `csc-742` to
  `evolutionary-computation`, `eng-684` to `/library` until the owner's Coursework page exists).
- `MOVED_TO_COURSE` disappears: `abstract-algebra` becomes a real page, `applied-statistics` goes to `SLUG_ALIASES`
  as `statistics`.
- A redirect never lands on another redirect; `www.` paths take two hops (host, then path), accepted.

**History.** Sitemap dates and revision counts should reflect the last edit a reader can see, not the migration.
After the merge, a follow-up commit lists the three commits' ids (stable under a merge commit) in
`app/content/.mechanical-commits`. `lastmod.py` follows renames for dates (it uses `--no-renames` today, which would
date every moved page to the migration) and skips listed commits when counting revisions and choosing the date; the
loader marks their revisions `mechanical`, and "Recently updated" on `/stats` takes the latest non-mechanical revision.
Pages created in the migration (the new collections) keep their real creation date. Until the follow-up lands (a
few minutes), dates show the migration; accepted.

**Caches.** The render cache key includes `parent`; the dense vectors are keyed by passage text and survive; the
search index cache and its ETag change with the generation.

### Before merge: acceptance run

Run on the full repository, against a local store (`STORE_DIR`) and a local SQL Server Express warehouse, before
release 3 is merged; the results go into `docs/reviews/` with the PR. Each is per item, not aggregate:

| Gate | Assertion |
|---|---|
| Rollout | old code with new data refuses it (site and warehouse); new code with old data refuses nothing it shouldn't; new code with new data serves; restart and a rollback to the old deploy behave |
| Identity | every uid before is a uid after; the only additions are the new collection pages; review rows resolve to the same uids |
| Navigation | the exact ordered child list of every page and collection; every breadcrumb chain |
| HTTP | every historical route (old sitemap, `/wiki/`, `/research/`, `/academics/`, aliases, `MOVED_TO_COURSE`) reaches the intended page in one hop with the exact `Location`, for GET and HEAD |
| Rendering | every page's body text, headings, anchors, resolved link targets, backlinks, media and passages are unchanged except on the allowlisted collection pages |
| Search | per query of the known-item evaluation: target uid and rank; grouping fixtures; section aliases; browser parity; hybrid still available |
| Reviews and history | per page: verdicts, changed-since-review, revision matches, dates and counts, on the site and in the warehouse after a real load |
| Provenance | suppress a collection, a unit, an article and a renamed page in turn: own page 410, dependents 503, APIs and search held, warehouse scrubbed, across a generation swap |

## Decided by the owner (2026-12-18)

1. `about-this-site` is a collection, unlisted (above): the site's pages about itself in one place, not beside the
   subject collections.
2. `language-models` is the collection; Karpathy's walkthrough (`language-models-from-scratch`) is its first unit,
   ready for the Neural LMs units. (Superseded before merge, 2026-12-18: the page was removed and the walkthrough is
   Data Science's last unit until an Artificial Intelligence collection takes it.)
3. `evolutionary-computation`, the field's name.

## Review of draft 1 (Codex, 2026-12-18) and what changed

| Finding | Change |
|---|---|
| Redefining `content_sha256` would let redacted text back into the warehouse | the source hash is untouched; a separate review hash (release 2) |
| The warehouse consumes a snapshot before the compatibility check; release A had no gate | release 1 moves the check first and gates the loader |
| A structural edit changes the hash a redaction is keyed on | the suppression gate (release 1) refuses while any redaction is unfixed |
| `language-models-from-scratch` cannot be both an alias and a live unit | no rename: a new `language-models` collection page |
| Code cannot serve both trees as specified | code and content ship together behind the compatibility rise (release 3) |
| A constant `section` breaks physical file lookup | `section` stays the physical directory |
| The warehouse rejects `type: collection` | no new type: roots stay topic pages without a parent |
| The ledger backfill would break revision matching and the TSV header | a new column, both hashes kept, warehouse columns added by migration |
| Redirect gaps: chains, slashes, query strings, `applied-statistics`, a loop for `abstract-algebra` | the redirect list above, one hop, from the request's generation |
| CI cannot stop publication of a malformed tree | one validator in CI, publisher and builder |
| The history-ignore file does not fix sitemap dates or `/stats` | dates follow renames; mechanical revisions marked in the warehouse |
| The review hash excluded `type` and filtered lines blindly | `type` kept; only parsed frontmatter keys removed; malformed blocks have no review hash |
| Search grouping could fold a collection away | flat, one-level grouping with fixtures on both implementations |
| Warm-cache transitions untested | `parent` in the render key; caches covered by the acceptance run |
| Course consumers beyond the listed views (crawlers, error page, MCP, browse) | listed in release 3, commit 1 |
| Step D's aggregate checks could hide substitutions | per-item gates, run before merge |
