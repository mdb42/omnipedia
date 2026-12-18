---
title: A History of Information Retrieval
summary: The field as a sequence of problems and the ideas that answered them, from microfilm selectors to Cranfield, SMART, TREC, link analysis, learned ranking, and neural retrieval.
tags: information retrieval, foundations, history
parent: information-retrieval-foundations
---

Each part of a modern search engine survives from an answer to a specific problem. Luhn's word counts (1957) made indexing automatic. Cleverdon's Cranfield experiments (1960s) found single-word indexing as good as or better than expert vocabularies, and created the test-collection method still in use. The vector space and probabilistic models of the 1960s and 1970s, with Spärck Jones's inverse document frequency (1972), waited until TREC (1992) to be tested at scale; there BM25 emerged and system effectiveness roughly doubled in six years. The web added link analysis and query logs, learning to rank combined hundreds of signals, and neural models since 2013 match meaning rather than words, though BM25 stays competitive on the BEIR benchmark. New methods absorb old ones rather than replace them.

The methods taught in an information retrieval course were not designed together. Each one answered a specific problem at a specific time, under the constraints of the hardware and the data then available. Inverse document frequency came from a study of why some index terms were more useful than others. BM25 was refined over several years of a shared evaluation. PageRank answered the problem that text matching alone could not separate good web pages from bad ones. So why does a modern search engine look the way it does, and which of its parts are older than the computers it runs on? It looks that way because each part was kept when the next was added. The oldest ideas in it, counting words to index a document and matching a request against a stored representation, date from the 1950s and earlier.

Knowing which problem a method was built for explains both why it works and where it fails. This article reads the history of the field that way, as a sequence of problems, attempts and answers rather than a list of dates. It draws on the histories by Sanderson and Croft (2012) and Harman (2019), which give fuller accounts.

First comes the flood of literature that made machines necessary, and the first idea that still survives: counting words. Then the field invents the experiment that decides whether a method works. Next come the ranking models of the 1960s and 1970s, which waited two decades for a test at scale. Finally the web, learned rankers and neural models bring the story to the present. Along the way we ask what each era would have made of the six Arctic documents from [[what-is-information-retrieval|What Information Retrieval Is]].

{{figure: timeline.svg | The events described in this article on two time axes, 1928 to 1988 above and 1987 to 2030 below, each marked by the kind of problem it addressed. Notice the long gap between the ranking models of the 1970s and TREC in 1992: the models existed but had not been shown to work at scale. After TREC, the web, learned and neural milestones crowd together.}}

## Before computers: too much to read

The problem predates digital computers. Scientific publication grew rapidly in the first half of the twentieth century. By the end of the Second World War it was clear that researchers could no longer keep up with the literature in their own fields.

In 1945, Vannevar Bush, who had directed U.S. wartime research, published "As We May Think" in *The Atlantic Monthly*. He described the **memex**, a hypothetical desk "in which an individual stores all his books, records, and communications, and which is mechanized so that it may be consulted with exceeding speed and flexibility." Bush's central criticism was of indexing itself. Libraries filed information alphabetically or by subject, in a single place, and retrieved it by following a classification down a hierarchy. "The human mind does not work that way," he wrote. "It operates by association." The memex would let a reader link any item to any other and save the resulting trails. It was never built, and it anticipated hypertext more than search engines. But it framed the goal: machine support for finding information in a body of material too large to remember.

Machines for searching documents already existed:

- Emanuel Goldberg patented a "statistical machine" in 1931 that searched microfilmed records for a coded pattern using a photoelectric cell (Buckland, 1992).
- Bush himself had built a microfilm "rapid selector" at MIT before the war.
- Calvin Mooers developed **Zatocoding**, a system of edge-notched cards on which several descriptors were superimposed in a single coded field. Around 1950 he gave the field its name: *information retrieval*.

These systems were mechanical, but they established that retrieval meant matching a request against a representation of each document, not reading the documents themselves. In all of them a person made the representation, by assigning codes or descriptors to each document. The next two sections describe how the machine came to make it instead, and how the field found out that the machine's version was good enough.

## Counting words

The first ideas that still appear in modern systems came from Hans Peter Luhn at IBM in the late 1950s. Luhn (1957) proposed that the frequency of a word in a document indicates how important the word is to it. A request could then be matched against documents by the overlap of their words, with no human indexer in between.

In 1958 he applied the same statistics to produce abstracts automatically. That paper included an observation that later reappeared as stop-word removal and term weighting. The most frequent words in a text, such as articles and prepositions, carry little meaning. The rarest words are too rare to be reliable. The significant words lie in between. [[term-statistics|Term statistics]] sets this band against the word-frequency distribution of a real collection.

Luhn also proposed **selective dissemination of information** (1958). Each reader's interests would be stored as a profile, and new documents would be matched against all profiles as they arrived. This is information filtering, the standing-query counterpart of search that underlies alerting services and news feeds today.

A different line of thought appeared at the same time. Maron and Kuhns (1960) argued that a system cannot know with certainty whether a document is relevant. It should therefore estimate the *probability* of relevance and rank documents by that estimate. The idea would take another fifteen years to develop into working models.

Applied to the six Arctic documents, word-overlap matching gives the count ranking: A and B first with three query words each, the useful D last with none. Luhn made indexing automatic, but not yet demonstrably good.

## Does any of this work?

By the late 1950s many indexing methods had been proposed: controlled vocabularies, faceted classification, keyword systems and statistical methods. There was no reliable way to tell which was best. Librarians and documentalists argued from experience and principle.

Cyril Cleverdon, librarian at the College of Aeronautics in Cranfield, England, set out to settle the question experimentally. The **Cranfield experiments** ran in two rounds from the late 1950s to the mid-1960s. They created three things:

- a collection of documents;
- a set of questions;
- for each question, a judgment of which documents were relevant to it.

Different indexing languages could then be compared by how well they retrieved the documents judged relevant. The measures were **recall** (the fraction of relevant documents retrieved) and **precision** (the fraction of retrieved documents that were relevant), now covered in [[precision-and-recall|precision and recall]].

**Example (expert vocabularies against single words).** Simple indexing by single words taken from the documents performed as well as or better than elaborate controlled vocabularies built by experts (Cleverdon, 1967). That was the outcome of the second round, which compared the two on a collection of 1,400 papers in aeronautics, and it surprised the field. The finding was resisted for years, but it justified automatic indexing, and the method outlasted the result. A test collection of documents, queries and relevance judgments, together with a measure computed from them, remains the basic instrument of the field. The [[retrieval-evaluation|evaluation topic]] describes it in detail, and [[relevance|Relevance]] describes the simplified notion of relevance the experiments built in.

## Boolean systems in practice

The first large operational systems used **Boolean retrieval**. A query combines terms with AND, OR and NOT, and the system returns exactly the documents that satisfy the expression. The milestones came quickly:

- the U.S. National Library of Medicine's MEDLARS began batch searching of the medical literature in 1964 and went online as MEDLINE in 1971;
- Lockheed's Dialog service opened commercially in 1972;
- LEXIS began full-text legal search in 1973, and Westlaw followed in 1975.

Boolean retrieval suited these settings. Searches were run by trained intermediaries, typically librarians, who could build long and precise queries. Results were predictable and could be explained. The computers of the time could evaluate set operations on sorted lists efficiently.

The model's weaknesses were also clear. It offers no ranking, so a query either returns too many documents to read or too few to be useful, and the searcher adjusts the query by trial and error. A document that satisfies four of five ANDed terms is excluded entirely.

**Example (a Boolean system on the Arctic documents).** For the thesis student's query, `climate AND arctic AND biodiversity`, on the six Arctic documents, one of these systems would have returned A and B, unordered: precision 0.50 and recall 0.33, as [[what-is-information-retrieval|the earlier article]] computed. The useless A has all three words; C and D are excluded outright. A trained searcher would rewrite the query, perhaps with ORs of synonyms, and try again.

Professional searchers kept Boolean retrieval for decades after ranked alternatives appeared, for reasons described in [[search-in-professional-domains|search in professional domains]]. The [[boolean-retrieval|Boolean retrieval topic]] covers the model and its query processing.

## Ranking

While commercial systems used Boolean retrieval, researchers developed models that score every document and rank the results.

The longest-running effort was Gerard Salton's **SMART** system, begun at Harvard in the early 1960s and continued at Cornell from 1965. SMART was an experimental platform, not a product. Over three decades it was used to test term weighting, document length normalization, relevance feedback and clustering on the test collections of the day.

From SMART came the **vector space model** (Salton, Wong, and Yang, 1975). Documents and queries are represented as vectors of term weights, and documents are ranked by the similarity of their vectors to the query vector, typically the cosine of the angle between them. Partial matching followed naturally, since a document missing one query term could still rank highly. J. J. Rocchio's **relevance feedback** method (1971), developed within SMART, moved the query vector toward documents the user marked relevant and away from those marked nonrelevant.

The weights mattered as much as the model. Karen Spärck Jones (1972) observed that a term occurring in many documents is a poor discriminator. She proposed weighting terms by a decreasing function of the number of documents containing them. Combined with Luhn's within-document frequency, this **inverse document frequency** became [[tf-idf|TF-IDF]] weighting, which remains the most widely known term weighting scheme in the field.

**Example (inverse document frequency on the Arctic documents).** Among the six Arctic documents, inverse document frequency weights *arctic* least of the three query words. It occurs in four of the six documents (A, B, C and F), while *climate* and *biodiversity* occur in three each. With the usual form of the weight, $\log_{10}(N/\mathit{df})$ for a term in $\mathit{df}$ of $N$ documents ([[tf-idf|TF-IDF]] derives it), *arctic* gets $\log_{10}(6/4) \approx 0.176$ and each of the other two gets $\log_{10}(6/3) \approx 0.301$. *Arctic* is the least able to tell documents apart, so it counts least. Note what weighting cannot do, though: D contains none of the three words, so no weights lift it.

The probabilistic line matured in the same decade:

- Stephen Robertson and Karen Spärck Jones (1976) derived term weights from the probability that a term appears in relevant and nonrelevant documents. The model is now called the [[binary-independence-model|Binary Independence Model]].
- Robertson (1977) stated the [[probability-ranking-principle|Probability Ranking Principle]], which shows that ranking by probability of relevance is optimal under stated assumptions.
- C. J. van Rijsbergen's textbook (1979) collected these results.

By 1980 the main families of ranking models existed. But they had been tested only on collections of a few thousand documents. Practitioners doubted that such results would carry over to operational systems with millions of documents.

## Scale and a common benchmark

The doubt began to be answered in 1992. That year the U.S. National Institute of Standards and Technology (NIST), with DARPA, started the **Text REtrieval Conference** (TREC) under Donna Harman. TREC distributed a collection of about two gigabytes of newswire and government documents, far larger than any previous test collection, with new topics each year. Participating groups ran their systems on the same topics and submitted rankings. NIST then assembled relevance judgments by pooling the top-ranked documents from all submissions.

TREC changed how research was done. Systems could be compared directly, ideas that worked spread quickly between groups, and results were obtained at a realistic scale. Voorhees and Harman (2005) report that the effectiveness of participating systems roughly doubled over TREC's first several years. Their overview of the sixth conference says, in its abstract, that the state of the art in retrieval effectiveness had roughly doubled in the six years since TREC began (Voorhees and Harman, 2000). The evidence is an experiment by the SMART group, which kept a frozen copy of the system it entered in each of the first eight conferences and ran every copy on every year's collection. On each collection the later versions scored about twice as high as the earliest (Voorhees, 2007).

One of the most durable results came from City University London. There Robertson, Walker and colleagues refined their Okapi system over successive TRECs. The ranking function they reported at TREC-3, **[[okapi-bm25|BM25]]**, added term frequency saturation and document length normalization to the probabilistic weights of the 1970s (Robertson et al., 1995). It remains a standard baseline. In 2016 it became the default similarity in Apache Lucene, the library underneath Elasticsearch and Solr.

TREC also widened the field through **tracks** for specific tasks: filtering, cross-language retrieval, spoken documents, question answering, web search, and later medical, legal and [[conversational-query-rewriting|conversational search]]. Many tracks created test collections that are still in use, and several founded research areas of their own.

The newswire writers in TREC's collections had no reason to care where a search engine ranked them. The authors of the next great collection did.

## The web

The web raised retrieval to a new scale and introduced a problem the field had not faced: documents written to be found. Early web search engines such as Lycos, Excite and AltaVista (1994–1995) ranked pages mostly by text matching, and their indexes grew quickly. Brin and Page (1998, §1.1) record an index of 110,000 pages for the World Wide Web Worm in 1994, and report that by November 1997 the leading engines claimed to index from 2 million to 100 million pages. Two difficulties quickly appeared. Short queries matched huge numbers of pages, and text-matching scores could not separate an authoritative page from an obscure or deceptive one. Page authors also learned that repeating popular terms raised their rankings, which made spam a permanent part of web retrieval.

The answer was to use the structure of the web itself. A hyperlink can be read as a judgment by one author that another page is worth visiting. Two algorithms built on that reading:

- Jon Kleinberg's **HITS** algorithm (1999) gave each page in the neighborhood of a query's results two scores. A good **authority** is linked to by good hubs, and a good **hub** links to good authorities, each score defined recursively through the other.
- Sergey Brin and Lawrence Page's **PageRank** (Brin and Page, 1998) instead assigned every page a single, query-independent score: the long-run probability that a random surfer following links visits it. Links from high-ranking pages therefore count for more.

Google combined PageRank with text matching and with **anchor text**, the words of links pointing to a page, which often describe it better than the page describes itself. The [[web-crawling|web crawling topic]] covers how such collections are gathered and the [[pagerank|PageRank article]] covers link analysis.

The web also brought query logs. A search engine serving millions of people records which queries they issue, which results they click, and when they reformulate. These logs provided a new source of evidence about relevance, at a scale no assessor pool could match.

Statistical **[[language-models-for-retrieval|language models]]** for retrieval appeared in the same period (Ponte and Croft, 1998). Instead of estimating the probability of relevance, they rank documents by the probability that a language model estimated from the document would generate the query. This gave the field a third principled family of models alongside vector space and probabilistic relevance.

## Learning to rank

By the 2000s, web search engines used hundreds of signals: several text-matching scores for different fields, link-based authority, freshness, URL structure, click statistics and spam indicators. The dataset that Yahoo released from its own engine for a public competition in 2010 describes each pair of query and page by up to 700 features (Chapelle and Chang, 2011). Combining so many by hand-tuned formulas did not scale. [[features-for-ranking|Features for Ranking]] sorts such signals into those that depend on the query, the document or both, using the LETOR benchmark's feature lists as a catalogue.

**[[learning-to-rank|Learning to rank]]** treats the combination as a supervised machine learning problem. Given queries, documents represented as feature vectors, and relevance labels, it learns a function that orders documents well. Early work dates to Fuhr (1989). The approach became standard in industry in the mid-2000s, with methods such as RankNet (Burges et al., 2005) and the gradient-boosted tree rankers that followed it. Liu (2009) surveys the methods. The classical models did not disappear; their scores became features in the learned ranker.

## Neural retrieval

The most recent shift replaces hand-designed representations with learned ones. It came in four steps:

- **Word embeddings** came into wide use after word2vec (Mikolov et al., 2013) made them cheap to train on large corpora. They represent words as vectors in which related words lie close together, a partial answer to vocabulary mismatch. [[word-embeddings|Word embeddings]] derives what such training computes.
- **Neural re-ranking.** In 2019, Nogueira and Cho showed that the pretrained language model BERT, fine-tuned to judge whether a passage answers a query, substantially outperformed previous methods at [[cross-encoder-reranking|re-ranking candidates]] retrieved by BM25.
- **Dense retrieval** followed. Queries and documents are each encoded as a single vector, and retrieval becomes a nearest-neighbor search in that vector space (Karpukhin et al., 2020; [[dense-passage-retrieval|dense passage retrieval]] describes their system). Unlike the re-ranker, which reads the query and passage together, this design encodes documents independently of any query, so their vectors can be computed and indexed in advance.
- **Retrieval-augmented generation** connects retrieval to large language models, which answer a question by reading passages a retriever has supplied (Lewis et al., 2020; the unit on [[retrieval-augmented-generation|retrieval-augmented generation]] covers it).

Learned representations give the history a new, automatic route to the Arctic document D, which contains none of the query words. Earlier methods could reach it only through a human indexer's subject headings, or through query expansion if D happened to share the added words. A model trained on enough text can, in principle, place *polar bears losing sea-ice habitat* near *Arctic biodiversity* without either.

**Example (BM25 after dense retrieval).** Dense retrieval can match meaning rather than words, and BM25 is still not obsolete. The BEIR benchmark tests systems on collections different from those they were trained on. There BM25 remained competitive with, and on several collections better than, the dense retrievers of the time (Thakur et al., 2021). [[limits-of-single-vector-retrieval|Limits of single-vector retrieval]] gives the BEIR table and sets out the conditions under which BM25 wins. Production systems commonly use a fast lexical method to retrieve candidates and a neural model to re-rank them.

## Problems, answers, and where they are taught

The history can be read backwards as a guide to the course. Each row below pairs a problem with the idea that answered it and the article where that idea is worked through in detail.

| Problem | Answer | Where in this course |
|---|---|---|
| Human indexing is slow and inconsistent | Index documents by the words they contain, weighted by frequency (Luhn, 1957) | [[term-statistics|Term statistics]], [[inverted-index|the inverted index]] |
| No way to tell which indexing method works | A test collection with relevance judgments, scored by recall and precision (Cranfield, 1960s) | [[test-collections|Test collections]], [[precision-and-recall|precision and recall]] |
| Boolean queries return all or nothing, unordered | Score every document by similarity to the query (SMART; Salton, Wong, and Yang, 1975) | [[vector-space-model|The vector space model]] |
| Common words swamp the match | Weight terms by how few documents contain them (Spärck Jones, 1972) | [[tf-idf|TF-IDF]] |
| Ranking has no principled justification | Rank by probability of relevance (Robertson, 1977; Robertson and Spärck Jones, 1976) | [[probability-ranking-principle|The probability ranking principle]], [[binary-independence-model|the binary independence model]] |
| The searcher's query is a poor statement of the need | Move the query toward documents the searcher marks relevant (Rocchio, 1971) | [[relevance-feedback|Relevance feedback]] |
| Results on small collections may not hold at scale | Large shared collections, pooled judgments, yearly comparison (TREC, 1992) | [[relevance-judgments|Relevance judgments and pooling]] |
| Long documents and repeated words distort scores | Saturating term frequency and length normalization (BM25, TREC-3) | [[okapi-bm25|Okapi BM25]] |
| Text matching cannot separate good pages from bad | Treat links as endorsements (PageRank, 1998; HITS, 1999) | [[pagerank|PageRank]] |
| Hundreds of signals are too many to combine by hand | Learn the combination from judged examples (learning to rank, from Fuhr, 1989) | [[learning-to-rank|Learning to rank]] |
| Words differ even when meanings match | Learned vector representations and dense retrieval (2013 onward) | [[topic-modeling|Topic modeling]] covers the earlier, latent-semantic form |

The course retraces much of this sequence, with one large exception. Evaluation, which came early in history, is taught after the first ranking models, once there are rankings to compare. Reading each method as the answer to a problem its predecessor could not solve is often the quickest way into it.

## Patterns in the history

Three patterns run through this history and recur throughout the course.

**Ideas accumulate.** New methods rarely replace old ones. They absorb them. Boolean operators survive in advanced-search interfaces and in the filters of every product search. Luhn's term frequency and Spärck Jones's inverse document frequency survive in BM25. BM25 in turn survives as the first stage of neural pipelines and as a feature in learned rankers. Salton's vectors reappear, learned instead of counted, as dense embeddings. Studying the older methods explains the parts of current systems.

**Progress follows evaluation.** Ranked retrieval models existed for twenty years before TREC showed at scale that they worked, and learned rankers became practical when query logs supplied training data. The major advances came when a new idea, a way to test it, and the computing to apply it arrived together.

**Formal structure meets uncertain language.** Each model imposes some structure on text, whether logic, geometry, probability or a learned vector space. Each eventually encounters the ambiguity of natural language that the structure does not capture. Rule-based linguistic methods lost to statistical ones, and statistical methods could not handle synonymy. Neural methods match meaning more flexibly but are harder to explain and can reproduce the biases of their training data. No approach has made the [[relevance|relevance]] problem disappear, and each new one has had to be judged by the same experimental method that Cleverdon introduced in the 1960s.

## What we have learned

The field's methods arrived as answers to a sequence of problems. Too much literature led to Luhn's word counting, and the question of what works to Cranfield's test collections. Boolean retrieval's all-or-nothing answers led to ranking models, which waited until TREC to be tested at scale. The web led to link analysis and learning to rank, and vocabulary mismatch to learned representations. Learned representations opened an automatic route to the Arctic document that shares no words with the query, and the older methods live on inside them.

Nearly every idea in this history now sits inside a working search engine. Luhn's counts are in the index, Spärck Jones's weights in the scoring, and Cranfield's method in the evaluation loop. The next article, [[search-engine-architecture|The Architecture of a Search Engine]], shows how those parts fit together by following four short documents through a complete engine.

## References

- Brin, S., and Page, L. (1998). The anatomy of a large-scale hypertextual Web search engine. *Computer Networks and ISDN Systems*, 30(1–7), 107–117.
- Buckland, M. K. (1992). Emanuel Goldberg, electronic document retrieval, and Vannevar Bush's Memex. *Journal of the American Society for Information Science*, 43(4), 284–294.
- Burges, C., Shaked, T., Renshaw, E., Lazier, A., Deeds, M., Hamilton, N., and Hullender, G. (2005). Learning to rank using gradient descent. In *Proceedings of ICML 2005*, 89–96.
- Bush, V. (1945). As we may think. *The Atlantic Monthly*, 176(1), 101–108.
- Chapelle, O., and Chang, Y. (2011). Yahoo! Learning to Rank Challenge overview. In *Proceedings of the Learning to Rank Challenge*, PMLR 14, 1–24.
- Cleverdon, C. W. (1967). The Cranfield tests on index language devices. *Aslib Proceedings*, 19(6), 173–194.
- Fuhr, N. (1989). Optimum polynomial retrieval functions based on the probability ranking principle. *ACM Transactions on Information Systems*, 7(3), 183–204.
- Harman, D. (2019). Information retrieval: The early years. *Foundations and Trends in Information Retrieval*, 13(5), 425–577.
- Karpukhin, V., Oğuz, B., Min, S., Lewis, P., Wu, L., Edunov, S., Chen, D., and Yih, W. (2020). Dense passage retrieval for open-domain question answering. In *Proceedings of EMNLP 2020*, 6769–6781.
- Kleinberg, J. M. (1999). Authoritative sources in a hyperlinked environment. *Journal of the ACM*, 46(5), 604–632.
- Lewis, P., Perez, E., Piktus, A., et al. (2020). Retrieval-augmented generation for knowledge-intensive NLP tasks. In *Advances in Neural Information Processing Systems 33*.
- Liu, T.-Y. (2009). Learning to rank for information retrieval. *Foundations and Trends in Information Retrieval*, 3(3), 225–331.
- Luhn, H. P. (1957). A statistical approach to mechanized encoding and searching of literary information. *IBM Journal of Research and Development*, 1(4), 309–317.
- Luhn, H. P. (1958). The automatic creation of literature abstracts. *IBM Journal of Research and Development*, 2(2), 159–165.
- Luhn, H. P. (1958). A business intelligence system. *IBM Journal of Research and Development*, 2(4), 314–319.
- Maron, M. E., and Kuhns, J. L. (1960). On relevance, probabilistic indexing and information retrieval. *Journal of the ACM*, 7(3), 216–244.
- Mikolov, T., Chen, K., Corrado, G., and Dean, J. (2013). Efficient estimation of word representations in vector space. arXiv:1301.3781.
- Nogueira, R., and Cho, K. (2019). Passage re-ranking with BERT. arXiv:1901.04085.
- Ponte, J. M., and Croft, W. B. (1998). A language modeling approach to information retrieval. In *Proceedings of SIGIR 1998*, 275–281.
- Robertson, S. E. (1977). The probability ranking principle in IR. *Journal of Documentation*, 33(4), 294–304.
- Robertson, S. E., and Spärck Jones, K. (1976). Relevance weighting of search terms. *Journal of the American Society for Information Science*, 27(3), 129–146.
- Robertson, S. E., Walker, S., Jones, S., Hancock-Beaulieu, M. M., and Gatford, M. (1995). Okapi at TREC-3. In *Overview of the Third Text REtrieval Conference (TREC-3)*, NIST Special Publication 500-225, 109–126.
- Rocchio, J. J. (1971). Relevance feedback in information retrieval. In G. Salton (Ed.), *The SMART Retrieval System: Experiments in Automatic Document Processing*, 313–323. Prentice-Hall.
- Salton, G., Wong, A., and Yang, C. S. (1975). A vector space model for automatic indexing. *Communications of the ACM*, 18(11), 613–620.
- Sanderson, M., and Croft, W. B. (2012). The history of information retrieval research. *Proceedings of the IEEE*, 100 (Special Centennial Issue), 1444–1451.
- Spärck Jones, K. (1972). A statistical interpretation of term specificity and its application in retrieval. *Journal of Documentation*, 28(1), 11–21.
- Thakur, N., Reimers, N., Rücklé, A., Srivastava, A., and Gurevych, I. (2021). BEIR: A heterogeneous benchmark for zero-shot evaluation of information retrieval models. In *Proceedings of the NeurIPS 2021 Datasets and Benchmarks Track*.
- van Rijsbergen, C. J. (1979). *Information Retrieval*, 2nd edition. Butterworths.
- Voorhees, E. M. (2007). TREC: Continuing information retrieval's tradition of experimentation. *Communications of the ACM*, 50(11), 51–54.
- Voorhees, E. M., and Harman, D. (2000). Overview of the sixth Text REtrieval Conference (TREC-6). *Information Processing and Management*, 36(1), 3–35.
- Voorhees, E. M., and Harman, D. K. (Eds.) (2005). *TREC: Experiment and Evaluation in Information Retrieval*. MIT Press.
