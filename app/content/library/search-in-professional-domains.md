---
title: Search in Professional Domains
summary: How legal, medical, patent, and scholarly search differ from web search. Recall-oriented tasks, authority and citation, controlled vocabularies, the persistence of Boolean queries, and the cost of a missed document.
tags: information retrieval, domain-specific search, legal search, medical search, patent search
parent: information-retrieval-foundations
---

Professional search in law, medicine, patents and scholarship must find all or nearly all relevant documents, and its searchers cannot see what a search missed: in Blair and Maron's (1985) legal study, searchers who believed they had three-quarters of the relevant documents had about a fifth. The professions answer with controlled vocabularies (West's key numbers, MeSH, patent classifications), Boolean strategies written out to be checked and rerun, recall estimated by sampling, and technology-assisted review. In the TREC 2009 legal track, the efforts of two teams had higher recall than manual review (76.7 against 59.3 percent, not significant) and much higher precision (84.7 against 31.7; Grossman and Cormack, 2011). On a toy collection of 30 citations, a block-by-block review strategy reaches recall 1.00 only when a missing synonym is added.

In the mid-1980s, David Blair and M. E. Maron evaluated a full-text retrieval system used by lawyers to find documents for a corporate lawsuit (Blair and Maron, 1985). The collection held about 40,000 documents. Experienced lawyers and paralegals searched it until they believed they had found at least three-quarters of the documents relevant to each request. When Blair and Maron measured what had actually been found, recall averaged about 20 percent. The searchers had found a fifth of what mattered while believing they had found most of it, and nothing in the system's output told them otherwise. If a searcher cannot see what a search missed, how should search be done where a miss is expensive? The professions' answer has four parts: vocabularies assigned by indexers, so that a concept is found whatever words the author used; search strategies written out in full, so that they can be checked and repeated; recall estimated by sampling, since it cannot be seen in the results; and, more recently, systems that learn from the reviewer's own judgments.

That gap between perceived and actual recall is the defining risk of **professional search**: search by trained specialists whose task requires finding all, or nearly all, of the relevant documents. On the web, a searcher who finds one good page is usually satisfied, and the many good pages not shown cost nothing. A miss in a professional domain can be costly and sometimes irreversible:

- a lawyer who misses a controlling precedent;
- a reviewer who misses a clinical trial;
- a patent examiner who misses prior art.

The [[search-applications|previous article]] split the settings of ad hoc search into those that need the top few results right and those that need everything. This article examines four domains of the second kind. First we list the features they share. Then we visit them in turn: law, medicine, patents, and scholarship. In medicine we build a systematic review search block by block and run it on a toy collection, to watch each choice change recall and precision. Finally we draw the lessons the four domains have in common.

## What sets professional search apart

Several features recur across these domains and distinguish them from web search.

**Recall matters as much as precision.** Many professional tasks require finding *all* the relevant documents, or as close to all as possible, not just a few good ones. Evaluation therefore emphasizes recall, and searchers are willing to read far more results than a web user would. Not every professional task is like this. A lawyer looking up a known decision needs one authoritative document, not all of them.

**Authority is formal.** In law, a decision from a higher court binds lower courts in its jurisdiction. In medicine, for a question about the effect of a treatment, a randomized controlled trial outweighs a case report. Authority on the web is estimated from links. In these domains it is defined by institutions and by recognized hierarchies of evidence, and ranking must respect it.

**Vocabularies are controlled.** Each domain maintains a curated vocabulary, built and applied by trained indexers. The reason is the vocabulary mismatch problem described in [[what-is-information-retrieval|What information retrieval is]]. Some of the thesis student's best Arctic documents never used the word *biodiversity*; in these domains, a missed synonym is too costly to leave to free-text matching.

**Searchers are experts, and they need to see why.** Professional searchers are trained, often search for hours, and must be able to justify and reproduce their searches. Many still prefer [[boolean-retrieval|Boolean]] queries. A Boolean query states exactly what was searched, and it returns the same result when it is run again on the same collection.

**General-purpose text processing can be wrong.** Domain language breaks the assumptions of generic tokenizers, stop-word lists, and stemmers, in ways described in each section below.

**Example (reproducible is not complete).** A Boolean search returns exactly the same documents every time it is run, and that does not make its result complete. Reproducible and complete are different properties. The lawyers in Blair and Maron's study could state precisely what they searched for, and still found about a fifth of the relevant documents. A Boolean query documents what was searched, not what was missed.

With those features in mind, we begin with the domain where Blair and Maron's study took place.

## Legal search

Legal research draws on three kinds of source:

- case law, the published decisions of courts;
- statutes and regulations;
- secondary sources such as treatises.

In litigation, it also includes **electronic discovery**: identifying the relevant documents among the emails and files of the parties to a lawsuit.

**Editorial classification.** The legal publishers built some of the most elaborate controlled vocabularies in any field. West's Key Number System organizes American case law into a hierarchy of legal topics and subtopics, each identified by a key number. Editors read each published decision and write **headnotes** summarizing each point of law it decides. They then assign each headnote to a key number. A lawyer can then find every decision on a narrow point of law, regardless of the words the judges used. This is human indexing at large scale, and it addresses the vocabulary mismatch problem directly. The key number stands for the legal concept, whatever words a judge used to express it.

**Citation and authority.** Legal documents cite one another constantly, and citations carry meaning beyond the link itself. A later decision may follow, distinguish, criticize, or overrule an earlier one. **Citators**, such as Shepard's (first published in the nineteenth century) and Westlaw's KeyCite, record how each decision has been treated by later courts. A lawyer can then check whether a case is still good law. Citation counts alone are a poor measure of legal authority, because they must be weighed by jurisdiction. A decision cited heavily in another state's courts may matter less to a local question than a moderately cited decision from the lawyer's own court system.

**Language.** Legal text defeats generic analysis. Words that general stop-word lists treat as noise can carry legal force. In a statute, *may* ordinarily grants permission and *shall* ordinarily imposes an obligation, and a system that discards modal verbs cannot tell them apart. Terms of art, Latin phrases, and citation formats need tokenizers that keep them intact. An example is `410 U.S. 113`, which identifies a Supreme Court decision by volume and page. Older statutes use older vocabulary, so a query about cars may need to match *motor vehicle* or *conveyance*.

**Boolean persistence.** Legal databases offered ranked natural-language search from the early 1990s. Yet Boolean "terms and connectors" searching, with proximity operators such as "within five words", remained the default for many professional users for well over a decade (Manning, Raghavan, and Schütze, 2008, §1.4). The reasons were control and accountability. A lawyer can state precisely what a Boolean search covered, and Blair and Maron's study showed why that statement may still be wrong. [[boolean-search-in-practice|Boolean search in practice]] works through these query languages, with their truncation and proximity operators, and the evidence comparing Boolean with ranked search on legal collections.

**Electronic discovery.** Litigation can require reviewing millions of documents to decide which must be produced to the other side. Manual review at that scale is slow and expensive. As Blair and Maron's study suggests, it is also less reliable than it appears. The TREC Legal track (2006–2011) evaluated retrieval and classification for discovery. Grossman and Cormack (2011) analyzed the results of its 2009 interactive task. They examined the **technology-assisted review** efforts of two teams, in which a system uses a reviewer's judgments to rank or classify the remaining documents. Averaged over the five topics the two teams addressed, the efforts had higher recall than exhaustive manual review (76.7 percent against 59.3, a difference that was not statistically significant) and much higher precision (84.7 percent against 31.7), while people reviewed between 0.5 and 4.1 percent of the collection (Grossman and Cormack, 2011, Table 7 and paragraph 26). Courts in the United States began to accept such review in 2012. The decision usually cited as the first to approve it is *Da Silva Moore v. Publicis Groupe* (S.D.N.Y., February 2012), whose opinion says it "appears to be the first in which a Court has approved of the use of computer-assisted review."

Electronic discovery is an applied case of [[relevance-feedback|relevance feedback]] and [[text-classification|text classification]] run to a recall target. It adds a documented method for deciding when enough has been found.

## Medical and biomedical search

Medicine adds a domain where the vocabulary is controlled most thoroughly of all. Medical search serves several groups with different needs:

- researchers search the biomedical literature;
- clinicians search for evidence to guide a decision about a patient;
- authors of systematic reviews search for every study on a question;
- patients search for information about their own health.

**MeSH.** The U.S. National Library of Medicine indexes the journal literature in MEDLINE with **Medical Subject Headings** (MeSH). MeSH is a controlled vocabulary of about 30,000 descriptors arranged in hierarchies (29,917 in the 2021 edition, the count given in the library's preface to MeSH). *Myocardial Infarction*, for example, sits beneath *Myocardial Ischemia*, which sits beneath *Heart Diseases*. For decades, trained indexers read each article and assigned its headings. Since April 2022 indexing has been automated, with human curators reviewing a subset of the indexed citations, as the library's page of questions about MEDLINE indexing states. The vocabulary is revised every year.

A search on a heading can be **exploded** to include every heading beneath it in the hierarchy. A search for *Heart Diseases* then also retrieves articles indexed only under narrower conditions. This is the hierarchy of a controlled vocabulary used directly as query expansion. It is one of the oldest successful forms of concept-based retrieval.

**PubMed and learned ranking.** PubMed, the public interface to MEDLINE and related databases, holds more than 40 million citations (the figure on its own About page, read in November 2026; it was 36 million when this article was first written). For most of its history it sorted results by date. In 2017 the National Library of Medicine introduced **Best Match** (Fiorini et al., 2018). It retrieves candidates with a BM25-style function. It then re-ranks them with a [[learning-to-rank|learning-to-rank]] model trained on aggregated user behavior, using features such as publication type and recency. The model is LambdaMART (Fiorini et al., 2018), derived in [[lambdarank-and-lambdamart|LambdaRank and LambdaMART]], and the bias of training on what users click is the subject of [[learning-from-clicks|learning from clicks]]. The design is the same staged ranking used in web search, adapted to a literature database.

**Systematic reviews.** A systematic review aims to find every study addressing a clinical question, then assess and combine them. Its searches are written by information specialists as long Boolean queries combining MeSH headings and free-text terms. They deliberately trade precision for recall. A search may return thousands of citations, of which a few dozen are eventually included. The query must be reported in full so that others can reproduce it.

These requirements explain two things. Reviewers continue to use Boolean databases even when ranked systems retrieve more relevant documents on the first page, and the effort has shifted toward ranking and classifying the retrieved citations to speed up screening, as the CLEF eHealth technology-assisted review tasks evaluated (Kanoulas et al., 2017).

The next subsection puts such a Boolean strategy together part by part and measures what each part does to recall.

### A search strategy, block by block

Systematic review searches are built from **concept blocks**. The question is split into its parts, typically the population, the intervention, and the type of study wanted. Each block collects every way that part might be expressed, joined by OR: a controlled-vocabulary heading, its narrower headings, and free-text words with truncation. The blocks are then joined by AND, so that a citation must mention each part in some form. OR within a block raises recall; AND across blocks raises precision.

The Arctic question would serve, but a medical question lets us use real MeSH headings and publication types. Take the question "Do exercise programs reduce pain in knee osteoarthritis, judged from randomized controlled trials?" Here is a small strategy for it, in a generic Boolean notation. In it, `*` truncates a word, `[MeSH]` searches the indexers' heading, and "exploded" includes the headings beneath it.

| Block | Concept | Terms joined by OR |
|---|---|---|
| P | Population: knee osteoarthritis | Osteoarthritis, Knee [MeSH]; "knee osteoarthritis"; "osteoarthritis of the knee" |
| P2 | P, widened | P; gonarthrosis |
| I1 | Intervention, one word | `exercis*` |
| I2 | I1 plus the heading | Exercise Therapy [MeSH, not exploded]; `exercis*` |
| I3 | I2 widened | Exercise Therapy [MeSH, exploded]; `exercis*`; `strengthen*`; walking; "tai chi"; training |
| D1 | Design, by indexing | Randomized Controlled Trial [publication type] |
| D2 | D1 plus free text | D1; `random*` |

The headings are real MeSH descriptors. Exploding *Exercise Therapy* brings in narrower descriptors such as *Resistance Training*, *Endurance Training*, and *Muscle Stretching Exercises* (checked against the National Library of Medicine's MeSH data, November 2026). Real strategies are much longer, with dozens of terms per block, but the structure is the same.

To see what each choice does, we ran the strategies over a toy collection of 30 invented citations. Each has a title, headings, and a publication type, and each is judged by the review's criterion. Ten are relevant: randomized trials of exercise in knee osteoarthritis. The other twenty are near misses of the kinds a real search turns up:

- the right population and intervention in a cohort study, review, or protocol;
- the right population and design with a drug, brace, or injection;
- the right intervention and design in hip osteoarthritis, back pain, or rheumatoid arthritis.

Two of the relevant records are hard on purpose. One is too recent to have been indexed, so it has no headings or publication type. The other calls the condition *gonarthrosis* and never says *knee osteoarthritis*.

The whole collection follows, so that every row of the results can be checked by hand. Records r1 to r10 are the relevant ones and n1 to n20 are not. Free-text terms are matched against the title. In the last column, RCT stands for the publication type Randomized Controlled Trial.

| ID | Title | Headings | Type |
|---|---|---|---|
| r1 | Home exercise program for knee osteoarthritis pain: a randomized trial | Osteoarthritis, Knee; Exercise Therapy | RCT |
| r2 | Quadriceps strengthening in knee osteoarthritis: randomised controlled trial | Osteoarthritis, Knee; Resistance Training | RCT |
| r3 | Aquatic exercise versus land exercise for osteoarthritis of the knee | Osteoarthritis, Knee; Exercise Therapy | RCT |
| r4 | Walking program and pain in knee osteoarthritis: randomized clinical trial | Osteoarthritis, Knee; Walking | RCT |
| r5 | Tai chi for knee osteoarthritis: a randomized trial | Osteoarthritis, Knee; Tai Ji | RCT |
| r6 | Physiotherapist-led home programme for painful knee osteoarthritis: randomised trial | Osteoarthritis, Knee; Exercise Therapy | RCT |
| r7 | Neuromuscular exercise for knee osteoarthritis, randomized trial (in process, not yet indexed) | none | none |
| r8 | Endurance cycling training in older adults with knee osteoarthritis: randomized trial | Osteoarthritis, Knee; Endurance Training | RCT |
| r9 | Gonarthrosis and supervised exercise: randomised trial | none | none |
| r10 | Stretching and strengthening exercise in knee osteoarthritis: randomized trial | Osteoarthritis, Knee; Muscle Stretching Exercises; Resistance Training | RCT |
| n1 | Exercise adherence in knee osteoarthritis: a cohort study | Osteoarthritis, Knee; Exercise Therapy | Observational Study |
| n2 | Exercise therapy for knee osteoarthritis: a narrative review | Osteoarthritis, Knee; Exercise Therapy | Review |
| n3 | Patients' views of strengthening exercise for knee osteoarthritis: qualitative study | Osteoarthritis, Knee; Resistance Training | none |
| n4 | Physical activity levels in people with knee osteoarthritis: cross-sectional survey | Osteoarthritis, Knee; Exercise | none |
| n5 | Intra-articular corticosteroid injection for knee osteoarthritis: randomized trial | Osteoarthritis, Knee | RCT |
| n6 | Topical NSAID for knee osteoarthritis pain: randomized placebo-controlled trial | Osteoarthritis, Knee | RCT |
| n7 | Knee brace for medial knee osteoarthritis: randomized trial | Osteoarthritis, Knee | RCT |
| n8 | Total knee arthroplasty versus nonsurgical treatment in osteoarthritis: randomized trial | Osteoarthritis, Knee; Arthroplasty, Replacement, Knee | RCT |
| n9 | Weight loss diet for overweight adults with knee osteoarthritis: randomized trial | Osteoarthritis, Knee | RCT |
| n10 | Exercise for hip osteoarthritis: randomized trial | Osteoarthritis, Hip; Exercise Therapy | RCT |
| n11 | Resistance training in rheumatoid arthritis: randomized trial | Arthritis, Rheumatoid; Resistance Training | RCT |
| n12 | Exercise after anterior cruciate ligament reconstruction of the knee: randomized trial | Anterior Cruciate Ligament Reconstruction; Exercise Therapy | RCT |
| n13 | Exercise for chronic low back pain: randomized trial | Low Back Pain; Exercise Therapy | RCT |
| n14 | Exercise for patellofemoral knee pain in adolescents: randomized trial | Patellofemoral Pain Syndrome; Exercise Therapy | RCT |
| n15 | Knee osteoarthritis prevalence and risk factors including exercise history | Osteoarthritis, Knee | Observational Study |
| n16 | Imaging biomarkers of knee osteoarthritis progression | Osteoarthritis, Knee | none |
| n17 | Randomized trial of glucosamine in knee osteoarthritis | Osteoarthritis, Knee | RCT |
| n18 | Protocol for a randomized trial of exercise in knee osteoarthritis | Osteoarthritis, Knee; Exercise Therapy | none |
| n19 | Exercise and cartilage in healthy runners: randomized trial | Cartilage, Articular; Running | RCT |
| n20 | Cost of knee osteoarthritis care in primary practice | Osteoarthritis, Knee; Health Care Costs | none |

Two details of the matching matter when checking rows. The truncated term `random*` matches both spellings, *randomized* and *randomised*. And the heading *Exercise* on n4 is a different descriptor from *Exercise Therapy*, so no intervention block matches n4 through its heading.

**Example (adding a block with AND).** Strategy A, the population block alone, finds 9 of the 10 relevant records among 23 retrieved. Strategy B adds the one-word intervention block, `P AND I1`, and recall falls from 0.90 to 0.40. AND can only remove records, and I1 removes every trial whose title describes the exercise without using the word *exercise*. The full results follow (computed by `tools/experiments/foundations/review_strategy.py`; recall and precision rounded to two places):

| Strategy | Retrieved | Relevant retrieved | Recall | Precision | Missed |
|---|---|---|---|---|---|
| A: P | 23 | 9 | 0.90 | 0.39 | the gonarthrosis record |
| B: P AND I1 | 9 | 4 | 0.40 | 0.44 | strengthening, walking, tai chi, cycling, programme, gonarthrosis |
| C: P AND I2 | 10 | 5 | 0.50 | 0.50 | as B, less the programme record |
| D: P AND I3 | 14 | 9 | 0.90 | 0.64 | the gonarthrosis record |
| E: P AND I3 AND D1 | 8 | 8 | 0.80 | 1.00 | gonarthrosis, the unindexed trial |
| F: P AND I3 AND D2 | 10 | 9 | 0.90 | 0.90 | the gonarthrosis record |
| G: P2 AND I3 AND D2 | 11 | 10 | 1.00 | 0.91 | none |

The records behind each row, by identifier:

| Strategy | Relevant records retrieved | Other records retrieved |
|---|---|---|
| A | r1 to r8, r10 | n1 to n9, n15 to n18, n20 |
| B | r1, r3, r7, r10 | n1, n2, n3, n15, n18 |
| C | r1, r3, r6, r7, r10 | n1, n2, n3, n15, n18 |
| D | r1 to r8, r10 | n1, n2, n3, n15, n18 |
| E | r1 to r6, r8, r10 | none |
| F | r1 to r8, r10 | n18 |
| G | r1 to r10 | n18 |

{{figure: review-strategies.svg | Recall against precision for the seven strategies on the toy collection. Follow the letters in order and notice that recall falls and recovers while precision mostly climbs. Adding a narrow intervention block (B, C) cuts recall from 0.9 to 0.4 or 0.5; widening it with exploded headings and synonyms (D) restores recall; the design filter by publication type alone (E) reaches perfect precision but loses the unindexed trial; adding free-text design terms and the synonym gonarthrosis (G) finds all ten.}}

Several lessons that hold for real searches show up even at this size.

- **AND costs recall unless every block is complete.** Strategy B keeps only the trials whose titles say *exercise*. Trials of quadriceps strengthening, walking, tai chi, or cycling are exercise trials, and a block that misses their vocabulary silently removes them. A block is only as good as its list of synonyms.
- **Explosion is query expansion along the hierarchy.** Exploding *Exercise Therapy* in I3 matches the trials indexed only under *Resistance Training* or *Endurance Training*, which the unexploded heading in I2 misses. In this toy collection those two trials also say *strengthening* and *training* in their titles, so I3's free-text words would have found them anyway. In a real database many records carry a narrower heading without the corresponding word, and explosion is what finds them.
- **Controlled vocabulary and free text cover each other's gaps.** The publication-type filter D1 is precise, but it cannot find a citation that has not been indexed yet. Adding the free-text word `random*` in D2 recovers it. The cost is one protocol that mentions a randomized trial it has not yet run.
- **A missing synonym defeats every other refinement.** Strategies A through F all miss the gonarthrosis trial, because the population block never names it. Only adding the word, in G, reaches full recall, and nothing in the output of F signals that anything was missing. That is Blair and Maron's finding in miniature: the searcher cannot see what the search failed to find.

The toy precision is far higher than in practice. A real review's search of a database of tens of millions of citations commonly returns thousands of records for a few dozen included studies. The number of records screened for each included study, the reciprocal of precision, therefore runs into the dozens or hundreds. That workload is what technology-assisted screening aims to reduce.

### Clinical questions and consumers

Systematic reviews are the most recall-hungry medical task, but not the only one.

**Clinical decision support.** TREC's Clinical Decision Support track (2014–2016) gave systems a patient case description. It asked them to retrieve articles that would help diagnose, test, or treat the patient. Case descriptions are long and full of findings that may or may not be relevant. The difficulty lies in deciding which parts of a long query matter.

**Consumers and safety.** Patients describe conditions in everyday language, and the literature uses clinical language: *heart attack* and *myocardial infarction*, *high blood pressure* and *hypertension*. Researchers have built consumer health vocabularies that map one to the other (Zeng and Tse, 2006). Medical search also adds a criterion that most domains lack: a highly ranked document that is wrong can cause harm. Evaluation for health search has therefore begun to measure whether systems promote correct and credible information over misinformation, not only whether results are on topic.

## Patent search

In a systematic review the query is long because the searcher builds it that way. In patent search the query often arrives long: it is a whole application. Patent search has several distinct tasks:

- A **prior art** search, performed by examiners and applicants, looks for anything published before an application that would make its invention not new or obvious.
- An **invalidity** search looks for prior art that would defeat an existing patent.
- A **freedom-to-operate** search checks whether a product would infringe patents in force.

Each is recall-oriented. In invalidity searches a single missed document can decide the outcome of a dispute worth a great deal of money (Lupu and Hanbury, 2013).

Patent search differs from other domains in several ways.

**The query is a document.** A prior art search often starts from an entire patent application, thousands of words long. Turning it into an effective query means selecting the terms that characterize the invention from a long, repetitive text. That is an unusual problem for retrieval systems designed for short queries.

**The language is deliberately abstract.** Patent claims are written to cover as much as the prior art allows, so drafters often prefer general terms to specific ones. A hook may become *a fastening means*, and a car *a vehicle having a plurality of wheels*. The vocabulary mismatch is largely intentional, and it works against the searcher.

**Classification carries much of the load.** Patent offices assign every document to codes in the International Patent Classification. The European and U.S. offices also use the more detailed Cooperative Patent Classification. Professional searchers combine classification codes with text terms, because classification captures the technical subject regardless of wording.

**Evaluation reflects recall.** The CLEF-IP and NTCIR patent evaluations built test collections for these tasks. Magdy and Jones (2010) proposed a measure, the Patent Retrieval Evaluation Score (PRES), that rewards finding all relevant documents within the number of results a professional is willing to review. It does not reward precision at the top of the list.

Here is the idea in one sentence: PRES asks how far down the list, on average, the relevant documents lie, on a scale whose far end is the last result the searcher is willing to read. Let $n$ be the number of relevant documents, $N_{\max}$ the number of results the searcher will check, and $r_i$ the rank of the $i$-th relevant document. Then

$$\text{PRES} = 1 - \frac{\dfrac{1}{n}\sum_{i=1}^{n} r_i - \dfrac{n + 1}{2}}{N_{\max}}.$$

The term $(n + 1)/2$ is the mean rank in the best case, where the relevant documents occupy ranks 1 to $n$, so the best case scores 1. A relevant document not found within the first $N_{\max}$ results is given a rank past the cutoff: if $k$ relevant documents were found, the missing ones are counted at ranks $N_{\max} + k + 1$ to $N_{\max} + n$. When nothing is found, the ranks are $N_{\max} + 1$ to $N_{\max} + n$, the mean rank is $N_{\max} + (n + 1)/2$, and the score is 0. For a system with recall $R$ at the cutoff, the authors state that PRES lies between $nR^2/N_{\max}$, when the found documents are at the very end of the window, and $R$, when they are at its top. The worked problems compute a case and verify those bounds.

## Scholarly search

The last domain is the thesis student's own. Researchers search the scholarly literature for three purposes: to find work on a topic, to follow a line of work forward and backward through citations, and to keep up with new publications.

**Citation indexing.** Eugene Garfield (1955) proposed a citation index for science: for each paper, a list of the later papers that cite it. He pointed to Shepard's legal citator as a working model, so the idea passed from legal search to scholarly search. Following citations forward finds newer work on a subject without knowing its vocabulary in advance. That partly solves the vocabulary mismatch problem through the citation graph. A student who finds one good paper on sea-ice habitat can follow its citers to work that never says *biodiversity*.

Garfield's work on citation analysis was one of the inspirations for [[pagerank|link-based ranking]] on the web. The influence now runs in both directions: academic search engines rank papers using citation counts and link-analysis methods derived from web search.

**Ranking and its biases.** Google Scholar, launched in 2004, does not publish its ranking formula. Beel and Gipp (2009) found empirically that citation counts carried substantial weight in it. Citation-weighted ranking surfaces influential work, but it favors older papers, which have had time to accumulate citations, and it reinforces papers that are already well cited.

**Example (a paper published last month).** The thesis student searches Google Scholar with the default ranking. A relevant paper published last month is unlikely to appear near the top, if citation counts carry the weight Beel and Gipp observed. A month-old paper has had no time to be cited. Researchers looking for recent or less-known work must compensate, for instance by sorting by date.

**Suitability for systematic searching.** Gusenbauer and Haddaway (2020) tested 28 academic search systems against the requirements of systematic reviews. These include support for complex Boolean queries, reproducible results, and transparent coverage. Many widely used systems, Google Scholar among them, did not meet those requirements well enough to serve as the main search tool for a systematic review. They remain useful supplements. The finding illustrates the theme of this article: a system tuned to give good results on the first page may still be unsuited to a task that must find everything and be reproducible.

**Representations of papers.** Scholarly search now also uses learned representations of papers. Cohan and colleagues (2020) trained document embeddings using the citation graph itself, treating papers that cite one another as similar. That combines Garfield's insight with dense retrieval.

## Common lessons

The four domains suggest several general lessons for retrieval system design.

1. **Know the cost of a miss.** Whether a task needs high recall determines most of the design: the evaluation measure, the query language, how many results the interface shows, and whether the system should explain when to stop searching. Blair and Maron's study shows that searchers cannot judge recall by looking at their own results.
2. **Controlled vocabularies are domain knowledge.** MeSH, the Key Number System, and patent classifications encode decades of expert judgment about which concepts are the same and how they relate. Learned representations can approximate some of that knowledge from text. But the curated vocabularies remain among the most effective tools these domains have.
3. **Generic preprocessing must be checked against domain language.** Stop-word lists, stemmers, and tokenizers designed for general text can remove the distinctions a domain depends on. The *may* and *shall* example is the clearest case. The same problem arises with chemical names, gene symbols, and citation formats.
4. **Transparency and reproducibility can outweigh effectiveness.** Professional searchers must be able to state what they searched for and repeat it. That requirement keeps Boolean retrieval in use. It also shapes how ranked and learned methods are introduced: usually as aids for ranking or screening the results of a documented search, rather than as replacements for it.

## Worked problems

These problems are posed on this article's toy collection of 30 citations and on the PRES measure defined above; none comes from the course text. The reference-pass block of `review_strategy.py` recomputes every number.

**Problem 1 (strategy F, one block at a time).** Starting from the collection table, find by hand the records retrieved by `P AND I3 AND D2`, saying which records each added block removes and why.

*Solution.* The strategy retrieves ten records, r1 to r8, r10 and n18: nine of the ten relevant records and one protocol.

- **P** matches every record with the heading *Osteoarthritis, Knee* or one of the two phrases in its title. That is 23 records: r1 to r8 and r10, and n1 to n9, n15 to n18 and n20. It misses r9, whose title says *gonarthrosis* and which has no headings. It also misses n10 to n14 and n19, which concern other conditions.
- **AND I3** keeps a record only if it has *Exercise Therapy* or a heading beneath it, or a title word matching `exercis*`, `strengthen*`, *walking*, *tai chi* or *training*. Nine of the 23 fail: n4 (physical activity, with the different heading *Exercise*), n5 to n9 (an injection, a drug, a brace, surgery and a diet), n16, n17 and n20. Fourteen remain: r1 to r8, r10, and n1, n2, n3, n15, n18. That is strategy D.
- **AND D2** keeps a record only if it has the publication type or a title word matching `random*`. Four of the fourteen fail: the cohort study n1, the review n2, the qualitative study n3, and the prevalence study n15. The unindexed trial r7 survives through the word *randomized* in its title, and so does the protocol n18. Ten remain.

Recall is $9/10 = 0.90$ and precision is $9/10 = 0.90$, the row for F. The same narrowing with D1 in place of D2 would also remove r7 and n18, which have no publication type, leaving the eight records of strategy E.

**Problem 2 (records screened for each study included).** For each of the seven strategies, compute the number of records a reviewer must screen for each relevant record found. Then compute it for a search that returns 3,000 records of which 30 are included.

*Solution.* On the toy collection the figure falls from 2.56 for strategy A to 1.00 for E and 1.10 for G; for the realistic search it is 100.

| Strategy | Retrieved | Relevant retrieved | Screened per relevant record |
|---|---|---|---|
| A | 23 | 9 | $23/9 = 2.56$ |
| B | 9 | 4 | $9/4 = 2.25$ |
| C | 10 | 5 | $10/5 = 2.00$ |
| D | 14 | 9 | $14/9 = 1.56$ |
| E | 8 | 8 | $8/8 = 1.00$ |
| F | 10 | 9 | $10/9 = 1.11$ |
| G | 11 | 10 | $11/10 = 1.10$ |

The figure is the reciprocal of precision. It is lowest for E, which is also the strategy that misses two trials: the cheapest search to screen is not the one a review can use. For the realistic search, $3{,}000/30 = 100$ records are screened for each study included, a precision of 0.01. A reviewer of the toy collection reads 11 records to find all 10 trials. A reviewer of the realistic search reads 3,000 to find 30, and still does not know how many were missed.

**Problem 3 (PRES for two systems).** There are $n = 4$ relevant documents and the searcher will check $N_{\max} = 10$ results. System Y returns three of them, at ranks 2, 5 and 9, and misses the fourth. System Z returns all four, at ranks 7, 8, 9 and 10. Compute recall and PRES for both, and check Y against the bounds $nR^2/N_{\max}$ and $R$.

*Solution.* Y has recall 0.75 and PRES 0.50; Z has recall 1.00 and PRES 0.40. Y's score lies between its bounds, 0.225 and 0.75.

- System Y: three documents were found, so the missing one is counted at rank $N_{\max} + 4 = 14$. The ranks sum to $2 + 5 + 9 + 14 = 30$, and the mean rank is $30/4 = 7.5$. The best possible mean is $(4 + 1)/2 = 2.5$. So $\text{PRES} = 1 - (7.5 - 2.5)/10 = 0.50$.
- System Z: the ranks sum to $7 + 8 + 9 + 10 = 34$, with mean 8.5. $\text{PRES} = 1 - (8.5 - 2.5)/10 = 0.40$.
- Bounds for Y, with $R = 0.75$: the lower bound is $4 \times 0.75^2 / 10 = 0.225$ and the upper bound is 0.75. The score 0.50 lies between them.

Z finds everything and scores lower than Y, because the searcher must read to the end of the window to collect what Z found. Recall at the cutoff ranks the systems one way and PRES the other. PRES counts both whether a document was found and how much reading it took. Z's score is also the lower bound for $R = 1$: $4 \times 1^2/10 = 0.40$, since its four documents are the last four of the window.

The script checks the rank assigned to missing documents against the authors' two bounds. If $k$ documents are found at ranks 1 to $k$, the sum of ranks exceeds the best case by $(n - k)N_{\max}$, and the score is $1 - (n - k)/n = R$. If they are found at the last $k$ ranks of the window, the excess is $nN_{\max} - k^2$, and the score is $k^2/(nN_{\max}) = nR^2/N_{\max}$. Both agree with the stated bounds. The script also places the found documents at every possible set of ranks, for up to four relevant documents and windows of up to eight results, and no score falls outside the two bounds.

## What we have learned

Professional search is defined by the cost of a miss. Blair and Maron showed that searchers who believed they had three-quarters of the relevant documents had about a fifth. Law, medicine, patents, and scholarship each answer that risk with formal authority, controlled vocabularies, and reproducible Boolean strategies. The toy review search showed the mechanics. OR within a block and explosion along the hierarchy restore recall, and AND across blocks buys precision. One missing synonym, *gonarthrosis*, kept recall below 1.00 in all six strategies from A to F, without any sign in the output.

These are collections searched by specialists for hours. Most search is the opposite: a few words typed by someone who is not a search expert, inside an organization, on a personal computer, or in a shop. The next article, [[enterprise-personal-and-product-search|Enterprise, Personal, and Product Search]], takes up those settings and shows what changes when the searcher is a non-specialist and the collection has no links, private permissions, or a price on every item.

## References

- Beel, J., and Gipp, B. (2009). Google Scholar's ranking algorithm: An introductory overview. In *Proceedings of the 12th International Conference on Scientometrics and Informetrics (ISSI 2009)*, 230–241.
- Blair, D. C., and Maron, M. E. (1985). An evaluation of retrieval effectiveness for a full-text document-retrieval system. *Communications of the ACM*, 28(3), 289–299.
- Cohan, A., Feldman, S., Beltagy, I., Downey, D., and Weld, D. S. (2020). SPECTER: Document-level representation learning using citation-informed transformers. In *Proceedings of ACL 2020*, 2270–2282.
- Fiorini, N., Canese, K., Starchenko, G., Kireev, E., Kim, W., Miller, V., Osipov, M., Kholodov, M., Ismagilov, R., Mohan, S., Ostell, J., and Lu, Z. (2018). Best Match: New relevance search for PubMed. *PLOS Biology*, 16(8), e2005343.
- Garfield, E. (1955). Citation indexes for science. *Science*, 122(3159), 108–111.
- Grossman, M. R., and Cormack, G. V. (2011). Technology-assisted review in e-discovery can be more effective and more efficient than exhaustive manual review. *Richmond Journal of Law and Technology*, 17(3), article 11.
- Gusenbauer, M., and Haddaway, N. R. (2020). Which academic search systems are suitable for systematic reviews or meta-analyses? Evaluating retrieval qualities of Google Scholar, PubMed, and 26 other resources. *Research Synthesis Methods*, 11(2), 181–217.
- Kanoulas, E., Li, D., Azzopardi, L., and Spijker, R. (2017). CLEF 2017 technologically assisted reviews in empirical medicine overview. In *CLEF 2017 Working Notes*.
- Lupu, M., and Hanbury, A. (2013). Patent retrieval. *Foundations and Trends in Information Retrieval*, 7(1), 1–97.
- Magdy, W., and Jones, G. J. F. (2010). PRES: A score metric for evaluating recall-oriented information retrieval applications. In *Proceedings of SIGIR 2010*, 611–618.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 1.4. Cambridge University Press.
- National Library of Medicine. *About PubMed*. U.S. National Institutes of Health. https://pubmed.ncbi.nlm.nih.gov/about/
- National Library of Medicine. *Frequently Asked Questions about Indexing for MEDLINE*. U.S. National Institutes of Health. https://www.nlm.nih.gov/bsd/indexfaq.html
- National Library of Medicine. *Medical Subject Headings: Preface*. U.S. National Institutes of Health. https://www.nlm.nih.gov/mesh/intro_preface.html
- Zeng, Q. T., and Tse, T. (2006). Exploring and developing consumer health vocabularies. *Journal of the American Medical Informatics Association*, 13(1), 24–29.
