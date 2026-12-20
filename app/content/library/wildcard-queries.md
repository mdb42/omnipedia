---
title: Wildcard Queries
summary: How a dictionary finds the terms that a pattern such as mon*, *mon, m*n or m*n*r stands for. Why a hash table cannot and a sorted dictionary or B-tree can, with a proof that a prefix's terms form one run; a reverse tree for leading wildcards and the length test that X*Y needs; the permuterm index and its rotation rule; the k-gram index and its post-filtering step. Every method worked on twenty Reuters terms, then measured on the 29,187-term Reuters-21578 vocabulary and 1,000 random patterns; what a wildcard costs in postings, and how Lucene, Solr and this site limit it. Seven worked problems.
tags: information retrieval, text processing, wildcard queries, permuterm index, k-gram index, B-tree, data structures
parent: text-processing-and-indexing
---

A wildcard query finds the dictionary terms its pattern matches, then reads their postings joined by OR. A sorted dictionary or B-tree, unlike a hash table, finds terms by prefix, because a prefix's terms form one run of the sorted order (proved here). A reverse tree answers leading wildcards, and intersecting both trees answers `X*Y` after a length test. The permuterm index answers any one-wildcard pattern exactly by one prefix lookup in 233,179 rotations of 29,187 Reuters-21578 terms; the k-gram index returns a superset that a string match must filter. Every method matched brute force on 1,000 random patterns. Expansion dominates the cost: `s*` reaches 2,990 terms and a tenth of the postings. Limits: one unstemmed newswire vocabulary, a byte model for sizes, no timings, short random patterns.

A searcher who cannot remember whether a news story said *monitor*, *monitors* or *monitoring* can ask for all three at once. Typed as `mon*` against the 10,788 Reuters-21578 news stories, the request is for every term in the collection's dictionary, its list of 29,187 distinct terms, that begins with *mon*. There are 70 of them, from *monarch* to *mony*. The direct way to find them tests the pattern against all 29,187 terms, and does so again for every query. The patterns `*mon`, `m*n` and `m*n*r` ask for the same kind of answer with the known letters in other places, and each of them defeats one of the structures that answers the one before.

A **wildcard query** is a query word containing the symbol `*`, which stands for any string of characters, including the empty one. The pattern `mon*` has a **trailing** wildcard and `*mon` a **leading** one; `m*n` has one wildcard in the middle, and `m*n*r` has two. Manning, Raghavan and Schütze (2008, §3.2, pp. 51–52) give four reasons for writing one: the searcher is unsure of a spelling (`S*dney` for *Sydney* or *Sidney*), wants every spelling of a word (*color* and *colour*), wants the variants a stemmer would merge without knowing whether the system stems (`judicia*`), or is unsure how a foreign name is rendered (`Universit* Stuttgart`). Query languages for professional search wrote trailing wildcards with symbols of their own: in Croft, Metzler and Strohman's example of a query an intermediary wrote for a legal search engine, `NEGLECT!` matches *neglected*, *neglects* and *neglect* (2010, §6.1, p. 188), and [[boolean-search-in-practice|Boolean Search in Practice]] describes the operator. A system that offers wildcards has to answer them from the dictionary, before any document is read.

This page assumes the Reuters-21578 vocabulary of [[term-statistics|Term Statistics: Zipf's Law and Heaps' Law]] and the k-gram index that [[spelling-correction|Spelling Correction and Phonetic Matching]] uses to find spelling candidates. It is the home of prefix lookup in a dictionary, the reverse tree, the permuterm index, and the k-gram index as a tool for wildcards. It follows Manning, Raghavan and Schütze (2008, §§3.1–3.2, pp. 49–56), with Zobel, Moffat and Sacks-Davis (1993) for the history of both indexes. Every Reuters number is computed by `tools/experiments/textproc/wildcard_queries.py`, which checks each method against a brute-force match.

## The answers every method must reproduce

Answering a wildcard query takes two steps. The first finds the dictionary terms that match the pattern. The second runs an ordinary query for those terms, joined by OR, against the index. The structures on this page serve the first step; the last section counts what the second step costs.

Twenty terms carry the worked examples. All are in the Reuters-21578 vocabulary (Lewis, 1997), lowercased and split into runs of letters as in [[term-statistics|Term Statistics]]:

```text
amount  common  main     major  man    manner  margin   miner   minor    monday
money   monitor month    motion red    reduce  retired  salmon  salomon  simon
```

Testing every one of the twenty terms against each pattern gives the answers that every method must reproduce:

| Pattern | Matching terms |
|---|---|
| `mon*` | monday, money, monitor, month |
| `*mon` | common, salmon, salomon, simon |
| `m*n` | main, man, margin, motion |
| `m*n*r` | manner, miner, minor, monitor |
| `*mon*` | common, monday, money, monitor, month, salmon, salomon, simon |
| `red*` | red, reduce |
| `ma*an` | none |

That test, one pattern match per term, is the baseline. It costs 20 matches on the twenty terms and 29,187 on Reuters, for every query. Zobel, Moffat and Sacks-Davis (1993, §3, p. 292) measured it: a standard regular-expression matcher took about 10 microseconds per word on a Sun SPARC 2, about a second for a dictionary of 100,000 words, and they judged that reasonable response needs more structured access. Every structure below finds the same terms while looking at far fewer.

## Hash tables scatter a prefix; search trees keep it together

Whether a dictionary can answer `mon*` quickly depends on how it stores its terms. Manning, Raghavan and Schütze (2008, §3.1, pp. 49–51) name two families of structure, hash tables and search trees, and only the second can answer a prefix.

A **hash table** computes from each term an integer, its hash, and stores the term's entry where the integer points; a lookup hashes the query term and follows the pointer, with any collisions between terms resolved by auxiliary structures. The design that makes exact lookup direct is the one that defeats a prefix. Similar terms receive unrelated integers, so *monday* and *money* land far apart, and nothing in the table leads from one term beginning with *mon* to the next. Manning, Raghavan and Schütze (p. 50) draw three consequences: there is no easy way to find minor variants of a term, such as *resume* with and without its accents; there is no way to seek every term beginning with a prefix such as *automat*; and where the vocabulary keeps growing, as on the Web, a hash function designed for today's dictionary may not suffice in a few years. A hash table can answer `mon*` only by examining every entry, which is the baseline again.

A **search tree** keeps the terms in sorted order. In a binary search tree each internal node holds a test that sends a lookup to its left or right subtree, and the lookup starts at the root. If the tree is balanced, so that the two subtrees of every node hold equal numbers of terms or differ by one, a lookup among $M$ terms takes a number of comparisons proportional to $\log M$; keeping that balance while terms are inserted and deleted is the cost of the design (p. 50).

A **B-tree** eases that cost by letting the number of children of an internal node vary between two fixed integers $a$ and $b$; Manning, Raghavan and Schütze's example has $a = 2$ and $b = 4$ (p. 50). An insertion into a full node splits it in two and promotes a separating key to the parent, and the split spreads upward only when the parent is full in turn, so a B-tree grows in height only when its root splits (Comer, 1979, p. 126; the structure is Bayer and McCreight's, 1972). On disk, $a$ and $b$ are set by the size of a disk block, so that reading one node fetches several levels' worth of binary tests at once (Manning, Raghavan and Schütze, 2008, p. 51). A search tree, unlike a hash table, requires that the characters of the terms have a prescribed order (p. 51).

What a sorted order offers that a hash table does not is that terms with a common prefix are neighbors.

**Claim.** Let $p$ be a nonempty string whose last character is not the largest character of the alphabet, and let $p^{+}$ be $p$ with its last character replaced by the next character of the alphabet. A term $t$ begins with $p$ if and only if $p \le t < p^{+}$ in dictionary order.

*Proof.* Suppose $t$ begins with $p$. Then $t \ge p$, since a string is never smaller than its own prefix. And $t < p^{+}$, because $t$ and $p^{+}$ agree before the last position of $p$ and there $t$ has the smaller character.

Conversely, suppose $p \le t < p^{+}$ and $t$ does not begin with $p$. Since $t \ge p$, $t$ is not a proper prefix of $p$, so the two strings first differ at some position $i$ of $p$, and $t$ has the larger character there. If $i$ is before the last position of $p$, then $p^{+}$ agrees with $p$ up to and at position $i$, so $t > p^{+}$, which contradicts $t < p^{+}$. If $i$ is the last position of $p$, the character of $t$ there is larger than the last character of $p$, so it is at least the last character of $p^{+}$. Then $t \ge p^{+}$, again a contradiction. $\blacksquare$

**Prefixes that end in the largest character.** With the alphabet a to z, the prefix *mz* has no $p^{+}$ of this kind, since nothing follows *z*. Write such a prefix as $p = q z^m$, where $q$ does not end in *z* and $m \ge 1$. If $q$ is not empty, the upper end is $q^{+}$: a term begins with $p$ if and only if $p \le t < q^{+}$. For *mz* that is *mz* $\le t <$ *n*. If $q$ is empty, as for the prefix *z*, there is no upper end, and the terms are those with $t \ge p$, to the end of the dictionary.

*Proof.* A term that begins with $p$ is at least $p$. It also begins with $q$, so it is below $q^{+}$ by the claim. Conversely, let $t \ge p$, and let $t < q^{+}$ if $q$ is not empty. Since $q \le p \le t$, the claim gives that $t$ begins with $q$, which holds trivially if $q$ is empty. Write $t = q w$. Then $t \ge q z^m$ means $w \ge z^m$. A string that is not below $z^m$ must begin with $z^m$: if it differed from $z^m$ at one of the first $m$ positions it would have a smaller character there, since *z* is the largest, and if it were a proper prefix of $z^m$ it would be smaller as well. So $w$ begins with $z^m$ and $t$ begins with $p$. $\blacksquare$

So the terms with a given prefix form one unbroken run of the sorted order, and two lookups find its ends. The script checks both rules against a plain test of every term for 609 prefixes of the Reuters vocabulary, more than 300 of them ending in *z*.

### The prefix lookup worked on the twenty terms

In the sorted list of the twenty terms, numbered from 0, the prefix $p$ is *mon* and $p^{+}$ is *moo*. A binary search for *mon* ends at position 9, the first term not smaller than it, which is *monday*. A binary search for *moo* ends at position 13, which is *motion*. The terms at positions 9 to 12 are the answer: *monday*, *money*, *monitor*, *month*. The term before the run is *minor* and the term after it is *motion*.

The same lookup in a small B-tree shows what a disk-based dictionary does. The tree below holds the twenty terms in leaves of three, with at most four children per node. Internal nodes hold separators, each the smallest term of the subtree to its right. All the terms sit in the leaves and each leaf is linked to the next, the variant that Comer (1979, p. 129) calls a B+-tree; its linked leaves, which he calls the sequence set, are what let a lookup walk on from one term to the next in order.

```text
root:    [ month ]
level 2: [ major | margin | monday ]                      [ reduce | salomon ]
leaves:  (amount common main) (major man manner)          (month motion red)
         (margin miner minor) (monday money monitor)      (reduce retired salmon) (salomon simon)
```

The search for *mon* makes these steps:

| Node | Comparison | Move to |
|---|---|---|
| Root, separator *month* | *mon* is before *month* | the left child |
| Level 2, separators *major*, *margin*, *monday* | *mon* is after *major* and *margin*, before *monday* | the third leaf |
| Leaf (*margin*, *miner*, *minor*) | all three are before *mon* | the next leaf |
| Leaf (*monday*, *money*, *monitor*) | all three begin with *mon* | the next leaf |
| Leaf (*month*, *motion*, *red*) | *month* begins with *mon*; *motion* is not before *moo* | stop |

Two internal nodes and three leaves are read, and the four answers are collected in order. The work is one descent of the tree plus a walk along the leaves that hold the answers.

On the Reuters vocabulary the same two binary searches land at positions 16,772 and 16,842 of the sorted dictionary. The 70 terms between them are the answer to `mon*`, preceded by *momentum* and followed by *mood*. Each search takes at most 15 steps, since $2^{14} \le 29{,}187 < 2^{15}$; [[inverted-index|The Inverted Index]] proves that bound for binary search in a sorted dictionary.

## A reverse tree for leading wildcards and one wildcard in the middle

A sorted dictionary answers `mon*` and fails on `*mon`. The terms that end in *mon* share nothing at the front: among the twenty, *common* sorts near the start and *salmon*, *salomon* and *simon* at the end, so no run of the sorted order holds them. The fix is to make the end of a term its front.

**Leading wildcards.** Keep a second tree, the **reverse tree**, that holds every term written backwards (Manning, Raghavan and Schütze, 2008, §3.2, p. 52). A term ends with *mon* exactly when its reversal begins with *nom*, so `*mon` becomes a prefix lookup in the reverse tree. The twenty reversed terms, sorted, are

```text
der     deriter  ecuder  htnom   nam     niam     nigram  noitom  nomis   nomlas
nommoc  nomolas  renim   rennam  rojam   ronim    rotinom tnuoma  yadnom  yenom
```

and the prefix *nom* selects positions 8 to 11: *nomis*, *nomlas*, *nommoc*, *nomolas*. Reversed again, they are *simon*, *salmon*, *common*, *salomon*, the answer to `*mon`.

**One wildcard in the middle.** For `m*n`, use both trees and intersect. The forward tree gives the terms that begin with *m*, twelve of the twenty. The reverse tree gives the terms that end with *n*: *common*, *main*, *man*, *margin*, *motion*, *salmon*, *salomon*, *simon*. Four terms are in both sets: *main*, *man*, *margin*, *motion*. Manning, Raghavan and Schütze (2008, pp. 52–53) describe the method with `se*mon`: the B-tree gives the set of terms with prefix *se*, the reverse B-tree the set with suffix *mon*, and the intersection of the two sets is taken as the answer.

The intersection is exact for `se*mon` and wrong for some other patterns, and a length test separates the two cases.

**Example (prefix and suffix are not enough).** "The terms matching `X*Y` are the terms that begin with X and end with Y" fails when an end of X can also be a start of Y. The pattern `ma*an` asks for *ma*, then anything, then *an*, so a matching term has at least four letters. The term *man* begins with *ma* and ends with *an*, and it has three letters: its *a* serves as the end of the prefix and the start of the suffix. The intersection of the two trees' answers is therefore *man*, and the true answer on the twenty terms is empty. The precise statement is that a term matches `X*Y` exactly when it begins with X, ends with Y, and has at least as many characters as X and Y together; a term with those three properties is X, then its middle characters, then Y. For the textbook's `se*mon` the test can never fire, because no end of *se* is a start of *mon*. On the Reuters vocabulary the two trees return 14 terms for `ma*an`, and the length test removes one, *man*, leaving the 13 that match, such as *malaysian* and *manhattan*.

The intersection also has a cost that the answer does not show. For `m*n` on Reuters the forward tree returns 1,708 terms and the reverse tree 2,689, to produce 159 matches, and both sets must be enumerated in full before they are intersected. A pattern with two wildcards, such as `m*n*r`, gets less help still: the trees can use only its first and last pieces, and every survivor must then be tested against the whole pattern. Both shortfalls come from the same limit. Each tree turns one end of the pattern into a prefix, and a pattern with known letters at both ends needs one lookup that uses both ends together.

## The permuterm index: one prefix lookup for any single wildcard

The permuterm index supplies that lookup. If every term is stored in all its rotations, then any pattern with one wildcard can be rotated until the wildcard is at the end, and the query becomes a single prefix lookup.

**Construction.** Add the symbol `$` to the end of each term to mark where it ends. A **rotation** moves characters from the front of the string to the back. The term *man* becomes `man$`, which has four rotations:

```text
man$   an$m   n$ma   $man
```

and *money* has six: `money$`, `oney$m`, `ney$mo`, `ey$mon`, `y$mone`, `$money`. The **permuterm index** is a search tree that holds every rotation of every term, each pointing back to the term it came from (Manning, Raghavan and Schütze, 2008, §3.2.1, p. 53). A term of $n$ letters contributes $n + 1$ rotations. The twenty terms have 109 letters and so 129 rotations.

**The rotation rule.** Write the query pattern with `$` at its end and rotate it until the `*` is the last character. What stands before the `*` is the prefix to look up:

| Query form | Example | Look up the rotations that begin with |
|---|---|---|
| `X` (no wildcard) | `money` | `money$`, as a whole key |
| `X*` | `mon*` | `$mon` |
| `*X` | `*mon` | `mon$` |
| `X*Y` | `m*n` | `n$m` |
| `*X*` | `*mon*` | `mon` |
| `X*Y*Z` | `m*n*r` | `r$m`, then test each term found |

For `m*n`, the pattern with its end marker is `m*n$`, and rotating it to bring the `*` to the end gives `n$m*`, the example Manning, Raghavan and Schütze give (p. 53).

**Why the rule is correct for one wildcard.** Take the form `X*Y`; the forms `X*` and `*Y` are the cases where Y or X is empty.

*Proof.* Suppose the term $t$ matches `X*Y`, so that $t$ is X, then some string $u$, then Y. Its marked form is X $u$ Y `$`, and the rotation that starts at Y is Y `$` X $u$, which begins with Y`$`X.

Conversely, suppose some rotation of the marked form of $t$ begins with Y`$`X. The rotation is the last part of $t$, then `$`, then the first part of $t$, and it contains only one `$`. So the `$` of the key is that `$`: the last part of $t$ is exactly Y, and the first part of $t$ begins with X. Hence $t$ is a string beginning with X followed by Y, which matches `X*Y`. $\blacksquare$

The proof also shows why the permuterm index needs no length test: the part of $t$ before Y and the part that is Y are separate pieces of $t$, so they cannot share a character the way *man* shared its *a*.

For `*X*`, a rotation begins with X exactly when X occurs somewhere in the term. The key contains no `$`, so it lies inside the term and cannot run across the end marker.

**Worked on the twenty terms.** For `m*n` the key is `n$m`. In the sorted list of 129 rotations, four begin with it:

| Rotation | Term |
|---|---|
| `n$ma` | man |
| `n$mai` | main |
| `n$margi` | margin |
| `n$motio` | motion |

These are the four answers, found by one prefix lookup, with no second set to enumerate.

For `ma*an` the key is `an$ma`. The term *man* has the rotation `an$m`, which is shorter than the key and does not begin with it. No rotation does, and the lookup returns nothing, which is the correct answer.

For `*mon*` the key is `mon`, and eight rotations begin with it: `mon$com`, `mon$sal`, `mon$salo`, `mon$si`, `monday$`, `money$`, `monitor$`, `month$`. They point to the eight terms of the table of answers. A term that contains the key twice is reached twice. For `*m*`, the term *common* is reached through `mmon$co` and through `mon$com`, so the 18 rotations found point to 17 distinct terms, and duplicates must be removed.

**Several wildcards.** For `m*n*r`, rotate so that the last wildcard is at the end and ignore what lies between the first and the last: the key is `r$m`, the lookup for `m*r`. It returns *major*, *manner*, *miner*, *minor* and *monitor*. Each is then tested against the full pattern, and *major*, which has no *n* between its *m* and its *r*, is dropped. Manning, Raghavan and Schütze's example is `fi*mo*er`: the lookup for `er$fi` returns terms such as *fishmonger* and *filibuster*, and the check for *mo* in the middle keeps the first and rejects the second (§3.2.1, pp. 53–54). With two wildcards the permuterm index becomes a filter whose answers need checking, and the middle of the pattern does none of the filtering.

**The size cost.** The permuterm index holds one key for every letter of every term, and one more per term. On the Reuters vocabulary that is $203{,}992 + 29{,}187 = 233{,}179$ rotations, 7.99 for each term. If every rotation is stored in full, the keys take 2,079,293 characters, 10.2 times the 203,992 characters of the terms themselves. Manning, Raghavan and Schütze name the size as the index's disadvantage (§3.2.1, p. 54) and put the increase for a dictionary of English terms at "almost ten-fold" (§3.2.2, p. 54), close to the 10.2 measured here.

**Where the index came from.** Bratley and Choueka (1982) proposed a "permuted dictionary": every rotation of every word, with a marker at the word's start, sorted, so that patterns of the forms `X*`, `*X`, `*X*` and `X*Y` could each be answered by binary search; they also described ways to omit shared prefixes and so save space (as Zobel, Moffat and Sacks-Davis, 1993, §3, p. 292, report them). The space stayed the obstacle. Zobel, Moffat and Sacks-Davis measured a permuted lexicon of 84,948 kilobytes for a 7,348-kilobyte lexicon of TREC terms, still 41,342 kilobytes at best after prefix omission (p. 292). Following Gonnet and Baeza-Yates (1991), they stored instead an array of pointers, one to each character position of the lexicon, sorted by the rotation that starts there, the form that the (term, offset) row of the Reuters size table below models; even so the structure took roughly two to three times the space of the lexicon it indexed (p. 293). Manning, Raghavan and Schütze (2008, §3.5, p. 65) credit Garfield (1976) with one of the first complete descriptions of the permuterm index, and Ferragina and Venturini (2007) with an approach to its size. By the abstract of their paper, their compressed permuterm index, built on a variant of the Burrows–Wheeler transform, answers a one-wildcard pattern in time proportional to the pattern's length, and in their experiments took space close to that of the dictionary compressed with gzip or bzip.

The name came from a different index. Garfield's Permuterm Subject Index, designed at the Institute for Scientific Information in 1964 and published from 1966, paired every significant word of an article's title with every other. Garfield calls the choice of name "quite deliberate": each title was "permuted (not merely rotated, as in a KWIC index)" into all possible pairs, and keyword-in-context indexes, he adds, are more appropriately called rotated indexes (Garfield, 1976, reprint pp. 70–72). The character index that now carries the name is a rotated one.

## The k-gram index: short pieces, then a check

The permuterm index is exact for one wildcard and large for every term; a structure that indexes terms by short pieces trades that exactness for size. A term that matches a pattern must contain every short piece of the pattern, so an index from short pieces to terms narrows the search to a few candidates, which are then checked.

**Construction.** A **k-gram** is a sequence of $k$ characters. Write each term with `$` at both ends and take every run of $k$ consecutive characters. With $k = 2$, the term *man*, written `$man$`, has the bigrams `$m`, `ma`, `an`, `n$`. With $k = 3$, the term *money* has the trigrams `$mo`, `mon`, `one`, `ney`, `ey$`. The **k-gram index** maps each k-gram to the sorted list of terms that contain it (Manning, Raghavan and Schütze, 2008, §3.2.2, pp. 54–55). It is an inverted index whose "documents" are the dictionary's terms. For the twenty terms the bigram index has 60 distinct bigrams and 128 postings, and the trigram index has 75 trigrams and 109 postings. [[spelling-correction|Spelling Correction and Phonetic Matching]] builds the same structure and uses it differently, counting the k-grams a typo shares with each term.

**The Boolean query.** Write the pattern with `$` at both ends, cut it at each `*`, and take the k-grams of each piece. The pattern `mon*` becomes `$mon` and an empty piece. With bigrams the query is

```text
$m AND mo AND on
```

The three postings lists on the twenty terms are:

| Bigram | Terms |
|---|---|
| `$m` | main, major, man, manner, margin, miner, minor, monday, money, monitor, month, motion |
| `mo` | amount, common, monday, money, monitor, month, motion, salmon, salomon, simon |
| `on` | common, monday, money, monitor, month, motion, salmon, salomon, simon |

Their intersection has five terms: *monday*, *money*, *monitor*, *month* and *motion*. The script intersects the lists shortest first, which keeps the set of surviving candidates small from the first step; [[postings-intersection|Intersecting Postings Lists]] gives the merge and its cost.

**Why a post-filtering step is needed.** *Motion* does not begin with *mon*. It is in the intersection because it begins with *m*, contains *mo* at its start, and contains *on* at its end. The Boolean query says that each k-gram occurs somewhere in the term. It does not say that they occur next to each other, in order, at the place the pattern requires. Every candidate must therefore be checked against the original pattern by an ordinary string match, and those that fail are discarded. Manning, Raghavan and Schütze call this the **post-filtering step** (§3.2.2, p. 55). The candidates are few, so the check is cheap, but it cannot be left out.

Manning, Raghavan and Schütze's own example uses trigrams. The pattern `red*` gives the query `$re AND red`. The term *retired* contains both: `$re` at its start and `red` at its end. It is returned by the Boolean query and does not match `red*` (p. 55). On the twenty terms the trigram query returns *red*, *reduce* and *retired*, and the filter keeps the first two. On the whole Reuters vocabulary it returns 70 terms, of which 54 begin with *red*. The 16 false candidates are *retired* and fifteen others of the same shape, among them *required*, *referred*, *recovered* and *restored*.

For `mon*` the two values of $k$ behave differently on Reuters. The bigram query returns 90 candidates for 70 matches. Its 20 false candidates include *motion*, *morton* and *morrison*, each beginning with *mo* and containing *on* later. The trigram query `$mo AND mon` returns exactly the 70 matches. That is an observation about this vocabulary, not a guarantee: a term such as *mormon*, which is not in the collection, contains both trigrams and does not begin with *mon*.

**Short pieces.** A piece of the pattern shorter than $k$ yields no k-gram. For `m*n` the pieces are `$m` and `n$`, two characters each. With bigrams the query is `$m AND n$`, which returns exactly *main*, *man*, *margin* and *motion*. With trigrams there is no query at all, and every term of the dictionary is a candidate. A larger $k$ filters better when the pieces are long and cannot be used when they are short.

**Overlap.** The pattern `ma*an` gives the bigram query `$m AND ma AND an AND n$`. The term *man* has all four bigrams and is returned. The post-filter removes it for the reason found with the two trees: its *a* would have to serve as the end of *ma* and the start of *an*. The k-gram index never needs a separate length test, because the string match already makes it.

**How k-gram search was made fast.** By 1993, indexing a dictionary by its n-grams was, in Zobel, Moffat and Sacks-Davis's phrase, "well known in information retrieval folklore as a method of resolving partially specified query terms", and done plainly it performed poorly: fast retrieval came only with indexes much larger than the lexicon itself (1993, §1, pp. 290–291). Their own example of a false match is *enter* for the pattern `ten*`, which contains *te* and *en* but not *ten*; marking the start and end of each string removes it, as `$` does here (§5, p. 295). They then made the index smaller and faster in four ways (§1, p. 291): compressing its postings; merging the shortest lists first and stopping once the candidates fall below a threshold, since the remaining lists are long and filter little, which found matches up to ten times faster (§5.2, p. 297); indexing short blocks of words as single strings; and, for a sorted lexicon, using binary search on the letters before the first wildcard (§5.4, p. 299). Their conclusion rests on the check at the end. "The single most important contributor to the success of our techniques has been the low cost of false match checking," they write (§6, p. 300): held in main memory, the dictionary can be checked so cheaply that "the index need only be a crude filter eliminating most of the non-matching records." They conclude that, suitably implemented, n-gram indexing runs orders of magnitude faster than brute-force search on typical lexicons and needs less main memory than permuted lexicons or tries (§6, p. 300).

## Both indexes measured on Reuters-21578

The script `tools/experiments/textproc/wildcard_queries.py` builds both indexes for the whole Reuters-21578 vocabulary of 29,187 terms, and also answers every pattern with a forward and a reverse sorted dictionary. Every answer is compared with a brute-force regular-expression match over all 29,187 terms.

### Size

The table compares the indexes' sizes on the Reuters vocabulary under one byte model:

| Structure | Keys | Entries | Bytes | Relative to the dictionary as a string |
|---|---|---|---|---|
| Permuterm, rotations stored in full | 233,179 | 233,179 | 3,012,009 | 5.7 |
| Permuterm, as (term, offset) pairs | 233,179 | 233,179 | 1,165,895 | 2.2 |
| Bigram index | 699 | 231,108 | 928,626 | 1.8 |
| Trigram index | 9,059 | 203,831 | 878,737 | 1.7 |

The byte counts follow a simple model, not a real file format: one byte per character, four bytes for a pointer or a term number, and no compression.

- A rotation stored in full costs its characters plus a 4-byte pointer to its term.
- A rotation stored as a pair costs a 4-byte term number and a 1-byte offset, and a comparison must then read the term.
- A k-gram index costs 4 bytes per posting, plus $k$ characters and a pointer for each distinct k-gram.

The last column divides by 525,049 bytes, the size of the dictionary in the dictionary-as-a-string layout of [[dictionary-compression|Dictionary Compression]], which stores the terms' characters in one long string with, for each term, a frequency, a postings pointer and a pointer into the string.

Two comparisons carry the table. First, the permuterm index and the bigram index hold almost the same number of entries, 233,179 against 231,108. A term of $n$ letters has $n + 1$ rotations and also $n + 1$ bigrams, fewer when a bigram repeats within the term. The indexes differ in what an entry is: a string key in a sorted structure, or an integer in a postings list. Under this model the permuterm index with full rotations is 3.2 times the size of the bigram index, and with pairs 1.26 times. Second, the bigram index needs only 699 keys, of the $27^2 = 729$ pairs of the 26 letters and `$`, and the trigram index 9,059 of 19,683. The longest postings lists are those of `s$`, with 4,854 terms, and `ed$`, with 2,043.

On this page's reading, the sources' size ratios for the permuterm index differ for the same reason as these rows. Manning, Raghavan and Schütze's "almost ten-fold" corresponds to rotations stored as strings (10.2 times the terms' characters here; 5.7 times the dictionary as a string), and Zobel, Moffat and Sacks-Davis's two to three times is for an array of pointers, the (term, offset) row. Their own figures show the same contrast: rotations stored in full took 11.6 times their lexicon (this page's division of their 84,948 and 7,348 kilobytes, p. 292), and the pointer array two to three times (p. 293). The size of a permuterm index depends on how its rotations are represented as much as on how many there are.

### Candidates

For the patterns of this page, the table gives the number of terms each index hands to the final check:

| Pattern | Matches | Permuterm candidates | Bigram candidates | Trigram candidates |
|---|---|---|---|---|
| `mon*` | 70 | 70 | 90 | 70 |
| `*mon` | 16 | 16 | 40 | 22 |
| `m*n` | 159 | 159 | 159 | 29,187 |
| `m*n*r` | 31 | 119 | 119 | 29,187 |
| `*mon*` | 162 | 162 | 197 | 162 |
| `red*` | 54 | 54 | 235 | 70 |
| `ma*an` | 13 | 13 | 22 | 14 |

The permuterm index returns exactly the matches for every pattern with one wildcard, as its proof says it must. For `m*n*r` it returns the 119 terms that match `m*r` and relies on the check. The k-gram indexes return supersets that are close when the pieces are long enough to give several k-grams, and the trigram index returns the whole dictionary when no piece has three characters.

A larger sample gives the same picture. The script cuts 1,000 patterns of five forms out of randomly chosen Reuters terms, 200 of each form, with random seed 790; some mix pieces of two terms, so that 37 of the `X*Y` patterns and 18 of the `X*Y*Z` patterns match nothing. All four methods return exactly the regular expression's answer for every one of the 1,000.

| Form | Mean matches | Mean candidates, permuterm | Mean candidates, bigram | Patterns with no trigram |
|---|---|---|---|---|
| `X*` | 475.4 | 475.4 | 482.8 | 46 of 200 |
| `*X` | 905.9 | 905.9 | 923.2 | 46 of 200 |
| `X*Y` | 29.0 | 29.0 | 30.0 | 26 of 200 |
| `X*Y*Z` | 15.1 | 157.5 | 33.1 | 200 of 200 |
| `*X*` | 462.2 | 462.2 | 476.4 | 64 of 200 |

For the forms with one wildcard, the permuterm candidates are the matches, and 97 to 98 percent of the bigram candidates match. For two wildcards the order reverses. The permuterm lookup uses only the first and last pieces, and 10 percent of its candidates match. The bigram query uses all three pieces, and 46 percent of its candidates match. The trigram index could not be used for 382 of the 1,000 patterns, including all 200 with two wildcards, because the pieces of these patterns are short, one to four characters. Where it could be used on a pattern with a single piece, it returned almost only matches: 100 percent, after rounding, for the forms `X*`, `*X` and `*X*`. On the 174 `X*Y` patterns where it could be used, only 8 percent of its candidates matched. In 91 of those 174 patterns only one piece was long enough to give a trigram, and their candidates matched 7 percent; in the other 83, where both pieces gave trigrams, 99 percent matched. These shares describe this sample of short patterns on this vocabulary and are not general constants.

## What a wildcard costs after its terms are found

Finding the terms is the smaller part of the work. Each matching term then has its own postings list, the list of documents that contain it, and the query is the OR of all of them. On Reuters-21578, with 725,793 postings in all:

| Pattern | Matching terms | Postings to read | Share of the index | Distinct documents |
|---|---|---|---|---|
| `mon*` | 70 | 2,946 | 0.4% | 2,222 |
| `*mon` | 16 | 781 | 0.1% | 770 |
| `m*n` | 159 | 6,148 | 0.8% | 5,474 |
| `m*n*r` | 31 | 788 | 0.1% | 747 |
| `s*` | 2,990 | 72,247 | 10.0% | 10,342 |
| `*s` | 4,854 | 121,279 | 16.7% | 10,679 |
| `*e*` | 16,373 | 348,202 | 48.0% | 10,719 |

A selective pattern costs little. A careless one, such as a single letter and a `*`, reads a tenth of the index and returns 10,342 of the 10,788 stories, an answer of no use to anyone. The cost is set by how many terms the pattern expands to, and the searcher rarely knows that number in advance. Manning, Raghavan and Schütze (2008, §3.2.2, p. 55) add that wildcards combined with Boolean operators, as in `re*d AND fe*ri`, mean a conjunction of disjunctions: every document that contains any term matching the first pattern and any term matching the second.

Systems respond in three ways.

- **They limit where the wildcard may stand, or prepare for it.** Lucene's `WildcardQuery` documentation warns that the query "can be slow, as it needs to iterate over many terms", and that to prevent extremely slow queries a wildcard term "should not start with the wildcard `*`" (Apache Software Foundation, Lucene 10.0.0 documentation). The query is compiled to a finite-state machine: `WildcardQuery` extends `AutomatonQuery`, which enumerates the term dictionary "in an intelligent way to reduce the number of comparisons", about four comparisons for the regular expression `[dl]og?` in the documentation's example. Solr's Reversed Wildcard Filter also indexes each token reversed, beside the original by default, "to provide faster leading wildcard and prefix queries", which is the reverse tree of this page (Apache Software Foundation, Solr Reference Guide).
- **They limit the expansion.** [[how-this-search-works|This site's own search]] accepts a trailing wildcard only, after at least two letters, as in `mon*`; a `*` anywhere else, or after a single letter, is read as a break between words, so `*mon` searches for *mon* and `m*n` for the separate words *m* and *n*. It finds the matching words by binary search in a sorted list of the words its pages use, as in the prefix lookup above, takes them most frequent first, and keeps at most 64 of their index terms for matching and the 16 most frequent of those for scoring (16 in the instant results shown while a query is typed).
- **They keep the feature out of the way.** Manning, Raghavan and Schütze observe that search engines which support such queries most commonly place them behind an advanced interface that most users never use, because exposing them encourages users to type wildcards they do not need, such as a prefix of their query followed by `*`, which increases the processing load on the engine (§3.2.2, pp. 55–56).

One more point follows from where the pattern is matched. A wildcard is matched against the dictionary's terms, so on an index of stems it matches stems, not the words of the text. The Reuters vocabulary of this page is unstemmed. A system that stems and also offers wildcards on whole words keeps the unstemmed words as well, as this site's search does with its sorted list of surface words, each mapped to its index term.

## Terms used on this page

- **Wildcard query**: a query word in which `*` stands for any string of characters, including the empty one.
- **Trailing and leading wildcard**: a `*` at the end of the pattern (`mon*`) or at its start (`*mon`).
- **Dictionary**: the list of a collection's distinct terms, each pointing to its postings list.
- **Hash table**: a dictionary that stores each term at a position computed from the term.
- **Search tree, B-tree, B+-tree**: dictionaries that keep terms sorted; a B-tree lets a node have between $a$ and $b$ children, and a B+-tree keeps all terms in linked leaves.
- **Reverse tree**: a search tree over the terms written backwards, so that a suffix becomes a prefix.
- **Rotation**: a string formed by moving characters from the front of a term, marked with `$` at its end, to the back.
- **Permuterm index**: a search tree over every rotation of every term, each pointing to its term.
- **k-gram**: a sequence of $k$ characters, taken from a term written with `$` at both ends.
- **k-gram index**: an index from each k-gram to the sorted list of terms that contain it.
- **Candidate**: a term returned by an index lookup that has not yet been checked against the pattern.
- **Post-filtering step**: the string match that removes candidates which do not match the pattern.

## Worked problems

The first six problems are Exercises 3.1 to 3.6 of Manning, Raghavan and Schütze (2008, §3.2, p. 56), restated and solved in our own words. The seventh is posed on this page's twenty terms. The script checks every answer except that of Problem 4, which has no numbers of its own.

**Problem 1 (adapted from Exercise 3.1).** In the permuterm index each rotation points to the term or terms it was derived from. How many terms can one rotation point to?

*Solution.* Exactly one. A rotation of a marked term contains the end marker `$` once, since terms contain no `$`. Let the rotation be $u$, then `$`, then $v$. It arose by moving a front part of the marked term to the back, so the marked term is $v$, then $u$, then `$`, and the term is $v$ followed by $u$. The rotation therefore determines its term: move everything up to and including the `$` to the back and remove the marker. Two different terms cannot share a rotation. The script confirms that the 233,179 rotations of the Reuters vocabulary are all distinct.

**Problem 2 (adapted from Exercise 3.2).** Write down the permuterm index entries generated by the term *mama*.

*Solution.* There are five: `mama$`, `ama$m`, `ma$ma`, `a$mam`, `$mama`. The marked term `mama$` has five characters, and each rotation moves one more character from the front to the back. All five are different strings, although *mama* repeats itself, because the single `$` falls in a different place in each.

**Problem 3 (adapted from Exercise 3.3).** Which key is looked up in a permuterm index for the query `s*ng`?

*Solution.* The key `ng$s`: all rotations that begin with it. The query has the form `X*Y` with X the letter *s* and Y the letters *ng*. Its marked form is `s*ng$`, and rotating the `*` to the end gives `ng$s*`. A rotation beginning with `ng$s` belongs to a term that ends with *ng* and begins with *s*. On the Reuters vocabulary the lookup returns 219 terms, among them *saying*, *selling* and *samsung*, and they are exactly the terms the regular expression finds.

**Problem 4 (adapted from Exercise 3.4).** The postings lists of a k-gram index hold their terms in dictionary order. Why is that order useful?

*Solution.* Because a Boolean query on the k-gram index is an intersection of these lists, and two lists sorted in the same order can be intersected in one pass. A pointer walks along each list, and at every step the pointer at the smaller term moves on, so lists of lengths $x$ and $y$ need at most $x + y - 1$ comparisons. [[postings-intersection|Intersecting Postings Lists]] derives that bound for lists of docIDs, and terms in dictionary order are compared the same way. Without a shared order, each term of one list would have to be sought in the whole of the other.

**Problem 5 (adapted from Exercise 3.5).** For the query `fi*mo*er`, give the Boolean query on a bigram index. Then name a term that the permuterm lookup for this query returns but that does not satisfy the Boolean query.

*Solution.* The Boolean query is `$f AND fi AND mo AND er AND r$`, and *filibuster* is such a term. The pattern with its markers is `$fi*mo*er$`. Its three pieces `$fi`, `mo` and `er$` give the bigrams `$f`, `fi`; `mo`; and `er`, `r$`. The permuterm lookup uses the key `er$fi`, which finds every term that begins with *fi* and ends with *er*. *Filibuster* is one, and it contains no *mo*, so it lacks the bigram `mo` and fails the Boolean query. *Fishmonger* passes both. On the Reuters vocabulary the permuterm lookup returns 16 candidates, *filibuster* among them, and its check rejects them all; the bigram query returns none. Both methods reach the same empty answer, and the bigram index does so without a check, because it used the middle piece.

**Problem 6 (adapted from Exercise 3.6).** Give a term that the conjunction of bigrams for `mon*h` returns although it does not match the pattern.

*Solution.* *Moonish* is one. The pattern with its markers is `$mon*h$`, whose bigrams are `$m`, `mo`, `on` and `h$`. *Moonish*, written `$moonish$`, contains all four: `$m` and `mo` at its start, `on` in the middle and `h$` at its end. It does not begin with *mon*, because its third letter is *o*, so the post-filtering step rejects it. The bigrams `mo` and `on` are present but not adjacent, which is the gap between "contains each piece" and "matches the pattern" that every k-gram query leaves for the check. A true match such as *month* passes both the conjunction and the check. (The exercise asks for a sentence; a k-gram index over the dictionary returns terms, and a sentence containing *moonish* is a false match for the same reason.)

**Problem 7.** Answer `s*on` on the twenty terms with the two trees, with the permuterm index, and with the bigram index.

*Solution.* All three give *salmon*, *salomon*, *simon*.

*Trees.* The forward tree gives the terms beginning with *s*: *salmon*, *salomon*, *simon*. The reverse tree, with the prefix *no*, gives the terms ending with *on*: *common*, *motion*, *salmon*, *salomon*, *simon*. The intersection is the first set. Each of its terms has at least three letters, the length of *s* and *on* together, so the length test removes nothing.

*Permuterm.* The key is `on$s`. Three rotations begin with it: `on$salm`, `on$salom` and `on$sim`, pointing to *salmon*, *salomon* and *simon*.

*Bigram index.* The pieces `$s` and `on$` give the query `$s AND on AND n$`. The list of `$s` has 3 terms, that of `n$` has 8, and that of `on` has 9. Intersecting them, starting with the shortest, leaves *salmon*, *salomon*, *simon*. Each is checked against the pattern and passes.

## A pattern is answered by turning it into a key, then checking what the key missed

Every method on this page answers a wildcard by turning the letters the pattern knows into a key that a sorted or inverted structure can look up. Where the key captures the whole pattern, the lookup is exact: a prefix is one run of a sorted dictionary, which a hash table cannot offer because it scatters neighbors, and a rotation turns any pattern with one wildcard into one prefix of the permuterm index, at the price of a key for every letter of every term (233,179 for the 29,187 Reuters terms). Where the key captures only part of the pattern, a string match on the candidates restores exactness: the length test after intersecting the forward and reverse trees, the check after a permuterm lookup for two wildcards, the post-filtering step that removes *retired* from `red*`. Manning, Raghavan and Schütze describe both general indexes in these terms, as a lookup whose answer is a superset of the matching terms, followed by a check (§3.2.1, p. 53). On this page's reading, the methods differ less in whether they check than in how much of the pattern their keys use and how much they leave to the check: on the random two-wildcard patterns, 10 percent of the permuterm candidates matched, because its key uses only the pattern's ends, and 46 percent of the bigram candidates, because its query uses every piece. Zobel, Moffat and Sacks-Davis built their case for the k-gram index on the same balance: in main memory the check is cheap enough for the index to be a crude filter. Once the terms are found, the cost moves to their postings, and `s*` expands to 2,990 terms and a tenth of the index.

[[inverted-index|The Inverted Index]] establishes what each dictionary entry points to, the postings lists whose union a wildcard reads, and proves the bound on binary search used here. [[dictionary-compression|Dictionary Compression]] stores the sorted dictionary as one string, in blocks with shared prefixes coded once, which keeps prefix lookup possible while roughly halving the dictionary. [[spelling-correction|Spelling Correction and Phonetic Matching]] uses the k-gram index for its other purpose, finding dictionary terms that share many k-grams with a misspelled word.

## References

- Apache Software Foundation. *Apache Lucene* 10.0.0 core API documentation: classes `WildcardQuery` and `AutomatonQuery`. https://lucene.apache.org/core/10_0_0/core/ Accessed 20 December 2026.
- Apache Software Foundation. *Apache Solr Reference Guide*: Filters, Reversed Wildcard Filter. https://solr.apache.org/guide/solr/latest/indexing-guide/filters.html Accessed 20 December 2026.
- Bayer, R., and McCreight, E. (1972). Organization and maintenance of large ordered indexes. *Acta Informatica*, 1(3), 173–189. Consulted as the 1970 Boeing Scientific Research Laboratories report, *Organization and maintenance of large ordered indices* (Mathematical and Information Sciences Report No. 20).
- Bratley, P., and Choueka, Y. (1982). Processing truncated terms in document retrieval systems. *Information Processing and Management*, 18(5), 257–266. Cited from Zobel, Moffat and Sacks-Davis (1993).
- Comer, D. (1979). The ubiquitous B-tree. *ACM Computing Surveys*, 11(2), 121–137.
- Croft, W. B., Metzler, D., and Strohman, T. (2010). *Search Engines: Information Retrieval in Practice*, §6.1 (p. 188). Addison-Wesley. Authors' PDF edition.
- Ferragina, P., and Venturini, R. (2007). Compressed permuterm index. In *Proceedings of SIGIR 2007*, 535–542. Abstract only.
- Garfield, E. (1976). The Permuterm Subject Index: An autobiographical review. *Journal of the American Society for Information Science*, 27(5–6), 288–291. Reprinted in *Essays of an Information Scientist*, vol. 3 (1977–78), pp. 70–75; page numbers follow the reprint.
- Gonnet, G., and Baeza-Yates, R. (1991). *Handbook of Algorithms and Data Structures*, 2nd edition. Addison-Wesley. Cited from Zobel, Moffat and Sacks-Davis (1993).
- Lewis, D. D. (1997). Reuters-21578 text categorization test collection, distribution 1.0.
- Manning, C. D., Raghavan, P., and Schütze, H. (2008). *Introduction to Information Retrieval*, §§3.1–3.2 (pp. 49–56, including Exercises 3.1–3.6) and §3.5 (p. 65). Cambridge University Press. Online edition (2009); page and exercise numbers follow it.
- Zobel, J., Moffat, A., and Sacks-Davis, R. (1993). Searching large lexicons for partially specified terms using compressed inverted files. In *Proceedings of the 19th International Conference on Very Large Data Bases (VLDB 1993)*, Dublin, 290–301.
