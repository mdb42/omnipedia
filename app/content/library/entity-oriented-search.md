---
title: Entity-Oriented Search
summary: Ranking entities, not documents, for a query. Entity descriptions built from a knowledge base as fielded documents; BM25F, the mixture of language models, PRMS and the fielded sequential dependence model (FSDM), with proofs that FSDM reduces to the mixture and to SDM; target types, graph links, entities in document retrieval and entity cards. On BEIR's two-field copy of DBpedia-Entity v2 (4.6 million entities), BM25F with a title weight of 12, tuned on 67 queries, beat BM25 by 0.019 in nDCG@10 on 400 test queries (p = 0.002), clearly on named-entity queries only. This site's search read as entity search. Five worked problems.
tags: information retrieval, entity search, entity retrieval, knowledge bases, BM25F, fielded retrieval, DBpedia, evaluation
parent: knowledge-stores-and-memory
---

Entity-oriented search ranks entities, not documents. Entity descriptions built from a knowledge base are fielded documents, ranked by BM25F, the mixture of language models (MLM), PRMS or the fielded sequential dependence model (FSDM). The page proves that FSDM ranks as MLM when it weights only single terms, and as SDM when there is one field. On BEIR's copy of DBpedia-Entity v2 (4.6 million entities, title and abstract only), BM25F with a title weight of 12, tuned on 67 queries, scored 0.343 in nDCG@10 against 0.324 for tuned BM25 on 400 test queries (paired randomization test, $p = 0.002$). The gain was clear on named-entity queries (0.620 against 0.550, $p < 0.001$) and not significant on list queries or questions. Limits: one small tuning set, one analyzer, two fields, pooled judgments.

The DBpedia-Entity v2 test collection contains the query *brooklyn bridge*, and its judges graded two entities as highly relevant: the bridge itself, and a painting of it by Albert Gleizes. Run BM25 over each entity's name and abstract together, and the bridge comes fourth, behind Brooklyn Bridge Park, a later bridge proposal called The Second Brooklyn Bridge, and an album. Give the name its own field, with a high weight and its own length normalization, as BM25F can, and the bridge comes first. The bridge's description held the evidence all along; what changed is which part of it the ranking listened to.

**Entity-oriented search** is search in which entities are the unit of retrieval, the unit of meaning, or both. Its central task is **ad hoc entity retrieval**: given a keyword query $q$ and an entity catalog $\mathcal{E}$, return a ranked list of entities by their relevance to $q$, inferred from unstructured or structured data about them (Balog, 2018, Definition 3.1). Balog's working definition of an entity is "a uniquely identifiable 'thing,' a typed object, with name(s), attributes, and relationships to other entities" (2018, ch. 3, introduction, recalling his Definition 1.1). Entities also serve document retrieval, by giving a machine a representation of what a query or a document is about, and they shape the result page, through entity cards.

This page assumes [[bm25f|BM25F]] and [[term-dependence-models|Term Dependence Models]]. It uses entities as [[entity-linking|Entity Linking]] ties them to text and as [[knowledge-graphs|Knowledge Graphs]] stores them. It is the home of entity descriptions as fielded documents, of the fielded entity-ranking models MLM, PRMS and FSDM, and of target types in entity ranking; BM25F itself is defined on its own page. It follows Balog (2018, chs. 3, 4, 8 and 9), Zhiltsov, Kotov and Nikolaev (2015) and Hasibi et al. (2017). Its numbers are computed by `tools/experiments/knowledge-stores/entity-oriented-search.py` in the site's repository.

## What kinds of query ask for entities

Entity-bearing queries come in several shapes, and the shapes need different evidence. Pound, Mika and Zaragoza (2010, §2.1) defined five categories for web queries: entity queries, which seek one particular entity; type queries, which seek entities of a class; attribute queries, which seek the value of an attribute; relation queries, which seek how entities are related; and other keyword queries. In a sample of a commercial search engine's query log annotated by human judges, 40.60% of queries were entity queries and 12.13% type queries (their Table 1), so that "more than half of the queries focus on an entity or entity type" (§3.2).

DBpedia-Entity v2 (Hasibi et al., 2017) assembled 467 queries from earlier evaluation campaigns into four categories, with these examples from the paper (§2.2) and these counts (Table 1):

- **SemSearch ES**: short and ambiguous queries for one particular entity, such as *brooklyn bridge* or *08 toyota tundra* (113 queries).
- **INEX-LD**: keyword queries in the style of IR test collections, such as *electronic music genres* (99).
- **ListSearch**: queries that seek a list of entities, such as *Professional sports teams in Philadelphia* (115).
- **QALD-2**: natural language questions answerable from DBpedia, such as *Who is the mayor of Berlin?* (140).

The categories differ in where the answer's evidence lies. A named-entity query is close to a known-item search: the answer's name is in the query. A list query names a type and a constraint, and the members of the list need not carry the type's words in their names. A question may need a relationship between entities that no single description states. Which part of an entity's description a ranking should listen to therefore depends on the kind of query.

## Entities as documents

The simplest way to rank entities is to write a "profile" document for each entity, containing everything known about it, and rank those documents with the models already built for documents (Balog, 2018, §3.1). The design question is what goes into the profile and how much of its structure to keep.

### From triples to fields

A knowledge base such as DBpedia stores facts as subject-predicate-object triples; [[knowledge-graphs|Knowledge Graphs]] describes the model. An entity's neighborhood can contain hundreds of distinct predicates, too many to give each its own field with its own weight. The common remedy is **predicate folding**: group the predicates into a handful of fields (Balog, 2018, §3.2.3.1). The groups Balog lists are these.

- **Name**: the entity's names, from predicates such as `foaf:name` and `rdfs:label`.
- **Name variants**: aliases, collected from redirects, disambiguation pages and link anchor texts. These are the alias dictionary of [[entity-linking|Entity Linking]] seen from the entity's side.
- **Attributes**: literal values, such as an abstract or a founding date, sometimes with the predicate's name in front ("founding date 1964").
- **Types**: the classes and categories the entity belongs to.
- **Outgoing and incoming relations**: the names of the entities it links to and of those that link to it.
- **Catch-all**: everything together.

A reference to another entity, a URI, is replaced by that entity's name, so that it can match query words (Balog, 2018, §3.2.3.2). The price, which Balog points out (§4.2.2), is that the unambiguous identifier becomes an ambiguous string again. Zhiltsov et al. (2015, §3.3 and Table 1) used five such fields for DBpedia: names, attributes, categories, similar entity names and related entity names. Their Table 2 shows the entity Barack Obama, whose related entity names field contains "spouse michelle obama" and "predecessor george walker bush".

### How many fields are needed

Fewer fields than the knowledge base offers can go a long way. Balog (2018, §3.2.3.1) notes that with as few as two, name and content, "it is possible to achieve solid performance", citing Neumayer, Balog and Nørvåg (2012), and that this "title+content" setting is a common baseline. The BEIR copy of DBpedia-Entity used in the experiment below is exactly that setting: a name and an abstract, with no types and no relations.

## Ranking fielded entity descriptions

Once entities are fielded documents, the fielded models of document retrieval apply. Four are standard in this literature, and they differ in where the field weights act, whether the weights may depend on the term, and whether word order counts.

### BM25F

[[bm25f|BM25F]], in the version of Robertson and Zaragoza (2009) with a length normalization parameter for each field (Balog, 2018, note to eq. 3.14), combines each field's length-normalized term frequency into one pseudo frequency before BM25's saturation. In Balog's notation (2018, eq. 3.14 and the equation after it),

$$\mathrm{score}(e; q) = \sum_{t \in q} c(t; q)\, \frac{(k_1 + 1)\, \tilde{c}(t; e)}{k_1 + \tilde{c}(t; e)}\, \mathrm{IEF}(t), \qquad \tilde{c}(t; e) = \sum_{f} \alpha_f\, \frac{c(t; f_e)}{1 - b_f + b_f\, l_{f_e} / \bar{l}_f} ,$$

where $c(t; q)$ counts $t$ in the query, $c(t; f_e)$ counts it in field $f$ of entity $e$, $\alpha_f$ is the field's weight, $b_f$ its length normalization parameter, $l_{f_e}$ the field's length and $\bar{l}_f$ its mean length over the catalog, and $\mathrm{IEF}(t)$ is the inverse entity frequency, the IDF computed over entities, without field information. In words: a title occurrence counts as $\alpha_{\text{title}}$ abstract occurrences, scaled by how long this entity's title is compared with the average title, and the total is saturated once. [[bm25f|BM25F]] derives why the fields are combined before the saturation, and shows, on three two-field documents whose field scores share one $k_1$, that no reweighting of the sum of per-field BM25 scores ranks them as BM25F does.

### The mixture of language models and PRMS

The **mixture of language models** (MLM) of Ogilvie and Callan (2003) estimates a smoothed language model for each field and mixes them with fixed weights,

$$P(t \mid \theta_e) = \sum_{f} \alpha_f\, P(t \mid \theta_{f_e}), \qquad \sum_f \alpha_f = 1 ,$$

and ranks entities by query likelihood under the mixture (Balog, 2018, §3.3.2.1, eq. 3.12). Each $P(t \mid \theta_{f_e})$ is a field model smoothed with that field's collection model, by linear interpolation or, as in [[language-models-for-retrieval|Language Models for Retrieval]], by a Dirichlet prior with a field-specific parameter. A fixed weight says how much a field counts for every term alike.

The **probabilistic retrieval model for semistructured data** (PRMS) of Kim, Xue and Croft (2009) lets the weight depend on the term: it replaces $\alpha_f$ by the probability $P(f \mid t)$ that term $t$ belongs in field $f$. By Bayes' rule and the law of total probability,

$$P(f \mid t) = \frac{P(t \mid f)\, P(f)}{\sum_{f'} P(t \mid f')\, P(f')} ,$$

where $P(t \mid f)$ is estimated from the collection-wide language model of field $f$, the field's total count of $t$ divided by the field's total length, and the prior $P(f)$ may carry domain knowledge or be left uniform (Balog, 2018, §3.3.2.2, eq. 3.13). The same rule, with relevance in place of the field, is derived and worked as counts in [[probability-for-information-retrieval|Probability for Information Retrieval]]. Balog's example, from IMDb (his Table 3.6, taken from Kim et al.), maps *Meg* to the cast field with probability 0.407 and *redemption* to the title field with 0.983. A term that is typical of titles is matched mainly against titles. PRMS has no free parameters, and it assumes that the fields have distinctive term distributions; Balog notes that it "works well only when these conditions are met". Worked problem 2 computes the mapping probabilities of *brooklyn* and *bridge* in DBpedia's two fields, where for *brooklyn* the rule leans toward the abstract (0.465 for the title), while BM25F's fixed weight of 12 leans heavily toward the title.

### The fielded sequential dependence model

The [[term-dependence-models|sequential dependence model]] (SDM) of Metzler and Croft (2005) scores a document by a weighted sum of three kinds of feature: single terms, ordered pairs of adjacent query terms (exact bigrams) and unordered pairs within a window. Each feature is the logarithm of a Dirichlet-smoothed probability over the whole document. Zhiltsov et al. (2015, §3.1) point out that this "considers term matches in different parts of a document as equally important": a match in the name counts exactly like a match deep in the attributes. Their **fielded sequential dependence model** (FSDM) replaces each single-document probability by a mixture over fields. For a query of terms $q_1, \dots, q_n$ and an entity document $D$ with fields $j = 1, \dots, F$, the unigram feature is (their §3.1)

$$\tilde{f}_T(q_i, D) = \log \sum_{j=1}^{F} w^T_j\, \frac{\mathit{tf}_{q_i, D_j} + \mu_j\, \mathit{cf}^{\,j}_{q_i} / \lvert C_j \rvert}{\lvert D_j \rvert + \mu_j} ,$$

where $\mathit{tf}_{q_i, D_j}$ is the term's frequency in field $j$ of $D$, $\lvert D_j \rvert$ the field's length, $\mathit{cf}^{\,j}_{q_i}$ and $\lvert C_j \rvert$ the term's count and the total length of field $j$ over the collection, $\mu_j$ a Dirichlet prior for the field, and the weights $w^T_j \ge 0$ sum to 1. The ordered and unordered bigram features $\tilde{f}_O$ and $\tilde{f}_U$ have the same form, with the frequency of the exact phrase $q_i q_{i+1}$, or of the two terms within a window of 8 positions, in place of $\mathit{tf}$, and each with its own field weights $w^O_j$ and $w^U_j$. The ranking function is their equation (1):

$$P_\Lambda(D \mid Q) \stackrel{\mathrm{rank}}{=} \lambda_T \sum_{i=1}^{n} \tilde{f}_T(q_i, D) + \lambda_O \sum_{i=1}^{n-1} \tilde{f}_O(q_i, q_{i+1}, D) + \lambda_U \sum_{i=1}^{n-1} \tilde{f}_U(q_i, q_{i+1}, D) .$$

Separate field weights for each kind of feature let the model treat phrases and loose word pairs differently by field. The authors' reasoning (§3.1) is that a higher weight on ordered bigrams in the name field "can be beneficial for navigational queries", while for an informational query such as *apollo astronauts who walked on the moon*, precision "is likely to increase" when unordered bigrams are matched in the descriptive fields rather than the name. The model has $3F + 3$ free parameters (§3.2). Zhiltsov et al. train them in two stages by coordinate ascent on mean average precision: first the field weights of each feature type separately, then the $\lambda$ (their Algorithm 1).

FSDM generalizes the two models it combines, and both reductions follow directly from the definitions.

**Reduction to MLM.** Set $\lambda = (1, 0, 0)$. The score becomes $\sum_i \tilde{f}_T(q_i, D) = \sum_i \log \sum_j w^T_j P(q_i \mid \theta^j_D) = \log \prod_i P(q_i \mid \theta_D)$, where $P(q_i \mid \theta_D) = \sum_j w^T_j P(q_i \mid \theta^j_D)$ is the mixture of field models. That is the logarithm of the query likelihood under MLM with weights $\alpha_j = w^T_j$, and the logarithm is increasing, so the ranking is MLM's. Zhiltsov et al. (2015, §3.1) state this special case.

**Reduction to SDM.** Take a single field, $F = 1$. The constraint that each weight vector sums to 1 forces $w^T_1 = w^O_1 = w^U_1 = 1$, each mixture has one term, and each feature becomes the logarithm of one Dirichlet-smoothed probability over the whole document, which is SDM's feature, $\log \frac{\mathit{tf} + \mu\, \mathit{cf} / \lvert C \rvert}{\lvert D \rvert + \mu}$, with the same window of 8 for unordered pairs. The ranking function is then SDM's, term for term. $\blacksquare$

The two reductions say different things. The first means that FSDM over a given set of fields contains MLM over the same fields. Algorithm 1 uses this: its search over $\lambda$ starts at $(1, 0, 0)$, which the authors note "is equivalent to MLM ranking model" (§3.2), with the unigram weights trained in its first stage. Their coordinate ascent is a series of line searches that keep the best value found, so the training measure never falls below its starting point. On this page's reading, FSDM trained this way (they also use 3 random restarts, §4.2) ends no lower on the training queries than that MLM, and nothing guarantees the same on unseen queries. The second reduction is a statement about the model family, not about a fixed index: SDM is FSDM over an index with one field. Over an index with several fields, no choice of weights gives SDM over the whole document. A weight of 1 on one field gives SDM over that field alone, and any other choice is a fixed mixture of field models, whereas the Dirichlet model of the concatenated document weights each field by its share of that document's length, which varies from document to document. With few training queries the extra $3F$ parameters can also be fitted to noise; Hasibi et al. (2017, §3.2) trained such models by cross-validation, for each query category separately.

### What the published comparison shows

Hasibi et al. (2017) ran these models, and others, on DBpedia-Entity v2 over five-field indexes of DBpedia 2015-10 built the way Zhiltsov et al. built theirs (§3.1; one of the two indexes adds a catch-all field). Their Table 2 reports nDCG@10 under the v2 judgments of all 467 queries, for untrained methods with default settings and for methods trained, per query category by cross-validation, on the older v1 judgments. BM25 over the flattened fields with default parameters ($k_1 = 1.2$, $b = 0.8$) scored 0.2558, PRMS 0.3905, MLM with equal field weights 0.4021, unigram language modeling 0.4182, SDM 0.4185, FSDM 0.4267 and BM25F trained by coordinate ascent 0.4378. The collection's repository reports the supervised methods trained on the v2 judgments (paper §4), with BM25F 0.4605 and FSDM 0.4524 in total, and per category (BM25F) 0.6281 on SemSearch ES, 0.4394 on INEX-LD, 0.4252 on ListSearch and 0.3689 on QALD-2 (Hasibi et al., 2017, repository table).

The paper points out one lesson in its own numbers: "default parameter settings may be unfitting for entity retrieval" (§4), since BM25 with trained parameters (BM25-CA, 0.4231 in Table 2) is far above BM25 with defaults, and the trained values were $b \approx 0.05$ and $k_1$ between 2 and 6, "depending on the query subtype". Balog's (2018, §3.6) summary of the same benchmark is that fielded representations with supervised learning give "a moderate, around 10%, relative improvement over unstructured and unsupervised models", and that models that handle queries for a particular entity well "perform 25–40% worse on more complex queries, such as relationship queries or natural language questions".

## Types: what kind of entity is wanted

A list query such as *Professional sports teams in Philadelphia* asks for entities of one type, and a description's words may not show the type. If the target type is known, from the user or from a classifier, results can be filtered or re-ranked by how well each entity's types match it (Balog, 2018, §4.3.2). The usual form is a linear mixture of the term-based score and a type-based score,

$$\mathrm{score}(e; \tilde{q}) = \lambda\, \mathrm{score}_t(e; q) + (1 - \lambda)\, \mathrm{score}_T(e; T_q) ,$$

where $T_q$ is the set of target types and $\lambda$ is chosen empirically. Balog (§4.3.3) describes four ways to compute $\mathrm{score}_T$:

- **Term-based**: put the labels of an entity's types in a field and match the type labels against it.
- **Set-based**: the share of target types that the entity has, $\lvert T_e \cap T_q \rvert / \lvert T_q \rvert$, possibly after expanding both sets with ancestors and descendants in the taxonomy.
- **Distance in the taxonomy**: $e^{-\alpha\, d(T_q, T_e)}$, where $d$ is zero if the sets share a type and otherwise the shortest path between a target type and an entity type, capped at a maximum ($\alpha = 3$ and a cap of 5 in the work Balog reports).
- **Probability distributions**: type models smoothed like language models, compared by Kullback–Leibler divergence.

Type systems are imperfect: types are missing or wrong, and taxonomies are uneven in depth. DBpedia's 2015-10 ontology has 739 types by Hasibi et al. (2017, §2.1); Balog's (2018, Table 4.3) overview of the same release counts 713 types in a hierarchy 7 levels deep, with 2.8 types per entity on average. Wikipedia's categories number over 1.3 million (1,333,352 in the same table) and do not form a well-defined is-a hierarchy (§4.3.1). Balog's conclusion (§4.3.1) is that in many applications with more than a handful of types, "target type information should be treated as 'hints' rather than as strict filters." Identifying the target types of a query automatically is its own task, for which Balog and Neumayer (2012) is a standard reference.

## Entity retrieval from a knowledge graph

An entity description folds the graph into text. Some methods use the graph directly. Tonon, Demartini and Cudré-Mauroux (2012), as Balog (2018, §4.4.1) describes them, first retrieve a few seed entities with a term-based model and then follow the graph's edges from those seeds to find more candidates. The best of their variants followed same-as links, redirects and disambiguation links from the top 3 seeds, and scored each candidate by an even mixture ($\lambda = 0.5$) of its own term-based score and the summed scores of the seeds that led to it.

A second approach keeps entity identifiers on both sides of the match. Hasibi, Balog and Bratsberg (2016) link the entities mentioned in the query (by the methods of [[entity-linking|Entity Linking]]) and represent each candidate by its related entities as well as its terms. Their ELR model adds to the SDM ranking function a fourth sum, $\lambda_E \sum_i f_E(e_i; e)$, over the query's linked entities $e_i$ (Balog, 2018, §4.2.2). On DBpedia-Entity v2, SDM with default parameters scored 0.4185 in nDCG@10, and SDM with ELR, trained, 0.4200 in Hasibi et al.'s (2017) Table 2 (trained on v1) and 0.4261 in the repository table (trained on v2). Each comparison mixes the added component with the training, so neither isolates what ELR adds.

A third approach needs no entity descriptions at all. Rank documents for the query, and give each entity the sum of the scores of the retrieved documents that mention it, weighted by how strongly it is associated with each:

$$\mathrm{score}(e; q) = \sum_{d \in D_q} \mathrm{score}(d; q)\, w(e, d)$$

(Balog, 2018, §3.4). This document-based ranking can be built on any search engine whose documents have been annotated with entities.

Ranking entities by their position in the graph, independent of the query, is the subject of [[pagerank|PageRank]]; Balog (2018, §4.6) treats such scores as query-independent priors for entities. [[knowledge-graph-embeddings|Knowledge Graph Embeddings]] covers the learned alternative, in which each entity and relation becomes a vector.

## Entities in the service of document retrieval

Entities also help retrieve documents. Balog (2018, §8.7) groups the methods into three families, ordered by how explicitly they use entities, and reports that effectiveness rises in the same order.

**Expansion.** The query's entities supply expansion terms. Meij et al. (2010) formulate it as two translations, from the query to entities and from entities to terms: $P(t \mid \hat{\theta}_q) \propto \sum_{e \in E_q} P(t \mid e, q)\, P(e \mid q)$ (Balog, 2018, eq. 8.5), so that the expanded query model mixes the vocabularies of the query's entities, each weighted by how strongly it is related to the query. This is [[query-expansion|query expansion]] with a knowledge base as the external resource. Dalton, Dietz and Allan (2014) combined entity annotations of documents with expansion by entities and their types and categories (Balog, 2018, §8.8).

**Projection.** The **latent entity space** model of Liu and Fang (2015) scores a document by passing through entities, $\alpha \sum_{e} P(q \mid e)\, P(e \mid d) + (1 - \alpha)\, P(q \mid d)$, mixed with the ordinary query likelihood (Balog, 2018, eq. 8.7), with $\alpha$ between 0.5 and 0.7 suggested in the absence of training data (Liu and Fang, 2015, §5.5). $P(e \mid d)$ projects the document onto an entity, from the negative cross-entropy of the entity's language model against the document's (the KL-divergence retrieval model; their §4.3.1, eq. 7), and $P(q \mid e)$ projects the query, best estimated, Liu and Fang found, from the similarity of $e$ to the query's own entities (§5.4.2).

**Entity-based representations.** Documents and queries are represented as bags of entities alongside their bags of words, and the two are matched together. Balog (2018, §8.7) reports, citing one study, that this family can outperform a language-modeling baseline by over 80% and a learning-to-rank baseline by over 20% in nDCG@20 on ClueWeb09-B.

Document scoring with entities is typically run as a re-ranking of a first-stage result list, with around the top 100 documents in published work (Balog, 2018, §8.5), which is the cascade of [[multi-stage-ranking|Multi-Stage Ranking]]. The test collections are TREC's web and Robust tracks. Of the 200 TREC 2009–2012 Web track queries, 94 contain an explicitly mentioned entity in the manual annotations of Google's FACC1 dataset, and the manually revised annotations of Dalton et al. raise that to 191 (Balog, 2018, §8.6).

## Entity cards

When a query names an entity, many search engines show an **entity card**: a panel with images, the entity's name and type, a short description, a few facts and related entities (Balog, 2018, §9.2.1). Balog (§9.2) calls cards the counterpart of document snippets for entities, and reports studies in which cards attracted users' attention, and relevant cards let users issue significantly fewer queries and finish tasks faster. The main retrieval problem inside a card is choosing which of an entity's hundreds of facts to show. Hasibi, Balog and Bratsberg (2017) rank facts by their **utility**, a mixture of a fact's general importance and its relevance to the query, $\mathrm{utility}(f, q) = \alpha\, \mathrm{importance}(f) + (1 - \alpha)\, \mathrm{relevance}(f, q)$ with equal weights (Balog, 2018, §9.2.2, eq. 9.3). The ranker is learned from crowdsourced labels of both, with features such as how many triples in the knowledge base share a fact's object value. A card is therefore query-biased in the same sense as a [[search-applications|query-biased summary]] of a document.

## BM25 and BM25F over 4.6 million entities

Hasibi et al.'s five-field indexes were not rebuilt for this page: they would need the full DBpedia 2015-10 dump and their preprocessing. What can be run is the two-field version that the BEIR benchmark distributes (Thakur et al., 2021). Each entity has its title and its DBpedia abstract, the 467 queries are those of DBpedia-Entity v2, and the judgments are the same three-grade judgments, divided by BEIR into 67 development queries drawn at random and 400 test queries (Thakur et al., 2021, appendix D.7). The experiment asks how far ranking the two fields separately, with BM25F, improves on running them together, and on which kinds of query.

### Setup

The data are fixed: the BEIR corpus file at a pinned revision of its Hugging Face repository, 4,635,922 entities, checked by SHA-256 on every run, with the test judgments from the companion repository. Text is analyzed almost as this site's search engine analyzes it: lowercase alphanumeric tokens, accents removed, the site's stop list of 33 words, and the Porter stemmer of `app/porter.py`. As of December 2026 the site also drops possessives, names Greek letters, spells letters such as ß and ø in ASCII, and leaves words of one or two letters unstemmed (`app/search.py`); the experiment does none of these. After analysis an entity's title averages 2.754 terms and its abstract 33.161. The 400 test queries have 43,515 judgments: 28,229 at grade 0, 8,785 at grade 1 and 6,501 at grade 2.

Every ranker scores all 4.6 million entities exhaustively, with the IDF of [[how-this-search-works|the site's engine]], $\ln\!\left(1 + \frac{N - \mathit{df} + 0.5}{\mathit{df} + 0.5}\right)$, over entities. Four rankers are compared.

- **BM25, BEIR's parameters**: title and abstract run together, $k_1 = 0.9$, $b = 0.4$, the Anserini defaults that BEIR used (Thakur et al., 2021, §4, call them "the default Lucene parameters"; Lucene's own BM25 defaults are $k_1 = 1.2$, $b = 0.75$).
- **BM25, tuned**: the same, with $k_1$ and $b$ chosen by coordinate ascent on nDCG@10 over the 67 development queries. The search settled on $k_1 = 0.6$, $b = 0.4$.
- **BM25F, tuned**: two fields, the abstract's weight fixed at 1, the title's weight, $b_{\text{title}}$, $b_{\text{abstract}}$ and $k_1$ tuned the same way. The search settled on a title weight of 12, $b_{\text{title}} = 0.9$, $b_{\text{abstract}} = 0$ and $k_1 = 0.9$.
- **Title only**: BM25 on the title field alone, with the tuned BM25 parameters, to show what the name carries by itself.

nDCG@10 uses the grade as the gain and the [[ndcg|logarithmic discount]], counts unjudged entities as grade 0, and takes the ideal from all the judged grades of the query, which is what `trec_eval` computes and what BEIR and Hasibi et al. report. Differences are tested with the paired two-sided randomization test of [[significance-testing|Comparing Systems with Significance Tests]]: 20,000 random sign flips of the 400 per-query differences, $p = (m + 1)/20{,}001$ where $m$ counts the flips at least as extreme, and the median $p$ over 30 seeds (0 to 29). The rankings themselves are deterministic; only the test is seeded.

### Results

The table gives nDCG@10 on the test queries, in total and by category.

| Ranker | All 400 | SemSearch ES (86) | INEX-LD (84) | ListSearch (105) | QALD-2 (125) |
|---|---|---|---|---|---|
| BM25, BEIR's parameters | 0.324 | 0.551 | 0.317 | 0.283 | 0.207 |
| BM25, tuned | 0.324 | 0.550 | 0.316 | 0.290 | 0.202 |
| BM25F, tuned | 0.343 | 0.620 | 0.342 | 0.270 | 0.213 |
| Title only | 0.275 | 0.574 | 0.242 | 0.199 | 0.155 |

The numbers in parentheses are the test queries of each category.

**BM25F is ahead of BM25 over the 400 test queries.** The mean difference in nDCG@10, BM25F minus tuned BM25, is 0.0188, with a standard deviation of 0.1207 per query, $t = 3.12$ and a randomization $p$ of 0.002. BM25F is better on 171 queries, worse on 136 and tied on 93. Tuning BM25 itself changed nothing measurable: against BEIR's parameters the mean difference is $-0.0005$ ($p = 0.83$). The same happened on Cranfield in [[comparing-ranking-models|Comparing Ranking Models]], where BM25 tuned on 112 queries gained 0.003 in mean average precision on the other 113.

**The clear gain is on queries that name things.** The same paired randomization test, run within each category, gives this:

| Category | Queries | BM25F minus BM25 | $t$ | $p$ |
|---|---|---|---|---|
| SemSearch ES | 86 | +0.0705 | 4.93 | < 0.001 |
| INEX-LD | 84 | +0.0264 | 2.27 | 0.025 |
| ListSearch | 105 | −0.0203 | −1.79 | 0.077 |
| QALD-2 | 125 | +0.0110 | 1.09 | 0.28 |

On the named-entity queries of SemSearch ES, BM25F scores 0.620 against 0.550 for tuned BM25. That category's gain, weighted by its 86 of the 400 queries, accounts for 0.015 of the overall difference of 0.019. On the INEX-LD keyword queries the gain, 0.342 against 0.316, has $p = 0.025$. On list queries BM25F is lower, 0.270 against 0.290, though not significantly ($p = 0.077$), and on questions the small gain, 0.213 against 0.202, has $p = 0.28$. Four tests on subsets of one comparison call for a correction for multiple comparisons ([[multiple-comparisons-and-bonferroni|Multiple Comparisons and the Bonferroni Correction]]): at a family-wise level of 0.05, Bonferroni's threshold for four tests is 0.0125, which only the SemSearch result passes.

The title alone carries a great deal for named-entity queries, 0.574, more than BM25 over both fields, and little for the others (0.199 on list queries, 0.155 on questions). A title weight of 12 makes a match in the name count like a dozen matches in the abstract. On this page's reading, which the experiment does not isolate, that helps when the query is a name and can hurt when the query's words describe a class of entities, whose members' names need not contain them; the list-query result points that way without establishing it.

**The opening query, traced.** For *brooklyn bridge*, BM25 over both fields ranks Brooklyn Bridge Park, The Second Brooklyn Bridge and the album Brooklyn Bridge above the bridge, which is fourth; its nDCG@10 for the query is 0.708. BM25F ranks the bridge first and the Gleizes painting third, for 0.825. Two settings favor the shorter name: the title's weight of 12, and the title field's own length normalization. With $b_{\text{title}} = 0.9$ and a mean title of 2.754 terms, a two-term title gets a normalizer of $1 - 0.9 + 0.9 \times 2/2.754 = 0.754$ and a three-term title 1.080, so the same title match adds 43% more to the pseudo frequency in *Brooklyn Bridge* than in *Brooklyn Bridge Park*. With $b_{\text{title}} = 0$ the two titles' matches would count the same. After the saturation, with pseudo frequencies near 18, the difference in score is much smaller than 43%, but among near-identical names a small difference decides the order. Which of the two settings decides this query's order was not tested separately. Worked problem 1 traces the bridge's score term by term.

**Beside the published numbers.** BEIR's BM25 on the same corpus and test queries is 0.313 (Thakur et al., 2021, Table 2), and the BM25 here with the same parameters is 0.324. The two are not the same implementation: BEIR indexed title and passage as separate fields in Anserini, with Lucene's analysis (§4), and the run here puts them together with the site's analyzer. Implementations that share BM25's name differ in their IDF, normalization and text analysis; [[implementing-bm25|Implementing BM25]] measures how much the formula variants move effectiveness on Cranfield, and Balog (2018, §3.6) observes that "careful data cleansing and pre-processing accounts for more than more sophisticated retrieval methods". Which difference produces the 0.011 gap was not tested. Hasibi et al.'s numbers are on a different footing again: five fields from the full knowledge base, a different index and analyzer, all 467 queries in place of BEIR's 400, and parameters trained separately for each query category by cross-validation (their §3.2), where these were tuned once on 67 mixed queries. The comparison is therefore only of orders of magnitude, not a finding of the experiment. With that caveat, the pattern is suggestive. On named-entity queries the two-field BM25F here (0.620) is in the neighborhood of their five-field one (0.6281). On list queries and questions it is far below (0.270 against 0.4252, and 0.213 against 0.3689). One possible reason, which this experiment does not test, is that the answers to list queries and questions are described in the categories and related entities that the BEIR copy leaves out. The pattern matches Balog's summary: queries for a particular entity are handled well, and complex queries much less so.

### What the experiment can and cannot show

- **Small tuning set.** The parameters were tuned on 67 queries, and a title weight of 12 with $b_{\text{abstract}} = 0$ is a choice those queries made. On the test queries the tuned BM25 was no better than BEIR's settings ($p = 0.83$). Two readings fit: the 67 queries are too few to tune BM25's two parameters, or the effectiveness surface is flat near BEIR's settings; the experiment does not separate them. BM25F's advantage held on the 400 test queries, which were not used in tuning.
- **Two fields.** The experiment says nothing about MLM, PRMS, FSDM or types, which need the fields the BEIR copy lacks, and it cannot test whether those fields close the gap on list queries and questions.
- **One query set, pooled judgments.** The judgment pool of DBpedia-Entity v2 combined the relevant entities of the v1 judgments, the top 20 of 37 earlier runs and 13 new ones, and, for the QALD-2 questions, the answers of their SPARQL queries (Hasibi et al., 2017, §2.3.1). None of the rankers here contributed to the pool. An unjudged entity counts as irrelevant, which can understate any system that retrieves entities the pooled systems did not; [[relevance-judgments|Relevance Judgments, Pooling, and Agreement]] describes the bias.

## This site's search as entity search

This site's own search box ranks pages that behave like entities: each has an identifier, its slug, and is indexed as a fielded description, as [[how-this-search-works|How This Search Works]] describes. As of December 2026 (`app/search.py`), the fields are the title with weight 12, the summary followed by the tags with weight 1, the section headings with weight 4, the body with weight 1, and the names of the Greek letters in the page's mathematics with weight 0.1, each with $b = 0.5$, and $k_1 = 1.2$; the code records that the weights were tuned on the first half of the site's own tuning queries (`tools/search/queries.tsv`). The correspondence with the fields of an entity description is close:

- the **title** is the name field;
- the **summary** is the short description, the role DBpedia's abstract plays;
- the **tags** are soft type labels, deliberately not a hierarchy;
- the `[[links]]` between pages are relations. The index turns each link into its text or, when it has none, the target page's title, which is Balog's replacement of a URI by a name (2018, §3.2.3.2) with the same price: the word *evaluation*, which [[entity-linking|Entity Linking]] finds linked to different pages in different places, is indexed as the word alone. The ranker uses the links in no other way, though they are the data of the site graph in [[knowledge-graphs|Knowledge Graphs]].

A named-entity query is not left to the title weight. A page whose title contains every query term receives a bonus added outside BM25F's saturation, larger the more of the title the query covers, and a page whose title's terms are exactly the query's terms is placed first. The site's tests require every page to be the top result for its own title, a named-entity query in SemSearch's sense. The full results page fuses BM25F with a dense ranking by reciprocal rank fusion ([[hybrid-retrieval|Hybrid Retrieval]]) and keeps the exact-title rule; the instant results remain BM25F. That the DBpedia tuning also chose a title weight of 12, from a different grid on a different collection, is a coincidence of the two grids, not a finding. Bibliography entries are served as pages of their own but kept out of the search index, so works and authors are entities the site describes and does not rank. This section reports no measurement of the site's search; its evaluation is the subject of the pages it links.

## Terms used on this page

- **Entity**: a uniquely identifiable thing with a type, names, attributes and relationships to other entities.
- **Entity catalog**: the set of entities a system can return, each with its identifier.
- **Ad hoc entity retrieval**: ranking the entities of a catalog by their relevance to a keyword query.
- **Entity description**: a document written for an entity from what a knowledge base holds about it, usually in fields.
- **Predicate folding**: grouping a knowledge base's many predicates into a few fields of an entity description.
- **Inverse entity frequency (IEF)**: the IDF of a term computed over entities.
- **Pseudo frequency**: BM25F's weighted, length-normalized sum of a term's counts over the fields.
- **Mixture of language models (MLM)**: query likelihood under a fixed-weight mixture of field language models.
- **PRMS**: MLM with each field's weight replaced by the probability that the term belongs in that field.
- **FSDM**: the sequential dependence model with each feature's probability replaced by a mixture over fields.
- **Target type**: the type of entity a query asks for.
- **Entity card**: a result-page panel that summarizes the entity a query names.

## Worked problems

These problems are posed on the DBpedia-Entity v2 experiment and on the models of the article. The script recomputes every number in them.

**Problem 1 (a BM25F entity score by hand).** The entity *Brooklyn Bridge* has a title of 2 analyzed terms and an abstract of 40. The query's two stems are *brooklyn*, which occurs once in the title and twice in the abstract, and *bridg*, once in the title and 4 times in the abstract. Their IDFs are 6.2791 and 5.3714. With the tuned parameters (title weight 12, $b_{\text{title}} = 0.9$, $b_{\text{abstract}} = 0$, $k_1 = 0.9$) and mean title length 2.754, compute the entity's BM25F score.

*Solution.* The title normalizer is $1 - 0.9 + 0.9 \times 2 / 2.754 = 0.7535$, and with $b_{\text{abstract}} = 0$ the abstract's normalizer is 1 whatever its length. The pseudo frequencies are

$$\tilde{c}(\textit{brooklyn}) = 12 \times \frac{1}{0.7535} + 2 = 17.925, \qquad \tilde{c}(\textit{bridg}) = 12 \times \frac{1}{0.7535} + 4 = 19.925 ,$$

computed from the unrounded mean title length (from the rounded 0.7535 they come to 17.926 and 19.926, which changes nothing below at the precision shown).

Each term contributes $\mathrm{IEF} \times \frac{(k_1 + 1)\,\tilde{c}}{k_1 + \tilde{c}}$: for *brooklyn*, $6.2791 \times \frac{1.9 \times 17.925}{18.825} = 11.360$, and for *bridg*, $5.3714 \times \frac{1.9 \times 19.925}{20.825} = 9.765$. The score is 21.125. Each term is close to its ceiling of $1.9 \times \mathrm{IEF}$ (11.930 and 10.206): one title occurrence, worth about 16 abstract occurrences here, nearly saturates the term on its own, as [[bm25f|BM25F]] finds for this site's title weight.

**Problem 2 (PRMS field mapping).** Over the whole catalog the title field holds 12,768,550 analyzed terms and the abstract field 153,733,381. *Brooklyn* occurs 736 times in titles and 10,181 times in abstracts; *bridg* 7,747 and 42,576 times. With a uniform prior over the two fields, compute $P(\text{title} \mid t)$ for each.

*Solution.* For *brooklyn*, $P(t \mid \text{title}) = 736 / 12{,}768{,}550 = 5.764 \times 10^{-5}$ and $P(t \mid \text{abstract}) = 10{,}181 / 153{,}733{,}381 = 6.623 \times 10^{-5}$. With equal priors the priors cancel, and $P(\text{title} \mid t) = 5.764 / (5.764 + 6.623) = 0.465$. For *bridg*, $P(t \mid \text{title}) = 7{,}747 / 12{,}768{,}550 = 6.067 \times 10^{-4}$ and $P(t \mid \text{abstract}) = 42{,}576 / 153{,}733{,}381 = 2.769 \times 10^{-4}$, so $P(\text{title} \mid t) = 6.067 / (6.067 + 2.769) = 0.687$. A bridge is named in titles relatively more often than Brooklyn is: PRMS would weight the title field 0.687 for *bridg* and only 0.465 for *brooklyn*. A fixed title weight treats both terms alike, and for this query, where *Brooklyn* belongs to the name being sought, PRMS would give its title match the smaller weight.

**Problem 3 (the two reductions of FSDM).** Show that FSDM with $\lambda = (1, 0, 0)$ ranks as MLM with field weights $w^T_j$, and that FSDM with one field ranks as SDM.

*Solution.* With $\lambda = (1, 0, 0)$ the ranking function is $\sum_{i=1}^{n} \log \sum_j w^T_j P(q_i \mid \theta^j_D)$. The inner sum is MLM's mixture probability $P(q_i \mid \theta_D)$ with $\alpha_j = w^T_j$, and a sum of logarithms is the logarithm of the product, so the score is $\log \prod_i P(q_i \mid \theta_D)$, the log query likelihood under MLM. Since the logarithm is strictly increasing, the two rank every pair of documents the same way. With $F = 1$, the constraint that each weight vector sums to 1 gives $w^T_1 = w^O_1 = w^U_1 = 1$. Each feature is then the logarithm of one Dirichlet-smoothed probability over the single field, the whole document: for unigrams $\log \frac{\mathit{tf}_{q_i, D} + \mu\, \mathit{cf}_{q_i}/\lvert C \rvert}{\lvert D \rvert + \mu}$, and the same with phrase and window counts for the bigram features. These are SDM's three features, and the ranking function has SDM's form with the same $\lambda$, so the rankings coincide.

**Problem 4 (nDCG@10 for one query).** For *brooklyn bridge*, the grades of BM25F's top ten are $2, 1, 2, 1, 1, 1, 0, 0, 0, 1$, and the query's ten best judged grades are $2, 2, 1, 1, 1, 1, 1, 1, 1, 1$ (it has 2 entities at grade 2 and 12 at grade 1). Compute nDCG@10.

*Solution.* DCG@10 is $\sum_{r=1}^{10} g_r / \log_2(r + 1)$:

$$\frac{2}{1} + \frac{1}{1.585} + \frac{2}{2} + \frac{1}{2.322} + \frac{1}{2.585} + \frac{1}{2.807} + \frac{1}{3.459} = 2 + 0.631 + 1 + 0.431 + 0.387 + 0.356 + 0.289 = 5.094 .$$

The ideal list gives $\frac{2}{1} + \frac{2}{1.585} + \sum_{r=3}^{10} \frac{1}{\log_2(r+1)} = 2 + 1.262 + 2.913 = 6.174$ (the terms are rounded; the total is summed before rounding). So nDCG@10 is $5.094 / 6.174 = 0.825$, the value in the article. BM25's list for the same query, with the bridge fourth, scores 0.708.

**Problem 5 (the paired t statistic).** Over the 400 test queries, the per-query differences in nDCG@10, BM25F minus tuned BM25, have mean 0.0188 and standard deviation 0.1207. Compute the standard error and $t$, and say what the t-test assumes that the randomization test does not.

*Solution.* The standard error is $0.1207 / \sqrt{400} = 0.1207 / 20 = 0.00604$, and $t = 0.0188 / 0.00604 = 3.11$ on 399 degrees of freedom; from the unrounded mean and standard deviation it is 3.12, the value in the article. The t-test treats the mean of the 400 differences as approximately normal, which with 400 queries the central limit theorem supports; the randomization test assumes only that, if the two rankers were interchangeable, each difference would be as likely to have either sign. The randomization test gives $p = 0.002$. The standard deviation is more than six times the mean: BM25F is better on 171 queries and worse on 136, so the gain is a shift of the balance over many queries, not an improvement on each.

## Which part of an entity counts depends on what the query asks

An entity can be searched like a document once its knowledge-base neighborhood is folded into a few fields, and the fields are not equally good evidence for every query. Where the query names its answer, the name carries it: on DBpedia-Entity v2's named-entity queries, BM25 on the title alone scored 0.574 against 0.550 for BM25 over title and abstract together, and BM25F, with the title as its own field at weight 12, scored 0.620. Where the query describes a class of entities, the name does not: the title alone scored 0.199 on list queries, and BM25F scored lower than BM25 there, though not significantly (0.270 against 0.290, $p = 0.077$). The models of this page differ in how far the field weights can follow the query: fixed for a collection in BM25F and MLM, set per term in PRMS, set per feature type in FSDM, trained per query category in Hasibi et al.'s baselines, and supplemented by target types, which match the kind of entity asked for rather than the query's words. Whether the categories and relations that BEIR's two-field copy leaves out would close the gap on list queries and questions was not tested here; the published five-field results, measured on a different footing, are consistent with it.

Entity descriptions fold a knowledge graph into text. [[knowledge-graph-embeddings|Knowledge Graph Embeddings]] keeps the graph and learns a vector for each entity and relation from its triples, and measures how well those vectors predict the graph's missing links. [[generative-retrieval|Generative Retrieval: The Model as the Index]] stores the index in a model's parameters, and its account of GENRE retrieves entities by generating their names. [[language-models-as-knowledge-bases|Language Models as Knowledge Bases?]] reports how many facts a pretrained model's weights can supply without any store at all.

## References

- Balog, K. (2018). *Entity-Oriented Search*. The Information Retrieval Series 39. Springer, Cham. Open access. doi:10.1007/978-3-319-93935-3.
- Balog, K., and Neumayer, R. (2012). Hierarchical target type identification for entity-oriented queries. In *Proceedings of CIKM 2012*, 2391–2394. doi:10.1145/2396761.2398648. Cited from Balog (2018).
- Dalton, J., Dietz, L., and Allan, J. (2014). Entity query feature expansion using knowledge base links. In *Proceedings of SIGIR 2014*, 365–374. doi:10.1145/2600428.2609628. Cited from Balog (2018).
- Hasibi, F., Balog, K., and Bratsberg, S. E. (2016). Exploiting entity linking in queries for entity retrieval. In *Proceedings of ICTIR 2016*, 209–218. doi:10.1145/2970398.2970406. Cited from Balog (2018).
- Hasibi, F., Balog, K., and Bratsberg, S. E. (2017). Dynamic factual summaries for entity cards. In *Proceedings of SIGIR 2017*, 773–782. doi:10.1145/3077136.3080810. Cited from Balog (2018).
- Hasibi, F., Nikolaev, F., Xiong, C., Balog, K., Bratsberg, S. E., Kotov, A., and Callan, J. (2017). DBpedia-Entity v2: A test collection for entity search. In *Proceedings of SIGIR 2017*, 1265–1268. doi:10.1145/3077136.3080751. Collection, runs and results table: https://github.com/iai-group/DBpedia-Entity (accessed 22 November 2026 and 22 December 2026). Authors' copy.
- Kim, J., Xue, X., and Croft, W. B. (2009). A probabilistic retrieval model for semistructured data. In *Advances in Information Retrieval (ECIR 2009)*, 228–239. doi:10.1007/978-3-642-00958-7_22. Cited from Balog (2018).
- Liu, X., and Fang, H. (2015). Latent entity space: A novel retrieval approach for entity-bearing queries. *Information Retrieval Journal*, 18(6), 473–503. doi:10.1007/s10791-015-9267-x.
- Meij, E., Trieschnigg, D., de Rijke, M., and Kraaij, W. (2010). Conceptual language models for domain-specific retrieval. *Information Processing & Management*, 46(4), 448–469. doi:10.1016/j.ipm.2009.09.005. Cited from Balog (2018).
- Metzler, D., and Croft, W. B. (2005). A Markov random field model for term dependencies. In *Proceedings of SIGIR 2005*, 472–479. Cited from Balog (2018).
- Neumayer, R., Balog, K., and Nørvåg, K. (2012). When simple is (more than) good enough: Effective semantic search with (almost) no semantics. In *Advances in Information Retrieval (ECIR 2012)*, 540–543. doi:10.1007/978-3-642-28997-2_59. Cited from Balog (2018).
- Ogilvie, P., and Callan, J. (2003). Combining document representations for known-item search. In *Proceedings of SIGIR 2003*, 143–150. doi:10.1145/860435.860463. Cited from Balog (2018).
- Pound, J., Mika, P., and Zaragoza, H. (2010). Ad-hoc object retrieval in the web of data. In *Proceedings of WWW 2010*, 771–780. doi:10.1145/1772690.1772769.
- Robertson, S., and Zaragoza, H. (2009). The probabilistic relevance framework: BM25 and beyond. *Foundations and Trends in Information Retrieval*, 3(4), 333–389. Cited from Balog (2018).
- Thakur, N., Reimers, N., Rücklé, A., Srivastava, A., and Gurevych, I. (2021). BEIR: A heterogeneous benchmark for zero-shot evaluation of information retrieval models. In *Proceedings of the NeurIPS 2021 Datasets and Benchmarks Track*. arXiv:2104.08663. arXiv version 4.
- Tonon, A., Demartini, G., and Cudré-Mauroux, P. (2012). Combining inverted indices and structured search for ad-hoc object retrieval. In *Proceedings of SIGIR 2012*, 125–134. doi:10.1145/2348283.2348304. Cited from Balog (2018).
- Zhiltsov, N., Kotov, A., and Nikolaev, F. (2015). Fielded sequential dependence model for ad-hoc entity retrieval in the web of data. In *Proceedings of SIGIR 2015*, 253–262. doi:10.1145/2766462.2767756. Authors' copy.
