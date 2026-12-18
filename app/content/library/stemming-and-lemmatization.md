---
title: Stemming and Lemmatization
summary: Reducing related word forms to a common index term. Inflection and derivation, stemming compared with lemmatization, the Lovins, Porter, Paice/Husk, Krovetz, and Snowball stemmers, typical errors, and what experiments show about the effect on retrieval.
tags: information retrieval, text processing, stemming, lemmatization, morphology
parent: text-processing-and-indexing
---

Stemming strips suffixes by rule, derived forms included. Lemmatization maps a word to its dictionary form using a lexicon and the word's part of speech, so it joins irregular forms such as *ran* and *run*. Both trade precision for recall. On the 28,390-word Reuters-21578 vocabulary, Porter's stemmer cuts the vocabulary by 26.4 percent and leaves 11.0 percent of same-lemma pairs apart; the aggressive Lancaster stemmer leaves 10 percent apart at the cost of over 6,000 merges across lemmas. For English, experiments find the retrieval gain modest and highly variable between queries; it is clearer for languages with richer morphology. On Cranfield, Porter stemming raised BM25's mean average precision from 0.282 to 0.307 ($p = 0.001$), with 129 of 225 queries gaining and 83 losing.

In the [[search-engine-architecture|architecture article]], the Porter stemmer turned *warms* in the first Arctic sentence and *warming* in the second into the same term, `warm`. The query `arctic climate warming` could therefore match both. But *warmer*, in the sentence about European winters, stayed `warmer`, and the same stemmer that joined *warms* to *warming* also reduces *operate*, *operating*, *operates*, *operation*, *operative*, *operatives*, and *operational* all to `oper`. A search for *operational research* will then match documents about *operating systems* that also mention *research* (Manning, Raghavan, and Schütze, 2008, §2.2.4). When does reducing words to a common form help a search, and when does it hurt?

Reducing words to a common form is mainly a recall device that can cost precision, and the cost varies with how aggressively the reduction is done. There are two main approaches. **Stemming** strips endings by rule, and **lemmatization** looks words up to find their dictionary form. The most widely used algorithm, the Porter stemmer, has [[porter-stemmer|its own article]].

Here is the route. First we separate the two kinds of variation in word forms, inflection and derivation. Then we compare stemming with lemmatization, using a real lemmatizer. Next we meet the best-known stemmers and measure their errors on the Reuters-21578 vocabulary. Finally we turn to what experiments say about retrieval, and follow one sentence through every stage of the pipeline. The article continues [[token-normalization|Token Normalization]], which merged tokens that differ in case, accents, and encoding.

## Inflection and derivation

Word forms vary in two ways.

**Inflectional morphology** changes a word's grammatical form without changing its basic meaning or part of speech: *cat* and *cats*, *walk* and *walked*, *good* and *better*. Merging inflected forms is usually what a searcher wants. The exact form can still matter in phrase and exact-match queries.

**Derivational morphology** forms new words, often of a different part of speech: *connect*, *connection*, *connective*; *organ*, *organize*, *organization*. Derived words are related, but their meanings can drift far apart. *Organization* has little to do with *organ*, and *university* little to do with *universe*. Merging derived forms helps some queries and hurts others.

So a system should merge most inflected forms and only some derived ones. The two approaches differ in how they decide.

## Stemming and lemmatization

**Stemming** reduces words by heuristic rules, usually by stripping suffixes, without consulting a dictionary or analyzing the word's grammar. The result is a **stem**, which need not be a word: *ponies* becomes `poni`, and *argued* becomes `argu`. Stemmers usually remove derivational suffixes as well as inflectional ones.

**Lemmatization** reduces words to their dictionary form, the **lemma**, using a vocabulary and a morphological analysis of the word. It typically handles inflection only. Manning, Raghavan, and Schütze give examples: *am*, *are*, and *is* all lemmatize to *be*, and *car*, *cars*, *car's*, and *cars'* all lemmatize to *car*.

A lemmatizer depends on the part of speech. *Saw* is the lemma *saw* as a noun and *see* as a verb. *Meeting* is a noun in *the meeting ran late* and a form of *meet* in *we are meeting*. Resolving such cases needs part-of-speech information, which requires analyzing the sentence, not just the word.

A real lemmatizer shows both the power and the dependence on part of speech. NLTK's interface to the WordNet lexical database takes a word and a part of speech and returns the lemma. The Porter stemmer takes only the word.

**Example (*are* and *ran*).** Asked for *are* as a noun, the lemmatizer returns *are* unchanged; only the verb reading gives *be*. A suffix-stripping stemmer can do nothing useful with *ran*, because no suffix separates it from *run*. The full comparison:

| Word | Lemma as noun | Lemma as verb or adjective | Porter stem |
|---|---|---|---|
| are | are | be (verb) | `ar` |
| meeting | meeting | meet (verb) | `meet` |
| better | better | good (adjective) | `better` |
| corpora | corpus | | `corpora` |
| ran | | run (verb) | `ran` |
| dying | | die (verb) | `dy` |
| saw | saw | saw (verb) | `saw` |

With the right part of speech, the lemmatizer handles exactly the irregular forms that defeat a stemmer: *are* to *be*, *better* to *good*, *corpora* to *corpus*, *ran* to *run*. With the wrong one it does nothing.

The last row shows that even the part of speech is not always enough. *Saw* as a verb can be the past tense of *see* or the present tense of *saw* (to cut wood). WordNet lists both *saw* and *see* as possible verb lemmas. NLTK's lemmatizer returns the shortest candidate without looking at the context, and of these two equally short ones it returns the first, *saw*. Only the sentence (*I saw her* or *they saw the logs*) decides.

It is tempting to conclude that a lemmatizer is simply a better stemmer. For retrieval it usually is not. The trade-offs run both ways:

- Stemmers are fast, need no dictionary, and handle unknown words. But they make errors and produce stems that are not words.
- Lemmatizers produce real words and typically make fewer conflation errors. But they need a lexicon, often need context to choose a part of speech, are usually slower, and merge fewer forms.

For retrieval, where stems never need to be shown to anyone, stemming has been the usual choice. That raises the question of which stemmer.

## The main stemmers

| Stemmer | Year | Approach |
|---|---|---|
| Lovins | 1968 | One pass: remove the longest matching ending from a list of 294, subject to conditions, then repair the stem with transformation rules |
| Porter | 1980 | Five steps of suffix rules, applied in sequence, each conditioned on the length of what remains |
| Paice/Husk (Lancaster) | 1990 | Iterative: a table of rules is applied repeatedly until no rule applies; very aggressive |
| Krovetz (KStem) | 1993 | Dictionary-based: removes inflections and some derivations only when the result is a word in the dictionary |
| Snowball English (Porter2) | 2001 | Porter's revised English stemmer, written in a language designed for stemmers, with stemmers for many other languages |

The history runs from a single pass, to a sequence of steps, to dictionaries:

- **Lovins** (1968) produced the first published stemmer. It removes the longest ending it recognizes in a single pass, then applies rules to fix spelling at the boundary, so that *absorption* and *absorbing* can both reach the same stem.
- **Porter** (1980) used a smaller set of suffixes, applied in five sequential steps, with conditions based on a measure of the stem's length. Its simplicity, published definition, and freely available code made it the standard for English.
- **Paice/Husk**, also called the Lancaster stemmer (Paice, 1990), applies rules iteratively and conflates far more aggressively.
- **Krovetz** (1993) took the opposite approach. It checks a dictionary before and after each reduction, removing an ending only if the result is a known word. That yields real words and fewer conflations.
- **Snowball** (Porter, 2001) is a small programming language for writing stemmers, in which stemmers for dozens of languages have been written. Its English stemmer, often called Porter2, is a revised algorithm, not a reimplementation of the 1980 rules.

The differences are easy to see on individual words.

**Example (the shortest stem for *operational*).** Of the three stemmers below, Lancaster, the iterative one, produces the shortest stem for *operational*: it takes the word all the way to `op`, where the other two stop at `oper`. The stems were computed with the NLTK implementations of the original Porter algorithm, the Lancaster stemmer, and the Snowball English stemmer:

| Word | Porter | Lancaster | Snowball |
|---|---|---|---|
| generalizations | `gener` | `gen` | `general` |
| organization | `organ` | `org` | `organ` |
| operational | `oper` | `op` | `oper` |
| argument | `argument` | `argu` | `argument` |
| corpora | `corpora` | `corpor` | `corpora` |
| dying | `dy` | `dying` | `die` |
| was | `wa` | `was` | `was` |
| news | `new` | `new` | `news` |

The Lancaster stemmer reduces most aggressively. Stems such as `gen` and `op` are so short that many unrelated words reach them. Snowball corrects several known faults of the original Porter algorithm, such as reducing *news* to `new` and *was* to `wa`. None of them handles irregular forms such as *corpora*, which only a lemmatizer with a dictionary can map to *corpus*.

## Errors

Every stemmer in that table makes mistakes. Stemming makes two kinds of error, which Paice (1994) proposed measuring separately:

- **Over-stemming** merges words that should be kept apart. The Porter stemmer maps *university* and *universe* to `univers`, *general* and *generous* to `gener`, *organization* and *organ* to `organ`, and *news* and *new* to `new`. Each merged pair lets queries about one retrieve documents about the other.
- **Under-stemming** fails to merge words that belong together. The Porter stemmer leaves *warmer* separate from *warm*, as the Arctic sentences showed. It also leaves irregular forms such as *ran* and *run*, or *better* and *good*, unconnected.

Reducing one error increases the other. A stemmer conservative enough to keep *university* and *universe* apart will also miss some legitimate merges. There is no setting that eliminates both.

### Measuring conflation on Reuters

The size of each error in practice can be measured by running several methods over the same vocabulary. The vocabulary here is every alphabetic word of two or more letters in Reuters-21578, lowercased: 28,390 distinct words. Besides the stemmers in the table above, the comparison includes two more methods:

- Harman's (1991) **S stemmer**, which only removes plural endings by three rules: *-ies* to *-y*, *-es* to *-e*, and a final *-s* dropped, each with a few exceptions;
- the WordNet lemmatizer applied without context, trying the noun, verb, and adjective readings in turn.

| Method | Distinct terms | Reduction | Classes of two or more words | Largest class |
|---|---|---|---|---|
| None | 28,390 | | | |
| S stemmer | 25,493 | 10.2% | 2,894 | 3 words |
| WordNet lemmatizer | 22,763 | 19.8% | 3,498 | 8 words (*be*) |
| Porter | 20,906 | 26.4% | 3,979 | 13 words (`oper`) |
| Snowball English | 20,868 | 26.5% | 3,927 | 14 words (`oper`) |
| Lancaster | 18,054 | 36.4% | 3,949 | 36 words (`fin`) |

The classes themselves show what the numbers mean. These are the Reuters words, among those occurring at least three times, that each stemmer puts in the same class as a probe word:

| Probe | Porter | Snowball | Lancaster |
|---|---|---|---|
| general | general, generally, generate, generated, generates, generating, generation, generic, generous | general, generale, generally | the Porter class plus gen, gene, generale, generalized |
| operational | oper, operable, operate, operated, operates, operating, operation, operational, operations, operative, operator, operators | the same | the same plus op, ope, open, opened, opening, openness, opens, operatorship, operatorships |
| news | new, news | news | new, newly, news |
| ran | ran | ran | ran |

Snowball's revised rules split *general* from *generate* and *generous*, which Porter's merge. Lancaster adds *open* to the class of *operate*, an error no query would want. And no stemmer connects *ran* to *run*, which the lemmatizer does.

To count both kinds of error, the lemmatizer's output can serve as a rough reference. Two words are a **same-lemma pair** if the lemmatizer maps them to the same lemma, as with *policy* and *policies* or *is* and *are*. Among the 8,135 Reuters words that occur at least five times and appear in WordNet, there are 3,766 such pairs. For each stemmer, two quantities are counted:

- the share of same-lemma pairs that it leaves in different classes, an under-merging rate;
- the number of pairs it merges although their lemmas differ.

The second count mixes real over-stemming (*general* and *generous*) with derivational merges that are often wanted (*operate* and *operation*). So it measures aggressiveness rather than error.

**Example (more merging, little gain).** Lancaster merges far more than Porter, and it does not leave far fewer same-lemma pairs apart. It leaves 10 percent apart against Porter's 11 percent, and pays for that point with thousands of extra merges. The figure shows the whole trade-off:

{{figure: stemmer-tradeoff.svg | For each method, the share of same-lemma word pairs it leaves apart (vertical axis) against the number of pairs it merges across different lemmas (horizontal axis), on the Reuters vocabulary. Notice how the curve flattens: the S stemmer merges almost nothing extra but leaves 71 percent of inflected pairs apart, Porter and Snowball leave about 11 percent apart while merging about 2,000 cross-lemma pairs, and Lancaster leaves slightly fewer apart, 10 percent, at the cost of over 6,000 extra merges.}}

Moving from the S stemmer to Porter cuts the under-merging rate from 70.7 percent to 11.0 percent, for about 1,920 additional merges. Moving on to Lancaster gains less than one percentage point for more than 4,000 further merges. The pairs that every stemmer leaves apart are the irregular ones. They are led by forms of *be* and *have*, and pairs such as *rise* and *rose*, which only a lemmatizer can join.

All numbers in this section come from `tools/experiments/textproc/stemming.py`. The S stemmer follows the rules as Harman lists them in a later report, applying them only to words of three or more letters (Harman, 1992, table 3).

## Does stemming help retrieval?

Conflation counts measure what a stemmer merges, not whether searches improve. For English, the answer from experiments is that stemming helps somewhat on average, and the average hides large variation between queries. A common belief is that stemming is a free gain in recall. The studies show a more mixed picture:

- Harman (1991) compared the Lovins, Porter, and S stemmers on three test collections (Cranfield, Medlars, and CACM). None produced a significant improvement in average effectiveness. Stemming improved some queries and harmed a comparable number of others.
- Krovetz (1993) found more consistent gains, particularly for collections of short documents, where a word is less likely to appear in more than one form.
- Hull (1996) analyzed results query by query, and found that stemming of some kind gave small but reliable improvements, that differences among reasonable stemmers were small, and that the effect depended heavily on the query.

Manning, Raghavan, and Schütze (2008, §2.2.4) summarize the evidence. Stemming increases recall and harms precision, and its overall benefit for English is modest. For languages with much more morphology, of which they name Spanish, German, and Finnish, the benefit is clearer.

That last point recurs across studies, although the size of the gain still depends on the collection and the queries. A language that expresses more grammatical information through word endings produces more forms of each word. A query in its dictionary form therefore misses more documents without stemming. Braschler and Ripplinger (2004) found clear gains from stemming German, and larger gains from splitting compounds (see [[tokenization|tokenization]]).

### Measured on Cranfield

The site's own experiments contain one direct measurement. The evaluation unit runs the same ranking function over the 1,400 abstracts and 225 queries of the Cranfield collection with and without the original Porter stemmer, both with a 33-word stop list ([[test-collections|Test Collections]] describes the collection). Effectiveness is [[mean-average-precision|mean average precision]] (MAP), the mean over queries of a score between 0 and 1 that rewards ranking relevant documents early.

| Ranking function | MAP, stemmed | MAP, unstemmed | Difference |
|---|---|---|---|
| [[okapi-bm25|BM25]] ($k_1 = 1.2$, $b = 0.75$) | 0.307 | 0.282 | +0.024 |
| TF-IDF | 0.294 | 0.274 | +0.020 |
| Query likelihood, Dirichlet smoothing | 0.277 | 0.255 | +0.022 |

(MAP rounded to three decimals; the differences are computed before rounding.) Stemming helps under all three ranking functions, by 0.020 to 0.024 in MAP. For BM25 that is a relative gain of 8.6 percent.

The per-query picture matches Harman's and Hull's. Of the 225 queries under BM25, 129 gain from stemming, 83 lose, and 13 are unchanged. The largest single gain in average precision is 0.716 and the largest loss is 0.453, both many times the mean difference of 0.024. The differences have a standard deviation of 0.109 across queries. A paired t-test gives $p = 0.001$ and a 95 percent confidence interval for the mean difference of 0.010 to 0.039, so on this collection the average gain is unlikely to be an accident of the queries. [[significance-testing|Comparing Systems with Significance Tests]] works that test in full and shows the per-query differences.

These are measurements on one small collection of short abstracts in one technical field, and they do not settle the question for other collections. They are consistent with the literature above: a modest average gain, made of many small changes and a few large ones in both directions. The numbers are the saved outputs of `tools/experiments/cranfield/significance.py` and `pooling.py`, which the script for this article reads and checks; no new experiment was run for this section.

Two refinements address over-stemming:

- **Corpus-based stemming** starts from an aggressive stemmer's equivalence classes. It splits each class according to whether its members actually co-occur in the collection. *University* and *universe*, which rarely appear in the same documents, then end up in different classes (Xu and Croft, 1998).
- **Query-time expansion** keeps unstemmed terms in the index and expands each query term to its variants, which allows different expansion rules for different queries. This is the asymmetric approach described in [[token-normalization|token normalization]].

## Current practice

What do working systems choose? Search libraries generally offer a choice. Lucene, and Elasticsearch which is built on it, provide the Porter and Snowball stemmers, a lighter stemmer based on Krovetz's, and minimal stemmers that remove only plurals (Apache Software Foundation, Lucene 10 documentation for the English and Snowball analysis packages). Light stemming, or none, is a common default where precision matters.

Neural retrieval models typically do not stem. They see text through [[tokenization|subword tokens]] and can learn from data that *running* and *ran* are related. That addresses the same problem by different means, though without a guarantee that every related form is matched. [[dense-passage-retrieval|Dense Passage Retrieval]] runs such a retriever against stemmed BM25 on the same Cranfield collection as the section above, and [[hybrid-retrieval|Hybrid Retrieval]] measures how far the two rankers' lists differ there and what fusing them gains.

For a classical inverted index over English text, a conservative stemmer such as Porter or Snowball remains a reasonable default. Documents and queries must be analyzed consistently, most simply by applying the same stemmer to both.

## The whole pipeline on one sentence

Stemming is the last stage that changes index terms, so this is the place to follow one sentence through all of them, from its bytes to its index terms. The sentence is

> The CEO’s résumé listed “state-of-the-art” operational ﬁndings.

It was chosen to exercise each stage:

- a typographic apostrophe and curly quotation marks;
- two accented letters;
- a hyphenated phrase;
- the *ﬁ* ligature that PDF extraction often produces;
- function words, and endings for the stemmer.

Each row of the table applies one stage to the output of the row before:

| Stage | Result |
|---|---|
| Bytes (UTF-8) | 73 bytes for 63 characters. The six non-ASCII characters take 2 or 3 bytes each: ’ `E2 80 99`, é `C3 A9` (twice), “ `E2 80 9C`, ” `E2 80 9D`, ﬁ `EF AC 81` |
| Decoded as Windows-1252 by mistake | The CEOâ€™s rÃ©sumÃ© listed â€œstate-of-the-artâ€� operational ï¬�ndings. |
| Decoded correctly, then NFKC | The CEO’s résumé listed “state-of-the-art” operational findings. (only the ligature changes) |
| Tokens (UAX #29) | `The` `CEO’s` `résumé` `listed` `state` `of` `the` `art` `operational` `findings` |
| Case folded | `the` `ceo’s` `résumé` `listed` `state` `of` `the` `art` `operational` `findings` |
| Diacritics and possessive removed | `the` `ceo` `resume` `listed` `state` `of` `the` `art` `operational` `findings` |
| Stop words removed (Lucene's list) | `ceo` `resume` `listed` `state` `art` `operational` `findings` |
| Porter stems | `ceo` `resum` `list` `state` `art` `oper` `find` |
| WordNet lemmas, instead of stems | `ceo` `resume` `list` `state` `art` `operational` `finding` |

The second row is the failure from the [[document-delineation|delineation article]] in a fuller form. The two bytes of each *é*, and the three bytes of each quotation mark and of the ligature, become separate wrong characters. Two bytes that Windows-1252 leaves undefined become replacement characters.

With correct decoding, each later stage removes some distinctions:

- NFKC turns the ligature into *fi*, so that *findings* can match at all.
- The tokenizer keeps *CEO’s* whole, because it never breaks at an apostrophe between letters. That is why a separate rule must strip the possessive.
- Case folding, accent removal, and the stop list take the ten tokens down to seven terms.
- The stemmer then merges *operational* with every word in its large `oper` class, the over-stemming described above.
- The lemmatizer leaves *operational* alone but turns *findings* into *finding* rather than *find*, since it is a noun.

Each of the seven final terms is what the [[inverted-index|inverted index]] records for this sentence. A query reaches the sentence only if its own words pass through the same stages to the same terms. (The rows are computed by `tools/experiments/textproc/stemming.py`.)

## Worked problems

The first problem is an exercise from the end of section 2.2 of the course text (Manning, Raghavan, and Schütze, 2008), restated and solved in our own words. The other two are posed on this article's S stemmer and on its measurements. The script `tools/experiments/textproc/stemming.py` checks every answer.

**Problem 1 (Exercise 2.1 of the course text).** Decide whether each statement is true or false. (a) In a Boolean retrieval system, stemming never lowers precision. (b) In a Boolean retrieval system, stemming never lowers recall. (c) Stemming increases the size of the vocabulary. (d) Stemming should be invoked at indexing time but not while processing a query.

*Solution.* (a) is false, (b) is true for queries without NOT and false with it, (c) is false, and (d) is false. Take three documents, d1 *the sea warms*, d2 *warming seas*, and d3 *a warm sea*, and the Porter stemmer.

(a) False. Unstemmed, the query `warm` retrieves only d3. Stemmed, it retrieves all three, because *warms* and *warming* both become `warm`. If the searcher wanted only what d3 says, two of the three results are now unwanted. The same happens between unrelated words: *university* and *universe* share the stem `univers`, so a query for one retrieves documents about the other.

(b) True for queries built with AND and OR only. If a document contains a query word, then after stemming it contains that word's stem, so every term of the query still matches wherever it matched before. A document that satisfied an AND or OR combination of the terms still satisfies it, and nothing retrieved is lost. With NOT the statement fails. The query `warm AND NOT warming` retrieves d3 without stemming. With stemming it becomes `warm AND NOT warm`, which retrieves nothing, so a document that was retrieved is lost. The statement is safe only for queries without negation.

(c) False. A stemmer maps each word to one stem, so the number of distinct stems cannot exceed the number of distinct words. On the Reuters vocabulary it falls from 28,390 to 20,906.

(d) False. The stemmer must be applied to both, or to neither. After stemming, the index holds `warm` and no entry for *warming*, so the unstemmed query `warming` retrieves nothing, where before stemming it retrieved d2. The alternative that stems neither side is the query-time expansion described above.

**Problem 2.** Apply the S stemmer, as stated in this article, to *policies*, *houses*, *news*, *circus*, *glass*, *series* and *goes*. The rules, tried in order, are: *-ies* becomes *-y* unless the word ends in *-eies* or *-aies*; *-es* becomes *-e* unless it ends in *-aes*, *-ees* or *-oes*; a final *-s* is dropped unless the word ends in *-us* or *-ss*. Only the first rule that applies is used.

*Solution.*

| Word | Rule that applies | Result |
|---|---|---|
| policies | *-ies* to *-y* | policy |
| houses | *-es* to *-e* | house |
| news | drop *-s* | new |
| circus | none: the *-us* exception blocks the third rule | circus |
| glass | none: the *-ss* exception blocks the third rule | glass |
| series | *-ies* to *-y* | sery |
| goes | the *-oes* exception blocks the second rule, so the third drops *-s* | goe |

Four of the seven are right. *News* becomes *new*, the same over-stemming error the Porter stemmer makes. *Series* becomes the non-word *sery*, which does no harm: the singular and the plural of that word are spelled alike, and both become *sery*. *Goes* becomes *goe* and so stays apart from *go*, an under-stemming error. Even a stemmer with three rules makes both kinds of error.

**Problem 3.** Using the counts of the Reuters comparison, 3,766 same-lemma pairs in all, find how many more same-lemma pairs Porter joins than the S stemmer and how many more Lancaster joins than Porter, and the cost of each step in pairs merged across lemmas.

*Solution.* Porter joins 2,246 more pairs than the S stemmer for 1,918 more cross-lemma merges; Lancaster joins 28 more than Porter for 4,210 more. The script's counts are:

| Method | Same-lemma pairs left apart | Pairs merged across lemmas |
|---|---|---|
| S stemmer | 2,662 (70.7%) | 45 |
| Porter | 416 (11.0%) | 1,963 |
| Lancaster | 388 (10.3%) | 6,173 |

From the S stemmer to Porter: $2{,}662 - 416 = 2{,}246$ more pairs joined, for $1{,}963 - 45 = 1{,}918$ more cross-lemma merges, about 1.17 wanted pairs per extra merge. From Porter to Lancaster: $416 - 388 = 28$ more pairs joined, for $6{,}173 - 1{,}963 = 4{,}210$ more cross-lemma merges, about 150 extra merges per wanted pair. This is the flattening of the curve in the figure, in numbers. The second count includes derivational merges that are often wanted, so the ratios measure aggressiveness and overstate the cost in errors.

## What we have learned

Stemming and lemmatization both merge related word forms, and both trade precision for recall. Stemmers strip suffixes by rule and merge derived forms too. Lemmatizers look words up and join the irregular forms that no rule can reach, but they need a part of speech and merge less. On the Reuters vocabulary, Porter's stemmer shrinks the vocabulary by 26.4 percent and leaves 11.0 percent of same-lemma pairs apart. More aggressive stemming buys little beyond that. Experiments find the retrieval benefit for English modest and highly variable between queries, and clearer for languages with richer morphology. On Cranfield the Porter stemmer raised BM25's mean average precision from 0.282 to 0.307, with 129 queries gaining and 83 losing.

Porter's algorithm came up again and again: it joined *warms* to *warming*, left *warmer* alone, and put *operational* in a class of thirteen words. The next article, [[porter-stemmer|The Porter Stemmer]], sets out how it decides, rule by rule, what to remove.

## References

- Apache Software Foundation. *Apache Lucene* 10 analysis documentation: packages `org.apache.lucene.analysis.en` and `org.apache.lucene.analysis.snowball`. https://lucene.apache.org/core/
- Braschler, M., and Ripplinger, B. (2004). How effective is stemming and decompounding for German text retrieval? *Information Retrieval*, 7(3–4), 291–316.
- Harman, D. (1991). How effective is suffixing? *Journal of the American Society for Information Science*, 42(1), 7–15.
- Harman, D. (1992). Automatic indexing. NIST Interagency Report 4873, table 3, "An 'S' stemmer". National Institute of Standards and Technology.
- Hull, D. A. (1996). Stemming algorithms: A case study for detailed evaluation. *Journal of the American Society for Information Science*, 47(1), 70–84.
- Krovetz, R. (1993). Viewing morphology as an inference process. In *Proceedings of SIGIR 1993*, 191–202.
- Lovins, J. B. (1968). Development of a stemming algorithm. *Mechanical Translation and Computational Linguistics*, 11(1–2), 22–31.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, section 2.2.4 and the exercises of section 2.2. Cambridge University Press.
- Paice, C. D. (1990). Another stemmer. *SIGIR Forum*, 24(3), 56–61.
- Paice, C. D. (1994). An evaluation method for stemming algorithms. In *Proceedings of SIGIR 1994*, 42–50.
- Porter, M. F. (1980). An algorithm for suffix stripping. *Program*, 14(3), 130–137.
- Porter, M. F. (2001). Snowball: A language for stemming algorithms. https://snowballstem.org/texts/introduction.html
- Xu, J., and Croft, W. B. (1998). Corpus-based stemming using cooccurrence of word variants. *ACM Transactions on Information Systems*, 16(1), 61–81.
