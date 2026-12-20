---
title: Stemming and Lemmatization
summary: Reducing related word forms to one index term. Inflection and derivation; stemming compared with lemmatization on a WordNet lemmatizer; the English stemmers from Lovins through Porter, Paice/Husk and Krovetz to Snowball, told as the problems each answered; over-, under- and mis-stemming, measured for six methods on the Reuters-21578 vocabulary; what experiments from Harman (1991) to Fautsch and Savoy (2009) and a Cranfield run find about retrieval; selective, query-time and corpus-based stemming; stemming in Lucene and in this site's search; one sentence through the whole text-processing pipeline. Four worked problems.
tags: information retrieval, text processing, stemming, lemmatization, morphology
parent: text-processing-and-indexing
---

Stemming strips word endings by rule, derived forms included; lemmatization maps a word to its dictionary form with a lexicon and the word's part of speech, joining irregular forms such as *ran* and *run*. On the 28,390-word Reuters-21578 vocabulary, Porter's stemmer cuts it by 26.4 percent and leaves 11.0 percent of same-lemma pairs apart; the aggressive Lancaster stemmer leaves 10 percent apart but merges over 6,000 pairs across lemmas. In English retrieval experiments the average gain is modest and varies widely between queries, good stemmers and lemmatization doing about equally; more inflected languages gain more. On Cranfield, Porter stemming raised BM25's mean average precision from 0.282 to 0.307 ($p = 0.001$); 129 of 225 queries gained and 83 lost. Limits: the Reuters reference is a context-free lemmatizer; Cranfield is one small collection.

A search engine that matches words exactly treats *warms* and *warming* as unrelated strings. In the four Arctic sentences of [[search-engine-architecture|The Architecture of a Search Engine]], the Porter stemmer turned *warms* in the first sentence and *warming* in the second into the same term, `warm`, so the query `arctic climate warming` matched both. *Warmer*, in the sentence about European winters, stayed `warmer` and was never matched. The same stemmer reduces *operate*, *operating*, *operates*, *operation*, *operative*, *operatives* and *operational* all to `oper`, so the Boolean query `operational AND research` also matches a document that mentions *operating* and *research*; Manning, Raghavan and Schütze (2008, §2.2.4, p. 34) expect such queries to lose considerable precision. And no rule about endings connects *swimming* to *swam*, although Croft, Metzler and Strohman (2010, §4.3.4, p. 91) point out that news articles about Mark Spitz's Olympic swimming career, written after the events, are likely to say *swam*.

**Stemming** and **lemmatization** both reduce the forms of a word to one index term, a merging that Croft, Metzler and Strohman also call **conflation** (p. 91). A stemmer strips endings by rule; a lemmatizer looks the word up to find its dictionary form. Either way the merge is decided when the index is built and must be made to queries in the same way. It lets a query find documents that use another form of its words, which raises recall, and it lets the query find documents that use a related form in another sense, which lowers precision. How much of each happens depends on how aggressively the reduction is done, on the language and on the query.

This page assumes [[tokenization|Tokenization]] and [[token-normalization|Token Normalization]], which merges tokens that differ in case, accents and encoding, either by equivalence classes or by asymmetric expansion of the query, and the measures of [[precision-and-recall|Precision and Recall]]. It is the home of the distinctions between inflection and derivation and between stemming and lemmatization, of over- and under-stemming, of the history of English stemmers and of the evidence on what stemming does to retrieval. The rules of the most widely used English stemmer are set out in [[porter-stemmer|The Porter Stemmer]]. It follows Manning, Raghavan and Schütze (2008, §2.2.4, pp. 32–35, and §2.5, p. 46) and Croft, Metzler and Strohman (2010, §4.3.4, pp. 91–96, and §6.2.1, pp. 190–193), with the original papers of Lovins (1968) and Porter (1980) and Porter's (2001) account of Snowball.

## Inflection and derivation

Word forms vary in two ways, and a search engine wants to merge one kind far more often than the other.

**Inflectional morphology** changes a word's grammatical form, such as its number or tense, without changing its basic meaning or part of speech: *cat* and *cats*, *walk* and *walked*, *good* and *better*. Merging inflected forms is usually what a searcher wants, although the exact form can still matter in phrase and exact-match queries.

**Derivational morphology** forms new words, often of a different part of speech, as the suffix *-ation* makes a noun of a verb (Croft, Metzler and Strohman, 2010, §4.3.4, p. 91): *connect*, *connection*, *connective*; *organ*, *organize*, *organization*. Derived words are related, but their meanings can drift far apart. *Organization* has little to do with *organ*, and *university* little to do with *universe*. Merging derived forms helps some queries and hurts others.

Porter (1980, §1) proposed a test for when two words should become one term: merge them if there appears to be no difference between the statements "a document is about W1" and "a document is about W2". *Connection* and *connections* pass. *Relate* and *relativity*, he wrote, seem not to, "especially if the document collection is concerned with theoretical physics", and his own algorithm merges them anyway. Between the clear cases lies a continuum on which opinions vary, as they vary about relevance. The test asks what documents are about, not how the words are built, and so its answer can change with the collection. Lovins (1968, §II, p. 23) had made a related point about the application. A stemming algorithm assumes close agreement of meaning between words with the same root, an assumption that in English "represents an approximation at best", and how good an approximation depends on what the stems are for. For an online library catalogue she wanted a strong algorithm that groups more words and so returns more document references; for counting word frequencies she would keep even *neutron* apart from *neutralizer*.

So a system should merge most inflected forms and only some derived ones, and the methods below differ in how they decide which.

## Stemming and lemmatization

**Stemming** reduces words by heuristic rules, usually by stripping suffixes, without consulting a dictionary or analyzing the word's grammar. Manning, Raghavan and Schütze (2008, §2.2.4, p. 32) describe it as "a crude heuristic process that chops off the ends of words in the hope of achieving this goal correctly most of the time". The result is a **stem**, which need not be a word: *ponies* becomes `poni`, and *argued* becomes `argu`. For matching, that does no harm. Lovins (1968, §II, p. 23) observed that the exact form of a stem is not critical if it is the same whatever suffixes were removed, and Manning, Raghavan and Schütze (p. 33) that only the equivalence classes a stemmer forms matter, not the stemmed form. Stemmers usually remove derivational suffixes as well as inflectional ones.

**Lemmatization** reduces words to their dictionary form, the **lemma**, using a vocabulary and a morphological analysis of the word, and normally removes inflectional endings only (Manning, Raghavan and Schütze, 2008, §2.2.4, p. 32). Their examples: *am*, *are* and *is* all lemmatize to *be*, and *car*, *cars*, *car's* and *cars'* all lemmatize to *car*.

A lemmatizer depends on the part of speech. *Saw* is the lemma *saw* as a noun and *see* as a verb; confronted with *saw*, Manning, Raghavan and Schütze note, a stemmer might return just *s*, while a lemmatizer would try to return *see* or *saw* according to the word's use (p. 32). *Meeting* is a noun in *the meeting ran late* and a form of *meet* in *we are meeting*, and *leaves* is the plural of the noun *leaf* and a form of the verb *leave*. Resolving such cases needs the part of speech, which needs the sentence, not just the word.

A real lemmatizer shows both the power and the dependence. NLTK's interface to the WordNet lexical database takes a word and a part of speech and returns a lemma, or the word unchanged if WordNet does not know it; the Porter stemmer takes only the word.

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

The two approaches fail in opposite places, and the reason is what each consults. A stemmer consults only the word, so it works on words nobody has listed. Croft, Metzler and Strohman (2010, §4.3.4, p. 94) observe that a dictionary cannot be infinitely long and so cannot react automatically to new words, while new words tend to follow regular grammatical conventions that an algorithmic stemmer handles well; the irregular words, such as the forms of *to be*, are the oldest. The stemmer pays for its independence by knowing nothing of irregular forms or of meaning: it misses *ran* and merges *organ* with *organization*. A lemmatizer consults a lexicon and needs the part of speech, and therefore the sentence. It produces real words and joins irregular forms, but it merges inflections only, and a word missing from its lexicon passes through unchanged.

**Example (lemmatizing in place of stemming).** It is tempting to conclude that a lemmatizer is simply a better stemmer. For retrieval the evidence does not show it. Manning, Raghavan and Schütze (2008, §2.2.4, pp. 33–34) judge that full morphological analysis "produces at most very modest benefits for retrieval", and they give the reason on the `oper` example: a lemmatizer would not fix it completely, because particular inflectional forms are used in particular collocations, so a sentence with the words *operate* and *system* is not a good match for `operating AND system`. In the other direction, the WordNet lemmatizer leaves the adjective *operational* as *operational*, apart from *operate*, which a searcher for *operational* procedures may have wanted joined. The measured comparisons, reported in the section on retrieval below, find lemmatization about equal to good stemmers, and in the results of Hollink et al. (2004) poorer. Where stems are never shown to anyone, a stem that is not a word costs nothing; Croft, Metzler and Strohman (pp. 94–95) treat the word fragments of the Porter stemmer as a concern only if the stems are used in the search interface.

## English stemmers, from one list of endings to dictionaries

Five stemmers mark the main lines of development for English:

| Stemmer | Year | Approach |
|---|---|---|
| Lovins | 1968 | One pass: remove the longest ending that matches a list of 294, each with a condition on the stem left, then repair the stem's last letters with recoding rules |
| Porter | 1980 | Five steps of suffix rules, applied in sequence, each conditioned on the length of what remains |
| Paice/Husk (Lancaster) | 1990 | Iterative: rules from one table are applied repeatedly until a rule says stop or none applies; very aggressive |
| Krovetz (KStem) | 1993 | Dictionary-checked: a word found in the dictionary is left alone or handled by an exception entry; otherwise a suffix is removed and the result looked up again |
| Snowball English (Porter2) | 2001 | Porter's revised English algorithm, defined in Snowball, a small language for writing stemmers |

Read in order, each addresses a weakness that the earlier ones show; the sources say what their authors were answering only for Lovins, Porter and Snowball.

**Lovins: a catalogue and a list of endings.** The problem behind Lovins's stemmer was a library catalogue. Project Intrex at MIT was building a retrieval system over about 10,000 documents in materials science and engineering, and the words a user typed would often not match the form of the words in a catalogue entry's subject terms. Stripping both of their suffixes would let them meet, so that *computational* and *computing* would both become `comput` (Lovins, 1968, §I, p. 22). Lovins knew of three earlier attempts: an algorithm by John Tukey with four classes of endings, the iterated longest-match algorithm written at Harvard by Michael Lesk under Gerard Salton, and a three-stage algorithm by James Dolby (§III, pp. 24–25). An iterative algorithm removes one class of endings at a time and needs fewer listed endings, but the endings it removes can change which further endings may come off, which complicates its rules. Because storage for endings "was not an immediate problem", Lovins chose the other design: a single list of complete endings, scanned longest first, so that the only context a rule needs is the stem it would leave (§III, p. 24). Her published list has 294 endings, each tagged with one of 29 conditions on the remaining stem, such as a minimum length (Appendices A and B, pp. 29–30).

One list could not cope with stems whose spelling changes with the suffix. The first phase turns *absorption* into `absorpt` and *absorbing* into `absorb` (§I, p. 23). Lovins's second phase repairs the end of the stem with recoding rules, such as `rpt` to `rb`, which turns `absorpt` into `absorb` (§V, p. 26). The rules had to be ordered: if a doubled consonant is undoubled first, *admittance* and *admission* both reach `admis`; in the other order they stay apart (p. 26). Every new rule risked an accidental merge. A rule turning `end` into `ens`, meant for pairs such as *extend* and *extensive*, also turned `send` into `sens`, the stem of *sense*, until it gained the condition "except following s" (p. 26). In trial runs *magnet* and *magnesium* reached the same recoded stem, until another rule gained the condition "except following n" (§VI, p. 29). Read as a sequence, the stemmer improved by patching its own collisions one at a time (§IV, p. 25; §VI, p. 29).

**Porter: fewer rules on purpose.** Porter (1980, §1) took the opposite view: "There comes a stage in the development of a suffix stripping program," he wrote, "where the addition of more rules to increase the performance in one area of the vocabulary causes an equal degradation of performance elsewhere." His program was small, under 400 lines of BCPL, and it ignored on purpose the cases in which a root changes its spelling with a suffix, as in *deceive* and *deception*, because they occur "much more rarely in real vocabularies than one might at first suppose" (§1). The one test the paper reports supports the economy. On the Cranfield 200 collection, ranked by coordination matching, the new algorithm and a much more elaborate program in use at Cambridge since 1971 gave recall and precision that were "not very different", and "the earlier, more elaborate system certainly performs no better" (§1; the test was run by C. J. van Rijsbergen). Applied to a vocabulary of 10,000 words, the algorithm left 6,370 distinct stems, a reduction of about one third (§2). Its rules remove suffixes in five steps, each conditioned on the measure of the stem that would remain; [[porter-stemmer|The Porter Stemmer]] sets them out. Manning, Raghavan and Schütze (2008, §2.2.4, p. 33) call it the most common algorithm for stemming English, one that "has repeatedly been shown to be empirically very effective".

**Paice/Husk: iteration and aggression.** The Lancaster stemmer of Paice (1990), also called Paice/Husk, returned to iteration. In the NLTK implementation used on this page (version 3.10.4, `nltk.stem.lancaster`), each rule gives an ending, whether it applies only to a word not yet changed, how many letters to remove, what to append, and whether stemming should continue. Rules are applied again and again until one says stop or none applies, provided that what remains is acceptable: a stem beginning with a vowel must keep at least two letters, and one beginning with a consonant at least three, one of them a vowel or *y*. The result is the most aggressive stemmer on this page, as the Reuters counts below show.

**Krovetz: ask a dictionary.** Krovetz (1993) made the stemmer consult a dictionary. As Croft, Metzler and Strohman (2010, §4.3.4, pp. 94–95) describe it, a word found in a general English dictionary is left alone, or stemmed by a hand-made exception entry; otherwise a suffix from a list of inflectional and derivational endings is removed and the dictionary checked again, with the ending adjusted when the first guess is not a word, so that *calories* becomes *calorie*. Compared with Porter's stemmer, it has fewer false merges and more missed ones, depending on the size of the exception dictionaries, and the two are "comparable" in search evaluations. Its stems are mostly words. In their comparison on a TREC query, *marketing* is not reduced to *market*, because *marketing* is in the dictionary, and *agrochemical* becomes the fragment `agrochemic`, because it is not (p. 95).

**Snowball: an exact definition.** Twenty years after his paper, Porter (2001, §1) found the problem was no longer the rules but their copies: "The disparity between the Porter stemmer definition and many of its purported implementations is much wider than is generally realised in the IR community." He named misunderstanding of the algorithm, bugs, and "the almost irresistible urge of programmers to add improvements". A Perl script advertised as his algorithm, tested in October 2001, stemmed 14 percent of the words of a large sample vocabulary incorrectly, and researchers who used faulty versions reported "Porter stemming" in experiments that could not quite be repeated. His answer was Snowball, a small language in which a stemmer is defined exactly, with a compiler to C or Java and standard vocabularies of words and their stems to check against. The English stemmer he wrote in it, often called Porter2, is a revised algorithm, not a re-encoding of the 1980 rules (Porter, Snowball English stemmer page). Among its changes, it leaves words of two letters alone, so *as* and *is* keep their *s*; it removes a final *s* only when a vowel occurs earlier than the letter just before it, so *gas* keeps its *s* and *gaps* loses it; and it treats a few words, *news* among them, as invariant. On its sample vocabulary, the page reports, Porter and Porter2 stem slightly over 5 percent of words differently. Snowball stemmers exist for many languages; Croft, Metzler and Strohman (2010, §4.3.4, p. 96) list fourteen besides English, from French to Turkish.

**Example (the shortest stem for *operational*).** Of the three stemmers below, Lancaster, the iterative one, produces the shortest stem for *operational*: it takes the word all the way to `op`, where the other two stop at `oper`. The stems were computed with the NLTK implementations of the original Porter algorithm, the Lancaster stemmer and the Snowball English stemmer:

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

The Lancaster stemmer reduces most aggressively. Stems such as `gen` and `op` are so short that many unrelated words reach them. The Snowball rules described above account for its differences on *was* and *news*, the forms the original algorithm reduces to `wa` and `new`. None of the three handles an irregular form such as *corpora*, which only a lemmatizer with a dictionary maps to *corpus*.

## Over-stemming, under-stemming and mis-stemming

Every stemmer in these tables makes mistakes, and even the simplest makes both kinds. Croft, Metzler and Strohman (2010, §4.3.4, p. 92) take a stemmer that treats every word ending in *s* as a plural. It cannot see that *century* and *centuries* are related, and it relates *I* to *is*. They call the first kind of error a false negative and the second a false positive, and observe that a stemmer that handles more suffixes finds more relationships, lowering its false negative rate, while its false positive rate "generally increases".

**Over-stemming** merges words that should be kept apart. The Porter stemmer maps *university* and *universe* to `univers`, *general* and *generous* to `gener`, *organization* and *organ* to `organ`, and *news* and *new* to `new`. Each merged pair lets queries about one retrieve documents about the other. Croft, Metzler and Strohman's table of errors made by the original Porter stemmer lists, among others, *organization*/*organ*, *university*/*universe* and *execute*/*executive* as false positives (Table 4.7, p. 93).

**Under-stemming** fails to merge words that belong together. The Porter stemmer leaves *warmer* separate from *warm*, as the Arctic sentences showed. It also leaves irregular forms such as *ran* and *run*, or *better* and *good*, unconnected. The same table lists *european*/*europe* and *matrices*/*matrix* as false negatives.

Porter (2001, §3) separates a third error from over-stemming. **Mis-stemming** takes off something that looks like an ending but is part of the stem: *-ly* may come off *cheaply* but not *reply*, which would otherwise join *rep*. Over-stemming, in his sense, takes off a true ending and so merges words of different meaning. *Provable* and *probable* are built exactly alike, both from Latin *probare*, but *provable* means "able to be proved" and *probable* does not mean "able to be probed"; removing *-able* is right for the first and over-stemming for the second. A dictionary helps against both, he notes, but over-stemming depends on meaning, and meaning changes: when *relativity* meant only "the condition of being relative to", merging it with *relative* was acceptable, and since Einstein it is over-stemming.

Reducing one error increases the other. A stemmer conservative enough to keep *university* and *universe* apart will also miss some legitimate merges, and no setting eliminates both. Paice (1994) proposed measuring stemmers against groups of words judged in advance to belong together, which yields indices of a stemmer's performance and of its weight, rather than only by retrieval scores, which give little guidance for improving a stemmer.

### Measuring conflation on Reuters

The size of each error in practice can be measured by running several methods over the same vocabulary. The vocabulary here is every alphabetic word of two or more letters in the 10,788 stories of Reuters-21578, lowercased: 28,390 distinct words, which occur 1,261,020 times. Besides the stemmers in the tables above, the comparison includes two more methods. One is Harman's **S stemmer**, which removes only plural endings, by three rules tried in order: *-ies* becomes *-y*, *-es* becomes *-e*, and a final *-s* is dropped, each with a few exceptions. The other is the WordNet lemmatizer applied without context, trying the noun, verb and adjective readings in turn and taking the first that changes the word.

| Method | Distinct terms | Reduction | Classes of two or more words | Largest class |
|---|---|---|---|---|
| None | 28,390 | | | |
| S stemmer | 25,493 | 10.2% | 2,894 | 3 words |
| WordNet lemmatizer | 22,763 | 19.8% | 3,498 | 8 words (*be*) |
| Porter | 20,906 | 26.4% | 3,979 | 13 words (`oper`) |
| Snowball English | 20,868 | 26.5% | 3,927 | 14 words (`oper`) |
| Lancaster | 18,054 | 36.4% | 3,949 | 36 words (`fin`) |

Porter's 26.4 percent on Reuters is smaller than the third he reported for his own 10,000-word vocabulary, which was not Reuters; the two vocabularies differ, so the comparison says only that the size of the reduction depends on the vocabulary.

The classes themselves show what the numbers mean. These are the Reuters words, among those occurring at least three times, that each stemmer puts in the same class as a probe word:

| Probe | Porter | Snowball | Lancaster |
|---|---|---|---|
| general | general, generally, generate, generated, generates, generating, generation, generic, generous | general, generale, generally | the Porter class plus gen, gene, generale, generalised |
| operational | oper, operable, operate, operated, operates, operating, operation, operational, operations, operative, operator, operators | the same | the same plus op, ope, open, opened, opening, openness, opens, operatorship, operatorships |
| news | new, news | news | new, newly, news |
| ran | ran | ran | ran |

Snowball's revised rules split *general* from *generate* and *generous*, which Porter's merge. Lancaster adds *open* to the class of *operate*, an error no query would want. And no stemmer connects *ran* to *run*, which the lemmatizer does.

To count both kinds of error, the lemmatizer's output can serve as a rough reference, in the spirit of Paice's word groups (the comparison with his method is this page's). Two words are a **same-lemma pair** if the lemmatizer maps them to the same lemma, as with *policy* and *policies* or *is* and *are*. Among the 8,135 Reuters words that occur at least five times and appear in WordNet, there are 3,766 such pairs. For each stemmer two quantities are counted: the share of same-lemma pairs that it leaves in different classes, an under-merging rate, and the number of pairs it merges although their lemmas differ. The second count mixes real over-stemming (*general* and *generous*) with derivational merges that are often wanted (*operate* and *operation*), so it measures aggressiveness rather than error.

**Example (more merging, little gain).** Lancaster merges far more than Porter, and it does not leave far fewer same-lemma pairs apart. It leaves 10 percent apart against Porter's 11 percent, and pays for that point with thousands of extra merges. The figure shows the whole trade-off:

{{figure: stemmer-tradeoff.svg | For each method, the share of same-lemma word pairs it leaves apart (vertical axis) against the number of pairs it merges across different lemmas (horizontal axis), on the Reuters vocabulary. Notice how the curve flattens: the S stemmer merges almost nothing extra but leaves 71 percent of inflected pairs apart, Porter and Snowball leave about 11 percent apart while merging about 2,000 cross-lemma pairs, and Lancaster leaves slightly fewer apart, 10 percent, at the cost of over 6,000 extra merges.}}

Moving from the S stemmer to Porter cuts the under-merging rate from 70.7 percent to 11.0 percent, for about 1,920 additional merges. Snowball sits beside Porter, leaving 404 pairs apart (10.7 percent) and merging 2,096. Moving on to Lancaster gains less than one percentage point for more than 4,000 further merges. The pairs that every stemmer leaves apart are the irregular ones. They are led by forms of *be* and *have*, and pairs such as *rise* and *rose*, which only a lemmatizer can join.

All numbers in this section come from `tools/experiments/textproc/stemming.py`, run with NLTK 3.10.4. The S stemmer follows the rules as Harman lists them in a later report, applying them only to words of three or more letters (Harman, 1992, §2.4, table 3).

## What stemming does to retrieval

Conflation counts measure what a stemmer merges, not whether searches improve. "The idea of stemming," Porter (2001, §2) writes, "is to improve IR performance generally by bringing under one heading variant forms of a word which share a common meaning", and he credits Harman (1991) with the first compelling evidence that it may not. For English, the evidence since then says that stemming helps somewhat on average and that the average hides large changes, in both directions, on individual queries.

**Harman (1991).** Harman tested three general-purpose suffixing algorithms, the S stemmer, Lovins's and Porter's (Harman, 1992, §2.4; Fautsch and Savoy, 2009, Related work), on the Cranfield 1400, Medlars and CACM test collections, and found no significant improvement in performance for any of them. A failure analysis suggested three changes to ranking: weighting term variants differently, and stemming selectively according to the length of the query or the importance of the term. None improved performance (abstract). Fautsch and Savoy (2009, Related work) report from her query-by-query analysis that the queries improved by stemming were nearly balanced by those it degraded.

**Later work.** Porter (2001, §2) reports that Lennon and colleagues (1981) found no appreciable difference between stemmers run on the same collection, and that Krovetz (1995) found "significant, although sometimes small, improvements across a range of test collections", with the degree of improvement varying considerably between collections. Hull (1996) argued that average figures must be checked with careful statistical analysis and query-by-query study, and used stemming as his case (abstract). As Fautsch and Savoy (2009, Related work) summarize this work, studies such as Hull's, with a single tf-idf ranking model, found modest improvements of 1 to 3 percent; in Hull's, every stemmer was significantly better than none and the S stemmer less effective than Lovins's or Porter's.

**With newer ranking models.** Fautsch and Savoy (2009) repeated the comparison on the English CLEF collections (169,477 newspaper articles from 1994 and 1995) with 284 queries and five ranking models, among them Okapi BM25. Stemming improved mean average precision significantly, by around 7 percent (abstract). Porter's stemmer, the stemmer of the SMART system, the S stemmer and a morphological analyzer returning lemmas performed alike, with no significant differences among them; Lovins's stemmer was not significantly better than no stemming, which the authors attribute, "in our opinion", to its removing too many letters (Conclusion). Single queries show why averages mislead. With one of their models and the SMART stemmer, *Barings*, in a query about the bankruptcy of Barings, was stemmed to `bare`, and the average precision fell from 0.7652 to 0.0082; in a query about a whale reserve, *Antarctic* became `antarct` and matched *Antarctica* in the one relevant document, and average precision rose from 0.0286 to 1.0 (Differences between stemming and nonstemming approaches).

The two textbooks summarize the English evidence with different emphasis. Manning, Raghavan and Schütze (2008, §2.2.4, p. 34) judge that stemming or lemmatization "tends not to improve English information retrieval performance in aggregate", or not by very much: "While it helps a lot for some queries, it equally hurts performance a lot for others." Croft, Metzler and Strohman (2010, §4.3.4, pp. 92 and 96) call the improvement "small but noticeable", from less than 5 percent on average for large collections to about 10 percent for small, domain-specific ones. The measurements above fit both readings: a real but small average gain, made of large changes in both directions.

**Other languages.** The gain is clearer where words take more forms. Croft, Metzler and Strohman (2010, §4.3.4, p. 96) report that an Arabic search engine with high-quality stemming can be more than 50 percent more effective on average than one without, since highly inflectional languages have many word variants; reducing Arabic words all the way to their roots would not work, because there are fewer than 2,000 roots, and the stemmer must instead handle a broad range of prefixes and suffixes. Manning, Raghavan and Schütze (2008, §2.5, p. 46) report the results of Hollink et al. (2004) across eight European languages, as percent changes in mean average precision over a baseline: stemming gained 30 percent for Finnish and 10 percent for Spanish, but for most languages, English included, 0 to 5 percent, and a lemmatizer did worse still. For German, Braschler and Ripplinger (2004) find stemming beneficial even with a simple approach, and carefully designed splitting of compound words a further large gain (abstract); [[tokenization|Tokenization]] reports their measurements.

### Measured on Cranfield

The site's own evaluation scripts contain one direct measurement. They run the same ranking function over the 1,400 abstracts and 225 queries of the Cranfield collection with and without the original Porter stemmer, both with Lucene's 33-word stop list ([[test-collections|Test Collections]] describes the collection). Effectiveness is [[mean-average-precision|mean average precision]] (MAP), the mean over queries of a score between 0 and 1 that rewards ranking relevant documents early.

| Ranking function | MAP, stemmed | MAP, unstemmed | Difference |
|---|---|---|---|
| [[okapi-bm25|BM25]] ($k_1 = 1.2$, $b = 0.75$) | 0.307 | 0.282 | +0.024 |
| TF-IDF | 0.294 | 0.274 | +0.020 |
| Query likelihood, Dirichlet smoothing | 0.277 | 0.255 | +0.022 |

(MAP rounded to three decimals; the differences are computed before rounding.) Stemming helps under all three ranking functions, by 0.020 to 0.024 in MAP. For BM25 that is a relative gain of 8.6 percent.

The per-query picture matches the studies above. Of the 225 queries under BM25, 129 gain from stemming, 83 lose and 13 are unchanged. The largest single gain in average precision is 0.716 and the largest loss is 0.453, both many times the mean difference of 0.024. The differences have a standard deviation of 0.109 across queries. A paired t-test gives $p = 0.001$ and a 95 percent confidence interval for the mean difference of 0.010 to 0.039, so on this collection the average gain is unlikely to be an accident of the queries. [[significance-testing|Comparing Systems with Significance Tests]] works that test in full and shows the per-query differences.

Harman's tests used the same Cranfield 1400 collection and found no significant improvement, while this run finds one. The two are not directly comparable: Harman ranked with the methods of her time, which this page does not reproduce, and the run here uses BM25. The size of the gain, 8.6 percent, is close to the roughly 7 percent Fautsch and Savoy found across five ranking models on a different collection (the comparison is this page's). These are measurements on one small collection of short abstracts in one technical field, and they do not settle the question for other collections. The numbers are the saved outputs of `tools/experiments/cranfield/significance.py` and `pooling.py`, which the script for this article reads and checks; no new experiment was run for this section.

## Stemming selectively: by query, at query time, by corpus

If stemming helps some queries and hurts others, the obvious remedy is to stem only where it helps, and several attempts have tried to say where that is.

**By query.** Harman's (1991) attempts to stem selectively, according to query length or term importance, did not improve performance (abstract). Harman (1992, §2.4, p. 7) reports a pragmatic rule from the Okapi project's work on online catalogs (Walker and Jones, 1987): always use a weak stemmer, which removes plurals, *-ed* and *-ing*, because it seldom hurt performance and gave significant improvement, and use a strong stemmer, a variant of Porter's, only when nothing matches, because it lowered precision on some queries. Her own recommendation for online systems was to stem automatically but let a user mark a term not to be stemmed and resubmit the query.

**At query time.** A system that stems at indexing time has decided for every future query. Croft, Metzler and Strohman (2010, §6.2.1, pp. 190–191) give the case: the query *fish village* should give very different results from *fishing village*, but many stemmers reduce *fishing* to *fish*. If the documents are indexed unstemmed, the system can decide at query time whether to stem *fishing*, for example not inside a quoted phrase. The query is then expanded with the word's variants, joined by a synonym operator, rather than reduced to a stem, since the documents hold no stems. Alternatively, documents can be indexed under both their words and their stems, which makes queries faster at the cost of a larger index (§6.2.1, p. 191; §4.3.4, p. 95). This is the asymmetric approach of [[token-normalization|Token Normalization]], and a narrow case of [[query-expansion|Query Expansion]].

**By corpus.** Expansion makes the size of a stem class matter, and stem classes can be large and wrong. Croft, Metzler and Strohman (2010, §6.2.1, pp. 191–192) show a class formed by the Porter stemmer on TREC news, with the stem `polic`, that holds 22 words, among them *police*, *policy* and *policies*: words about police and words about policy should not be in one class, and adding 22 words to a short query also slows it down. Corpus-based stemming, for which they refer to Xu and Croft (1998), tests each class against the collection. For every pair of words in a class it counts how often the two occur in the same text window of typically 50 to 100 words, computes an association such as Dice's coefficient, $2 n_{ab}/(n_a + n_b)$, where $n_a$ and $n_b$ count the windows containing each word and $n_{ab}$ those containing both, and keeps an edge between words whose association exceeds a threshold. The connected components of that graph are the new classes. On TREC data the `polic` class splits into *policies* and *policy* on one side and *police*, *policed* and *policing* on the other, and Croft, Metzler and Strohman report that the technique "produces good ranking effectiveness with a moderate level of query expansion" (p. 192). The 1980 algorithm as defined, and every Porter implementation this page uses, keeps *policy* (`polici`) apart from *police* (`polic`); the class above is the one Croft, Metzler and Strohman report from their implementation, and their Table 4.7 lists the same pair. Their method does not separate *fish* from *fishing*, which co-occur in documents; that decision depends on the other words of the query, and they suggest that query logs, where *fish* is unlikely to occur with *village*, might supply it (pp. 192–193). The same method works when the initial classes are crude: grouping words that share their first three letters gives classes far larger than a stemmer's, the co-occurrence analysis reduces them to similar sizes, and retrieval experiments find typically little difference in effectiveness between the result and an algorithmic stemmer (p. 193).

## Stemming in working systems

Search libraries offer the stemmers of this page as interchangeable parts. In the Lucene library, the analyzer for English is built from the standard tokenizer, a filter that removes possessives, lowercasing, a stop filter and the Porter stemmer (`EnglishAnalyzer`); the same package provides a stemmer after Krovetz (1993) and a minimal English stemmer, and another provides Lucene's modified versions of the Snowball stemmers. A filter can also keep the original term beside the stemmed one, the index-both arrangement above (Apache Software Foundation, Lucene 10 documentation).

This site's own search stems with Porter's 1980 algorithm as the paper defines it (`app/porter.py`), with one departure that Porter's own C implementation also makes: words of one or two letters are left unchanged, so that *s* does not stem to nothing and *es* does not become the *e* of *e.g.* (`stem` in `app/search.py`). The same function stems the document terms when the index is built and each query word when a query is parsed, so the two always meet. It does not lemmatize, and it stems at indexing time, so *fishing* and *fish* always match each other. [[how-this-search-works|How This Search Works]] describes the rest of the engine.

Neural retrieval models usually do not stem. They see text through [[tokenization|subword tokens]], so any relation between *running* and *ran* must be learned from data rather than given by a rule, and nothing guarantees that every related form is matched. [[dense-passage-retrieval|Dense Passage Retrieval]] runs such a retriever against BM25 on the same Cranfield collection as the measurement above, and [[hybrid-retrieval|Hybrid Retrieval]] measures how far the two rankers' lists differ there and what fusing them gains.

The evidence gives no reason to prefer an aggressive stemmer for English. In Fautsch and Savoy's comparison, Porter's stemmer, the S stemmer and lemmatization performed alike and Lovins's did worse, and the authors recommend the S stemmer for English because users understand its merges more easily than an aggressive stemmer's (Conclusion). Whatever is chosen, documents and queries must be analyzed consistently, most simply by applying the same function to both.

## The whole pipeline on one sentence

Stemming is the last stage that changes index terms, so one sentence can now be followed through all of them, from its bytes to its index terms. The sentence is

> The CEO’s résumé listed “state-of-the-art” operational ﬁndings.

It was chosen to exercise each stage. It has a typographic apostrophe and curly quotation marks, two accented letters, a hyphenated phrase, the *ﬁ* ligature that PDF extraction often produces, function words, and endings for the stemmer. Each row of the table applies one stage to the output of the row before:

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

The second row is the decoding failure of [[document-delineation|From Bytes to Documents]] in a fuller form. The two bytes of each *é*, and the three bytes of each quotation mark and of the ligature, become separate wrong characters. Two bytes that Windows-1252 leaves undefined become replacement characters.

With correct decoding, each later stage removes some distinctions:

- NFKC turns the ligature into *fi*, so that *findings* can match at all.
- The tokenizer keeps *CEO’s* whole, because it never breaks at an apostrophe between letters. That is why a separate rule must strip the possessive.
- Case folding, accent removal and the stop list take the ten tokens down to seven terms.
- The stemmer then merges *operational* with every word in its large `oper` class, the over-stemming described above.
- The lemmatizer leaves *operational* alone but turns *findings* into *finding* rather than *find*, since it is a noun.

Each of the seven final terms is what the [[inverted-index|inverted index]] records for this sentence. A query reaches the sentence only if its own words pass through the same stages to the same terms. (The rows are computed by `tools/experiments/textproc/stemming.py`.)

## Terms used on this page

- **Inflection**: a change in a word's grammatical form (number, tense) that keeps its basic meaning and part of speech.
- **Derivation**: the formation of a new word from another, often of a different part of speech.
- **Stem**: what a stemmer leaves of a word; it need not be a word.
- **Lemma**: a word's dictionary form, the result of lemmatization.
- **Conflation**: merging the forms of a word under one index term.
- **Stem class**: the set of words a stemmer maps to the same stem.
- **Over-stemming**: merging words that should be kept apart (a false positive).
- **Under-stemming**: failing to merge words that belong together (a false negative).
- **Mis-stemming**: removing what looks like an ending but is part of the stem.
- **Same-lemma pair**: two words that the WordNet lemmatizer, used without context, maps to the same lemma; this page's reference for counting under-merging.

## Worked problems

Problems 1 and 2 are exercises from section 2.2 of Manning, Raghavan and Schütze (2008), restated and solved in our own words. Problem 3 is posed on the S stemmer and problem 4 on the Reuters measurements. The script `tools/experiments/textproc/stemming.py` checks the answers to problems 1, 3 and 4.

**Problem 1 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 2.1).** Decide whether each statement is true or false. (a) In a Boolean retrieval system, stemming never lowers precision. (b) In a Boolean retrieval system, stemming never lowers recall. (c) Stemming increases the size of the vocabulary. (d) Stemming should be invoked at indexing time but not while processing a query.

*Solution.* (a) is false, (b) is true for queries without NOT and false with it, (c) is false, and (d) is false. Take three documents, d1 *the sea warms*, d2 *warming seas*, and d3 *a warm sea*, and the Porter stemmer.

(a) False. Unstemmed, the query `warm` retrieves only d3. Stemmed, it retrieves all three, because *warms* and *warming* both become `warm`. If the searcher wanted only what d3 says, two of the three results are now unwanted. The same happens between unrelated words: *university* and *universe* share the stem `univers`, so a query for one retrieves documents about the other.

(b) True for queries built with AND and OR only. If a document contains a query word, then after stemming it contains that word's stem, so every term of the query still matches wherever it matched before. A document that satisfied an AND or OR combination of the terms still satisfies it, and nothing retrieved is lost. With NOT the statement fails. The query `warm AND NOT warming` retrieves d3 without stemming. With stemming it becomes `warm AND NOT warm`, which retrieves nothing, so a document that was retrieved is lost. The statement is safe only for queries without negation.

(c) False. A stemmer maps each word to one stem, so the number of distinct stems cannot exceed the number of distinct words. On the Reuters vocabulary it falls from 28,390 to 20,906.

(d) False. The stemmer must be applied to both, or to neither. After stemming, the index holds `warm` and no entry for *warming*, so the unstemmed query `warming` retrieves nothing, where before stemming it retrieved d2. The alternative that stems neither side is the query-time expansion described above.

**Problem 2 (adapted from Manning, Raghavan and Schütze, 2008, Exercise 2.3).** The Porter stemmer reduces each of these pairs to one stem: *abandon*/*abandonment*, *absorbency*/*absorbent*, *marketing*/*markets*, *university*/*universe*, *volume*/*volumes*. Which pairs should not be merged, and why?

*Solution.* Apply Porter's (1980) test: merge two words if "a document is about W1" and "a document is about W2" say the same thing. *Volume* and *volumes* are inflections of one noun and pass in any collection. *Abandon* and *abandonment*, and *absorbency* and *absorbent*, are derivations that keep their meaning; a document about the absorbency of a material is about absorbent materials, so they pass too, though less certainly. *University* and *universe* fail: a document about a university is not about the universe, and the shared Latin root does not make them substitutes. *Marketing* and *markets* are the doubtful pair. A document about marketing, the promotion of products, need not be about markets, the places or systems of exchange, so in general text the merge fails the test; whether it fails in a given collection is the kind of question a corpus-based check of co-occurrence answers. The Krovetz stemmer avoids the merge altogether, because *marketing* is a dictionary word (Croft, Metzler and Strohman, 2010, §4.3.4, p. 95). So *university* and *universe* should never be merged, *marketing* and *markets* not in general text, and the other three pairs may be.

**Problem 3.** Apply the S stemmer, as stated on this page, to *policies*, *houses*, *news*, *circus*, *glass*, *series* and *goes*. The rules, tried in order, are: *-ies* becomes *-y* unless the word ends in *-eies* or *-aies*; *-es* becomes *-e* unless it ends in *-aes*, *-ees* or *-oes*; a final *-s* is dropped unless the word ends in *-us* or *-ss*. Only the first rule that applies is used.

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

**Problem 4.** Using the counts of the Reuters comparison, 3,766 same-lemma pairs in all, find how many more same-lemma pairs Porter joins than the S stemmer and how many more Lancaster joins than Porter, and the cost of each step in pairs merged across lemmas.

*Solution.* Porter joins 2,246 more pairs than the S stemmer for 1,918 more cross-lemma merges; Lancaster joins 28 more than Porter for 4,210 more. The script's counts are:

| Method | Same-lemma pairs left apart | Pairs merged across lemmas |
|---|---|---|
| S stemmer | 2,662 (70.7%) | 45 |
| Porter | 416 (11.0%) | 1,963 |
| Lancaster | 388 (10.3%) | 6,173 |

From the S stemmer to Porter: $2{,}662 - 416 = 2{,}246$ more pairs joined, for $1{,}963 - 45 = 1{,}918$ more cross-lemma merges, about 1.17 wanted pairs per extra merge. From Porter to Lancaster: $416 - 388 = 28$ more pairs joined, for $6{,}173 - 1{,}963 = 4{,}210$ more cross-lemma merges, about 150 extra merges per wanted pair. This is the flattening of the curve in the figure, in numbers. The second count includes derivational merges that are often wanted, so the ratios measure aggressiveness and overstate the cost in errors.

## Whether two forms are one term depends on how they are used

The question underneath every case on this page was not how two words are built but how they are used. Porter's test asks whether two words say the same thing about a document. Lovins's strong and weak stemmers differed by application, not by morphology. *Operate* and *operating system* part because of a collocation, *saw* needs its sentence, *relativity* changed its meaning under a stable spelling, *police* and *policy* separate because they keep different company in a collection, and *fishing* should be stemmed in one query and not in another. Manning, Raghavan and Schütze (2008, §2.2.4, p. 34) draw the conclusion for English: "Getting better value from term normalization depends more on pragmatic issues of word use than on formal issues of linguistic morphology." Connecting that sentence to the other cases is this page's reading. Rules about endings and lexicons of forms are approximations to it, which is why the selective, query-time and corpus-based methods all bring in evidence of use: the query, its other words, or the collection. That is also why rules about endings buy little past Porter's on Reuters, and why the retrieval gain is small on average but large in both directions on single queries.

[[porter-stemmer|The Porter Stemmer]] sets out the rules by which the algorithm strips *warming* to `warm` and leaves *warmer* whole, and measures on Reuters that it is not idempotent and that NLTK's default mode disagrees with the original algorithm on 590 words, so an index must record which version built it. [[spelling-correction|Spelling Correction and Phonetic Matching]] turns to query words that no normalization makes match, because they are not in the dictionary at all. [[query-expansion|Query Expansion]] widens a query beyond word forms to related words, and [[significance-testing|Comparing Systems with Significance Tests]] works through the paired tests behind the Cranfield comparison.

## References

- Apache Software Foundation. *Apache Lucene* 10.0 analysis documentation: classes `EnglishAnalyzer`, `KStemFilter` and `EnglishMinimalStemFilter` in package `org.apache.lucene.analysis.en`, and package `org.apache.lucene.analysis.snowball`. https://lucene.apache.org/core/ Accessed 20 December 2026.
- Braschler, M., and Ripplinger, B. (2004). How effective is stemming and decompounding for German text retrieval? *Information Retrieval*, 7(3–4), 291–316.
- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, §4.3.4 (pp. 91–96), §6.2.1 (pp. 190–193) and the References and Further Reading of chapters 4 and 6. Addison-Wesley. Authors' PDF edition.
- Fautsch, C., and Savoy, J. (2009). Algorithmic stemmers or morphological analysis? An evaluation. *Journal of the American Society for Information Science and Technology*, 60(12), 1616–1624. Authors' manuscript; locations are its section headings.
- Harman, D. (1991). How effective is suffixing? *Journal of the American Society for Information Science*, 42(1), 7–15. Abstract only.
- Harman, D. (1992). Automatic indexing. NIST Interagency Report 4873, §2.4 and table 3, "An 'S' stemmer". National Institute of Standards and Technology.
- Hollink, V., Kamps, J., Monz, C., and de Rijke, M. (2004). Monolingual document retrieval for European languages. *Information Retrieval*, 7(1), 33–52. Cited from Manning, Raghavan and Schütze (2008).
- Hull, D. A. (1996). Stemming algorithms: A case study for detailed evaluation. *Journal of the American Society for Information Science*, 47(1), 70–84. Abstract only.
- Krovetz, R. (1993). Viewing morphology as an inference process. In *Proceedings of SIGIR 1993*, 191–202. Cited from Croft, Metzler and Strohman (2010).
- Krovetz, R. (1995). *Word sense disambiguation for large text databases*. PhD thesis, University of Massachusetts Amherst. Cited from Porter (2001).
- Lennon, M., Pierce, D. S., Tarry, B. D., and Willett, P. (1981). An evaluation of some conflation algorithms for information retrieval. *Journal of Information Science*, 3, 177–183. Cited from Porter (2001).
- Lovins, J. B. (1968). Development of a stemming algorithm. *Mechanical Translation and Computational Linguistics*, 11(1–2), 22–31.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §2.2.4 (pp. 32–35, including the exercises of §2.2) and §2.5 (p. 46). Cambridge University Press. Online edition (2009); page and exercise numbers follow it.
- NLTK Project. NLTK 3.10.4: modules `nltk.stem.lancaster`, `nltk.stem.porter`, `nltk.stem.snowball` and `nltk.stem.wordnet`. https://www.nltk.org/
- Paice, C. D. (1990). Another stemmer. *SIGIR Forum*, 24(3), 56–61. Cited from Manning, Raghavan and Schütze (2008); the description on this page follows NLTK's implementation.
- Paice, C. D. (1994). An evaluation method for stemming algorithms. In *Proceedings of SIGIR 1994*, 42–50. Abstract only.
- Porter, M. F. (1980). An algorithm for suffix stripping. *Program*, 14(3), 130–137. Author's plain-text reprint at tartarus.org; locations are its section numbers.
- Porter, M. F. (2001). Snowball: A language for stemming algorithms. https://snowballstem.org/texts/introduction.html Accessed 20 December 2026.
- Porter, M. F. The English (Porter2) stemming algorithm. https://snowballstem.org/algorithms/english/stemmer.html Accessed 20 December 2026.
- Walker, S., and Jones, R. M. (1987). *Improving subject retrieval in online catalogues*. British Library Research Paper 24. Cited from Harman (1992).
- Xu, J., and Croft, W. B. (1998). Corpus-based stemming using cooccurrence of word variants. *ACM Transactions on Information Systems*, 16(1), 61–81. Cited from Croft, Metzler and Strohman (2010).
