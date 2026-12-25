# Intake: finding what to write next (plan, draft 1, Nov 2026)

**Status.** Draft 1, for outside review. Nothing here is built except the transcription tools of section 1.3.
This is phase 5 of `docs/plan.md` ("new content pipelines": interviews and paper tracking), planned in
detail. It changes nothing on the live site: everything runs locally and writes to the private vault.

**For reviewers.** This document stands alone; section 1 describes the site as it is. Section 13 lists the
questions we most want answered. Please say where the plan is wrong, where it is more complicated than it needs
to be, and what it misses. Numbers in section 3 were measured on 2026-11-25 unless marked otherwise; claims about
an API's limits or terms should come with a source, and we check them before relying on them.

## Contents

0. Principles
1. The site today
2. Goals and non-goals
3. Sources, with measured volumes and costs
4. The item: one record for every source
5. The pipeline
6. Scoring: what makes an item worth the owner's time
7. The digest and the owner's feedback
8. Storage, scheduling and cost
9. Evaluation
10. Phases
11. Risks
12. Relation to other plans
13. Questions for reviewers
14. Questions for the owner
15. Accounts

## 0. Principles

1. **The library decides what matters.** An item is worth reading because of what the site already covers,
   cites or lacks, not because it is new or popular. The library's own pages, references and gaps are the
   query.
2. **Few items, well chosen.** The output is a weekly digest a person reads in under half an hour, about 20 to
   40 items, each with a reason. Volume goes into ranking, not into the owner's inbox.
3. **Every suggestion says why.** "Cites 3 works our pages cite (list)", "close to page X, which lacks Y",
   "a speaker we have transcribed disputes it". No unexplained scores.
4. **Sources are used on their terms.** Rate limits and licenses are followed as published. Nothing is
   republished; metadata and abstracts are for ranking, full texts are read, not copied (publication rules 3
   and 7 in the roadmap).
5. **Private by default.** Intake output lives in the gitignored vault. Nothing enters the site until an
   article is written from it and reviewed like any other.
6. **The owner's judgment trains it.** Each digest item can be marked useful or not; the marks tune the
   weights and become a test set (section 9).
7. **Cheap and local.** Local CPU and GPU, free or nearly free APIs, a hard daily cap on paid calls.

## 1. The site today

### 1.1 The site

omnipedia.tech is a personal research site (Flask on Azure App Service): about 230 academic articles from
graduate courses (information retrieval, evolutionary computing, applied statistics, abstract algebra) and about
580 library articles in five collections (Anthropic Research, Data Science, Statistics, Information Retrieval,
Language Models from Scratch), with a planned Human-Computer Interaction collection. Pages are Markdown with
frontmatter, written by Claude models at the owner's direction and reviewed by other models; each page's review
status is recorded. A planned consolidation moves everything into one Library tree.

The site's main readers are AI agents, through a JSON API and an MCP server, as well as people.

### 1.2 What intake can build on

- **The bibliography**: 2,041 cited works parsed from every page's References, grouped into works, with
  DOIs, arXiv ids and OpenAlex ids where a lookup resolved them (`tools/bibliography/lookup.py`). For each work we
  know which pages cite it.
- **Search**: a BM25F index and a dense index of passages (the pinned MiniLM sentence encoder, run with
  onnxruntime), with an evaluation set of about 2,400 relevance judgments.
- **Content analysis** (`tools/analysis/`): a link graph, an inventory, term statistics and lint, including
  links to pages not yet written (the site's list of known gaps).
- **Course and collection plans** (`vault-library/course-plans/`, outside the repository since 2026-12-25): planned article slugs that do not exist yet.
- **Hardware**: a local RTX 5060 Ti (16 GB) and the owner's workstation.

### 1.3 What intake already has

- **Video transcripts** (`tools/transcribe/`): faster-whisper large-v3-turbo with pyannote speaker labels, at
  about 28 times real time; a queue file the owner pastes links into; the description, chapters and top
  comments of each video. About 170 videos transcribed (Anthropic's channel, Machine Learning Street Talk) and
  about 150 HCI course lectures queued.
- **Published podcast transcripts**: a fetcher for Sean Carroll's Mindscape (353 guest episodes, the podcast's
  own transcripts with speaker labels).
- All transcripts are private working material in the vault: quoted briefly with timestamps and links, never
  republished.

## 2. Goals and non-goals

**Goals**

1. A weekly digest of new papers, posts and talks that extend, challenge or fill gaps in the library.
2. Following the citation graph forward from the works the library already cites.
3. Mapping transcripts (talks, interviews, lectures) against the library: claims and concepts covered, partly
   covered, missing.
4. An inbox for material the owner collects by hand (social media posts, links, notes).
5. A record of what was suggested, what the owner thought of it, and what became an article.

**Non-goals**

- Automated posting or drafting of articles. Intake suggests; writing and review stay as they are.
- Scraping sites that do not offer an API or a feed, or reading social media automatically (the owner pastes
  what is worth keeping).
- Full-text archives of papers. We keep metadata and abstracts; full texts are fetched when an article is
  written.
- Real-time alerts. Weekly is enough.

## 3. Sources, with measured volumes and costs

### 3.1 OpenAlex: citations forward (first)

OpenAlex indexes about 250 million works with references, and its API filters works by what they cite. We hold
an API key (`OPENALEX_API_KEY` in the local `.env`).

- **Cost, measured**: the key has a budget of $1.00 a day. A single-work lookup costs nothing; a filtered list
  query (such as "works citing W, published since D") cost $0.0001; the existing lookup tool budgets a
  title search at $0.001.
- **Volume, measured**: works citing *Constitutional AI* (Bai et al., 2022) published since 2026-10-01: 403.
  Heavily cited works bring hundreds of new citers a month, so citing one of our works is weak evidence on
  its own; citing several is strong (section 6).
- **A sweep, measured**: of the 2,041 works, 1,165 have an OpenAlex id today (the rest are books, web pages and
  works the lookup has not resolved). One `cites:` filter takes at most 100 ids joined by `|` (101 returned
  "Maximum number of values exceeded"), so a sweep is 12 filtered queries plus pagination. The first 100 ids
  alone were cited by 4,256 works published 2026-11-01 to 2026-11-25, so a monthly sweep over all of them is
  likely tens of thousands of citing works: a few hundred pages of 200 at $0.0001 each, a few cents.
- **Not available to this key**: a `from_created_date` filter returned 403 Forbidden, so "new since" must use
  `from_publication_date`, which misses late-indexed works with old dates. A sliding window (the last 60 days,
  deduplicated against what we have seen) covers that.

### 3.2 arXiv: new papers in our fields

arXiv's API (`export.arxiv.org/api/query`) is free and keyless; its terms ask automated clients for no more than
one request every three seconds. Daily RSS feeds per category and an OAI-PMH interface for bulk metadata also
exist. Metadata is CC0; papers carry their own licenses, most often arXiv's non-exclusive license, which allows
reading but not republishing.

**Volume, measured** for submissions dated 2026-11-09 to 2026-11-15 (a category counts a paper listed in it,
including cross-lists):

| Category | Papers in the week |
|---|---|
| cs.LG Machine Learning | 1,118 |
| cs.AI Artificial Intelligence | 1,087 |
| cs.CL Computation and Language | 459 |
| stat.ML Machine Learning (statistics) | 156 |
| cs.HC Human-Computer Interaction | 130 |
| cs.IR Information Retrieval | 84 |
| cs.NE Neural and Evolutionary Computing | 34 |
| **All seven, without double counting** | **2,256** |

About 320 papers a day. Fetching their metadata is about 25 API pages a week at 100 per page: a minute and a half
of polite requests. The problem is ranking, not access.

### 3.3 Others, in the order we would add them

| Source | Access | What it adds | Volume (estimate) |
|---|---|---|---|
| Semantic Scholar | free API, key on request | citations with intent and influence flags, TLDRs, SPECTER2 paper embeddings, a recommendations endpoint ("papers like these") | as needed |
| Lab and researcher blogs | RSS or Atom | Anthropic (research, engineering, alignment), Transformer Circuits, DeepMind, BAIR, Stanford HAI, individual researchers | 10 to 30 posts a week |
| OpenReview | public API | reviews and author responses for ICLR, NeurIPS, TMLR and others: experts' objections to a paper | seasonal, thousands per conference |
| Podcasts with published transcripts | RSS, episode pages | Mindscape (built), Dwarkesh Patel, others to choose | a few episodes a week |
| YouTube channels | yt-dlp listing | new videos from channels we follow, routed to the transcription queue | a few a week |
| Hugging Face Daily Papers | public API | a hand-curated, upvoted slice of arXiv: a second opinion on attention | about 10 to 20 a day |
| Course syllabi and reading lists | pages, fetched by hand | experts' maps of a field (HCI first) | occasional |
| The owner's inbox | a Markdown file in the vault | social media posts, links, notes: pasted by hand | as it comes |

Bluesky has an open API that allows reading public posts; X's does not on reasonable terms. Following chosen
researchers on Bluesky could be automated later if the owner wants it; for now social media comes through the
inbox.

### 3.4 Demand from the site itself (later, with the content store)

The privacy page says API and MCP queries are not stored, so today the site cannot say what visitors searched
for and did not find. A count of queries with weak results (no personal data, just the query and the best score)
would be the best demand signal there is. That is a privacy-policy change and a live-site change, so it waits
for the content-store work and the owner's decision.

## 4. The item: one record for every source

Every source produces the same record, so ranking, deduplication and the digest do not care where it came from.

| Field | Meaning |
|---|---|
| `item_id` | stable: DOI, arXiv id (without version), OpenReview id, or a hash of the canonical URL |
| `kind` | paper, preprint, post, talk, episode, review, note |
| `source` | openalex, arxiv, rss:<feed>, youtube:<channel>, inbox, ... |
| `title`, `authors`, `date`, `url` | as published |
| `text` | the abstract, the post's summary, or a transcript's description; never a full paper |
| `ids` | every identifier known (DOI, arXiv, OpenAlex, Semantic Scholar), for merging |
| `references` | OpenAlex ids of works it cites, when known |
| `first_seen`, `sources_seen` | when and where we met it; an item seen in three places is stronger |

Deduplication merges records sharing any identifier, then near-identical titles (the same 0.9 title similarity
the bibliography lookup uses). The arXiv version and the published version of a paper become one item.

## 5. The pipeline

```
fetch  ->  normalize  ->  merge with what we have seen  ->  score against the library  ->  route  ->  digest
```

1. **Fetch** each source on its schedule, with its rate limit, into a local cache keyed by the request
   (as the bibliography lookup does), so reruns cost nothing.
2. **Normalize** into the item record.
3. **Merge** with the item store (section 8): new items, new sightings of known items.
4. **Score** every new item against the library (section 6).
5. **Route** each item over a threshold to one or more groups:
   - *extends a page*: close to an existing article, with what it adds;
   - *fills a gap*: matches a planned or linked-but-unwritten slug;
   - *challenges*: contradicts or corrects something a page says (needs a model to read it; section 6.4);
   - *new topic*: strong evidence (citations, several sightings) but near nothing in the library;
   - *transcribe*: a talk or episode worth adding to the transcription queue.
6. **Digest**: one Markdown file a week in the vault (section 7).

Transcripts join the same pipeline through a second path: a model reads each transcript and extracts claims
and concepts (with timestamps), and each is matched against the library like an item. The output is a per-
transcript map (covered, partly covered, missing) plus digest entries for the strongest gaps.

## 6. Scoring: what makes an item worth the owner's time

Scores are sums of explained signals; each signal shows up in the digest as a reason.

### 6.1 Citation signals (OpenAlex, Semantic Scholar)

- **Co-citation with the library**: the number of distinct library works the item cites, weighted by how
  rarely those works are cited elsewhere (citing *Attention Is All You Need* says little; citing three works
  only our IR pages cite says a lot). An inverse-document-frequency weight over OpenAlex citation counts.
- **Breadth**: how many of our pages cite the works it cites (spread across the library, or one page).
- **Influence**: Semantic Scholar's "influential citation" flag, where available.

### 6.2 Content similarity

- **Dense**: cosine similarity of the item's title and abstract to the library's passage vectors, with the same
  encoder the site's search uses. The best-matching passage names the page and section it would extend.
- **Lexical**: BM25F of the title and abstract against the site's index, for exact terms (names, methods) that a
  small encoder blurs.
- **Gap match**: similarity to the titles and planned summaries of unwritten slugs (course plans, broken links).

### 6.3 Attention signals (weak, used to break ties)

Sightings in several sources; Hugging Face upvotes; mentions in the owner's inbox (strong: the owner chose it);
authors already in the library or in our transcripts.

### 6.4 The second pass: a model reads the shortlist

The top 100 or so items a week (by the signals above) go to a model, which reads the abstract and the matched
passages and writes one or two sentences: what the item adds to which page, whether it disagrees with it, and
whether it is worth the owner's time. This is the only paid-model step; at about 100 abstracts a week it fits
the existing subscription (to be measured). A local model could do it later.

### 6.5 Starting weights

Chosen by hand for the first month, then fit to the owner's marks (section 9). No learning before there are
marks to learn from.

## 7. The digest and the owner's feedback

`vault-library/intake/digest-YYYY-Www.md`, one a week:

```
# Intake digest, week 2026-W48 (20 items from 2,412 new)

## Extends a page
- [ ] **Title** (Authors, 2026; arXiv 2611.12345) — extends [[bm25]] section "Saturation":
      proposes ... Cites 4 works our IR pages cite (Robertson 2009, ...). Similarity 0.71.
      → mark: useful / not useful / already known / write it

## Fills a gap
...
## Challenges
...
## Worth transcribing
...
## The owner's inbox, sorted
...
```

The owner edits the file: ticks an item, or writes a word after the arrow. The next run reads the marks back
into the item store. "Write it" puts the item on a writing list for when the content hold ends.

## 8. Storage, scheduling and cost

- **Code**: `tools/intake/` (local only, never deployed, like the rest of `tools/`).
- **Item store**: a local SQLite file in the vault (gitignored with it): items, sightings, scores, marks, and a
  log of every run. Small (tens of thousands of rows a year). SQLite because it needs no server, survives
  restarts and is easy to query; it can move into the Azure SQL warehouse later if that is useful.
- **Cache**: raw responses under `tools/intake/cache/` (gitignored), keyed without API keys.
- **Schedule**: one command, run weekly by hand at first (`python -m tools.intake week`); Windows Task Scheduler
  later if the owner wants it unattended.
- **Cost per week (estimate)**: OpenAlex a few cents (hard cap well under the $1 daily budget); arXiv, RSS,
  Semantic Scholar free; local encoder seconds; one model pass of about 100 abstracts.
- **Keys**: read from the local `.env`, sent only to their own service, never printed, cached or written to the
  vault.

## 9. Evaluation

- **Precision**: the share of digest items the owner marks useful. Target: half or more after a month.
- **Recall, checked backwards**: for papers the library already cites that appeared in the last two years,
  would intake have suggested them in their first month? A replay over OpenAlex and arXiv history measures
  this before the first live digest, and sets the starting thresholds.
- **Recall, checked forwards**: papers the owner meets elsewhere (the inbox) that intake missed are logged
  as misses, with the reason.
- **Cost and time**: logged per run.
- The marks become a judged set like the search evaluation's, so a change to the weights can be compared with
  the last.

## 10. Phases

1. **Backward replay** (no live digest yet): OpenAlex citations and arXiv metadata for the last 24 months,
   scored against the library; measure recall on works we already cite; choose thresholds.
2. **First digest**: OpenAlex forward citations and arXiv (cs.LG, cs.AI, cs.CL, cs.HC, cs.IR, cs.NE, stat.ML),
   the owner's inbox, weekly by hand. Marks recorded.
3. **Feeds**: lab and researcher blogs; YouTube channels and podcast feeds routed to the transcription queue;
   new Mindscape episodes fetched automatically.
4. **Transcript mapping**: claims and concepts from transcripts matched against the library.
5. **Semantic Scholar and OpenReview**: influence flags, recommendations, reviews as "challenges".
6. **Tuning**: weights fit to marks; a local model for the second pass if quality holds.

Phase 1 and 2 are a few days of work and can start during the current hold, because nothing reaches the site.

## 11. Risks

- **The digest becomes noise and stops being read.** Mitigations: a hard cap on items, reasons on every item,
  precision measured from week one; drop a source that never produces a useful item.
- **Popularity bias**: heavily cited and much-discussed work crowds out the rare paper that matters to one
  page. The rarity weight (6.1) and the gap group work against it.
- **The library's own blind spots are reinforced**: scoring by similarity to what we have finds more of the
  same. The *new topic* group, the owner's inbox and course reading lists are the counterweight; we should
  watch how many useful items come from outside the library's neighbourhood.
- **Metadata quality**: OpenAlex merges and misattributes some works; arXiv versions and published versions
  differ. Identifiers merge first, titles second, and nothing is cited on the strength of intake alone: the
  bibliography lookup still verifies every reference.
- **Terms change**: OpenAlex introduced paid budgets; arXiv could tighten limits. Each source is one adapter;
  losing one does not stop the rest.
- **Model second pass misreads an abstract**: its sentence is a suggestion for the owner, not a claim on the
  site; articles are written and reviewed from the paper itself.

## 12. Relation to other plans

- **Content store** (`docs/design/content-store.md`): intake writes nothing to the site, so it does not depend on
  the store. When the content hold ends, "write it" items become the writing queue; drafts go through the
  store and review like any page.
- **Review process**: intake's "challenges" group is a source of corrections for existing pages; a correction
  follows publication rule 5 (a dated note on the page).
- **Bibliography**: the intake item store and the bibliography share identifiers; a work that moves from intake
  into a References section is then verified by the bibliography lookup as usual.
- **Topic analytics** (`docs/plan.md`, ideas): the gap list and the passage vectors are the same ones topic analytics
  needs; intake is their first user.

## 13. Questions for reviewers

1. **Ranking**: is co-citation with rarity weighting plus dense similarity the right core, or is there a simpler
   or better-tested method (for example Semantic Scholar's recommendations, or SPECTER2 embeddings instead of
   MiniLM for papers)?
2. **Recall measurement**: is the backward replay (would we have found the papers we later cited) a fair test,
   given that the library was partly built from those papers?
3. **Volume**: is 20 to 40 items a week the right size for one reader, or should the digest be split by
   collection?
4. **The second pass**: is a model's one-sentence judgment of an abstract worth its cost, or does it add false
   confidence?
5. **Sources missing** from section 3 that a researcher in ML, IR and HCI would follow.
6. **OpenAlex**: does `from_publication_date` with a sliding window miss much (our key cannot filter by
   `from_created_date`)? Is there a better way to get "newly indexed" works on a budgeted key? With tens of
   thousands of citing works a month, is co-citation enough to cut them to a shortlist, or should the sweep be
   restricted (to works cited by two or more pages, say) before ranking?
7. **Simplicity**: what could be dropped from phases 1 and 2 without losing most of the value?

## 14. Questions for the owner

1. Which arXiv categories, beyond the seven above? (Candidates: cs.CY for AI and society, q-bio for the
   malaria-diagnosis work, cs.CV for diagnosis from images, eess.AS for speech.)
2. Which blogs, researchers, channels and podcasts to follow first?
3. Digest day and size; one digest, or one per collection?
4. Should "worth transcribing" items be queued automatically, or only listed?
5. The inbox: one file, or a folder of pasted notes?
6. A Semantic Scholar API key (section 15)?

## 15. Accounts

Status on 2026-11-26. Keys live in the local `.env` under the names below, are sent only to their own service,
and are never printed, cached or written to the vault.

| Account | Status | `.env` names | Why | Phase |
|---|---|---|---|---|
| OpenAlex | held; $1 a day budget | `OPENALEX_API_KEY` | citations forward, metadata | 1 |
| Semantic Scholar | held; introductory limit 1 request a second | `S2_API_KEY` | influence flags, TLDRs, SPECTER2 embeddings, recommendations | 1 or 5 |
| CORE | held; personal (non-partner) account | `CORE_API_KEY` | open-access full texts not on arXiv, when an article is written | later |
| Podcast Index | held | `PODCASTINDEX_API_KEY`, `PODCASTINDEX_API_SECRET` | finding podcast feeds and episodes by person or topic | 3 |
| Hugging Face | held (the token used for speaker labels) | (Hugging Face cache) | Daily Papers | 3 |
| Bluesky | owner's account | an app password, if used | the owner's likes or bookmarks as an inbox (below) | 3 |
| Mathstodon (Mastodon) | owner's account | a read-only access token, if used | the same | 3 |
| arXiv, Crossref, RSS feeds | no account needed | | | 1 to 3 |
| OpenReview | **dropped** | | its API now answers anonymous requests with a challenge (403, measured 2026-11-26), and an account asks for public pages linking the owner's name and email; reviews can still be read by hand | |

Not used: X's API (cost and terms), a YouTube Data API key (yt-dlp's listing is enough), Google Scholar (no API;
scraping is against its terms).

**Semantic Scholar commitments** (from the key application and its license agreement): one request at a time,
under the 1 a second limit; exponential backoff with jitter on 429 and 5xx responses (in the first checks the
API answered 429 to about half of single-paper lookups spaced 5 seconds apart, so backoff is needed in practice);
every response cached; the key used at least every 60 days or it may be removed; no redistribution of its data;
Semantic Scholar credited wherever its data contributes to something published, and "The Semantic Scholar Open
Data Platform" cited in any publication using results from its API.

**Social accounts as an inbox.** Reading public posts needs no account on either network (Bluesky's public
AppView and Mastodon's public timelines both answered without authentication). The useful signal is the owner's
own choices: posts the owner likes or bookmarks would be read weekly into the inbox, so curating on a phone
replaces copying and pasting. That needs read-only access to the owner's account: a Bluesky app password (never
the account password) and a Mastodon access token limited to `read:favourites` and `read:bookmarks`. Nothing
would ever post.
