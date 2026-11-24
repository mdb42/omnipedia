# **Architectural review: Content store, draft 5**

**Overall assessment: I endorse the architectural direction, but I would not yet approve the complete design for implementation.** I would approve migration steps 1 and 2, while requesting another design revision before implementing the authoritative content store and publishing machinery in step 4.

The previous rounds of review have been productive. In particular, abandoning the segmented search index in favor of rebuilding compact arrays from persistent token records is a substantial improvement. Choosing SQL as the authoritative store also makes sense given the site's eventual ambitions as an openly contributed research library.

However, I think several of the solutions introduced during the previous reviews have created second-order problems. The individual components are generally well conceived, but the contracts between them are not sufficiently defined.

My biggest concerns are:

- The publish feed does not contain enough information to reliably reconstruct historical states.
- Several supposedly immutable artifacts have cache keys that do not uniquely identify their contents.
- Coalescing events and centrally quarantining them introduce consistency problems of their own.
- Redaction is incompatible with some of the proposed recovery and backup mechanisms.
- The transition between Git-based authoring and database authority leaves a window for conflicting histories.
- The distinction between authoritative, derived, and operational data needs further refinement.

I would resolve those issues before committing to the database schema or publishing protocol.

I have treated the document as a standalone specification, as requested in its introduction. I have not inspected the repository or independently measured the running application, so my conclusions concern the proposed architecture rather than the correctness or performance of its eventual implementation.

## **1. Decisions I strongly support**

| Design decision                                           | Assessment                                                     |
| --------------------------------------------------------- | -------------------------------------------------------------- |
| SQL as the authoritative content store                    | Strongly agree                                                 |
| Immutable revision text                                   | Strongly agree                                                 |
| Permanent page identities independent of slugs            | Strongly agree                                                 |
| One revision API for every contributor                    | Strongly agree                                                 |
| Serving independently of database availability            | Strongly agree, with qualifications for redaction and recovery |
| A single immutable `Site` view                            | Strongly agree                                                 |
| Full rebuild of compact search arrays                     | Agree, subject to measurement                                  |
| Exact equivalence to full rendering and indexing          | Strongly agree                                                 |
| Serializing publication transactions                      | Agree                                                          |
| Retaining Git as a readable historical record             | Agree, with qualifications                                     |
| Incremental migration with independently deployable steps | Strongly agree                                                 |

One thing I particularly appreciate about this design is that it does not treat Omnipedia's current size as justification for adopting infrastructure designed for millions of documents. It is optimizing for a single owner, inexpensive hosting, reliable retrieval, and maintainability.

At approximately 890 pages, with a prospective scale of several thousand, a conventional search cluster, message broker, distributed cache, or elaborate event-sourcing framework would introduce more operational burden than benefit.

I would resist introducing any of them.

## **2. Critical issues to resolve before implementation**

### **2.1. The publish feed is ordered, but it is not sufficiently self-contained**

**Severity: Critical**

Sections 5 and 7 establish a correctly ordered publication feed. The application lock addresses the out-of-order commit problem identified in the earlier review.

However, ordering is only one requirement of a replayable feed. The events must also contain enough information to reconstruct the state they represent.

Consider the following sequence:

| Sequence | Event                                           |
| -------- | ----------------------------------------------- |
| 101      | Publish revision 40 of page A                   |
| 102      | Rename page A from `old-name` to `new-name`     |
| 103      | Move page A to another parent                   |
| 104      | Publish revision 41 of page A                   |
| 105      | Redact revision 41, falling back to revision 40 |

The proposed event schema contains `page_id`, `revision_id`, `kind`, and `old_slug`. It does not explicitly contain the new slug, new parent, new sort order, resulting publication status, or resulting current revision after redaction.&#x20;

Pasted markdown(20261124-121802).md



Consequently, replaying an event may require querying the *current* `content.page` row. But the current row might reflect sequence 110 while the instance is applying sequence 105.

You could therefore end up with a snapshot labeled 105 containing some state from 110.

There is another subtle problem: Azure SQL's READ COMMITTED SNAPSHOT provides statement-level consistency, not necessarily a single consistent snapshot across multiple queries in the same transaction. Reading the feed, followed by separate queries for current page state, does not automatically solve this problem.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://learn.microsoft.com\&sz=32)

Microsoft Learn+1



#### **My recommended solution: make the feed an invalidation mechanism**

I would question whether Omnipedia actually needs to replay every intermediate publication state.

Your requirements are to:

- Preserve every revision for historical inspection.
- Preserve an ordered record of publication decisions.
- Bring each serving instance to a consistent current state.
- Export the appropriate history to Git.

None of these necessarily requires rendering every intermediate state.

Instead, I would introduce a compact **publication manifest**, representing the current authoritative state of the library:

```
PublicationManifest
    store_epoch
    seq
    pages:
        page_uid
        revision_id
        content_sha256
        slug
        parent_page_uid
        sort_order
        publication_status
        review_state_version
    aliases
    bibliography_state_version
    visibility_state_version
```

The manifest is a logical read model, not necessarily another persisted table or a JSON blob written on every publication.

When an instance discovers that its applied sequence is behind:

1. Read the authoritative manifest and its high-water mark from a consistent database view.
2. Compare the manifest with the instance's current manifest.
3. Load only the changed revision bodies and metadata.
4. Calculate the affected set.
5. Build and activate the new view.

The publication feed remains an append-only audit record and a means of discovering changes. It no longer has to function as a complete event-sourcing system for the serving layer.

At 900 to 5,000 pages, comparing a compact manifest is likely inexpensive, although I would measure it on the Basic database tier.

Proposed separation of the publication audit trail from the mechanism that synchronizes serving instances.

This is the most consequential architectural change I would propose. It potentially simplifies the feed, failure recovery, coalescing, divergence detection, and snapshot design simultaneously.

If you retain true event replay instead, every event must contain or reference its complete immutable resulting state, and the replay algorithm must never substitute later mutable state for it.

### **2.2. Artifact cache keys do not account for dependencies**

**Severity: Critical — definite design defect**

Section 7 correctly recognizes that changing one page can change the rendered output and indexed text of other pages.

But it then specifies:

- Rendered HTML keyed by revision ID and renderer version.
- Token records keyed by revision ID and analyzer version.

Those identifiers are insufficient.&#x20;

Pasted markdown(20261124-121802).md

Pasted markdown(20261124-121802).md



For example, suppose article A contains:

```
The method is described in [[vector-space-model]].
```

The title of the target page changes from *Vector Space Model* to *Vector Space Model for Information Retrieval*.

Article A's revision has not changed, but:

- Its rendered HTML changes.
- Its indexed body text changes.
- Potentially its passage text and embedding change.
- Its snippet output changes.

The design would generate different artifacts under the same keys.

This can also invalidate an older snapshot whose manifest references the original artifact.

The current deployment-time render cache already recognizes linked-page titles as inputs. I would preserve that principle in the new architecture rather than regress to revision-based cache keys.

My recommendation:

| Artifact       | Key inputs                                                  |
| -------------- | ----------------------------------------------------------- |
| Rendered HTML  | Renderer version + hash of all effective rendering inputs   |
| Token record   | Analyzer version + hash of actual indexed fields            |
| Passage vector | Encoder configuration + passage text hash                   |
| Search arrays  | Index format version + corpus analysis manifest hash        |
| Snapshot       | Store identity + sequence + format identity + manifest hash |

Prefer content-addressed immutable artifacts in Blob Storage. A snapshot should reference exact artifacts, not names whose contents might subsequently change.

For example:

```
artifacts/
    html/v3/<input_hash>.html
    tokens/v2/<input_hash>.npz
    vectors/minilm-v1/<passage_hash>.npy

snapshots/
    <store_epoch>/<seq>/<manifest_hash>.json
```

This also allows multiple revisions with identical effective content to reuse existing artifacts.

### **2.3. Coalescing events is not safe as currently specified**

**Severity: Critical**

The instruction in section 7 that only the last event for each page counts is only safe if events represent complete replacement states.

A rename followed by a publication does not necessarily supersede the rename. A move followed by a redaction does not supersede the move. Multiple renames may each establish aliases that must survive.&#x20;

Pasted markdown(20261124-121802).md



There is also a boundary problem:

```
Event 101: broken revision of A
Events 102–200: unrelated publications
Event 201: corrected revision of A
```

With `SELECT TOP 100`, an instance stuck before sequence 101 never discovers event 201. It repeatedly reads the same batch.

The correction mechanism introduced in the last review therefore does not fully resolve the original blocking problem.

I agree with the intention behind stopping rather than silently skipping events. But I disagree with the proposed implementation.

The manifest-based reconciliation model would eliminate much of this difficulty. The instance would see the latest valid revision of A without needing to materialize its broken intermediate state.

### **2.4. Central quarantine does not guarantee convergence**

**Severity: High**

Consider two application instances:

- Instance A successfully applies revision 101.
- Instance B cannot apply revision 101.
- The owner subsequently quarantines event 101.
- Instance B skips it.

Instance A has already processed that event. Unless the quarantine also produces a new state change that A must apply, the two instances can remain permanently inconsistent.

Meanwhile, SQL still identifies the quarantined revision as the current authoritative revision unless a separate transaction changes that pointer.

I would **remove event quarantine from the first implementation**.

When a published revision cannot be materialized, the owner should have three explicit recovery options:

- Publish a corrected revision.
- Restore a previous revision through a new publication.
- Retire or redact the problematic revision, as appropriate.

All three change authoritative state. All three allow instances to converge on the same result.

If quarantine is introduced later, it should be defined as an authoritative publication decision, not simply permission to ignore an event.

## **3. Redaction, history, and the limits of offline serving**

**Severity: Critical before outside contributions are accepted**

This is the area where I think the previous review was too accepting.

The design treats redaction primarily as a visibility flag on a revision, supplemented by a delayed Git export. But the revision's content may already exist in:

- The current serving view.
- Requests still using a previous view.
- Rendered HTML and token artifacts.
- Dense vectors and snippet data.
- Previous recovery snapshots.
- Git history and deployed application bundles.
- Database backups.
- Browser caches, API responses and external mirrors.

Several of the recovery mechanisms in section 9 could therefore restore material that has since been redacted.

For example:

1. Revision 500 is published and included in a snapshot.
2. Revision 500 is redacted.
3. The application restarts while SQL is unavailable.
4. The application loads the old snapshot or Git fallback.
5. Revision 500 becomes publicly accessible again.

Every step follows the current design, but the result violates its redaction policy.

### **Separate three different operations**

| Operation          | Meaning                                            | Historical text remains public? |
| ------------------ | -------------------------------------------------- | ------------------------------- |
| Supersede          | Replace with an improved revision                  | Yes                             |
| Withdraw or retire | Remove from the active library                     | Policy-dependent                |
| Redact             | Suppress access to prohibited or sensitive content | No                              |

Redaction should not be treated as ordinary content rollback.

I would introduce a small, independently versioned **redaction ledger** or visibility manifest. Every snapshot should record the visibility state under which it was generated.

An instance restoring an older snapshot should reconcile its visibility state before exposing revision text. Its caches, source endpoints, snippets and search results must honor that state too.

There is an unavoidable trade-off:

**You cannot simultaneously guarantee indefinite offline availability and guarantee that a disconnected instance never serves newly redacted material.**

I would explicitly acknowledge this limitation in goal 4. The site can continue serving its last known valid state during an outage, but stronger redaction guarantees may require affected endpoints to fail closed when their visibility state cannot be verified.

For the owner-only phase, this need not become elaborate infrastructure. But I would settle the policy now.

### **The Git history problem**

The 24-hour export delay reduces the likelihood of exporting material that must subsequently be redacted. It does not provide a meaningful guarantee.

Some privacy and copyright problems will be discovered months after publication. A later commit removing the text does not remove it from Git history.

GitHub's own guidance explains that complete removal may involve rewriting history, addressing pull request references, contacting GitHub Support, and coordinating with owners of forks. Even then, existing clones remain outside the repository owner's control.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://docs.github.com\&sz=32)

GitHub Docs



I respect the preference for maintaining one readable repository containing the site's complete history. I would keep that approach during the owner-only phase.

Before accepting outside contributions, however, I would reconsider exporting their complete text history into Git. A current-content export with publication metadata may be a better default for outside contributions, while SQL retains the controlled revision history.

This is a policy decision, not merely a technical implementation detail.

## **4. Search architecture**

I agree with Gemini's recommendation to abandon the segmented index. However, I would simplify the replacement even further in several respects.

### **4.1. A persistent global vocabulary introduces unnecessary shared state**

Section 8 proposes an append-only vocabulary that assigns stable integer identifiers to terms.&#x20;

Pasted markdown(20261124-121802).md



Consider two instances independently analyzing two new pages:

| Term          | Instance A ID | Instance B ID |
| ------------- | ------------- | ------------- |
| `eigenvalue`  | 35001         | 35002         |
| `eigenvector` | 35002         | 35001         |

Both assignments are locally valid. Their token records, however, are incompatible.

If the instances share token records through Blob Storage, the situation becomes particularly problematic. Restoring a snapshot with a different vocabulary could silently corrupt the index.

A persistent vocabulary would need its own authoritative allocation mechanism, synchronization protocol, versioning, recovery and validation.

I would avoid all of that.

Instead, give each token record its own local dictionary:

```
PageTokenRecord
    local_terms:
        0 -> eigenvalue
        1 -> eigenvector
        2 -> matrix

    title_term_ids: [...]
    body_term_ids: [...]
    positions: [...]
```

During the full index rebuild:

1. Collect and deduplicate the local vocabularies.
2. Assign deterministic global term IDs for that index generation.
3. Translate each page's local term IDs through an integer lookup array.
4. Assemble the postings.

The resulting global IDs need not persist across generations. They are implementation details of a particular search index.

This introduces some additional dictionary processing during a rebuild, but it does not require re-tokenizing or stemming the corpus. I would benchmark it against the persistent-vocabulary approach before accepting the coordination burden of the latter.

### **4.2. Rebuilding compact arrays is the right default**

I think the proposed design is entirely reasonable at the intended scale. I would not, however, treat the earlier reviewer's performance estimates as sufficiently reliable to design around.

The complete rebuild involves more than concatenating and sorting arrays:

- Reading and potentially decompressing hundreds or thousands of token records.
- Translating term identifiers.
- Assembling positional postings.
- Computing corpus statistics.
- Building spelling and prefix structures.
- Constructing snippet data structures.
- Assembling the dense passage matrix.
- Writing and opening new memory-mapped files.
- Managing concurrent requests during the rebuild.

For the persistent token records, `.npz` is a reasonable format to investigate. For the final memory-mapped search arrays, use individual `.npy` files or an explicitly defined binary layout. A compressed `.npz` archive is not equivalent to directly memory-mapped numerical arrays.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://numpy.org\&sz=32)

NumPy v2.5 Manual+2



I would also keep serialization free of Python object arrays and disable pickle loading.

### **4.3. The memory budget deserves more attention than the rebuild time**

The document reports approximately 765 MB of current process memory and a working limit of 1.4 GB.&#x20;

Pasted markdown(20261124-121802).md



The reductions anticipated by draft 5 are promising. But memory mapping does not make memory consumption disappear. Frequently accessed mapped pages still occupy physical memory, and rebuilding can require multiple temporary copies.

Consider just the dense passage matrix at the intended future scale:

### **Dense vector storage at 5,000 pages**

Illustrative calculation for 100,000 passages × 384 dimensions

Float32

153.6 MB

Float16

76.8 MB

Int8

38.4 MB

Two simultaneous float32 generations alone occupy 307.2 MB of raw vector storage, excluding temporary arrays and metadata.

The proposed fallback to a delta segment if rebuilding exceeds five seconds is premature.

Given that publication latency matters less than search consistency, I would prefer a 15-second or even 30-second full rebuild over adding a permanently more complicated indexing architecture, provided interactive query latency remains acceptable and the two-minute publication objective is met.

Measure:

| Measurement                             | Why it matters                      |
| --------------------------------------- | ----------------------------------- |
| Steady-state process memory             | Ordinary serving capacity           |
| Peak container memory during rebuild    | Risk of container termination       |
| Peak local disk usage                   | Risk of failed writes               |
| Cold and warm rebuild time              | Startup and publishing performance  |
| Search p95 and p99 latency during apply | Reader experience                   |
| Maximum dependency fan-out              | Worst-case publication cost         |
| Memory after 100 successive publishes   | Leaks and retained generations      |
| Dense encoding throughput under load    | Competition for the single CPU core |

Run these on the actual B1 instance, not just the workstation. Synthetic data should contain realistic article lengths, vocabulary diversity, passage counts and link structures.

### **4.4. Define what makes search results identical**

The commitment to exact full-rebuild equivalence is one of the strongest parts of the document.

I would distinguish three separate requirements:

| Comparison                                           | Required equivalence                                  |
| ---------------------------------------------------- | ----------------------------------------------------- |
| Incremental update vs. full rebuild                  | Same rankings for the same effective corpus           |
| Suggestion endpoint vs. lexical search               | Same lexical ranking where their candidate sets agree |
| New search implementation vs. current implementation | No unintended changes to established behavior         |

Section 8 says the suggestion endpoint will be compared with full search, but the site uses hybrid BM25F and dense ranking for full results. Those endpoints may legitimately differ.

Also, adding slug-based tie-breaking is an intentional ranking change for some tied documents. Vector quantization could introduce another.

Neither is necessarily wrong. They simply need to be distinguished from regressions.

I would establish the post-migration full rebuild as the correctness oracle while keeping the existing ranking implementation as a separate behavioral baseline.

### **4.5. Dense passage invalidation must follow indexed inputs**

Section 7 re-encodes the passages of changed pages. The affected set, however, includes unchanged revisions whose effective text has changed.

If passage extraction includes resolved internal link labels, bibliography text, or generated headings, those pages may require new vectors as well.

The decision should be based on the resulting passage text and encoder input hash, not whether the underlying revision ID changed.

## **5. Cross-page dependencies**

The proposed affected set is more comprehensive than most first designs of this kind. It already accounts for backlinks, unresolved links becoming resolvable, topic membership, renaming, bibliography changes and indexed link text.

Nevertheless, I would avoid turning section 7's list into an ever-growing collection of special cases.

Instead, define the dependencies by **derived projection**.

| Derived projection     | Potential dependencies                                                       |
| ---------------------- | ---------------------------------------------------------------------------- |
| Article body           | Revision text, shortcode configuration, link target identities and titles    |
| Backlinks              | Incoming link graph, source titles, source URLs, visibility                  |
| Navigation             | Parent relationships, ancestor titles, ordering, active pages                |
| Bibliography           | Citation entries, work identities, aliases, work-page associations           |
| Review display         | Revision hash, review ledger, pass definitions, public visibility            |
| Search                 | Effective indexed fields, corpus statistics, grouping metadata               |
| API/MCP representation | Article metadata, links, bibliography, reviews, navigation                   |
| History                | Revision records, publication decisions, contributor attribution, visibility |

This would expose several dependencies that may not yet be covered:

- **Breadcrumbs:** renaming or moving a parent can affect every descendant.
- **Backlink labels:** renaming a source page can change backlink text on its targets even when the link graph itself is unchanged.
- **Previous/next navigation:** moving or reordering one article can change its neighbors.
- **Retired pages:** aliases, browse results, backlinks and bibliography associations may need updating.
- **Review-only changes:** a new review changes the public representation without changing the page's content hash.
- **Shared configuration:** a changed shortcode, citation parser, review registry or renderer can invalidate large portions of the corpus.

Some of these features may not exist in the current repository. I mention them as dependencies to verify, rather than confirmed omissions.

### **Separate rendering from contextual page elements**

There is a particularly attractive simplification available here.

Instead of caching fully assembled pages, cache the rendered article body and assemble small contextual components from the current `Site` view when serving a request:

```
Page response
    Rendered article body       <- immutable cached artifact
    Breadcrumbs                 <- current Site view
    Backlinks                   <- current Site view
    Review status               <- current Site view
    Member article list         <- current Site view
    Previous / next links       <- current Site view
```

Now a change to a page's backlinks does not require rewriting its rendered article body.

This could substantially reduce the affected set and the number of generated artifacts. The same separation fits the JSON and MCP interfaces particularly well.

I would still precompute expensive structures such as reverse link maps and navigation trees. There is no need to query SQL to assemble these components.

## **6. Revision schema and API**

I agree with the fundamental relational design, including separating contributors from API keys. There are, however, several invariants I would establish before writing the final DDL.

### **6.1. Revisions and publication decisions are different things**

The revision statuses are currently:

```
draft | pending | published | rejected | superseded
```

This combines several independent concepts:

- Submission and moderation status.
- Whether the revision has ever been published.
- Whether the revision is currently active.
- Whether its historical text remains visible.

I would separate them conceptually.

| Concept                     | Representation                       |
| --------------------------- | ------------------------------------ |
| Immutable submitted content | `page_revision`                      |
| Moderation decision         | Decision record or moderation status |
| Publication history         | `publish_event`                      |
| Current active revision     | `page.current_revision_id`           |
| Historical visibility       | Revision visibility state            |

Being superseded is largely derivable: a previously published revision that is no longer current is historical.

I would not build the entire moderation schema yet. But I would avoid a revision status enumeration that forces unrelated concepts into mutually exclusive states.

### **6.2. Database invariants that should be enforced**

| Invariant                                                      | Recommendation                                                 |
| -------------------------------------------------------------- | -------------------------------------------------------------- |
| Current revision belongs to its page                           | Composite foreign key or equivalent enforced constraint        |
| Base revision belongs to the same page                         | Composite foreign key                                          |
| Current revision is eligible for publication                   | Enforce in the publication transaction                         |
| Slugs cannot conflict with aliases                             | Unified slug namespace or equivalent transactional enforcement |
| Page cannot parent itself                                      | Constraint                                                     |
| Page cannot be its own ancestor                                | Validation under the publication lock                          |
| Idempotency keys are optional but unique when supplied         | Filtered unique index                                          |
| Published attribution cannot be silently rewritten             | Preserve historical attribution                                |
| Redacted text cannot be obtained through alternative endpoints | Centralized authorization and visibility policy                |

The first two are especially important. A foreign key to `revision_id` alone proves that the revision exists, not that it belongs to the correct page.

A unified slug namespace is also worth considering. Separate uniqueness constraints on `page.slug` and `page_alias.slug` do not prevent a canonical slug from colliding with an existing alias in the other table.

### **6.3. Keep the publication lock**

The transaction-scoped `sp_getapplock` is an appropriate solution for this workload.

I would require that:

- All operations that change public state acquire the same lock.
- The return code is checked before continuing.
- Lock acquisition has a bounded timeout.
- A failure rolls back the transaction.
- No rendering, embedding generation or Blob Storage calls occur while the lock is held.

SQL Server's application lock procedure has explicit failure return codes, so it is not sufficient to merely call the procedure and continue.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://learn.microsoft.com\&sz=32)

Microsoft Learn



A sequence counter row might be another reasonable implementation, but I see no compelling reason to replace the current approach.

### **6.4. Idempotency requires more than uniqueness**

Suppose an agent submits an edit with the following header:

```
Idempotency-Key: edit-123
```

The request succeeds, but the response is lost.

The agent retries with the same key. Returning the original result is correct.

Now suppose the agent accidentally uses that same key for a completely different page or revision body. Returning the previous success would be misleading.

Store a request fingerprint alongside the key and original result. A repeated key with a different fingerprint should produce an explicit conflict.

The idempotency lookup must also happen before evaluating the stale-base condition on a legitimate retry.

### **6.5. Preserve the exact historical text**

The schema stores parsed frontmatter, Markdown body and a SHA-256 hash of the exported file.

But the acceptance tests require reproducing every historical Git file byte for byte.&#x20;

Pasted markdown(20261124-121802).md



Parsed frontmatter cannot necessarily reconstruct:

- Original field ordering.
- Quoting styles.
- Comments.
- Whitespace.
- Newline conventions.
- YAML formatting.

Given the relatively modest size of the content, I would store the exact source document as the canonical revision payload.

```
source_text          -- exact canonical Markdown document
source_sha256        -- hash of defined source bytes
parsed_frontmatter   -- derived representation
```

For imported history, retain the original source bytes or a representation demonstrably capable of reconstructing them. For new API submissions, define a canonical UTF-8 serialization and newline policy.

This also protects the existing review ledger, whose integrity depends on being able to identify exactly which text was reviewed.

## **7. Git integration and the transition of authority**

I agree with your preference for keeping code and content history in one repository. I would not challenge that merely because a separate repository might be architecturally cleaner.

But there is a significant distinction between **one repository** and **one authoritative writer**.

### **7.1. The merge-before-publish workflow is not atomic**

Section 10 describes content being merged into `main`, then submitted to the store.&#x20;

Pasted markdown(20261124-121802).md



Consider this sequence:

1. A pull request passes its database freshness checks.
2. A revision is published directly through the API.
3. The pull request merges into `main`.
4. The publishing tool submits the merged content.
5. SQL rejects it because its base revision is stale.

The Git repository now contains a revision that was never accepted into the authoritative store.

The freshness checks narrow this window but cannot eliminate it.

Rebasing an exporter after a non-fast-forward push does not solve the underlying conflict either. It only handles the Git-level concurrency problem.

### **My recommendation: use two explicitly distinct operating phases**

**Phase A — Closed authoring**

Git PR

Publish bridge

SQL

One serialized publishing bridge. No independent direct content writers.

**Phase B — Open contribution**

Agents / people

API + SQL

Git export

SQL decides what is accepted. Git reflects those decisions.

In Phase A, the planned Git workflow is reasonable because the bridge is the sole publication path. Nevertheless, it needs a durable queue, reconciliation mechanism, or equivalent recovery procedure for cases where Git merges successfully but publication fails.

In Phase B, agents may still prepare edits in Git worktrees and use pull requests for discussion. But I would not allow an ordinary Git merge to independently establish accepted content.

**SQL must be the arbiter, not merely the last destination in the pipeline.**

### **7.2. The exporter needs its own durable checkpoint**

The exporter must track which publication events it has successfully processed.

Revision IDs in commit messages are useful, but I would also place an explicit export watermark in the repository:

```
{
  "store_epoch": "production-1",
  "exported_through_seq": 1842,
  "export_format_version": 1
}
```

Commit the watermark together with the corresponding export changes.

The exporter can then recover from interruption between commits and pushes without duplicating or omitting events.

It must process more than API-origin revision text:

- Renames.
- Moves.
- Retirements.
- Redactions.
- Alias changes.
- Publication metadata relevant to the exported history.

Skipping Git-origin revisions should mean their text need not be committed again. It should not mean all associated publication-state changes can be ignored.

### **7.3. Multi-page publication should be supported**

Agents frequently create or revise related articles as a group.

For example, a single pull request might create a topic page, three new articles, and a set of links between them.

Publishing these through independent API calls can expose partially applied editorial changes.

I would introduce a lightweight `publication_batch_id` or changeset identity now, with atomic multi-page publication as an option. Validate the entire changeset, then apply all its authoritative changes in one transaction.

There is no need for an elaborate changeset editor. This is simply a useful transactional primitive for your existing agent-driven workflow.

## **8. Snapshots, cold starts and rollback**

I agree with moving snapshot generation out of GitHub Actions and into the application. The running application already possesses most of the necessary materialized state.

But I would redefine snapshots as **recoverable serving generations**, rather than simply collections of cached artifacts.

### **8.1. What a complete snapshot must contain**

The snapshot described in section 9 includes rendered pages, token records, vectors and bibliography state.&#x20;

Pasted markdown(20261124-121802).md



To support the public APIs independently of SQL, it may also need:

| Component                           | Required for                       |
| ----------------------------------- | ---------------------------------- |
| Publication manifest                | Current page identity and revision |
| Markdown source                     | View Source and agent retrieval    |
| Aliases                             | Old URL resolution                 |
| Page hierarchy                      | Browse API and navigation          |
| Link graph                          | Backlinks and dependency analysis  |
| Review metadata                     | Public review status               |
| Bibliography identities and aliases | Stable references                  |
| Visibility state                    | Redaction enforcement              |
| Vocabulary and format metadata      | Interpreting search artifacts      |
| Publication watermark               | Catching up with SQL               |

There is also an unanswered question concerning the History tab.

Will historical revisions be available during a database outage? If so, their contents need a local read model as well. If not, the availability goal should distinguish ordinary library serving from historical revision retrieval.

I would permit History to become temporarily unavailable rather than require every application instance to maintain the entire historical database locally.

### **8.2. Atomic pointer updates are not sufficient**

Updating `snapshots/current.json` last is a good start, but several additional conditions are necessary.

Consider:

- Instance A finishes snapshot 200.
- Instance B finishes snapshot 210 and updates the pointer.
- Instance A subsequently updates the pointer to snapshot 200.

Every individual write can be atomic while the current snapshot still moves backward.

Use conditional Blob Storage writes with ETags and validate that the replacement snapshot is newer and compatible. Azure Blob Storage provides the required optimistic concurrency mechanism.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://learn.microsoft.com\&sz=32)

Microsoft Learn



Also:

- Do not publish a snapshot manifest until every referenced artifact is available and verified.
- Distinguish snapshots produced by incompatible application versions.
- Explicitly support intentional rollback without confusing it with accidental pointer regression.
- Preserve the previously usable snapshot until the replacement is verified.
- Capture one immutable `Site` reference when generating a snapshot, rather than mixing artifacts from successive active views.

### **8.3. Prefer packed recovery bundles initially**

My preference at the present scale would be:

- Individual immutable artifacts for incremental reuse.
- One packed recovery bundle for each retained snapshot.

The first minimizes repeated work during publishing. The second simplifies recovery.

Thousands of small downloads introduce latency, request overhead, partial-download recovery and more opportunities for failure. A single archive is operationally easier to validate.

The archive should contain ready-to-use memory-mappable arrays where practical. There is little advantage in rebuilding them during every cold start if the snapshot already corresponds to a compatible index format.

I would retain perhaps three verified serving generations initially, with the actual number determined by disk and storage measurements.

### **8.4. The startup fallback should have four levels**

I would change the proposed recovery order to the following:

1. **Latest compatible snapshot**

   Verify its manifest, formats, files and visibility state, then synchronize with SQL when available.
2. **Previous compatible snapshot**

   Recover from a corrupt, incomplete or incompatible latest snapshot.
3. **Authoritative SQL rebuild**

   If Blob Storage is unavailable but SQL is reachable, build directly from authoritative source content.
4. **Bundled Git fallback**

   Serve a known historical generation in degraded mode, subject to the visibility policy.

The SQL rebuild path is important. If Blob Storage really holds only derived artifacts, losing it must not require falling back to older Git content when the authoritative database remains available.

The bundled fallback must also carry its publication watermark. Otherwise, the application cannot reliably distinguish which changes have already been incorporated.

### **8.5. Separate database recovery from serving recovery**

Once SQL becomes authoritative, database loss is fundamentally different from database unavailability.

Git and serving snapshots may recover public content, but they may not recover:

- Unpublished submissions.
- Moderation decisions.
- Contributor records.
- Review findings.
- Redaction decisions.
- Complete publication metadata.

Azure SQL Basic supports a maximum of seven days of configurable point-in-time backup retention. Microsoft also supports longer-term backup retention policies.&#x20;

[image](https://www.google.com/s2/favicons?domain=https://learn.microsoft.com\&sz=32)

Microsoft Learn+2



I would establish an explicit database backup and restoration policy during step 4, including a periodically tested recovery procedure.

One particularly subtle case is restoring a database to an earlier point in time. It may reuse publication sequence numbers that surviving snapshots already contain. A `store_epoch` or equivalent recovery-generation identifier prevents an instance from mistakenly treating the restored database as the same uninterrupted feed.

## **9. Concurrency inside the application**

The document specifies that the immutable `Site` view is replaced in one assignment and that in-flight requests finish on the previous view. This is a good design.

But immutability must extend beyond the top-level Python object.

If the old and new views reference the same mutable bibliography dictionaries, link maps or cache entries, modifying those structures can change what an existing request sees.

I would establish four implementation rules:

1. Every request captures the current `Site` reference once and uses that reference throughout its lifetime.
2. All structures reachable from a published `Site` are immutable or otherwise isolated from subsequent builds.
3. Only one apply operation can execute per application process.
4. Artifacts belonging to an old generation remain accessible until all readers using that generation have finished.

The third rule is necessary even with one Gunicorn worker because section 7 allows both periodic polling and immediate application following a publish. Those triggers could overlap.

The fourth concerns section 8's instruction to delete the previous index directory immediately after swapping. Open memory-mapped files can behave differently from files that are opened lazily by an old view. I would tie cleanup to the lifetime of the serving generation rather than assume the swap ends all use of its artifacts.

### **Distinguish committed from live**

The publication API also needs to make the difference between SQL acceptance and public availability explicit.

For example:

```
{
  "revision_id": 4851,
  "publication_seq": 1870,
  "status": "published",
  "applied_seq": 1869,
  "live_on_this_instance": false
}
```

This is particularly important for agent contributors, who will often publish a revision and immediately retrieve the article to verify their work.

An accepted revision is not necessarily a live revision yet.

I would expose the active publication sequence in API responses, perhaps through an `X-Content-Seq` header. This would also help diagnose discrepancies when a client makes several requests across a publication boundary.

## **10. Data authority and the existing warehouse**

This is an area I expected the document to address in more detail.

The existing warehouse already contains pages, sections, passages, links, tags, bibliography records, review records and search evaluations. The proposed migration makes some of those tables authoritative, while removing the deployment process that currently refreshes the warehouse.

The question is: **what keeps the remaining derived tables current?**

I would refine the authority classification as follows.

| Data                                         | Authority                                    |
| -------------------------------------------- | -------------------------------------------- |
| Submitted revision source                    | SQL                                          |
| Page identity and current revision           | SQL                                          |
| Slugs, aliases and hierarchy                 | SQL                                          |
| Contributor identities                       | SQL                                          |
| Publication decisions                        | SQL                                          |
| Review decisions and findings                | SQL, following their migration               |
| Stable bibliography work identities          | SQL or explicitly governed identity registry |
| Parsed citation occurrences                  | Derived                                      |
| Sections, passages, tags and links           | Derived                                      |
| Search index                                 | Derived                                      |
| Embeddings                                   | Derived                                      |
| Editorial and retrieval evaluation judgments | Authoritative research records               |
| Serving snapshots                            | Derived                                      |
| Original figures and uploaded media          | Authoritative binary assets                  |
| Apply failures and monitoring data           | Operational                                  |

Two details matter here.

### **Bibliography identities cannot remain instance-local**

The document says work IDs remain stable through the existing lock and alias rules. But if work IDs currently live in a Git lock file, and the application has no repository write access, how will new works receive permanent IDs?

There is a difference between deriving citation groupings and assigning persistent identities to those groups.

Stable bibliography identities and merge decisions need a shared authority. Otherwise, two serving instances could derive different permanent work IDs.

I would migrate those identity records into SQL or retain an explicitly managed authoritative registry until that migration occurs.

### **Figures and media are not necessarily derived artifacts**

Section 4 says that everything in Blob Storage can be rebuilt from SQL and code, while also identifying Blob Storage as the home of figures and media.&#x20;

Pasted markdown(20261124-121802).md



That is only true for reproducible generated assets.

Original images, uploaded media, and other irreplaceable binary content require their own backup and retention rules.

Similarly, goal 4 should distinguish text serving from media availability if HTML pages still reference Blob Storage URLs during an outage.

## **11. Security and contributor attribution**

I agree with deferring full identity and moderation infrastructure until it is needed. I would not defer the basic security boundary.

### **Treat even your own agents' output as untrusted**

Section 12 postpones HTML sanitization, URL scheme restrictions and related protections until outside contributions are accepted.&#x20;

Pasted markdown(20261124-121802).md



I would move the following into the initial revision API:

- Markdown and HTML sanitization.
- URL scheme validation.
- Request size limits.
- Frontmatter schema validation.
- Escaping of generated link labels.
- Safe shortcode parsing.
- Protection against path traversal.
- Validation of embedded media and asset references.
- Authorization checks on every revision retrieval endpoint.

Your current agents consume external source material. They may reproduce unexpected HTML or follow instructions embedded in research materials. Trusting the operator does not make every generated input safe.

For a site intended primarily for AI agents, I would also include explicit provenance and trust metadata in its API responses.

An article is evidence for an agent to evaluate, not a source of executable instructions. Your MCP interface should preserve that distinction as consistently as possible.

### **Separate the submitter from the author**

The contributor model is a reasonable beginning, but it conflates several possible roles.

An agent can write an article. The owner's publishing tool can submit it. Another model can review it. A human can approve it.

Those are four different acts.

I would distinguish:

| Role         | Meaning                                             |
| ------------ | --------------------------------------------------- |
| Submitted by | Authenticated principal responsible for the request |
| Authored by  | Person or model credited with creating the text     |
| Reviewed by  | Person or model that evaluated it                   |
| Approved by  | Principal authorizing publication                   |

A mutable contributor-level `model` field is not sufficient for historical attribution either. The model associated with an agent may change over time.

Preserve the model identity used for a particular revision or review at the time that action occurred. Also distinguish authenticated attribution from self-reported attribution.

This fits particularly well with Omnipedia's existing emphasis on showing readers how content was produced and evaluated.

## **12. Acceptance tests I would add**

The existing acceptance tests are substantially better than those in most design documents. In particular, using full rendering and full search rebuilding as correctness oracles is an excellent choice.

I would extend section 14 with the following adversarial tests.

| Test                                                              | Required result                                    |
| ----------------------------------------------------------------- | -------------------------------------------------- |
| Rename, move and publish the same page within one batch           | All changes are retained                           |
| Correct a broken revision more than 100 events later              | Instance recovers without manual feed manipulation |
| Rename a linked page without modifying its incoming links         | Dependent artifacts receive correct new identities |
| Restore a snapshot created before a redaction                     | Redacted content is not inadvertently re-exposed   |
| Complete two snapshots in reverse sequence order                  | Current snapshot does not regress                  |
| Crash halfway through artifact generation                         | Previous serving generation remains intact         |
| Crash after SQL commit but before API response                    | Retry returns the correct original revision        |
| Reuse an idempotency key with a different payload                 | Explicit conflict                                  |
| Publish while another apply operation is running                  | No concurrent generation corruption                |
| Keep a request open across a view swap                            | Request finishes consistently using the old view   |
| Import source files with unusual YAML formatting and line endings | Historical source hashes remain valid              |
| Publish a review without editing the article                      | Public review state updates                        |
| Lose Blob Storage while SQL remains available                     | Site can rebuild directly from SQL                 |
| Restore SQL to an earlier recovery point                          | Existing snapshots cannot cause sequence confusion |
| Introduce a canonical slug matching another page's alias          | Transaction is rejected                            |
| Publish a batch containing mutually linked new pages              | Entire changeset becomes visible together          |
| Apply hundreds of successive publications under query load        | No unbounded memory, disk or artifact growth       |

### **Property-based testing**

Rather than relying exclusively on carefully selected sequences, I would add randomized state-transition tests.

Generate operations such as:

```
CreatePage
PublishRevision
RenamePage
MovePage
RetirePage
RestorePage
AddReview
RedactRevision
```

After each randomly generated sequence:

```
assert incremental_state == full_rebuild_state
```

Compare canonical representations of:

- Active pages and their revisions.
- Slugs and aliases.
- Navigation and links.
- Bibliography associations.
- Review status.
- Rendered content.
- Search statistics and rankings.

This is probably the single most valuable testing technique for the incremental update machinery.

The publication model is sufficiently small that you could implement a slow, deliberately simple reference implementation against which the optimized application is tested.

The slow implementation need not be used in production.

## **13. What I would simplify or defer**

The design is already much simpler than draft 3, but I believe another round of simplification would be beneficial.

| Proposed feature                          | My recommendation                                             |
| ----------------------------------------- | ------------------------------------------------------------- |
| Segmented search index                    | Defer indefinitely unless measurements justify it             |
| Persistent global term IDs                | Replace with per-record dictionaries and generation-local IDs |
| Strict event-by-event serving replay      | Replace with manifest reconciliation                          |
| Event coalescing rules                    | Remove if manifest reconciliation is adopted                  |
| Event quarantine                          | Defer; use authoritative corrective publications              |
| Running hash of processed event IDs       | Replace with canonical state and artifact hashes              |
| Full historical content available offline | Defer; allow degraded History functionality                   |
| Embedding quantization                    | Defer until memory measurements establish a need              |
| Multi-instance optimization               | Preserve correctness, but do not optimize for it yet          |
| Trust levels and sophisticated scopes     | Minimal owner-only implementation first                       |
| Real-time publication                     | Keep the relaxed two-minute objective                         |
| Complex background job infrastructure     | Avoid                                                         |

One important distinction concerning the proposed running hash in section 12: hashing the sequence numbers and revision IDs that an instance processed proves only that it processed those identifiers.

It does not prove that the instance:

- Rendered the correct HTML.
- Applied the correct aliases.
- Constructed the correct bibliography.
- Calculated the correct search statistics.
- Associated the correct vectors with the correct passages.

Two instances can process identical event sequences and produce different serving states.

I would instead hash a canonical publication manifest and derived artifact manifests, and use the full rebuild tests to establish semantic correctness.

## **14. Recommended migration sequence**

I would expand step 4 of the existing migration into several independently testable steps. It currently contains most of the architectural risk in one stage.&#x20;

Pasted markdown(20261124-121802).md



### **1**

**Immutable serving state**

Introduce the `Site` abstraction, isolate generations, and establish request consistency.

Git remains authoritative.

### **2**

**Compact storage and search**

Move rendered bodies and search arrays to local disk. Benchmark realistic workloads and establish parity.

Git remains authoritative.

### **3**

**Incremental materialization**

Implement reconciliation from file-based manifests. Test dependencies, generation swaps and failure recovery.

No database dependency yet.

### **4**

**SQL history import and shadow validation**

Import all historical content, establish canonical hashes, and compare SQL-derived state with the Git-derived state.

SQL is populated but not yet authoritative.

### **5**

**Revision API and recovery mechanisms**

Exercise publication transactions, idempotency, snapshots and the export bridge in a staging or isolated environment.

No public content authority switch yet.

### **6**

**Authority cutover**

Freeze content merges briefly, perform the final synchronization, verify manifests, and change the production writer.

SQL becomes authoritative.

### **7**

**Library features and open contribution**

Introduce the tree, History and Sources tabs, the review system, identity and moderation.

Incremental feature development resumes.

I would explicitly disable the old warehouse loader's ability to overwrite newly authoritative tables at cutover.

Ideally, enforce that through database permissions as well as application configuration. A forgotten deployment script must not be capable of replacing authoritative revision history with an older Git export.

I would also distinguish rollback before and after cutover. Before cutover, reverting to Git authority is straightforward. After new authoritative SQL revisions exist, switching back to Git without synchronization risks losing accepted publications.

## **15. Direct answers to the eight reviewer questions**

Returning specifically to section 13 of the design document:

| Question                           | My answer                                                                                                                                                                 |
| ---------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| **1. Store versus Git as truth**   | SQL is the correct choice. Git should become a projection of accepted public content, not a competing authority.                                                          |
| **2. Full rebuild of flat arrays** | Appropriate at the intended scale. Benchmark the complete pipeline and prefer generation-local vocabularies. Do not optimize prematurely.                                 |
| **3. Dependency tracking**         | Good but incomplete. Pay particular attention to hierarchy, backlink labels, review-only changes, bibliography identities and effective artifact inputs.                  |
| **4. Apply failures**              | Stop serving-state advancement rather than silently skip. Reconcile against corrected authoritative state instead of introducing quarantine exceptions.                   |
| **5. Git export and transition**   | Safe only with clearly separated authoring phases, one authoritative writer, durable checkpoints and a stronger redaction policy.                                         |
| **6. Snapshots**                   | Application-generated snapshots are appropriate. Use immutable artifacts, compatible generation manifests, conditional pointer updates and packed recovery bundles.       |
| **7. Simplicity**                  | Remove strict serving replay, central quarantine, persistent vocabulary coordination and premature segmented indexing.                                                    |
| **8. Future requirements**         | Establish historical attribution, visibility, publication batches, stable identities, database recovery, and explicit public-state contracts before opening contribution. |

## **16. Proposed architectural principles for draft 6**

If I were collaborating on the next version of this document, I would use the following principles to resolve many of the individual questions.

**Principle 1: One authority.** SQL decides the accepted state of the library. Git, snapshots, indexes and rendered content reflect that state.

**Principle 2: Immutable evidence.** Every submitted revision has an exact, verifiable source representation. Publication, review and moderation decisions are separately attributable.

**Principle 3: Reconciliation over replay.** Serving instances converge on a consistent authoritative state without being required to materialize every intermediate state.

**Principle 4: Explicit generation boundaries.** Every serving view, artifact, index and snapshot identifies the inputs and versions that produced it.

**Principle 5: Derived state is disposable.** Losing a search index, rendered artifact, or recovery bundle cannot result in the permanent loss of authoritative information.

**Principle 6: Visibility is a security boundary.** Redaction is not an ordinary content edit and requires its own recovery and cache policies.

**Principle 7: Correctness before optimization.** Maintain a simple full-rebuild reference implementation and require optimized implementations to agree with it.

**Principle 8: Operational simplicity is a feature.** A system maintained by one person should prefer understandable failure modes, bounded resource consumption and recoverable state over theoretical throughput.

## **Final assessment**

I think this project has reached an interesting architectural turning point. Omnipedia is evolving from a collection of research documents published through a web application into a research library with its own persistent editorial, historical and evidentiary infrastructure.

That changes what the system needs to preserve.

The most valuable long-term assets will not necessarily be the individual Markdown files. They will be the relationships between articles, revisions, sources, claims, reviewers, contributors and evaluations accumulated over years of work.

The database-centric design is the right foundation for that.

My strongest recommendation is to reconsider the role of the publication feed before proceeding with the final schema. Much of draft 5's complexity arises from asking the same feed to function as an audit trail, synchronization protocol, recovery mechanism and export queue.

Those responsibilities need not be identical.

If the authoritative state is clearly defined, the artifacts are immutable and properly identified, and serving instances reconcile against a consistent manifest, I believe the resulting architecture can be **both simpler and more reliable than draft 5**.

I would be comfortable beginning the memory and search migration now. I would request a draft 6 addressing the publication-state contract, artifact identity, redaction, recovery and authority cutover before implementing the authoritative content system itself.