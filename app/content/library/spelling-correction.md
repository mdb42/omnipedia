---
title: Spelling Correction and Phonetic Matching
summary: How a search system matches query words that are misspelled, or spelled differently from the documents, against its dictionary. The two principles of nearness and frequency, traced on the typo bord; edit distance, its dynamic-programming table and a proof that the table is right, with transpositions and weights; k-gram indexes that find candidates cheaply, measured on the Reuters-21578 vocabulary; the noisy channel model, from Kernighan, Church and Gale to query logs, worked on goverment; correction in context; Soundex, from Russell's 1918 patent to the census code; and how this site's own search corrects queries. Five worked problems.
tags: information retrieval, text processing, spelling correction, edit distance
parent: text-processing-and-indexing
---

A spelling corrector chooses, among dictionary terms, the one nearest to what was typed and, among equally near terms, the most frequent. Nearness is edit distance, computed by a dynamic program in time proportional to the product of the lengths; Damerau's variant counts an adjacent swap as one edit. A bigram index with a Jaccard threshold supplies candidates. On Reuters-21578, 21 of the filter's 33 candidates for `bord` lie one edit away, and only frequency picks *board*. A noisy channel with one error rate per edit corrects *goverment* (8 occurrences) to *government* (1,730) only if that rate exceeds about 0.0046. Limits: the threshold can drop short words and swapped letters, Soundex matches names by sound but never across different first letters, and a dictionary drawn from text contains misspellings.

A query word that is not in the dictionary matches nothing. Typed against the four Arctic sentences of [[search-engine-architecture|The Architecture of a Search Engine]], the query `artic climate` loses its first word: the dictionary holds `arctic`, from d1, d2 and d4, and not `artic`. A searcher who types *retreival* against a dictionary that holds *retrieval* gets nothing for the same reason. The Reuters-21578 news stories add a harder case. The misspelling *goverment* occurs 8 times in the collection, so it *is* in the dictionary, beside *government* with 1,730 occurrences. Looking a word up is therefore not enough to decide whether it was meant. A system has to choose, quickly and from what it has stored, the word the searcher most likely intended.

**Spelling correction** is that choice. Croft, Metzler and Strohman (2010, §6.2.2, p. 193) put the share of web search queries that contain spelling errors at about 10 to 15 percent, and Cucerzan and Brill (2004, §1.1) give the same range. *Retreival* and *retrieval* differ by two letters in swapped order, and the corrector has to settle on *retrieval* without proposing *retrial* or *reversal*. Names raise a related problem. *Muller* and *Mueller*, or *Chebyshev* and *Tchebycheff*, are one name written several ways, and matching them calls for comparing how they sound rather than how they are spelled; that is **phonetic matching**.

This page assumes the dictionary and the Reuters-21578 vocabulary of [[term-statistics|Term Statistics: Zipf's Law and Heaps' Law]] and the merging of word forms in [[token-normalization|Token Normalization]], which spelling correction extends to variants that no rule anticipates. It is the home of edit distance and its dynamic program, of k-gram indexes as a source of spelling candidates, of the noisy channel model of spelling errors and of Soundex. It follows Manning, Raghavan and Schütze (2008, §§3.3–3.5) and Croft, Metzler and Strohman (2010, §6.2.2), with the original papers.

## Two principles, traced on one typo

A corrector needs two judgments, and one typo shows both. Suppose `bord` is typed and the dictionary holds six words: *board*, *bored*, *border*, *lord*, *boardroom* and *abroad*. Counting the fewest single-letter changes that turn `bord` into each word, *board* needs one (insert *a*), *bored* one (insert *e*), *lord* one (replace *b* by *l*) and *border* two (add *e* and *r*); *abroad* needs three and *boardroom* five. Three words tie at one change. In the Reuters-21578 stories *board* occurs 1,159 times, *lord* 28 times and *bored* not at all, so a corrector that breaks the tie by frequency answers *board*.

Manning, Raghavan and Schütze (2008, §3.3.1, p. 57) state the two principles that this trace follows, and that underlie most correction algorithms:

1. **Prefer the nearest alternative.** Among dictionary terms, choose those closest to what was typed, by some measure of distance between strings.
2. **Among equally near alternatives, prefer the more common one.** Their example is *grnt*, for which *grunt* and *grant* are equally plausible. "More common" can be counted in the collection or, as many web search engines do, in the queries other users have typed (p. 57). A query log reflects what people search for, and it can also hold many misspellings, as [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]] shows with Cucerzan and Brill's logs.

Taken literally, the principles give a strict order: distance first, frequency only to break ties. Frequency is already doing more than breaking ties, though. It is the only evidence on the page so far that a dictionary word is a word anyone meant, which matters as soon as the dictionary is built from real text. The noisy channel model below weighs the two judgments against each other in one probability, so that a slightly farther but much more likely word can win. A corrector may also change a word that *is* in the dictionary, since a valid word can be the wrong one; correction in context, below, handles those cases.

Counting changes by eye works for `bord` against six words. For *retreival* against *retrieval* the count already depends on what counts as one change, and for a dictionary of tens of thousands of terms it has to be computed. Both needs lead to a precise definition of distance.

## Edit distance

The **edit distance**, or **Levenshtein distance**, between two strings is the minimum number of single-character insertions, deletions and substitutions that transform one into the other (Manning, Raghavan and Schütze, 2008, §3.3.3, p. 58; they credit the notion to Levenshtein, §3.5). Brill and Moore (2000, §2) cite the paper usually given for it, Levenshtein (1966). *Cat* and *cut* are at distance 1, one substitution. *Kitten* and *sitting* are at distance 3: substitute *s* for *k*, substitute *i* for *e*, and insert *g*.

**Example (the Arctic typo).** The edit distance from `artic` to *arctic* is 1: one insertion, the missing *c*. No shorter sequence exists, since the strings differ.

The computation rests on one observation. The cheapest edit sequence for two whole strings ends with one of three possible last moves, so its cost follows from the costs for shorter prefixes, which can be computed first.

**The formal version.** The distance is computed by **dynamic programming**. Let $D[i][j]$ be the distance between the first $i$ characters of string $a$ and the first $j$ characters of string $b$. Then $D[i][0] = i$, $D[0][j] = j$, and

$$D[i][j] = \min \begin{cases} D[i-1][j] + 1 & \text{(delete } a_i\text{)} \\ D[i][j-1] + 1 & \text{(insert } b_j\text{)} \\ D[i-1][j-1] + [a_i \ne b_j] & \text{(substitute, free if equal)} \end{cases}$$

where $[a_i \ne b_j]$ is 1 if the characters differ and 0 if they are equal. In words: the distance between two prefixes is the cheapest of three ways to finish, dropping the last character of the first, adding the last character of the second, or matching the two last characters, at a cost only if they differ.

**Why the recurrence is correct.** An edit sequence may change the same position several times and in any order, so "the last operation" of a sequence is not obviously an operation on the last characters. The proof therefore goes in two steps. First, the distance equals the cost of the cheapest *alignment* of the two strings. Second, cheapest alignments obey the recurrence. The dynamic program is the one published by Wagner and Fischer (1974), who solve the problem in time proportional to the product of the two lengths (Manning, Raghavan and Schütze, 2008, §3.5).

An **alignment** of $a$ and $b$ is a sequence of columns of three kinds: a pair $(a_i, b_j)$, a character of $a$ alone $(a_i, -)$, or a character of $b$ alone $(-, b_j)$. Reading the top entries from left to right must give $a$, and reading the bottom entries must give $b$. The **cost** of an alignment is the number of its columns that are not a pair of equal characters. For *kitten* and *sitting*, this alignment has cost 3, from its first, fifth and seventh columns:

```text
k i t t e n -
s i t t i n g
```

**Lemma.** The edit distance between $a$ and $b$ is the least cost of an alignment of $a$ and $b$.

*Proof.* *The distance is at most the least cost.* An alignment of cost $c$ gives $c$ edits that turn $a$ into $b$: working through the columns from left to right, delete the character of each column $(a_i, -)$, insert the character of each column $(-, b_j)$, and substitute $b_j$ for $a_i$ in each pair of unequal characters. Pairs of equal characters need no edit.

*The least cost is at most the distance.* We show by induction on $k$ that if $k$ edits turn $a$ into $b$, then some alignment of $a$ and $b$ has cost at most $k$. For $k = 0$ the strings are equal, and pairing each character with itself costs 0. For $k \ge 1$, let the first edit turn $a$ into $a'$. The other $k - 1$ edits turn $a'$ into $b$, so by the induction hypothesis there is an alignment $A'$ of $a'$ and $b$ of cost at most $k - 1$. Change $A'$ into an alignment of $a$ and $b$ according to the first edit:

- *The edit substituted a character at position $p$.* Then $a$ and $a'$ differ only there. Replace the top entry $a'_p$ of its column by $a_p$. If the column was $(a'_p, -)$ its cost is unchanged, and if it was a pair its cost changes by at most 1.
- *The edit deleted $a_p$.* Then $a'$ is $a$ without that character. Add a column $(a_p, -)$ to $A'$ immediately before the column that holds the next character of $a$, or at the end if there is none. The top row now reads $a$, and the cost rises by 1.
- *The edit inserted a character,* which is $a'_p$. Find its column in $A'$. If the column is $(a'_p, -)$, remove it, and the cost falls by 1. If it is a pair $(a'_p, b_j)$, replace it by $(-, b_j)$, which costs 1 where the pair cost 0 or 1.

In each case the top row reads $a$, the bottom row still reads $b$, and the cost is at most $(k - 1) + 1 = k$. $\blacksquare$

**Theorem.** The table defined by $D[i][0] = i$, $D[0][j] = j$ and the recurrence above holds, in $D[i][j]$, the edit distance between $a_1 \dots a_i$ and $b_1 \dots b_j$.

*Proof.* By the lemma it is enough to show that the least alignment cost of the two prefixes, call it $C[i][j]$, satisfies the same boundary values and recurrence. An alignment of $a_1 \dots a_i$ with the empty string consists of $i$ columns $(a, -)$, so $C[i][0] = i$, and in the same way $C[0][j] = j$. Now let $i, j \ge 1$ and look at the last column of an alignment of $a_1 \dots a_i$ and $b_1 \dots b_j$. Because the rows read the strings in order, there are three cases:

- **The last column is $(a_i, -)$**, so $a_i$ is deleted. The other columns align $a_1 \dots a_{i-1}$ with all of $b_1 \dots b_j$, at a cost of at least $C[i-1][j]$, and the last column adds one.
- **The last column is $(-, b_j)$**, so $b_j$ is inserted. The other columns align $a_1 \dots a_i$ with $b_1 \dots b_{j-1}$, at a cost of at least $C[i][j-1]$, plus one.
- **The last column is the pair $(a_i, b_j)$.** The other columns align $a_1 \dots a_{i-1}$ with $b_1 \dots b_{j-1}$, at a cost of at least $C[i-1][j-1]$. The pair is free if the characters are equal and costs one substitution if not.

So every alignment costs at least the minimum of the three expressions in the recurrence. Conversely, a cheapest alignment of the shorter prefixes in any of the three cases, with the matching last column added, is an alignment of $a_1 \dots a_i$ and $b_1 \dots b_j$ with exactly that cost. Hence $C[i][j]$ is that minimum. $C$ and $D$ have the same boundary values and the same recurrence, so they are equal in every cell, by induction on $i + j$. $\blacksquare$

Each cell depends only on the cells above, to the left, and diagonally above-left. Filling the table row by row, left to right, therefore always has the needed values ready. As a check that does not use the proof, the script compares the table with a breadth-first search over single edits for every pair of strings of length up to three over a two-letter alphabet, and the two agree.

The table for *kitten*, down the rows, against *sitting*, across the columns:

| | | s | i | t | t | i | n | g |
|---|---|---|---|---|---|---|---|---|
| | 0 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| **k** | 1 | 1 | 2 | 3 | 4 | 5 | 6 | 7 |
| **i** | 2 | 2 | 1 | 2 | 3 | 4 | 5 | 6 |
| **t** | 3 | 3 | 2 | 1 | 2 | 3 | 4 | 5 |
| **t** | 4 | 4 | 3 | 2 | 1 | 2 | 3 | 4 |
| **e** | 5 | 5 | 4 | 3 | 2 | 2 | 3 | 4 |
| **n** | 6 | 6 | 5 | 4 | 3 | 3 | 2 | 3 |

The bottom-right cell gives the distance, 3. The computation fills a table of $(|a|+1)(|b|+1)$ cells, so it takes time proportional to the product of the lengths.

One cell shows the rule at work. The cell for *kitte* against *sitti* (row **e**, column for the second *i*) holds 2. Its three neighbors are 2 above (*kitt* against *sitti*), 2 to the left (*kitte* against *sitt*), and 1 diagonally (*kitt* against *sitt*). Since *e* and *i* differ, the candidates are $2 + 1$, $2 + 1$, and $1 + 1$, and the minimum is 2.

The table also records how to achieve the distance. Starting at the bottom-right cell and repeatedly stepping back to a neighbor that produced its value recovers an optimal sequence of edits, a **backtrace**. For *kitten*, the path runs along the diagonal from the top-left corner to row **n**, column *n*, and then one step right. Along the diagonal the value increases twice, at *k* against *s* and at *e* against *i*, which are the two substitutions. The final rightward step from 2 to 3 is the insertion of *g*. Spelling correction usually needs only the distance. The alignment shows a reader, or a weighted error model, which edits were made.

The tables for the typed `retreival` against *retrieval* show where plain Levenshtein distance misjudges a common slip: the swapped *e* and *i* cost two substitutions. With transpositions allowed, as described next, the same swap costs one.

{{figure: retrieval-table.svg | Edit-distance tables for the typed retreival, down the rows, against retrieval, across the columns, with the cells of an optimal path highlighted. On the left, plain Levenshtein distance: follow the path down the diagonal and notice that the value rises twice, at the two letters that are out of place, for a distance of 2. On the right, transpositions are allowed: at the dashed cell the path jumps two rows and two columns at a cost of one, for a distance of 1.}}

### Transpositions and weights

Levenshtein distance charges two edits for two swapped letters, one of the commonest slips at a keyboard. **Damerau–Levenshtein distance** also counts the transposition of two adjacent characters as a single operation. Damerau's (1964) corrector assumed that a word missing from the dictionary contained at most one error, a wrong, missing or extra letter or a single transposition, and compared the word with the dictionary under each assumption in turn. Brill and Moore (2000, §2) cite Damerau and later studies for the observation that a high percentage of misspelled words differ from the correct word by one insertion, substitution, deletion or transposition, and Croft, Metzler and Strohman (2010, §6.2.2, p. 194) report that studies have put the share of such single-character errors at 80 percent or more. Under Damerau–Levenshtein distance, `retreival` is at distance 1 from *retrieval* rather than 2. Croft, Metzler and Strohman define edit distance in this form; Manning, Raghavan and Schütze use plain Levenshtein distance. This page says which one it means wherever the two differ.

The choice changes which word wins, not only the count. In Reuters, the misspelling *recieve* occurs 4 times. Under plain Levenshtein distance the dictionary words one edit from it are *relieve* (12 occurrences) and *recieved* (1), while *receive*, with 227 occurrences, is two edits away, so a corrector that looks past the typed word itself for the nearest alternative prefers *relieve*. Counting the swap as one edit puts *receive* at distance 1 as well, where its 227 occurrences outweigh the 12 of *relieve*.

The restricted version of Damerau–Levenshtein distance needs one more case in the recurrence. When $a_{i-1} a_i = b_j b_{j-1}$, meaning the two characters are swapped, $D[i][j]$ may also be $D[i-2][j-2] + 1$. In the figure's table with transpositions, for `retreival` against *retrieval*, that case applies at row **i**, column *e*. There *ei* in the typed string is *ie* reversed, so the cell takes $D[4][4] + 1 = 0 + 1 = 1$ instead of the 2 that substitutions give.

Two versions are in use. The restricted version, also called optimal string alignment, never edits a substring more than once. It can therefore give a larger distance than the unrestricted one: *ca* and *abc* are at distance 3 under the restricted version and 2 under the unrestricted one.

**Example (*ca* and *abc*).** Two edits turn *ca* into *abc* when a transposed pair may be edited again: transpose *ca* into *ac*, then insert *b* between the two letters. The second edit changes the substring the first one produced, and the extra case of the recurrence cannot express that. The case applies only when the last two characters of one prefix are the last two of the other in reverse order, and it then steps back two rows and two columns at once, with no room for a character between the swapped pair. For *ca* against *abc* the case never applies: the adjacent pairs of *abc* are *ab* and *bc*, and neither is *ac*, the reverse of *ca*. The restricted table is therefore the plain Levenshtein table:

| | | a | b | c |
|---|---|---|---|---|
| | 0 | 1 | 2 | 3 |
| **c** | 1 | 1 | 2 | 2 |
| **a** | 2 | 1 | 2 | 3 |

Its distance is 3: for instance insert *a*, substitute *b* for *c*, and substitute *c* for *a*. The unrestricted distance of 2 is computed in the script by a dynamic program that keeps, for each character, the last row in which it occurred, and so allows a transposition across characters inserted or deleted between the pair. Lowrance and Wagner (1975) extended the string-to-string correction problem to transpositions and showed that, under certain restrictions on the costs of the operations, it can still be solved in time proportional to the product of the lengths. A breadth-first search over the four kinds of edit, also in the script, gives the same 2. On every pair of strings of length up to three over two letters, the script confirms that the unrestricted distance is at most the restricted one, which is at most the Levenshtein distance.

**Weighted edit distance** assigns different costs to different operations. Substituting a letter with one next to it on the keyboard can cost less than substituting a distant one: replacing *s* by *a*, its neighbor, costs less than replacing it by *p*. Manning, Raghavan and Schütze (2008, §3.3.3, p. 58) give this example and report that weights set by the likelihood of such substitutions are very effective in practice. A weight of this kind is a statement about which mistakes people make, and the noisy channel model below turns such statements into probabilities.

{{demo: edit-distance | Fill an edit-distance table one cell at a time. Each step shows the three neighbors the new cell is computed from (and, with transpositions allowed, the cell two rows and two columns back), and the readout gives the arithmetic. When the table is full, an optimal path is shaded. Try retreival with and without transpositions, and notice that ca and abc stay at distance 3, because the restricted transposition rule cannot help.}}

## Finding candidates with a k-gram index

Edit distance says how near two strings are, but not where to look. Computing the distance from a query term to every term of a large dictionary is, in Manning, Raghavan and Schütze's words, "inordinately expensive" (2008, §3.3.3, p. 60), so practical correctors first find a small set of plausible candidates. The simplest heuristic they describe keeps only dictionary terms that begin with the same letter as the query, in the hope that spelling errors do not occur in the first character (p. 60). Croft, Metzler and Strohman (2010, §6.2.2, p. 195) list it among several such restrictions, with words of similar length and words that sound the same, on the grounds that spelling errors rarely change the first letter or the length. Each restriction is a bet about where errors fall, and a typo in the first letter loses the first one.

A **k-gram index** makes a bet that is easier to tolerate: that a typo spoils only some of a word's short letter sequences. It maps each sequence of $k$ characters to the dictionary terms that contain it. With $k = 2$ and `$` marking the start and end of a word, the term *board* contains the bigrams `$b`, `bo`, `oa`, `ar`, `rd` and `d$`. To correct `bord`, take its bigrams, `$b`, `bo`, `or`, `rd` and `d$`, and retrieve the terms that share many of them.

A plain count of shared bigrams is not enough. *Lord* and *boardroom* each share three bigrams with `bord`, yet *boardroom* is an implausible correction; Manning, Raghavan and Schütze (2008, §3.3.4, pp. 60–61) make the same point with a rule that keeps every term sharing two of three bigrams. Long terms share many bigrams with almost anything. The **Jaccard coefficient** corrects for that by dividing the size of the intersection of the two bigram sets by the size of their union:

| Candidate | Shared bigrams | Union | Jaccard |
|---|---|---|---|
| board | `$b` `bo` `rd` `d$` | 7 | 0.571 |
| bored | `$b` `bo` `or` `d$` | 7 | 0.571 |
| border | `$b` `bo` `or` `rd` | 8 | 0.500 |
| lord | `or` `rd` `d$` | 7 | 0.429 |
| boardroom | `$b` `bo` `rd` | 12 | 0.250 |
| abroad | `d$` | 11 | 0.091 |

The first row, in full. The bigram set of `bord` has 5 members, and that of *board*, `$b`, `bo`, `oa`, `ar`, `rd`, `d$`, has 6. They share 4. The union needs no second pass over the sets, since $|A \cup B| = |A| + |B| - |A \cap B| = 5 + 6 - 4 = 7$. The coefficient is $4/7 = 0.571$. A scan of the k-gram index's postings can therefore compute every coefficient from a count of shared k-grams and the two set sizes, provided the index stores each term's number of k-grams (Manning, Raghavan and Schütze, 2008, §3.3.4, p. 61). The other rows follow the same arithmetic: $4/(5 + 6 - 4)$ for *bored*, $4/(5 + 7 - 4)$ for *border*, $3/(5 + 5 - 3)$ for *lord*, $3/(5 + 10 - 3)$ for *boardroom*, and $1/(5 + 7 - 1)$ for *abroad*. *Boardroom*'s ten bigrams put it at 0.250, against 0.429 for *lord* with the same three shared.

The filter then runs to its end in three steps:

1. **Threshold.** Terms with a coefficient of at least 0.4, say, are kept: *board*, *bored*, *border* and *lord*. *Boardroom* (0.250) and *abroad* (0.091) are dropped without any edit distance being computed.
2. **Edit distance.** Only the four survivors are compared with `bord`. *Board*, *bored* and *lord* are at distance 1, and *border* is at distance 2, so the first principle drops *border*.
3. **Frequency.** The tie among *board*, *bored* and *lord* is broken by the second principle. In Reuters-21578, *board* occurs 1,159 times and *lord* 28 times, and *bored* does not occur. The correction is *board*.

Manning, Raghavan and Schütze (2008, §3.3.4, p. 62) describe this two-stage method, k-gram candidates and then edit distance, as one "that has some empirical support", and report that Zobel and Dart (1995) found k-gram indexing very effective for finding candidates but in need of a finer technique such as edit distance to choose among them (§3.5). The threshold is a heuristic, not a guarantee. A correct term that shares few k-grams with the typo, as often happens with short words, falls below it and is never considered. The k-gram index is built once, from the dictionary, and it is small, because it indexes terms rather than documents.

The same index also answers **wildcard queries** such as `bo*d`, by intersecting the postings of the k-grams the pattern requires and then checking each candidate against the pattern itself. [[wildcard-queries|Wildcard Queries]] works that use in full, beside the permuterm index.

### On the Reuters dictionary

A dictionary built from real text is less tidy than six hand-picked words. Take the vocabulary of Reuters-21578 (Lewis, 1997): 29,187 terms from 10,788 news stories, lowercased and split into runs of letters as in [[term-statistics|Term Statistics: Zipf's Law and Heaps' Law]]. In its bigram index, 6,031 terms share at least one bigram with `bord`. Of those, 33 have a Jaccard coefficient of at least 0.4. The highest-scoring ones:

| Candidate | Jaccard | Edit distance | Collection frequency |
|---|---|---|---|
| borad | 0.571 | 1 | 1 |
| board | 0.571 | 1 | 1,159 |
| baord | 0.571 | 1 | 1 |
| ord | 0.500 | 1 | 1 |
| brd | 0.500 | 1 | 1 |
| bor | 0.500 | 1 | 17 |
| border | 0.500 | 2 | 31 |
| borden | 0.500 | 2 | 9 |
| boasrd | 0.500 | 2 | 1 |

Two of the three best candidates, *borad* and *baord*, are themselves typing errors that occur once each in the newswire. *Ord*, *brd* and *bor* are fragments and abbreviations. All five tie with *board* on distance, and so do fifteen more of the 33 survivors, among them *bond* (260 occurrences), *borg* (140), *ford* (46) and *lord* (28), which sit just below the table at a coefficient of $3/7 = 0.429$. In all, 21 survivors are one edit from `bord`. Only frequency, the second principle, separates them: *board* occurs 1,159 times, more than four times as often as its most frequent rival, *bond*, and the misspellings and fragments in the table at most 17 times each. Any dictionary built from real text contains its own misspellings, as the [[term-statistics|long tail of hapax legomena]] showed. That is why frequency, not mere membership in the dictionary, is the evidence that a word was meant.

**Example (a transposition at the threshold).** The typo `exprot` is one transposition away from *export*, which occurs 1,067 times in Reuters, and *export* passes a Jaccard threshold of 0.4 only just. The two words have seven bigrams each and share four, `$e`, `ex`, `xp` and `t$`. The coefficient is $4/(7 + 7 - 4) = 0.4$ exactly, because swapping two letters breaks three bigrams at once. With a slightly stricter threshold, *export* would never reach the edit-distance stage. Short words and transposed letters are where k-gram filters most often lose the right answer.

## The noisy channel model

The two principles rank candidates in a strict order, distance first and frequency second, and neither says how much nearness is worth against frequency. The noisy channel model answers by treating a typo as evidence about an intended word. Kernighan, Church and Gale (1990) built it into a program, `correct`, for the words that the Unix `spell` checker rejected. Their account of the problem (§5) is that `spell`'s author had concentrated on detecting errors and considered correction a bad idea while a corrector could not separate plausible candidates from implausible ones; a long list of mostly implausible candidates distracts more than it helps. Their contribution, as they put it, was "the emphasis on scoring".

Treat the typed string $q$ as the output of a noisy channel applied to an intended word $w$, and choose the $w$ that maximizes

$$P(w \mid q) \propto P(q \mid w)\, P(w).$$

The proportionality is Bayes' rule with the denominator $P(q)$ dropped, since it is the same for every candidate. The two factors are separate models:

- $P(w)$, the **language model**, measures how likely the intended word is. It is estimated from text or from query logs.
- $P(q \mid w)$, the **error model** or channel model, measures how likely the typed string is as a corruption of the intended word. It is estimated from observed pairs of errors and corrections.

In words: prefer the intended word that is both likely in itself and likely to have been mistyped as what was seen. The second principle is a crude language model, and edit distance a crude error model.

Kernighan, Church and Gale's version (§§2–3) took as candidates the dictionary words one insertion, deletion, substitution or reversal from the typo. They estimated the language model as $(\mathit{freq}(c) + 0.5)/N$ from the 1988 Associated Press newswire, with $N$ = 44 million words; the added 0.5 keeps a word that never occurs, such as *bored* in Reuters, from receiving probability zero. The error model came from four confusion matrices (for example, how often *xy* was typed as *x*), learned by starting from uniform probabilities, correcting the rejected words of a year of newswire, and re-estimating from those corrections. Judges saw 564 typos that had two candidates each. On the 329 where at least two judges chose a candidate and agreed, `correct` matched the majority in 87 percent of cases, against 80 percent without the prior, 75 percent without the channel and 52 percent for always taking the first candidate (§4). The judges themselves reached 96 to 99 percent.

The authors' hardest example shows what the model still missed. For *acress* it ranked *acres* (45 percent) above *actress* (37 percent), and the sentence around the typo, about a "stellar and versatile acress", makes *actress* nearly certain (§3). They name the remedy themselves: a prior model that uses context, such as word trigrams of the kind used in speech recognition. Later work improved the other factor as well. Brill and Moore (2000, §2) let the error model rewrite whole substrings, so that *ph* typed as *f* or *ent* as *ant* is one edit with its own probability, conditioned on its position in the word. On a 10,000-word corpus of common English spelling errors, with a dictionary of about 200,000 words and a language model that treats all words as equally likely, their best model was right first time in 95.0 percent of cases against 89.5 percent for a single-letter error model in the manner of Church and Gale, a 52 percent reduction in errors (§5.1). With a trigram language model the reduction was 74 percent (§5.2).

### A worked noisy-channel example

The model's behavior is easiest to see with deliberately simple components, applied to *goverment* in Reuters-21578:

- For the language model, take each word's share of the Reuters-21578 text, $P(w) = \mathit{cf}_w / T$, where $\mathit{cf}_w$ is the word's collection frequency and $T$ the total number of tokens.
- For the error model, assume that each edit happens independently with a small probability $\varepsilon$. Then $P(q \mid w) = \varepsilon^{d(q, w)}$, where $d$ is the edit distance, and an intended word is typed correctly, $d = 0$, with probability about 1.

Real error models are learned and give different edits different probabilities. This one has a single parameter, the typist's error rate.

*Goverment* makes a good test because it occurs 8 times in the collection and so is in the dictionary. Its main rival is *government*, with 1,730 occurrences, one edit away. The posterior odds between them are

$$\frac{P(\textit{government} \mid q)}{P(\textit{goverment} \mid q)} = \frac{\varepsilon^{1} \times 1730}{\varepsilon^{0} \times 8} = 216.25\,\varepsilon.$$

The correction wins when this exceeds 1, that is, when $\varepsilon > 1/216.25 \approx 0.0046$. In words: the corrected word must be more common than the typed one by a factor that outweighs the improbability of the one slip that would turn it into the typed string.

**Example (an error rate of one in a thousand).** If typists make an error on one edit in a thousand, $\varepsilon = 0.001$, then `goverment` is not corrected. The odds are $216.25 \times 0.001 \approx 0.22$, below 1, so the word as typed wins. Normalizing over all the dictionary terms within two edits of the query gives the probabilities for this rate and for a ten times higher one:

| Assumed error rate $\varepsilon$ | $P(\textit{government} \mid q)$ | $P(\textit{goverment} \mid q)$ | Choice |
|---|---|---|---|
| 0.01 | 0.683 | 0.316 | government |
| 0.001 | 0.178 | 0.822 | goverment |

(Probabilities rounded to three decimals; other candidates share the remaining 0.001 or less.) The same typed string is corrected under one assumption about how often people mistype and left alone under the other. The strict order of the two principles has become a threshold that can be estimated from data, by measuring how often real users mistype.

How much the crude error model costs depends on the language model beside it. Cucerzan and Brill (2004, §6, Table 2), whose language model came from query logs, found that setting all edit weights equal changed little: on 180 misspelled queries the full system agreed with annotators on 67.2 percent and the equal-weight version on 66.1 percent, while a language model of single words without word pairs fell to 41.7 percent. Croft, Metzler and Strohman (2010, §6.2.2, p. 199) add, without naming the studies, that other work found the error model more important when the language model comes only from the collection of documents, as it does here.

## Correction in context

Every method so far looks at one word at a time, so it cannot fix an error that produces a real word. In `flew form Heathrow` each word is correctly spelled, and the error is that *form* should be *from* (Manning, Raghavan and Schütze, 2008, §3.3.2, p. 58). Manning, Raghavan and Schütze (§3.3.5, p. 62) describe the simplest remedy: enumerate corrections of each query word, even a correctly spelled one, try the substitute phrases, and keep those that are common. Because the combinations multiply, they keep only the most frequent pairs of words, counted in the collection or in the query logs, and extend only those to the next word; *flew from* survives, while *fled fore* is likely to be rare.

**Example (context decides, counted on Reuters).** For the two-word query `fell form`, phrase counts in Reuters-21578 choose *fell from*. Both typed words are in the dictionary, and *form* occurs 183 times, so isolated-term correction leaves the query alone. Take as variants of each word the dictionary terms within one edit of it, counting a transposition as one edit and including the word itself. *Fell* has 18 variants and *form* has 19, which gives $18 \times 19 = 342$ candidate phrases. Counting each as a pair of adjacent words in the collection: the typed *fell form* never occurs, *fell from* occurs 15 times, and the next most frequent candidates are *well for* (8), *sell for* (6) and *fall from* (6). Only 9 of the 342 occur at all. The most frequent phrase, *fell from*, changes one word by one transposition, and it is the correction. The count of candidate phrases is the product of the variant counts, which is why longer queries need the pruning that Problem 4 below quantifies.

The noisy channel takes context through its language model. Croft, Metzler and Strohman (2010, §6.2.2, pp. 197–198) mix the probability of a word with the probability that it follows the previous word $w_p$,

$$\lambda P(w) + (1 - \lambda) P(w \mid w_p),$$

where $\lambda$ sets the weight of the two. Their example is `fish tink`: *tank* and *think* are each one edit from *tink* and both are common, but *tank* is far more likely after *fish*. The same model can suggest *course* for *curse* in `golf curse`, because the error model also gives a probability to typing the intended word correctly, and the language model can still prefer another word (p. 197).

Web search adds query logs, which hold the names and new words of current queries. Cucerzan and Brill (2004) estimated their language model from word and word-pair frequencies in query logs, refined the weights of their edit distance with statistics from the same logs (§§3–4), and corrected a query in repeated steps, each to the most probable string nearby, until nothing better was found. [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]] follows their corrector and its evaluation. In their ablation, removing the trusted dictionary cost less on misspelled queries than removing the query log (61.1 against 52.8 percent; §6). Croft, Metzler and Strohman (2010, §6.2.2, pp. 198–199) judge the query log likely to be the best source for correcting queries when one exists, the document collection otherwise, and a trusted dictionary worth using in addition wherever one is available.

## Phonetic matching and Soundex

Names are often misspelled in ways that keep their sound rather than their letters: *Smith* and *Smyth*, *Herman* and *Hermann*. Edit distance counts letters, so it judges such pairs by the wrong measure. **Phonetic algorithms** map strings to codes intended to give names that sound alike the same code.

The problem predates computers. Robert C. Russell's patent of 1918 starts from card indexes of names: many names have two or more spellings, and an alphabetical index files them in widely separated places (Russell, 1918, p. 1). His remedy grouped names by sound. The patent sorts the sounds into eight classes, numbered 1 to 8: the vowels with *y*; *b*, *f*, *p*, *v*; *c*, *g*, *k*, *q*, *s*, *x*, *z*; *d*, *t*; *l*; *m*; *n*; and *r*. It sets aside the *gh* of *Wright* as usually silent and a final *s* or *z*, and counts a run of letters from one class only once. It keeps each name's initial letter as a letter, which divides the index into twenty-six parts by initial (pp. 1–2). Russell patented a second index in 1922 (Russell, 1922). Manning, Raghavan and Schütze (2008, §3.5, p. 65) attribute the Soundex algorithm to Margaret K. Odell and Russell, from these patents.

The code in common American use, which the National Archives uses for its census indexes, shares Russell's initial letter and his idea of classes, with fewer classes and no vowels (National Archives and Records Administration, "The Soundex indexing system"):

1. Keep the first letter.
2. Replace the remaining letters with digits: *b, f, p, v* → 1; *c, g, j, k, q, s, x, z* → 2; *d, t* → 3; *l* → 4; *m, n* → 5; *r* → 6. Vowels, *h*, *w* and *y* get no digit.
3. Merge adjacent letters with the same digit into one, including when they are separated only by *h* or *w*. A vowel (*a*, *e*, *i*, *o* or *u*, the letters the National Archives names) between them keeps them separate. A letter with the same digit as the first letter is also merged into it, so *Pfister* is P236.
4. Keep the first letter and the first three digits, padding with zeros if necessary.

Textbook versions differ on step 3. Manning, Raghavan and Schütze (2008, §3.4, p. 64) and Croft, Metzler and Strohman (2010, §6.2.2, p. 195) treat *h* and *w* like vowels, so that letters on either side of them are both coded. The National Archives gives the case that separates the two rules: *Ashcraft* is A261, "not coded A-226". This page follows the National Archives.

**Example (*Lee* and *Leigh*).** *Lee* and *Leigh* do not receive the same code. In *Lee*, every letter after the *L* is a vowel, so the code is L000. In *Leigh*, the *g* is coded 2, giving L200, although it is silent. Russell's 1918 rules set the *gh* aside, so by them the two names would fall together; the census code has no such rule. Some results, computed with the procedure above:

| Names | Codes |
|---|---|
| Robert, Rupert | R163, R163 |
| Muller, Mueller | M460, M460 |
| Smith, Smyth | S530, S530 |
| Herman, Hermann | H655, H655 |
| Lee, Leigh | L000, L200 |
| Chebyshev, Tchebycheff | C121, T212 |

The failures show the algorithm's assumptions. Soundex keeps the first letter, the choice that once divided a card index by initial, so variants that differ in their first letter, such as *Chebyshev* and *Tchebycheff*, can never match. It knows nothing about silent letters, so the *gh* in *Leigh* separates it from *Lee*. Its classes also depend on the writing system: Manning, Raghavan and Schütze (2008, §3.4, p. 64) note that it maps Wade-Giles *hs* and Pinyin *x* alike but Wade-Giles *j* and Pinyin *r* differently. Used for ordinary spelling correction, it can separate a typo from its word: Croft, Metzler and Strohman (2010, §6.2.2, p. 195) give *poiner*, P560, against *pointer*, P536, and note that more elaborate phonetic codes have been developed for spelling correction, such as the one in the GNU Aspell checker.

Zobel and Dart (1996) compared phonetic matching techniques for retrieving names by recall and precision. Their new techniques were more effective than Soundex and than edit distances, and combining the evidence of several techniques improved the results further. Manning, Raghavan and Schütze (2008, §3.5, p. 65) report from the same paper that a variant of Soundex performs poorly for general spelling correction, while other algorithms based on the phonetic similarity of pronunciations perform well. Manning, Raghavan and Schütze (§3.4, p. 63) describe phonetic matching as mainly used for proper nouns, through a separate index from codes to terms.

## Where correction runs, and how it is shown

Spelling correction usually runs on queries and leaves the index unchanged: query terms not found in the dictionary, or found only rarely, are checked for close alternatives. How the result is shown is a separate decision. Manning, Raghavan and Schütze (2008, §3.3.1, p. 57) list four designs for the query *carot*: always retrieve documents for the typed term and for its corrections, such as *carrot* and *tarot*; do so only when the typed term is not in the dictionary; do so only when the original query returns fewer than some number of documents; or, in that case, show a suggestion instead ("Did you mean carrot?"). Croft, Metzler and Strohman (2010, §6.2.2, p. 196) point out that a "Did you mean" line has room for one suggestion, so ranking the candidates matters more for a query than in a word processor's list. [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]] compares suggesting, rewriting with notice and rewriting silently.

[[how-this-search-works|This site's own search]] corrects queries with the methods of this page (`SearchIndex.suggest` in `app/search.py`). Its bigram index covers the alphabetic words its pages use, with the start and end of each word marked as above. A candidate must reach a Jaccard coefficient of 0.3 and lie within one edit of the typed word, or two for words of six letters or more, counting a swap of adjacent letters as one edit in the restricted version. Among the survivors it prefers the smallest distance, then words that occur in the same pages as the query's other words, then the most frequent: the two principles, with a little context between them. A word whose index term no page contains is replaced, and if the corrected query finds anything, it is run and the results page says "Showing results for ..." with a link to the original. A word that occurs in at most two pages is only suggested ("Did you mean ...?"), unless the original query finds nothing, and only when the alternative is at least ten times as frequent and appears in at least five pages. The browser's instant results do no correction.

Correcting documents rather than queries is a different problem. Text produced by optical character recognition has errors at the level of single characters (Croft, Metzler and Strohman, 2010, §11.6, pp. 471–472). In evaluations at TREC and elsewhere, such errors generally did not significantly reduce retrieval effectiveness, because important words recur in a document and across relevant documents; they did reduce it for short documents and at high error rates, where character n-gram indexing and expansion with related terms can help (p. 472). Kukich (1992) surveys the detection of misspelled words in text, isolated-word correction and correction in context.

## Terms used on this page

- **Spelling correction**: choosing, for a typed word, the dictionary word the user most likely meant.
- **Edit distance (Levenshtein distance)**: the least number of single-character insertions, deletions and substitutions that turn one string into another.
- **Damerau–Levenshtein distance**: edit distance that also counts a swap of two adjacent characters as one edit; its **restricted** version (optimal string alignment) never edits a substring twice.
- **Alignment**: two strings written in columns, each column a pair of characters or one character against a gap; its cost is the number of columns that are not equal pairs.
- **Backtrace**: an optimal sequence of edits, recovered by stepping back through the edit-distance table.
- **Weighted edit distance**: edit distance in which different operations have different costs.
- **k-gram index**: an index from each sequence of $k$ characters to the dictionary terms that contain it.
- **Jaccard coefficient**: the size of the intersection of two sets divided by the size of their union.
- **Isolated-term correction**: correcting each query word on its own; **context-sensitive correction** uses the neighboring words.
- **Noisy channel model**: a model that scores an intended word $w$ for a typed string $q$ by $P(q \mid w)\,P(w)$.
- **Language model**: here, the probability $P(w)$ of an intended word or word sequence.
- **Error model (channel model)**: the probability $P(q \mid w)$ of typing $q$ when $w$ was intended.
- **Phonetic matching**: matching strings by how they sound; **Soundex** is the oldest such code.

## Worked problems

The first four problems are exercises from Manning, Raghavan and Schütze (2008, §3.3, pp. 62–63), restated with their data and solved in our own words. The fifth is posed on this page's Soundex procedure. The script `tools/experiments/indexing/spelling.py` checks every table and number.

**Problem 1 (Exercise 3.8).** Compute the edit distance between *paris* and *alice*, writing down the array of distances between all prefixes.

*Solution.* The distance is 4. The table has a row for each prefix of *paris* and a column for each prefix of *alice*, starting with the empty prefix:

| | | a | l | i | c | e |
|---|---|---|---|---|---|---|
| | 0 | 1 | 2 | 3 | 4 | 5 |
| **p** | 1 | 1 | 2 | 3 | 4 | 5 |
| **a** | 2 | 1 | 2 | 3 | 4 | 5 |
| **r** | 3 | 2 | 2 | 3 | 4 | 5 |
| **i** | 4 | 3 | 3 | 2 | 3 | 4 |
| **s** | 5 | 4 | 4 | 3 | 3 | 4 |

Two cells show the rule. In row **a**, column *a*, the characters are equal, so the diagonal neighbor 1 is copied without cost; the other candidates are $1 + 1$ from above and $2 + 1$ from the left, and the minimum is 1. In row **s**, column *e*, the characters differ and the neighbors are 4 above, 3 to the left and 3 diagonally, so the cell is $3 + 1 = 4$.

A backtrace from the bottom-right cell gives one optimal sequence of four edits: delete *p*, substitute *l* for *r*, insert *c*, substitute *e* for *s*. Applied in order, *paris* becomes *aris*, *alis*, *alics*, *alice*. As an alignment:

```text
p a r i - s
- a l i c e
```

Four of its six columns are not pairs of equal characters.

**Problem 2 (Exercise 3.7).** Show that the edit distance between two strings $s_1$ and $s_2$ is never more than $\max\{|s_1|, |s_2|\}$.

*Solution.* It is enough to exhibit a sequence of at most that many edits. Suppose first that $|s_1| \le |s_2|$. Substitute, where they differ, the first $|s_1|$ characters of $s_2$ for the characters of $s_1$: at most $|s_1|$ substitutions. Then insert the remaining $|s_2| - |s_1|$ characters of $s_2$ at the end. That is at most $|s_1| + (|s_2| - |s_1|) = |s_2|$ edits. If instead $|s_1| > |s_2|$, substitute within the first $|s_2|$ positions and delete the last $|s_1| - |s_2|$ characters of $s_1$, at most $|s_2| + (|s_1| - |s_2|) = |s_1|$ edits. In both cases the number of edits is at most the longer length, and the distance, being the minimum over all sequences, is no larger. In the table this sequence is the path down the main diagonal and then straight along the last row or column.

The same count gives a lower bound. Each edit changes the length of the string by at most one, so the distance is at least $\big||s_1| - |s_2|\big|$. For *paris* and *alice* the two bounds are 0 and 5, and the distance is 4.

**Problem 3 (Exercise 3.10).** In the bigram index of Manning, Raghavan and Schütze's Figure 3.7, the bigram *or* has the postings *border*, *lord*, *morbid* and *sordid*. Compute the Jaccard coefficient between the query `bord` and each of these terms. The figure uses bigrams without boundary markers, so `bord` has the three bigrams *bo*, *or*, *rd*.

*Solution.* The coefficients are 0.6, 0.5, 0.143 and 0.333.

| Term | Bigrams | Shared with `bord` | Union | Jaccard |
|---|---|---|---|---|
| border | bo, or, rd, de, er | bo, or, rd | $3 + 5 - 3 = 5$ | $3/5 = 0.600$ |
| lord | lo, or, rd | or, rd | $3 + 3 - 2 = 4$ | $2/4 = 0.500$ |
| morbid | mo, or, rb, bi, id | or | $3 + 5 - 1 = 7$ | $1/7 = 0.143$ |
| sordid | so, or, rd, di, id | or, rd | $3 + 5 - 2 = 6$ | $2/6 = 0.333$ |

With a threshold of 0.4, *border* and *lord* go on to the edit-distance step and the other two do not. The coefficients differ from those in the `bord` table of "Finding candidates with a k-gram index", where *border* scored 0.500 and *lord* 0.429, because that table adds the boundary bigrams `$b` and `d$` to `bord`. Boundary markers reward words that start and end like the query. *Border* matches `$b` but not `d$`, and *lord* matches `d$` but not `$b`, so each gains one shared bigram and three in the union: $4/8$ and $3/7$.

**Problem 4 (Exercise 3.11).** The four-term query `catched in the rye` is to be corrected in context. Isolated-term correction suggests five alternatives for each of the four terms. How many corrected phrases must be considered if every combination is tried?

*Solution.* $6^4 = 1{,}296$. Each of the four positions has six variants, the original term and its five alternatives, and the choices are independent, so there are $6 \times 6 \times 6 \times 6$ phrases. The count grows as $6^k$ with the number of terms $k$, which is why context-sensitive correctors prune: they extend only the most frequent corrected prefixes, word by word, instead of scoring every combination.

**Problem 5.** Compute the Soundex codes of *Tchebycheff* and of *Ashcraft*, step by step, by the procedure of "Phonetic matching and Soundex".

*Solution.* The codes are T212 and A261.

*Tchebycheff.* Keep the first letter, T. The remaining letters are c, h, e, b, y, c, h, e, f, f. Their digits are c → 2, b → 1, c → 2, f → 1, f → 1, with h, e and y giving none. The first digit, 2, differs from the digit of the first letter (T is 3), so it stays. The two 2s are separated by the vowel e and by b, so both stay. The final two f's are adjacent with the same digit and merge into one 1. The digits are 2, 1, 2, 1, and the first three give T212. The companion spelling *Chebyshev* starts with C and gives C121, so the two spellings of the same name can never match.

*Ashcraft.* Keep A. The remaining letters are s, h, c, r, a, f, t, with digits s → 2, c → 2, r → 6, f → 1, t → 3. The s and the c have the same digit and are separated only by h, so by step 3 they merge into one 2. A vowel between them would have kept both. The digits are 2, 6, 1, 3, and the first three give A261. Under the textbook rule that treats *h* like a vowel, both 2s would stay and the code would be A226, the code the National Archives says *Ashcraft* does not receive.

## A correction weighs a likely word against a likely mistake

A corrector never sees what the searcher meant. It can only weigh two things: how likely each candidate word is to have been meant, and how likely the typed string is as a slip for it. Read together, the methods on this page are cheap, fixed stand-ins for those two quantities; the reading is this page's, though Manning, Raghavan and Schütze (2008, §3.5) note that noisy channel models give a place to phonetic similarity, keyboard closeness and data from real mistakes. Frequency stands in for the first, and edit distance, its weights and its transpositions for the second. The first-letter rule, the k-gram threshold and Soundex are bets about where slips do not fall. Each works where its bet holds and fails without warning where it does not: `exprot` reaches the edit-distance stage only at a threshold of 0.4 or lower, plain Levenshtein distance prefers *relieve* to *receive*, *Tchebycheff* can never meet *Chebyshev*, and *goverment* is corrected or kept depending on an assumed error rate. Dictionary membership settles nothing, because a dictionary drawn from real text holds the errors too; *board* is the answer for `bord` because it is common, not because it is listed.

Other pages take the subject further. [[wildcard-queries|Wildcard Queries]] uses the same k-gram index, and the permuterm index, to find every term that matches a pattern such as `bo*d`. [[how-web-search-answers-a-query|How a Web Search Engine Answers a Query]] follows a corrector built on query-log statistics and how visibly an engine should apply it. [[how-this-search-works|How This Search Works]] traces this site's corrector on real misspellings. [[language-models-for-retrieval|Language Models for Retrieval]] ranks documents with the same kind of probability model that supplies $P(w)$ here, and [[inverted-index|The Inverted Index]] establishes the structure that stores the corrected terms so that a query can find every document that contains them.

## References

- Brill, E., and Moore, R. C. (2000). An improved error model for noisy channel spelling correction. In *Proceedings of ACL 2000*, 286–293.
- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, §6.2.2 (pp. 193–199) and §11.6 (pp. 471–472). Addison-Wesley. Authors' PDF edition.
- Cucerzan, S., and Brill, E. (2004). Spelling correction as an iterative process that exploits the collective knowledge of web users. In *Proceedings of EMNLP 2004*, 293–300.
- Damerau, F. J. (1964). A technique for computer detection and correction of spelling errors. *Communications of the ACM*, 7(3), 171–176. Abstract only.
- Kernighan, M. D., Church, K. W., and Gale, W. A. (1990). A spelling correction program based on a noisy channel model. In *Proceedings of COLING 1990*, 205–210.
- Kukich, K. (1992). Techniques for automatically correcting words in text. *ACM Computing Surveys*, 24(4), 377–439. Abstract only.
- Levenshtein, V. I. (1965). Binary codes capable of correcting spurious insertions and deletions of ones. *Problems of Information Transmission*, 1, 8–17. Cited from Manning, Raghavan and Schütze (2008, §3.5).
- Levenshtein, V. I. (1966). Binary codes capable of correcting deletions, insertions, and reversals. *Soviet Physics Doklady*, 10(8), 707–710. Cited from Brill and Moore (2000).
- Lewis, D. D. (1997). Reuters-21578 text categorization test collection, distribution 1.0.
- Lowrance, R., and Wagner, R. A. (1975). An extension of the string-to-string correction problem. *Journal of the ACM*, 22(2), 177–183. Abstract only.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §§3.3–3.5 (pp. 56–65, including the exercises). Cambridge University Press. Online edition (2009); page and exercise numbers follow it.
- National Archives and Records Administration. The Soundex indexing system. https://www.archives.gov/research/census/soundex. Accessed 20 December 2026.
- Russell, R. C. (1918). Index. U.S. Patent 1,261,167, granted 2 April 1918.
- Russell, R. C. (1922). Index. U.S. Patent 1,435,663, granted 14 November 1922.
- Wagner, R. A., and Fischer, M. J. (1974). The string-to-string correction problem. *Journal of the ACM*, 21(1), 168–173. Abstract only.
- Zobel, J., and Dart, P. (1995). Finding approximate matches in large lexicons. *Software: Practice and Experience*, 25(3), 331–345. Cited from Manning, Raghavan and Schütze (2008, §3.5).
- Zobel, J., and Dart, P. (1996). Phonetic string matching: Lessons from information retrieval. In *Proceedings of SIGIR 1996*, 166–172. Abstract only.
