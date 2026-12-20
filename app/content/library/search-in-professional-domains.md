---
title: Search in Professional Domains
summary: How lawyers, systematic reviewers, patent searchers and scholars search when a missed document is expensive. Blair and Maron's 1985 study, in which searches that lawyers believed had found over 75 percent of the relevant documents had found at most about 20 percent; editorial classification, citators and terms-and-connectors queries in law; MeSH, its indexing history and PubMed's Best Match; a systematic review strategy built block by block on 30 invented citations; technology-assisted review in TREC and in court; patent queries, classification and the PRES measure; citation indexing and Google Scholar's ranking. Recall in all four domains is estimated from outside the search.
tags: information retrieval, domain-specific search, legal search, medical search, patent search
parent: information-retrieval-foundations
---

Professional search in law, medicine, patents and scholarship must find all or nearly all relevant documents, and no result list shows its misses. In Blair and Maron's (1985) legal study, lawyers accepted searches as finding over 75 percent of the relevant documents; measured recall averaged at most 20 percent. The professions answer with indexers' vocabularies, written Boolean strategies, sampling and technology-assisted review. In the TREC 2009 legal track, two selected teams' reviews had higher precision than manual review (84.7 against 31.7 percent) and higher recall (76.7 against 59.3 percent, not significant; Grossman and Cormack, 2011). On 30 toy citations, a review strategy reaches full recall only once a missing synonym is added. Limits: the legal evidence is from United States litigation, and every recall figure here is itself an estimate.

In 1985 David Blair and M. E. Maron published an evaluation of a full-text retrieval system used to defend a large corporate lawsuit. The collection held just under 40,000 documents, about 350,000 pages (p. 290). Two lawyers, the principal defense attorneys, made 51 requests for information. Two paralegals, who knew the case and the system, turned each request into queries and searched. The lawyers judged what came back and asked for more searching until each one stated in writing that more than 75 percent of the relevant documents had been retrieved. Blair and Maron then estimated what had been missed, by sampling the unretrieved documents. Over 40 of the requests, recall averaged 20 percent, while precision averaged 79 percent. The lawyers had seen only the documents the searches returned, and most of those were relevant. Nothing they were shown pointed to the four relevant documents in five that the searches never returned.

That gap between believed and measured recall is the central risk of **professional search**: search by trained specialists whose task requires finding all, or nearly all, of the documents that bear on a question. On the web, a searcher who finds one good page is usually satisfied, and the good pages not shown cost nothing. In professional work a miss can be costly and sometimes cannot be undone. A lawyer can miss a decision that binds the court, a systematic reviewer a trial that changes the pooled result, and a patent examiner the prior publication that makes an invention not new.

This page assumes [[precision-and-recall|precision and recall]], [[boolean-retrieval|Boolean retrieval]], and the vocabulary mismatch problem of [[what-is-information-retrieval|What information retrieval is]]. It follows [[search-applications|Search applications]], which sorts search settings by what a mistake costs. The account of legal search systems follows Manning, Raghavan and Schütze (2008, §1.4) and the primary studies. It is the home of professional search, concept-block strategies and the PRES measure. The toy collection of 30 citations and the check of PRES's stated bounds are this page's own.

## What sets professional search apart

Several features recur across law, medicine, patents and scholarship, and each traces back to the cost of a miss.

**Recall matters as much as precision.** Many professional tasks require finding all the relevant documents, or as close to all as possible, not just a few good ones. Evaluation therefore weighs recall heavily, and searchers will read far more results than a web user would. Not every professional task is like this. A lawyer looking up a known decision needs one authoritative document. For a patent invalidity search, Lupu and Hanbury (2013, §2.1) suggest mean reciprocal rank, which scores the rank of the first relevant document. It might suit better than the MAP-style measures the evaluation campaigns reported. In principle, one document is enough to invalidate a claim.

**Authority is formal.** On the web, authority is estimated from links. In law, a decision of a higher court binds the lower courts beneath it in the same system, while decisions from elsewhere can only persuade (Georgetown Law Writing Center, 2017). In medicine, schemes such as the Oxford Centre for Evidence-Based Medicine levels rank kinds of study as "a hierarchy of the likely best evidence". For the benefits and harms of a treatment, a search begins with systematic reviews of randomized trials. The same document warns that no ranking of evidence can be used "without a healthy dose of judgment and thought" (OCEBM Levels of Evidence Working Group, 2011). Institutions and recognized hierarchies define authority in these domains, and a ranking that ignores them can put the weaker document first.

**Vocabularies are controlled.** Each domain maintains a curated vocabulary, built and applied by trained indexers. The reason is the vocabulary mismatch problem: authors and searchers use different words for the same thing. In [[what-is-information-retrieval|What information retrieval is]], some of a thesis student's best Arctic documents never used the word *biodiversity*. On the web a missed synonym costs one page among many. In a professional search it can cost the one document that decides the case.

**Searchers are experts, and they must show their work.** Professional searchers are trained, often search for hours, and must be able to justify and repeat their searches. Many still prefer [[boolean-retrieval|Boolean]] queries. A Boolean query states exactly what was searched, and it returns the same result when it is run again on the same collection.

**General-purpose text processing can be wrong.** Domain language breaks the assumptions of generic tokenizers, [[stop-words|stop-word lists]] and [[stemming-and-lemmatization|stemmers]]. Examples include *shall* and *may* in statutes and the deliberately general language of patent claims.

**Example (reproducible is not complete).** A Boolean search returns the same documents every time it runs, and that does not make its result complete. Reproducible and complete are different properties. The searchers in Blair and Maron's study could state exactly which queries they had run, and those queries still found about a fifth of the relevant documents. A written query records what was searched. It says nothing about what was missed.

## Legal search

Legal research draws on three kinds of source: case law, the published decisions of courts; statutes and regulations; and secondary sources such as treatises. In litigation it also includes **electronic discovery**, the search for the relevant documents among the emails and files of the parties to a lawsuit. Blair and Maron's collection was of that kind.

### Editorial classification and citators

The legal publishers built some of the most elaborate controlled vocabularies in any field. West's Key Number System, now part of Thomson Reuters' Westlaw, arranges American case law into a hierarchy of legal topics and subtopics, each with a key number. Attorney editors read each published decision. They write **headnotes**, short summaries of each point of law the decision addresses, and assign each headnote a topic and key number (Thomson Reuters, n.d.). A company post from 2022 put the yearly volume at over 490,000 headnotes and over 550,000 key number assignments (Elstad, 2022). The publisher's own description of the system's purpose is to find cases on a legal concept "even if those search terms aren't in the opinion". The key number stands for the concept, whatever words a judge used to express it.

Legal documents also cite one another constantly, and a citation carries meaning beyond the link. A later decision may follow an earlier one, distinguish it, criticize it, or overrule it. A **citator** records how each decision has been treated by later courts, so that a lawyer can check whether a case is still good law. Shepard's citations have served the legal profession since 1873, as Garfield (1955) noted when he took them as his model for science. Westlaw's KeyCite flags rulings that have been overruled and points of law that have been undermined by later decisions (Thomson Reuters, n.d.).

Time matters here in a way it rarely does on the web. A decision that was good law when a brief was drafted can be overruled before the case is argued. A search that found every relevant decision last year can therefore mislead today, though not one of the decisions it found has changed; a new decision has changed their standing. The citator is a second index, kept current, of what each document's status now is.

Raw citation counts are a weak guide to legal authority. Whether a decision binds depends on the court that made it and the court that will hear the argument (Georgetown Law Writing Center, 2017). On this page's reading, a decision cited heavily in another state's courts may therefore matter less to a local question than a less cited decision from the lawyer's own court system. A citation ranking for law would have to weigh each citation by jurisdiction and treatment, not just count it.

### Language that generic processing breaks

Legal text defeats generic analysis. Words that general stop-word lists treat as noise can carry legal force. The Supreme Court of the United States has written that "unlike the word 'may,' which implies discretion, the word 'shall' usually connotes a requirement" (*Kingdomware Technologies v. United States*, 2016, Part III-A). A system that discards modal verbs as stop words cannot tell a permission from an obligation. Terms of art, Latin phrases and citation formats need tokenizers that keep them intact. For example, `579 U.S. 162`, the citation of the *Kingdomware* decision just quoted, identifies it by volume, reporter and page, and a tokenizer that splits it into three tokens loses the identifier. Older statutes also use older vocabulary, so a query about cars may need to match *motor vehicle* or *conveyance*.

### The STAIRS study: what the searchers could not see

Blair and Maron's study is the field's sharpest evidence about recall, and its details explain why. The system was IBM's STAIRS, which matched the words of a Boolean query against the full text of every document (Blair and Maron, 1985, p. 289). The lawyers had stipulated in advance that they needed at least 75 percent of the relevant documents for each request. They called that whole 75 percent essential to the defense (p. 291).

**The measurement.** Recall cannot be read off a result list, because the missed documents are by definition not in it. Blair and Maron estimated it by sampling. For each request they drew random samples from subsets of the unretrieved documents that were likely to be rich in relevant ones. The lawyers judged the samples blind, not knowing they were samples rather than search results. Because the hunt for misses covered only those subsets, the authors describe the resulting figures as a maximum value for recall (pp. 292–293). The true recall could be lower still. They computed recall and precision for 40 of the 51 requests and used the other 11 to check the sampling.

**The result.** Average precision was 79.0 percent, and average recall 20.0 percent, with a range from 2.8 to 78.7 percent (p. 293). For 80 percent of the requests, recall was 20 percent or less. The two lawyers' requests did about equally well: 22.7 and 18.0 percent recall, a difference that was not statistically significant. In a check on five requests chosen at random, a lawyer searching directly raised average recall from the paralegals' 10.7 percent to 15.2 percent, again not a significant difference (p. 294).

**Why recall was so low.** Blair and Maron traced the misses to language (pp. 295–296). Relevant documents named the same thing in many ways, and the name often depended on the writer's point of view. Those who wrote critically about the accident at the center of the case called it an "accident". Those involved in it wrote of an "unfortunate situation" or a "difficulty". Other documents called it an "event", "incident" or "problem". For one request, the evaluators later found 26 more words and phrases that retrieved relevant documents beyond its 3 key terms. For another, they found 44 more beyond its 4. One search of their own followed a chain of names, each discovered in the documents the last had retrieved. "Trap correction" led to "wire warp", then "shunt correction system", then the inventor's "Roman circle method", and finally "air truck". The chain consumed over a 40-hour week of online searching, and the authors saw "no reason to believe that we had reached the end of the trail; we simply ran out of time". Misspellings such as "flatening", "guage" and "correspondance" hid still other documents from correctly spelled queries.

The obvious repair, searching on fewer and broader words, failed the other way. A search for every document that mentioned one company retrieved over 5,000 documents, about 40,000 pages (p. 296). To cut such a set to a readable size, searchers added terms with AND. The authors give a mechanism for what that costs (pp. 296–297). For a relevant document to be retrieved, the searcher must choose each query term, and the document must contain it. In their Table II, the searcher uses the first term with probability 0.6 and a relevant document contains it with probability 0.7. For the second term the figures are 0.5 and 0.6. Treating all four events as independent, the chance of retrieving a given relevant document is $0.6 \times 0.7 \times 0.5 \times 0.6 = 0.126$. For a five-term query with every probability at 0.7, which the authors call "an optimistic average value", ten factors give $0.7^{10} \approx 0.028$: under 3 percent of the relevant documents. At "a more realistic average" of 0.5, $0.5^{10} \approx 0.001$, about one relevant document in a thousand. Queries of four or five intersecting terms were not uncommon in the study. Each term added with AND multiplies in another chance of a miss, and the searcher sees only that the results became more precise.

**Why the users believed otherwise.** People who have used such a system, the authors wrote, "will have seen only the retrieved set of documents and not the total corpus of relevant documents" (p. 295). The retrieved set was mostly relevant, so it looked like success. The lawyers could recognize relevant documents "with uncanny consistency"; shown the same sets again in a blind test, they judged them almost perfectly consistently (p. 296). What they could not do was recall every phrase in which a relevant fact had been written down. Recognition worked on what was shown, and nothing showed the misses.

**The authors' hedge and their conclusion.** Blair and Maron did not claim to have found every relevant unretrieved document. In their words, "we may not have found even half of them, as our sampling technique covered only a small percentage of the database" (p. 298). The study took almost six months, with sometimes over 40 hours of online searching for one request. They placed the burden on the system, not the searchers. They compared a full-text system to a combination lock whose maker leaves finding the combination to the buyer: possible in principle, impossibly difficult in practice (p. 298). They also argued that full text was not cheaper than human indexing. Its records were about 20 times longer than manually indexed ones, so input, storage and dictionaries grew to match (p. 298). They noted that Westlaw "has now begun to supplement its full-text retrieval with manually assigned index terms" (p. 298): editorial classification of the kind described above, used against the failure they had measured.

### Terms and connectors

Westlaw, started in 1975, offered ranked natural-language search from 1992. Yet in 2005 Boolean search, which Westlaw calls "Terms and Connectors", was still the default. In 2007, Manning and colleagues report, the majority of law librarians "still seem to recommend" it for high-recall searches (Manning, Raghavan and Schütze, 2008, §1.4). The operators include proximity within a sentence (`/s`) or paragraph (`/p`) and truncation with `!`. The same section reports Turtle's (1994) finding that natural-language queries did better than Boolean queries written by Westlaw's reference librarians for most information needs on a legal test collection. Manning and colleagues explain the persistence by control: Boolean queries are precise and offer "greater control and transparency" over what is retrieved. Blair and Maron's study shows the limit of that control. A lawyer can state exactly what a Boolean query covered, and that statement says nothing about the documents it never matched. [[boolean-search-in-practice|Boolean search in practice]] works through these query languages and the evidence comparing Boolean with ranked search.

### Discovery and technology-assisted review

Litigation in the United States can require reviewing millions of documents to decide which must be produced to the other side. Reading every one is slow and expensive. Blair and Maron's study suggests that it is also less reliable than it appears, since searches that the case's own lawyers accepted left most relevant documents unfound.

The TREC Legal track ran from 2006 to 2011 and built test collections for discovery (Hedin et al., 2009; Grossman et al., 2011). Its 2009 interactive task used a collection of Enron email and seven topics. The track overview counts 847,791 documents, messages and attachments together (Hedin et al., 2009, p. 5); Grossman and Cormack count 836,165 (2011, ¶25). For each topic a senior lawyer, the **topic authority**, defined what counted as relevant, and teams could consult them. Submissions were scored against a stratified sample judged by first-pass reviewers. Where a team disagreed with a first-pass judgment, it could appeal to the topic authority, whose decision became final.

Grossman and Cormack (2011) used those results to compare two kinds of review. In **technology-assisted review**, as they describe it, people review only a small part of the collection, chosen by the computer, and the computer uses that review to code the rest (¶2). The two efforts they selected worked differently. The University of Waterloo team searched and judged interactively, then trained an online active-learning classifier from the reviewers' judgments. From those same judgments it estimated how far down its ranking to stop, spending about 118 hours in total (¶40–43). The other team, H5, wrote precise, rule-based queries, designed partly with automatic tools, and checked them by sampling some 20,000 documents (¶38–39). The first is [[relevance-feedback|relevance feedback]] and [[text-classification|text classification]] run to a recall target; the second is a highly engineered Boolean search. The authors group both under computer search, knowledge engineering, machine learning and sampling (¶32), and count both as technology-assisted.

The comparison set five topic efforts against manual review: Waterloo's on topics 201, 202, 203 and 207, and H5's on topic 204. Each effort had people review between 4,369 and 34,446 documents, 0.5 to 4.1 percent of the collection (Table 6, ¶26). The manual review was the first-pass assessment of TREC's own reviewers: law students for two topics and professional document reviewers for the other three. Their judgments were scored, like the teams', against the topic authority's final ones (¶34–36).

| Review | Average recall | Average precision | Average F1 |
|---|---|---|---|
| Technology-assisted (five efforts) | 76.7% | 84.7% | 80.0% |
| Manual (first-pass reviewers) | 59.3% | 31.7% | 36.0% |

The differences in precision and F1 were statistically significant (P < 0.001), and the difference in recall was not (P > 0.1; Table 7, ¶46, ¶52). The significant differences survived a correction for the eleven teams the authors could have chosen (¶60). In the authors' reading, the technology-assisted efforts thus found at least as much as manual review, with far fewer wrong documents. They reviewed on average 1.9 percent of the collection, which the authors call "a fifty-fold savings" (¶52). For two topics, the authors examined the 211 relevant documents that manual reviewers had missed. They found 65 percent relevant on their face and 31 percent clearly relevant under the topic's guidelines; only 4 percent were arguable (Table 8).

The authors list the study's limits themselves (¶56–60). The two teams were chosen from the eleven in the task because they were considered the most likely to show the effect, not at random. Teams appealed mainly where their results disagreed with the first-pass reviewers, so errors they agreed with could stand uncorrected in the gold standard. Some limits cut the other way. The Enron story and data are well known, and participants and topic authorities may have known them. The teams had less detailed guidance than the manual reviewers, and manual review was run on a sample richer in relevant documents than the whole collection. The authors argue that these two features may have overstated manual review's effectiveness. Within those limits they conclude that "the myth that exhaustive manual review is the most effective ... approach to document review is strongly refuted" (¶61). Their evidence is about these processes, on these topics and this collection. They add that not all technology-assisted reviews, and not all manual reviews, are equal.

Courts began to accept such review in 2012. In *Da Silva Moore v. Publicis Groupe* (S.D.N.Y. 24 February 2012), the parties had agreed to use computer-assisted review but disagreed about how to carry it out (p. 2 n. 1, p. 17). Magistrate Judge Andrew Peck settled the protocol. The opinion explains recall and precision and cites Grossman and Cormack (pp. 17–19). It also shows why keyword culling alone was unattractive in that case: single words drew enormous hit counts, 165,208 documents for "training" and 201,179 for the plaintiff's name (p. 20). Judge Peck wrote that computer-assisted review is not "a magic, Staples-Easy-Button, solution appropriate for all cases". What courts must examine, he wrote, is "the process used and the interaction of man and machine", and such review "appears to be better than the available alternatives" (pp. 17, 21). The opinion describes itself as appearing "to be the first in which a Court has approved of the use of computer-assisted review" (p. 25).

A learned review still has to stop somewhere, and the decision to stop rests on an estimate of recall. The last TREC Legal track, in 2011, asked participants to estimate the recall their own rankings achieved at each cutoff. Its organizers report that "most runs for most topics dramatically overestimated recall at all cutoff levels". They warn that such an overestimate could lead the manager of a review to stop too early (Grossman et al., 2011, §6). Learned systems narrowed the gap Blair and Maron found between what was retrieved and what existed. Measuring that gap from inside the review remained hard.

## Medical and biomedical search

Medicine has the most thoroughly controlled vocabulary of the four domains, and several groups search it with different needs. Researchers search the biomedical literature, and clinicians look for evidence to guide a decision about a patient. Authors of systematic reviews search for every study on a question. Patients look for information about their own health.

### MeSH and its indexers

The U.S. National Library of Medicine (NLM) indexes the journal literature in MEDLINE with **Medical Subject Headings** (MeSH). MeSH is a controlled vocabulary "used for indexing, cataloging, and searching" biomedical information, organized in a hierarchy "so that broad searches will find articles indexed more narrowly" (National Library of Medicine, *MeSH Preface*). *Myocardial Infarction*, for example, sits beneath *Myocardial Ischemia*, which sits beneath *Heart Diseases*. Entry terms map synonyms and variant spellings to the preferred heading, so that a searcher's word reaches the indexers' concept.

The vocabulary has grown with the literature. It began with the library's 1954 *Subject Heading Authority List*. The thoroughly revised edition of 1960, which appeared with the new series of *Index Medicus*, held 4,400 descriptors. The 2021 edition held 29,917, beside 270,373 supplementary concept records for chemicals and other substances (*MeSH Preface*). The preface describes the vocabulary as continually updated, with hundreds of new concepts and thousands of modifications each year.

A search on a heading can be **exploded** to include every heading beneath it. A search for *Heart Diseases* then also retrieves articles indexed only under *Myocardial Infarction* or any other narrower condition. This is the hierarchy used directly as [[query-expansion|query expansion]], one of the oldest forms of concept-based retrieval in daily use.

How headings are assigned has changed too. MEDLINE indexing was done by people until 2011. Automated suggestions were then curated by indexers for some journals, and full automation began for some journals in 2019. Since April 2022 all journals have been indexed automatically, with human review and curation of a subset (National Library of Medicine, *Frequently Asked Questions about Indexing for MEDLINE*). The library's figures show what automation changed. In fiscal year 2021, a citation waited on average 145 days for human indexing, while automated indexing finishes within a day. Automated indexing works from the title and abstract, and citations indexed since 2011 record whether their indexing was automated or curated.

The lag matters for recall. A citation not yet indexed has no headings and no publication type. A search built only on headings cannot find it, and nothing in the result says so. Before 2022, a recent trial could sit in this state for months. Automated indexing has narrowed that window to about a day, but a citation still waits in it until it is processed. The toy collection below includes one such trial.

### From date order to Best Match

PubMed's relevance ranking is learned from what its users click, and clicks can credit only what users were shown. PubMed, the public interface to MEDLINE and related databases, holds more than 40 million citations (National Library of Medicine, *About PubMed*, read November 2026). Until 2020 it listed matching citations newest first by default. When Best Match was introduced, PubMed served about 2.5 million users and 3 million searches on a working day. Over 80 percent of clicks fell on the first page of results, so the order decided what most users saw (Fiorini et al., 2018). A relevance sort based on term weighting was added in 2013 as an option. Best Match replaced it in June 2017, while date order stayed the default; the paper reports Best Match being tested as the default in a trial version of PubMed. It became the default sort in the new PubMed, which the library announced in November 2019 would become the default site in spring 2020 (Collins, 2019). PubMed's help pages now name it the default (National Library of Medicine, *PubMed Help*, read December 2026).

Best Match ranks in two stages. A BM25-style function retrieves candidates, and a [[learning-to-rank|learning-to-rank]] model, LambdaMART, re-ranks the top 500 (Fiorini et al., 2018). The model's features describe the document (publication year and type, and past usage), the match between query and document (BM25 scores, which fields matched, and 19 proximity features), and the query. Its training labels were derived from users' clicks on 46,000 queries. On that click-derived standard, the new ranking reached an NDCG of 0.48, against 0.15 for the earlier relevance sort. An online test ran on a quarter of relevance-sorted searches from 1 March to 8 June 2017. Clicks on the top three results rose 40 percent over date order, and on the top twenty 22 percent.

LambdaMART is derived in [[lambdarank-and-lambdamart|LambdaRank and LambdaMART]], and the bias of training on what users click is the subject of [[learning-from-clicks|learning from clicks]]. Fiorini and colleagues name the limits themselves. Users rarely explore the whole result set, so relevant documents may be missing from the click-derived standard or counted as irrelevant. The training also did not account for the position at which a document was clicked. Best Match serves the searcher who wants a few good articles. A systematic reviewer needs every article, and the click logs say nothing about what that search missed.

### Systematic reviews and their Boolean searches

A **systematic review** aims to find every study that addresses a clinical question, then appraise and combine them. Kanoulas and colleagues (2017, §1) describe its retrieval in three stages. Information specialists write a Boolean search; reviewers screen the titles and abstracts of everything it returns; and they then read the full text of those that pass. The searches combine MeSH headings and free-text terms, and they deliberately trade precision for recall. The query is reported in full so that others can rerun and check it. Gusenbauer and Haddaway (2020, §4.1) call the query-based search form "the backbone of systematic reviews"; in their tests, that meant Boolean query searching.

The CLEF 2017 technology-assisted review task measured what that trade costs. Its test set paired the Boolean searches of Cochrane diagnostic test accuracy reviews with their outcomes. Of 117,562 retrieved citations, 1,857 (1.58 percent) were judged relevant at the abstract stage and 607 (0.52 percent) after the full text was read (Kanoulas et al., 2017, §2). The organizers put the typical number needed to read for these reviews, the number of studies screened to identify one eligible study, at about 80. With an average of 7,000 results and one minute per abstract, they estimate about 120 hours of screening for a review (§3). Fourteen teams submitted 68 runs that ranked or classified the retrieved citations, so that screening could find the relevant ones sooner.

The organizers add a hedge that matters for the whole enterprise. The precision of the Boolean searches is typically low, they write, and "the recall of the searches is often assumed to be 100%, which may not be the case" (§1). A relevant study that the Boolean search never returned cannot be found by any re-ranking of what it did return. The screening tools work inside the search's output. Its recall is assumed, not measured.

### A search strategy, block by block

Systematic review searches are built from **concept blocks**. The question is split into its parts, typically the population, the intervention, and the type of study wanted. Each block collects every way its part might be expressed, joined by OR: a controlled-vocabulary heading, its narrower headings, and free-text words with truncation. The blocks are then joined by AND, so that a citation must mention every part in some form. OR within a block raises recall; AND across blocks raises precision.

Take the question "Do exercise programs reduce pain in knee osteoarthritis, judged from randomized controlled trials?" Here is a small strategy for it, in a generic Boolean notation. In it, `*` truncates a word, `[MeSH]` searches the indexers' heading, and "exploded" includes the headings beneath it.

| Block | Concept | Terms joined by OR |
|---|---|---|
| P | Population: knee osteoarthritis | Osteoarthritis, Knee [MeSH]; "knee osteoarthritis"; "osteoarthritis of the knee" |
| P2 | P, widened | P; gonarthrosis |
| I1 | Intervention, one word | `exercis*` |
| I2 | I1 plus the heading | Exercise Therapy [MeSH, not exploded]; `exercis*` |
| I3 | I2 widened | Exercise Therapy [MeSH, exploded]; `exercis*`; `strengthen*`; walking; "tai chi"; training |
| D1 | Design, by indexing | Randomized Controlled Trial [publication type] |
| D2 | D1 plus free text | D1; `random*` |

The headings are real MeSH descriptors. Exploding *Exercise Therapy* brings in narrower descriptors such as *Resistance Training*, *Endurance Training* and *Muscle Stretching Exercises* (checked against the National Library of Medicine's MeSH data, December 2026). Real strategies are much longer, with dozens of terms in a block, but the structure is the same.

To see what each choice does, we ran the strategies over a toy collection of 30 invented citations. Each has a title, headings and a publication type, and each is judged by the review's criterion. Ten are relevant: randomized trials of exercise in knee osteoarthritis. The other twenty are near misses of the kinds a real search turns up:

- the right population and intervention in a cohort study, review, or protocol;
- the right population and design with a drug, brace, or injection;
- the right intervention and design in hip osteoarthritis, back pain, or rheumatoid arthritis.

Two of the relevant records are hard on purpose. One is too recent to have been indexed, so it has no headings or publication type. The other calls the condition *gonarthrosis*, a clinical synonym, and never says *knee osteoarthritis*.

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

**AND costs recall unless every block is complete.** Strategy B keeps only the trials whose titles say *exercise*. Trials of quadriceps strengthening, walking, tai chi or cycling are exercise trials, and a block that misses their vocabulary silently removes them. This is Blair and Maron's conjunction mechanism on a small scale: each block multiplies in its own chance of missing a relevant record. A block is only as good as its list of synonyms.

**Explosion is query expansion along the hierarchy.** Exploding *Exercise Therapy* in I3 matches the trials indexed only under *Resistance Training* or *Endurance Training*, which the unexploded heading in I2 misses. In this toy collection those two trials also say *strengthening* and *training* in their titles, so I3's free-text words would have found them anyway. In a real database many records carry a narrower heading without the corresponding word, and explosion is what finds them.

**Controlled vocabulary and free text cover each other's gaps.** The publication-type filter D1 is precise, but it cannot find a citation that has not been indexed yet. Strategy E reaches perfect precision and loses the unindexed trial r7. Adding the free-text word `random*` in D2 recovers it, at the cost of one protocol that mentions a randomized trial it has not yet run.

**A missing synonym defeats every other refinement.** Strategies A through F all miss the gonarthrosis trial, because the population block never names it. Only adding the word, in G, reaches full recall. Nothing in the output of F signals that anything was missing: its ten records include nine relevant ones, and a reviewer reading them would see a search that works. Only a reviewer who already knew of r9, or who searched for it some other way, could tell.

The toy precision is far higher than in practice. In the CLEF 2017 test set, about one retrieved citation in 194 was finally included ($117{,}562/607$), and the organizers put the typical number needed to read at about 80 (Kanoulas et al., 2017). The number of records screened for each included study, the reciprocal of precision, therefore runs into the dozens or hundreds. That workload is what technology-assisted screening aims to reduce.

### Clinical questions

Systematic reviews are the most recall-hungry medical task, but not the only one. A clinician with a patient in front of them wants a few articles that help with this case, now.

TREC's Clinical Decision Support track (2014–2016) tested that task. In 2014 and 2015 each topic was a case report written as an idealized medical record. Systems retrieved articles from a snapshot of PubMed Central's open-access articles that would help with a diagnosis, a test or a treatment (Simpson, Voorhees and Hersh, 2014). In 2016 the topics became real nursing admission notes from the MIMIC-III intensive care database, de-identified, terse and full of abbreviations. Each topic came in three versions: the note, a longer description in plain language, and a one-sentence summary (Roberts et al., 2016).

The versions differed sharply. For the median run, the one-sentence summary gave the best scores: an inferred NDCG of 0.186, against 0.123 for the note and 0.104 for the description. Precision at ten followed the same order, 0.263, 0.183 and 0.153 (Roberts et al., 2016, §6). The organizers call retrieval from the note itself "indeed challenging" (§7). A long clinical query contains many findings, and most of them are not what the question is about. On this page's reading, choosing which words matter is a summarizing task, and whoever wrote the summary had done the hardest part of it.

### Consumers and misinformation

Patients describe their health in everyday language, and the literature uses clinical language. Zeng and Tse (2006) give examples of consumers writing "loss of appetite" for anorexia and "pain killer" for analgesic. They also note that lay people may use terms such as "hair loss" and "heart failure" without the technical meanings clinicians attach to them. They argue that the mismatch runs deeper than words, into how lay people relate and model health concepts, and propose consumer health vocabularies that map everyday terms to clinical ones.

Health search also adds a criterion that most domains lack: a highly ranked document that is wrong can cause harm. The TREC Health Misinformation track (called the Decision track in 2019) evaluated whether systems ranked correct and credible information above misinformation. In 2020 its collection was news about COVID-19 from the first months of the year. Assessors judged each document for usefulness, for whether its answer to the question was correct, and for credibility. The ranking task rewarded documents that were useful, correct and credible together, and a separate recall task asked systems to find the misinformation (Clarke et al., 2020). On-topic is no longer enough. The ranking must also keep wrong answers down.

## Patent search

In a systematic review the query is long because the searcher builds it that way. In patent search the query often arrives long: it is a whole patent application.

Lupu and Hanbury (2013, §1.4) list the main kinds of patent search. A **prior art** (novelty or patentability) search looks for anything published before an application that would make its invention not new or obvious. An **invalidity** search looks for prior art that would defeat a patent already granted. A **freedom-to-operate** search checks whether a product would infringe patents in force. State-of-the-art and portfolio searches survey a field or a company's holdings. The legal nature of the task, they write, puts a large emphasis on finding all relevant documents. In an invalidity search, a single document can decide the result, since in principle one is enough to invalidate a claim (§2.1).

**The query is a document.** A prior art search often starts from an entire application, thousands of words long. Turning it into an effective query means choosing the terms that characterize the invention from a long, repetitive text. Lupu and Hanbury (§3.3) report work by Xue and Croft finding an optimal query length of about 30 terms on their test collection, which was not a standard one. That is an unusual problem for systems designed for queries of two or three words.

**The language is chosen to resist search.** A patent claim defines what the patent protects, and its drafters face competing pressures. Lupu and Hanbury (§3.2) quote Sheremetyeva on the result: a claim "must be composed so as to make patent infringement difficult". They gloss this as a claim that is "neither too restrictive, nor too broad, neither too clear, nor too opaque". General terms widen the protection, so a drafter may write *fastening means* where an engineer would write *hook*. That example is ours, but the pressure behind it is the one Sheremetyeva and Lupu and Hanbury describe. Vocabulary mismatch in patents is partly intended, and it works against the searcher.

**Some documents are hard for any query to reach.** Lupu and Hanbury (§3.3) describe work on **findability**, brought to the patent domain by Azzopardi and Vinay. Under a given ranking function, a document may be indexed so that, whatever terms a query uses, other documents always score higher. Such a document may not be retrieved by any query at all. It is invisible to searchers through no fault of any one search.

**Classification carries much of the load.** Patent offices assign every document codes in the International Patent Classification, a hierarchy of eight sections subdivided down to narrow technical groups. The European and U.S. offices launched the more detailed Cooperative Patent Classification on 2 January 2013. Based on the European office's own scheme, it has over 200,000 categories (Lupu and Hanbury, 2013, §4.2). Professional searchers combine classification codes with text terms, because a code captures the technical subject whatever words the drafter chose.

### Measuring a recall-oriented ranking

The CLEF-IP and NTCIR evaluations built test collections for these tasks. CLEF-IP 2009 used about a million European patent documents filed between 1985 and 2000. On the 400 of its 500 topics that Magdy and Jones used, there were on average six relevant documents per topic, and the task received 48 runs from 15 participants (Magdy and Jones, 2010). On such tasks, the usual measures favor what web search favors: relevant documents at the very top. A patent examiner, by contrast, may check more than a hundred results before reformulating the query (Magdy and Jones, 2010, §6.3, citing a personal communication from the European Patent Office).

Magdy and Jones (2010) proposed the **Patent Retrieval Evaluation Score** (PRES) for that searcher. It rewards finding all relevant documents within the number of results a professional is willing to review, rather than precision at the top of the list. The idea in one sentence: PRES asks how far down the list, on average, the relevant documents lie, on a scale whose far end is the last result the searcher will read. Let $n$ be the number of relevant documents, $N_{\max}$ the number of results the searcher will check, and $r_i$ the rank of the $i$-th relevant document. Then

$$\text{PRES} = 1 - \frac{\dfrac{1}{n}\sum_{i=1}^{n} r_i - \dfrac{n + 1}{2}}{N_{\max}}.$$

The term $(n + 1)/2$ is the mean rank in the best case, where the relevant documents occupy ranks 1 to $n$, so the best case scores 1. A relevant document not found within the first $N_{\max}$ results is given a rank past the cutoff. If $k$ relevant documents were found, the missing ones are counted at ranks $N_{\max} + k + 1$ to $N_{\max} + n$. When nothing is found, the ranks are $N_{\max} + 1$ to $N_{\max} + n$, the mean rank is $N_{\max} + (n + 1)/2$, and the score is 0.

For a system with recall $R$ at the cutoff, the authors state that PRES lies between two bounds. It is $nR^2/N_{\max}$ when the found documents are at the very end of the window, and $R$ when they are at its top. Their own illustration of the rule for missing documents has $n = 10$ relevant documents and a window of $N_{\max} = 100$; with seven found, the missing three are placed at ranks 108, 109 and 110. On the CLEF-IP 2009 runs, with $N_{\max} = 1000$, the ranking of runs by PRES agreed with their ranking by recall at Kendall's $\tau = 0.87$, and with their ranking by MAP at 0.66 (§6.2). It behaves mostly as a recall measure, refined by where in the window the found documents lie. Problem 3 below computes a case and verifies the bounds.

PRES, like any measure, scores a ranking against the documents known to be relevant. In CLEF-IP those were the patents each topic patent cited (Magdy and Jones, 2010, §6). On this page's reading, prior art that the original citations also missed is absent from the judgments. A system that finds it earns nothing, and one that misses it loses nothing.

## Scholarly search

Researchers search the scholarly literature for three purposes: to find work on a topic, to follow a line of work forward and backward through citations, and to keep up with new publications. The thesis student of [[search-applications|Search applications]], following papers on Arctic biodiversity, does all three.

### Citation indexing

Eugene Garfield (1955) proposed a citation index for science: for each paper, a list of the later papers that cite it. His problem was a failure of recall with consequences. He opened by quoting a warning against the "uncritical citation" of disputed data: critical notes, buried in journals, are overlooked with time, while the studies they criticize are rediscovered. His own aim was a system that could "eliminate the uncritical citation of fraudulent, incomplete, or obsolete data". A citation index would let a careful scholar find every later paper that discussed a given one, criticisms included. Garfield called it an "association-of-ideas index", one that would "bring together material that would never be collated by the usual subject indexing". He pointed to Shepard's legal citator, in use since 1873, as a working model, so the idea passed from legal search to scholarly search. The same paper uses the phrase "impact factor" for a paper's influence.

Following citations forward finds newer work on a subject without knowing its vocabulary in advance. That partly answers the vocabulary mismatch problem through the citation graph. A student who finds one good paper on sea-ice habitat can follow its citers to work that never says *biodiversity*. Garfield's citation analysis was one of the inspirations for [[pagerank|link-based ranking]] on the web, and the influence now runs both ways: academic search engines rank papers with citation counts and link-analysis methods.

### Ranking and its biases

Google Scholar, launched as a beta on 18 November 2004 (Google, 2004), does not publish its ranking formula. Beel and Gipp (2009) tried to infer it from its results, in a research-in-progress paper. They found citation counts to be the most heavily weighted factor they could detect, with words in the title also strongly weighted. How often a query term occurred in the full text had little or no effect. Their searches also found no sign that Google Scholar matched synonyms; every full text they checked contained the query term itself. They say plainly that the exact weighting of the factors remains unclear.

**Example (what citation weight predicts, and what Beel and Gipp's data showed).** If citation counts carry the most weight, a paper published last month should rarely rank near the top. It has had no time to be cited. The authors' own summary draws that conclusion: Google Scholar suits "standard literature" better than "gems, the latest trends" or work that departs from the mainstream. Yet their one test of age, the mean publication year at each position of the results for 10 full-text queries, found that top-ranked articles were "not necessarily older" than those further down. From it they suggest, hedged with "it appears", that Google Scholar weighs recent articles more "in order to compensate for the Matthew effect", the tendency of well-cited work to gather still more citations. The data show that top results are not older on average; they do not show a preference for new papers. What the paper does support is the citation weighting itself. Highly cited articles were found in top positions significantly more often, and the authors argue that this brings them more readers and so more citations, strengthening the Matthew effect. On recency the paper leaves the question open.

### Suitability for systematic searching

Gusenbauer and Haddaway (2020) tested 28 academic search systems against the requirements of systematic reviews, in February and March 2019. Only 17 of the 28 handled Boolean queries without fault, and Google Scholar failed all or all but one of the Boolean tests. Two systems failed to return the same results for a repeated query: WorldWideScience at all times, and Google Scholar during some periods, in ways that database growth could not explain (§3.4). The authors judged 14 of the 28 suitable as principal search systems, PubMed among them. Google Scholar they judged suitable only as a supplementary source. They did not measure precision or recall directly (§4.5). A system tuned to put good results on the first page can still be unsuited to a search that must find everything and be repeated.

### Learned representations of papers

Scholarly search now also uses [[text-embeddings-and-dense-retrieval|learned representations]] of papers. Cohan and colleagues (2020) trained SPECTER, a document encoder initialized from SciBERT, with the citation graph as supervision. For each query paper, a paper it cites was treated as similar, and papers it does not cite as dissimilar. The hardest negatives were papers cited by its cited papers but not by the query paper itself. At inference the model needs only a paper's title and abstract, so it can place a new paper with no citations yet. That combines Garfield's insight with dense retrieval. The citation graph teaches the model, and the model then serves papers the graph cannot yet reach.

## Terms used on this page

- **Professional search**: search by trained specialists whose task requires finding all, or nearly all, of the relevant documents.
- **Controlled vocabulary**: a curated set of terms, such as MeSH or the West key numbers, assigned to documents by indexers.
- **Headnote**: an editor's summary of one point of law in a published decision.
- **Citator**: a service that records how later decisions have treated each decision, such as Shepard's or KeyCite.
- **Electronic discovery**: finding the relevant documents among the parties' files in a lawsuit.
- **Technology-assisted review**: review in which people examine a part of the collection chosen by the computer, and the computer uses their judgments to code the rest.
- **Topic authority**: in the TREC Legal track, the senior lawyer whose judgment of relevance was final.
- **Exploding a heading**: searching a heading together with every heading beneath it in the hierarchy.
- **Systematic review**: a review that aims to find, appraise and combine every study on a clinical question.
- **Concept block**: the OR of every term for one part of a question; blocks are joined by AND.
- **Number needed to read**: records screened for each relevant record found, the reciprocal of precision.
- **Prior art, invalidity, freedom to operate**: patent searches for earlier publications, for grounds to defeat a granted patent, and for patents a product might infringe.
- **Findability**: how easily a document can be retrieved by the queries likely to be put to its collection.
- **PRES**: the Patent Retrieval Evaluation Score, a recall-oriented measure over the first $N_{\max}$ results.
- **Citation index**: for each paper, the list of later papers that cite it.

## Worked problems

These problems are posed on the toy collection of 30 citations and on the PRES measure defined above. The reference-pass block of `review_strategy.py` recomputes every number.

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

## A search cannot see its own misses

Blair and Maron's lawyers accepted searches that found at most a fifth of what mattered, and they were not careless. They judged the documents they were shown with almost perfect consistency. What they could not judge was the documents they were not shown. Every domain on this page meets the same limit. In the toy review, strategy F returned nine relevant records out of ten. Nothing in it pointed to the gonarthrosis trial, and only a different search found it. Systematic reviewers, the CLEF organizers note, often assume their Boolean searches reach full recall. The TREC 2011 participants, asked to estimate their own recall, mostly estimated too high. Some patent documents are hard for any query to reach, and a measure scored against known citations cannot count prior art that nobody cited.

The professions' tools are ways of looking past the result list. Indexers' vocabularies and explosion reach documents whose words the searcher did not guess, though a citation not yet indexed slips past them. Citators and citation indexes reach documents through other documents instead of words. Written Boolean strategies let a second searcher check the first one's blocks. Sampling the unretrieved documents, as Blair and Maron did, and as one of the two TREC teams did, measures recall from outside. Each of these is fallible, and where the estimates on this page went wrong, they erred upward. The general lesson is that recall belongs to the collection, not the result. It can be estimated only by looking where the search did not, and the searcher's confidence is not evidence for it.

Several pages carry these threads further. [[boolean-search-in-practice|Boolean search in practice]] works through professional query languages, with their truncation and proximity operators, and the evidence comparing them with ranked search. [[relevance-feedback|Relevance feedback]] and [[text-classification|text classification]] establish the mechanisms that technology-assisted review runs to a recall target. [[learning-to-rank|Learning to rank]] and [[learning-from-clicks|learning from clicks]] derive the kind of model behind PubMed's Best Match and explain why click labels cannot credit unseen documents. [[test-collections|Test collections]] shows how judgments are pooled, and why documents no system retrieved go unjudged. [[enterprise-personal-and-product-search|Enterprise, personal, and product search]] turns to search by non-experts, where collections carry private permissions and shop items have prices.

## References

- Azzopardi, L., and Vinay, V. Work on findability (retrievability) in patent search. Cited from Lupu and Hanbury (2013, §3.3); not read for this page.
- Beel, J., and Gipp, B. (2009). Google Scholar's ranking algorithm: An introductory overview. In *Proceedings of the 12th International Conference on Scientometrics and Informetrics (ISSI 2009)*, 230–241. Read in full.
- Blair, D. C., and Maron, M. E. (1985). An evaluation of retrieval effectiveness for a full-text document-retrieval system. *Communications of the ACM*, 28(3), 289–299. Read in full, from a copy archived on a university course site.
- Clarke, C. L. A., Maistro, M., Rizvi, S., Smucker, M. D., and Zuccon, G. (2020). Overview of the TREC 2020 Health Misinformation Track. In *Proceedings of the Twenty-Ninth Text REtrieval Conference (TREC 2020)*. NIST. Read in full.
- Cohan, A., Feldman, S., Beltagy, I., Downey, D., and Weld, D. S. (2020). SPECTER: Document-level representation learning using citation-informed transformers. In *Proceedings of ACL 2020*, 2270–2282. Read in the arXiv version.
- Collins, M. (2019). The new PubMed is here. *NLM Technical Bulletin*, 2019 Nov–Dec (431), e3. Read in full.
- *Da Silva Moore v. Publicis Groupe*, No. 11 Civ. 1279 (ALC)(AJP), Opinion and Order (S.D.N.Y. 24 February 2012) (Peck, M.J.), ECF No. 96. Read in full.
- Elstad, J. (2022, 20 July). Caselaw taxonomy and the evolution of the legal system. Thomson Reuters. https://www.thomsonreuters.com/en-us/posts/our-purpose/caselaw-taxonomy-and-the-evolution-of-the-legal-system/ Read for the headnote and key number figures only.
- Fiorini, N., Canese, K., Starchenko, G., Kireev, E., Kim, W., Miller, V., Osipov, M., Kholodov, M., Ismagilov, R., Mohan, S., Ostell, J., and Lu, Z. (2018). Best Match: New relevance search for PubMed. *PLOS Biology*, 16(8), e2005343. Read in full.
- Garfield, E. (1955). Citation indexes for science: A new dimension in documentation through association of ideas. *Science*, 122(3159), 108–111. Read in full, in the reprint in Garfield's *Essays of an Information Scientist*, vol. 6 (1983).
- Georgetown Law Writing Center (2017). *Which court is binding?* Read in full, in the 2017 version; the handout was revised in 2025.
- Google (2004, 18 November). Scholarly pursuits. *Official Google Blog*. https://googleblog.blogspot.com/2004/10/scholarly-pursuits.html Read in full.
- Grossman, M. R., and Cormack, G. V. (2011). Technology-assisted review in e-discovery can be more effective and more efficient than exhaustive manual review. *Richmond Journal of Law and Technology*, 17(3), article 11. Read in full.
- Grossman, M. R., Cormack, G. V., Hedin, B., and Oard, D. W. (2011). Overview of the TREC 2011 Legal Track. In *Proceedings of the Twentieth Text REtrieval Conference (TREC 2011)*. NIST. Read in full.
- Gusenbauer, M., and Haddaway, N. R. (2020). Which academic search systems are suitable for systematic reviews or meta-analyses? Evaluating retrieval qualities of Google Scholar, PubMed, and 26 other resources. *Research Synthesis Methods*, 11(2), 181–217. Read in full, in the PubMed Central copy.
- Hedin, B., Tomlinson, S., Baron, J. R., and Oard, D. W. (2009). Overview of the TREC 2009 Legal Track. In *Proceedings of the Eighteenth Text REtrieval Conference (TREC 2009)*. NIST. Read for the track's history and the interactive task's design.
- Kanoulas, E., Li, D., Azzopardi, L., and Spijker, R. (2017). CLEF 2017 technologically assisted reviews in empirical medicine overview. In *CLEF 2017 Working Notes*, CEUR Workshop Proceedings 1866. Read in full.
- *Kingdomware Technologies, Inc. v. United States*, 579 U.S. 162 (2016). Read Part III-A, in the Legal Information Institute's copy.
- Lupu, M., and Hanbury, A. (2013). Patent retrieval. *Foundations and Trends in Information Retrieval*, 7(1), 1–97. Read sections 1 to 4.
- Magdy, W., and Jones, G. J. F. (2010). PRES: A score metric for evaluating recall-oriented information retrieval applications. In *Proceedings of SIGIR 2010*, 611–618. Read in full, in the Dublin City University repository copy.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 1.4. Cambridge University Press. Read in full.
- National Library of Medicine. *About PubMed*. U.S. National Institutes of Health. https://pubmed.ncbi.nlm.nih.gov/about/ Read November 2026.
- National Library of Medicine. *Frequently Asked Questions about Indexing for MEDLINE*. U.S. National Institutes of Health. https://www.nlm.nih.gov/bsd/indexfaq.html Read December 2026.
- National Library of Medicine. *Medical Subject Headings: Preface*. U.S. National Institutes of Health. https://www.nlm.nih.gov/mesh/intro_preface.html Read December 2026.
- National Library of Medicine. *PubMed Help*. U.S. National Institutes of Health. https://pubmed.ncbi.nlm.nih.gov/help/ Read December 2026, for the default sort order.
- OCEBM Levels of Evidence Working Group (2011). *The Oxford 2011 Levels of Evidence: Introductory document*. Oxford Centre for Evidence-Based Medicine. Read in full; the levels table itself was not read.
- Roberts, K., Demner-Fushman, D., Voorhees, E. M., and Hersh, W. R. (2016). Overview of the TREC 2016 Clinical Decision Support Track. In *Proceedings of the Twenty-Fifth Text REtrieval Conference (TREC 2016)*. NIST. Read in full.
- Sheremetyeva, S. Cited from Lupu and Hanbury (2013, §3.2); not read for this page.
- Simpson, M. S., Voorhees, E. M., and Hersh, W. (2014). Overview of the TREC 2014 Clinical Decision Support Track. In *Proceedings of the Twenty-Third Text REtrieval Conference (TREC 2014)*. NIST. Read for the task design.
- Thomson Reuters (n.d.). *Westlaw editorial enhancements* (Key Number System and KeyCite). Read December 2026.
- Turtle, H. (1994). Natural language vs. Boolean query evaluation: A comparison of retrieval performance. In *Proceedings of SIGIR 1994*. Cited from Manning, Raghavan and Schütze (2008, §1.4); not read for this page.
- Xue, X., and Croft, W. B. Studies of query generation from patent applications. Cited from Lupu and Hanbury (2013, §3.3); not read for this page.
- Zeng, Q. T., and Tse, T. (2006). Exploring and developing consumer health vocabularies. *Journal of the American Medical Informatics Association*, 13(1), 24–29. Read in full.
