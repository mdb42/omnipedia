---
title: Cosets and Lagrange's Theorem
summary: The translates gH of a subgroup H split a group into pieces of equal size. Left and right cosets in the octagon's group D_8, where they differ, and in Z_36, where they are congruence classes; congruence modulo a subgroup and the index. Lagrange's theorem that the order of a subgroup divides the order of a finite group, and its corollaries: element orders divide the group order, groups of prime order are cyclic, and Euler's and Fermat's theorems. The converse fails in A_4; orbit-stabilizer and the Rubik's cube group. Worked problems on cosets in U(16), S_5, a cyclic group of order 15 and Z_6 x D_3, and on the subgroups of Z_12.
tags: abstract algebra, groups, cosets, Lagrange's theorem, index, Euler's theorem, Fermat's little theorem, orbit-stabilizer, proofs
parent: cosets-and-quotient-groups
---

For a subgroup $H$ of a group $G$, the left cosets $gH$ partition $G$ into pieces of exactly $\lvert H \rvert$ elements, and $aH = bH$ exactly when $a^{-1}b \in H$. The right cosets $Hg$ partition $G$ in the same way and are as many, but they need not be the same sets: in the octagon's group $D_8$, $rH \ne Hr$ for $H = \{1, r^4, s, r^4 s\}$. Lagrange's theorem follows: for a finite group, $\lvert G \rvert = [G : H] \cdot \lvert H \rvert$, so the order of every subgroup and of every element divides $\lvert G \rvert$. Hence every group of prime order is cyclic, and Euler's and Fermat's theorems hold. The converse fails: $A_4$, of order 12, has no subgroup of order 6. For a finite group of permutations, $\lvert G \rvert = \lvert Gx \rvert \cdot \lvert G_x \rvert$ (orbit-stabilizer).

The sixteen symmetries of the stop sign's octagon fall into two sets of eight: the rotations $1, r, \ldots, r^7$ and the reflections $s, rs, \ldots, r^7 s$ ([[dihedral-groups]]). The rotations form a subgroup. The reflections do not, but they are a copy of it moved over: multiplying every rotation on the right by $s$ produces every reflection, once each. In $\mathbb{Z}_{36}$ the multiples of 4 form a subgroup of 9 elements. Adding 1, 2 or 3 to each of them produces three more sets of 9, and the four sets fill $\mathbb{Z}_{36}$ without overlap. Each time, a subgroup and its translates cut the group into pieces of the same size. Does every subgroup cut every group this way, and what does that force on the sizes of subgroups?

The translates are called **cosets**, and the answer to the first question is yes. The answer to the second is the first general theorem about finite groups: the order of a subgroup divides the order of the group. That is **Lagrange's theorem**, and it constrains every finite group:

- a group of order 16 has no subgroup of order 6 and no element of order 3;
- a group of prime order has no subgroups other than the two it must have, and is therefore cyclic;
- for every unit $a$ modulo $n$, $a^{\varphi(n)} \equiv 1$. This is Euler's theorem from [[fermats-little-theorem]], recovered as a fact about the group $U(n)$.

First we define cosets and see in $D_8$ that left and right cosets can differ. Then we prove that the cosets split a group into equal pieces, which is Lagrange's theorem. Finally we follow its consequences, from the orders of elements to the orbit-stabilizer relation behind the order of the Rubik's cube group.

This is the first article of [[cosets-and-quotient-groups|Cosets, Normal Subgroups and Quotient Groups]], and the home of cosets of a subgroup and of Lagrange's theorem. It covers §8.1 of the course text (Hungerford, 2014), with Judson (2026, Chapter 6) as a free companion. The course text works with right cosets $Ka$. This article, like Judson and the class sessions, uses left cosets $gH$, and every statement holds with the sides exchanged. It uses [[subgroups-and-cyclic-groups]] and the [[equivalence-relations-and-partitions|equivalence relations]] of an earlier unit.

## Cosets

**Definition.** Let $H$ be a subgroup of a group $G$ and $g \in G$. The **left coset** of $H$ with representative $g$ is

$$gH = \{\, gh : h \in H \,\},$$

and the **right coset** is $Hg = \{\, hg : h \in H \,\}$. In an additive group they are written $g + H$ and $H + g$, and they are equal, since addition is commutative.

The subgroup itself is a coset, $H = eH = He$. It is the only coset that is a subgroup, since a coset containing $e$ is $H$ itself, as shown below. Two families of examples have been met already.

**Congruence classes.** In $\mathbb{Z}$, the cosets of $n\mathbb{Z}$ are the sets $a + n\mathbb{Z}$, which are the [[congruence-modulo-n|congruence classes modulo $n$]]. In $\mathbb{Z}_{36}$, the subgroup $\langle 4 \rangle$ of multiples of 4 has the four cosets

| Coset | Elements |
|---|---|
| $0 + \langle 4 \rangle$ | 0, 4, 8, 12, 16, 20, 24, 28, 32 |
| $1 + \langle 4 \rangle$ | 1, 5, 9, 13, 17, 21, 25, 29, 33 |
| $2 + \langle 4 \rangle$ | 2, 6, 10, 14, 18, 22, 26, 30, 34 |
| $3 + \langle 4 \rangle$ | 3, 7, 11, 15, 19, 23, 27, 31, 35 |

Each is the set of classes with a given remainder modulo 4. Since 4 divides 36, that remainder is well defined on $\mathbb{Z}_{36}$. The [[quotient-rings|cosets of an ideal]] were sets of exactly this kind, $a + I$, for the additive group of a [[rings|ring]].

**Rotations and reflections.** In $D_8$, the rotation subgroup $\langle r \rangle$ has two left cosets: $\langle r \rangle$ itself, and $s\langle r \rangle = \{ s r^a \} = \{ r^{-a} s \}$, which is the set of all eight reflections, since $-a$ runs over all exponents modulo 8 as $a$ does. No other left coset exists. For a rotation $g = r^b$, $g\langle r \rangle = \{ r^{b+a} \}$ is the set of rotations. For a reflection $g = r^b s$, $g\langle r \rangle = \{ r^b s r^a \} = \{ r^{b-a} s \}$ is the set of reflections. The right cosets are the same two sets: $\langle r \rangle r^b = \{ r^{a+b} \}$ is the set of rotations, and $\langle r \rangle r^b s = \{ r^{a+b} s \}$ is the set of reflections.

### Left and right cosets can differ

Is $gH$ always the same set as $Hg$? In a nonabelian group it need not be. Take the subgroup

$$H = \langle r^4, s \rangle = \{1, \; r^4, \; s, \; r^4 s\}$$

of $D_8$, of order 4, made of the half turn, the identity and the reflections in two perpendicular mirror lines. Its left cosets are computed with the rule $r^a \cdot r^b s = r^{a+b}s$. Its right cosets need the rule $s r^a = r^{-a} s$ of [[dihedral-groups]] as well; for example $Hr$ contains $sr = r^{-1}s = r^7 s$. The row of $r$, in full:

$$rH = \{r \cdot 1, \; r \cdot r^4, \; r \cdot s, \; r \cdot r^4 s\} = \{r, \; r^5, \; rs, \; r^5 s\},$$

$$Hr = \{1 \cdot r, \; r^4 \cdot r, \; s \cdot r, \; r^4 s \cdot r\} = \{r, \; r^5, \; r^7 s, \; r^3 s\},$$

where $r^4 s \cdot r = r^4 r^{-1} s = r^3 s$. The script computes all four rows:

| Representative | Left coset $gH$ | Right coset $Hg$ |
|---|---|---|
| $1$ | $1, r^4, s, r^4 s$ | $1, r^4, s, r^4 s$ |
| $r$ | $r, r^5, rs, r^5 s$ | $r, r^5, r^3 s, r^7 s$ |
| $r^2$ | $r^2, r^6, r^2 s, r^6 s$ | $r^2, r^6, r^2 s, r^6 s$ |
| $r^3$ | $r^3, r^7, r^3 s, r^7 s$ | $r^3, r^7, rs, r^5 s$ |

{{figure: cosets-in-d8.svg | The 16 symmetries of the octagon, rotations above and reflections below, each lettered and outlined by the coset of $H = \langle r^4, s \rangle$ that contains it: left cosets gH in the upper panel and right cosets Hg in the lower one. Notice that both families split the group into four pieces of four, and both group the rotations in the same pairs r^a, r^(a+4). Then compare the reflections: rH contains rs and r^5 s, while Hr contains r^3 s and r^7 s.}}

Both families consist of four sets of four that fill $D_8$ without overlap, but they are different families. The left coset $rH$ and the right coset $Hr$ share the rotations $r, r^5$ and differ in their reflections. For $g = r^2$ the two cosets agree. In fact $gH = Hg$ holds for exactly eight of the sixteen elements, those of $\langle r^2, s \rangle$. For $g = r^a$,

$$gH = \{r^a, \; r^{a+4}, \; r^a s, \; r^{a+4}s\}, \qquad Hg = \{r^a, \; r^{a+4}, \; r^{-a}s, \; r^{4-a}s\},$$

and for $g = r^a s$,

$$gH = \{r^a s, \; r^{a+4}s, \; r^a, \; r^{a+4}\}, \qquad Hg = \{r^a s, \; r^{a+4}s, \; r^{-a}, \; r^{4-a}\}.$$

In both cases the two sets agree exactly when $\{a, a+4\} = \{-a, 4-a\}$ modulo 8. That happens when $2a \equiv 0$ or $2a \equiv 4 \pmod 8$, that is, when $a$ is even: for the four rotations $r^a$ and the four reflections $r^a s$ with $a$ even, which are the elements of $\langle r^2, s \rangle$. The script confirms the count. Subgroups for which left and right cosets always agree are the normal subgroups of the [[normal-subgroups-and-quotient-groups|next article]].

On either side, the cosets were pieces of one size that did not overlap. The next two sections prove that this always happens.

## Congruence modulo a subgroup

The cosets of $H$ are the classes of an equivalence relation, as the congruence classes modulo $n$ were.

**Definition.** Let $H \le G$. For $a, b \in G$, say $a$ is **congruent to $b$ modulo $H$** if $a^{-1}b \in H$.

In additive notation the condition reads $-a + b \in H$, or $b - a \in H$. For $H = n\mathbb{Z}$ that is ordinary congruence modulo $n$, and for an ideal $I$ it is [[quotient-rings|congruence modulo $I$]]. In a nonabelian group the order of the factors matters: the condition $ab^{-1} \in H$, which the course text uses, describes the right cosets instead.

**Theorem.** Congruence modulo $H$ is an equivalence relation on $G$, and the equivalence class of $a$ is the left coset $aH$.

The idea: the three properties of an equivalence relation are the three subgroup properties (identity, inverses, closure) read through the element $a^{-1}b$.

*Proof.* *Reflexive:* $a^{-1}a = e \in H$. *Symmetric:* if $a^{-1}b \in H$, then its inverse $(a^{-1}b)^{-1} = b^{-1}a$ is in $H$, by the [[basic-properties-of-groups|reversal rule]] and closure of $H$ under inverses. *Transitive:* if $a^{-1}b \in H$ and $b^{-1}c \in H$, then their product $a^{-1}b\,b^{-1}c = a^{-1}c$ is in $H$.

*The class of $a$.* If $b$ is congruent to $a$, then $a$ is congruent to $b$ by symmetry, so $h = a^{-1}b$ is in $H$ and $b = ah \in aH$. Conversely, an element $ah$ of $aH$ satisfies $a^{-1}(ah) = h \in H$, so $a$ is congruent to $ah$, and by symmetry $ah$ is congruent to $a$. So the class of $a$ is exactly $aH$. $\blacksquare$

Because the classes of an equivalence relation partition the set they live in ([[equivalence-relations-and-partitions]]), the left cosets of $H$ partition $G$: every element lies in exactly one of them. The theorem also gives a practical test for when two cosets are the same.

**Corollary.** For $a, b \in G$ the following are equivalent:

1. $aH = bH$;
2. $b \in aH$;
3. $a^{-1}b \in H$;
4. $aH$ and $bH$ have an element in common.

The idea: each statement says, in its own way, that $a$ and $b$ lie in the same class.

*Proof.* Statements 2 and 3 both say that $b$ lies in the class of $a$, by the theorem. If 3 holds, $a$ and $b$ are in the same class, so their classes $aH$ and $bH$ are equal, which is 1. If 1 holds, then $b = be \in bH = aH$, which is 2, and in particular $b$ is a common element, which is 4. If 4 holds, a common element $c$ is congruent to both $a$ and $b$, so $a$ and $b$ are congruent to each other, which is 3. $\blacksquare$

So two cosets are either equal or disjoint, and **any element of a coset can serve as its representative**: if $b \in aH$, then $bH = aH$. A coset has many names, one for each of its elements, and none of them is the correct one. With $a = e$, a coset $bH$ equals $H$ exactly when $b \in H$. That is why $H$ is the only coset containing $e$, and the only coset that is a subgroup. Back to the table above: $r^3 H$ contains $r^7 s$, as the test confirms: $(r^3)^{-1} r^7 s = r^4 s \in H$. And $r^3 s$ is not in $rH$, since $r^{-1} \cdot r^3 s = r^2 s \notin H$.

### Right cosets

The mirror statements hold for right cosets, with $ab^{-1}$ in place of $a^{-1}b$.

**Proposition.** Let $H \le G$. The relation "$ab^{-1} \in H$" between elements $a, b$ of $G$ is an equivalence relation, and the class of $a$ is the right coset $Ha$. So the right cosets of $H$ partition $G$, and $Ha = Hb$ exactly when $ab^{-1} \in H$.

The idea: the proof for left cosets, with every product written in the other order.

*Proof.* *Reflexive:* $aa^{-1} = e \in H$. *Symmetric:* if $ab^{-1} \in H$, then its inverse $(ab^{-1})^{-1} = ba^{-1}$ is in $H$. *Transitive:* if $ab^{-1} \in H$ and $bc^{-1} \in H$, then their product $ab^{-1}\,bc^{-1} = ac^{-1}$ is in $H$.

*The class of $a$.* If $b$ is related to $a$, then $h = ba^{-1}$ is in $H$ by the definition of the relation, and $b = ha \in Ha$. Conversely, an element $ha$ of $Ha$ satisfies $(ha)a^{-1} = h \in H$, so it is related to $a$. So the class of $a$ is exactly $Ha$. The classes of an equivalence relation partition the set ([[equivalence-relations-and-partitions]]), and two elements have the same class exactly when they are related. That is the statement that $Ha = Hb$ exactly when $ab^{-1} \in H$. $\blacksquare$

These are the course text's Theorems 8.1 and 8.2 and Corollary 8.3. In the table above, $Hr$ contains $r^7 s$, and the test agrees: $r \cdot (r^7 s)^{-1} = r \cdot r^7 s = r^8 s = s \in H$, since a reflection is its own inverse.

On either side, the cosets never partly overlap. The next section shows that they also all have the same size.

## All cosets have the same size

**Lemma.** For every $g \in G$, the map $h \mapsto gh$ is a bijection from $H$ onto $gH$. In particular, if $H$ is finite, every left coset of $H$ has exactly $\lvert H \rvert$ elements, and so does every right coset.

The idea: multiplying by $g$ can be undone by multiplying by $g^{-1}$, so it never merges two elements.

*Proof.* The map is onto $gH$ by the definition of $gH$. It is one-to-one by left cancellation: $gh = gh'$ implies $h = h'$ ([[basic-properties-of-groups]]). So $gH$ has as many elements as $H$. For right cosets, the map $h \mapsto hg$ is onto $Hg$ by the definition of $Hg$, and it is one-to-one by right cancellation: $hg = h'g$ implies $h = h'$. So $Hg$ has as many elements as $H$ too. $\blacksquare$

The lemma is where cancellation is used. In a set with an operation but no cancellation, multiplying a set by an element can shrink it.

**Example (translates of a subset that is not a subgroup).** The translates $gS$ of the subset $S = \{1, r\}$ of $D_8$ still cover the group and still have two elements each, but they overlap. The cosets of a subgroup cover $G$, never partly overlap, and all have $\lvert H \rvert$ elements; of these three facts, only the first and the third survive for $S$, which is not a subgroup because $r \cdot r = r^2$ is not in it. Covering survives because $1 \in S$, so $g = g \cdot 1 \in gS$. Equal size survives because cancellation still holds, so $x \mapsto gx$ is one-to-one on $S$. Disjointness fails: $1S = \{1, r\}$ and $rS = \{r, r^2\}$ share $r$ without being equal. The script finds 16 different translates of 2 elements each, too many to be separate pieces of a 16-element group. Disjointness came from the equivalence relation, which needed the subgroup properties.

**Definition.** The **index** of $H$ in $G$, written $[G : H]$, is the number of left cosets of $H$ in $G$.

The index counts cosets, which may be infinitely many: $[\mathbb{Z} : n\mathbb{Z}] = n$ for $n \ge 1$, while $\{0\}$ has infinitely many cosets in $\mathbb{Z}$, the one-element sets $a + \{0\} = \{a\}$. The definition chose left cosets. Could a subgroup have more right cosets than left ones? The next proposition shows that it cannot.

**Proposition.** The rule $gH \mapsto Hg^{-1}$ is a well-defined bijection from the set of left cosets of $H$ onto the set of right cosets. So $H$ has as many right cosets as left cosets.

The idea: taking inverses of all the elements of a set turns the left coset $gH$ into the right coset $Hg^{-1}$, since $(gh)^{-1} = h^{-1}g^{-1}$.

*Proof.* By the proposition on right cosets, $Hx = Hy$ exactly when $xy^{-1} \in H$. Now $aH = bH$ holds exactly when $a^{-1}b \in H$, and $a^{-1}b = a^{-1}(b^{-1})^{-1}$, so this holds exactly when $Ha^{-1} = Hb^{-1}$. Read from left to right, this says the rule does not depend on the representative, so it is a function. Read from right to left, it says the rule is one-to-one. It is onto, since $Hg$ is the image of $g^{-1}H$. $\blacksquare$

Judson (2026, Theorem 6.1.8) proves the count with the same map.

## Lagrange's theorem

**Theorem (Lagrange).** Let $G$ be a finite group and $H$ a subgroup of $G$. Then

$$\lvert G \rvert = [G : H] \cdot \lvert H \rvert.$$

In particular, the order of every subgroup of $G$ divides the order of $G$, and $[G : H] = \lvert G \rvert / \lvert H \rvert$.

The idea: $G$ is cut into $[G : H]$ separate pieces of $\lvert H \rvert$ elements each.

*Proof.* Let $g_1 H, \ldots, g_k H$ be the different left cosets of $H$, so $k = [G : H]$. By the theorem on congruence modulo $H$, every element of $G$ lies in exactly one of them, so

$$\lvert G \rvert = \lvert g_1 H \rvert + \lvert g_2 H \rvert + \cdots + \lvert g_k H \rvert.$$

By the lemma, each of the $k$ terms equals $\lvert H \rvert$. $\blacksquare$

This is the course text's Theorem 8.5 and Judson's Theorem 6.2.2. The proof has three ingredients, each proved above: the cosets cover the group, they do not overlap, and they all have the same size. The theorem carries the name of Joseph-Louis Lagrange, whose memoir of 1770 to 1771 on the solution of equations studied permutations of the roots of polynomials ([[definition-of-a-group]]), long before groups had been defined.

Back to the opening examples. In $\mathbb{Z}_{36}$ the subgroup $\langle 4 \rangle$ gave $36 = 4 \cdot 9$, and in $D_8$ the subgroup $\langle r^4, s \rangle$ gave $16 = 4 \cdot 4$. The script checks the theorem on every subgroup of several groups met in this course:

| Group | Order | Subgroups | Orders of subgroups |
|---|---|---|---|
| $\mathbb{Z}_{36}$ | 36 | 9 | 1, 2, 3, 4, 6, 9, 12, 18, 36 |
| $D_8$ | 16 | 19 | 1, 2, 4, 8, 16 |
| $U(9)$ | 6 | 4 | 1, 2, 3, 6 |
| $U(45)$ | 24 | 16 | 1, 2, 3, 4, 6, 8, 12, 24 |

Lagrange's theorem also gives indices without listing a single coset. Take the [[rubiks-cube-group|Rubik's cube group]] $G$, of order 43,252,003,274,489,856,000. Every subgroup order in that article's table divides $\lvert G \rvert$. The subgroup $\langle U, D, R2, L2, F2, B2 \rangle$ of order 19,508,428,800 has index

$$\frac{43{,}252{,}003{,}274{,}489{,}856{,}000}{19{,}508{,}428{,}800} = 2{,}217{,}093{,}120.$$

These cosets are the pieces into which Rokicki, Kociemba, Davidson and Dethridge (2013, §4) divided the positions of the cube in their proof that every position can be solved in 20 moves.

## Consequences

The idea: each element generates a cyclic subgroup, so its order is a subgroup order too.

**Corollary.** Let $G$ be a finite group and $a \in G$. Then the order of $a$ divides $\lvert G \rvert$, and $a^{\lvert G \rvert} = e$.

*Proof.* The order of $a$ is the order of the cyclic subgroup $\langle a \rangle$ ([[subgroups-and-cyclic-groups]]), which divides $\lvert G \rvert$ by Lagrange's theorem. Write $\lvert G \rvert = \lvert a \rvert \cdot m$; then $a^{\lvert G \rvert} = (a^{\lvert a \rvert})^m = e^m = e$. $\blacksquare$

This is the course text's Corollary 8.6. The script confirms it for every element of $\mathbb{Z}_{36}$, $D_8$, $U(9)$, $U(32)$ and $U(45)$. The elements of $D_8$ have orders 1, 2, 4 and 8. Those of $U(32)$, also a group of order 16, have orders 1, 2, 4 and 8 as well, three of them of order 2. So neither group has an element of order 3 or 16. On the cube, the move $RU$ has order 105, and the move $R\,U2\,D'\,B\,D'$ has order 1260, the largest possible; both divide

$$\lvert G \rvert = 2^{27} \cdot 3^{14} \cdot 5^3 \cdot 7^2 \cdot 11,$$

and since 13 is not a factor, no move of the cube has order 13 or any multiple of 13.

[[cayleys-theorem|Cayley's theorem]] already contained a proof of this corollary. There the permutation $x \mapsto gx$ of $G$ was shown to split $G$ into cycles $\{x, gx, g^2 x, \ldots\}$, all of length $\lvert g \rvert$. Those cycles are the right cosets $\langle g \rangle x$, so that argument was Lagrange's theorem for a cyclic subgroup, counted with right cosets.

**Corollary.** Every group of prime order $p$ is cyclic, and is generated by each of its elements other than $e$. So every group of order $p$ is isomorphic to $\mathbb{Z}_p$.

The idea: the only divisors of $p$ are 1 and $p$, and only the identity has order 1.

*Proof.* Let $\lvert G \rvert = p$ and $a \ne e$. The order of $a$ divides $p$ and is not 1, so it is $p$, and the $p$ powers of $a$ fill $G$. A cyclic group of order $p$ is isomorphic to $\mathbb{Z}_p$ by the [[group-homomorphisms|classification of cyclic groups]]. $\blacksquare$

This is the course text's Theorem 8.7 and Judson's Corollary 6.2.4. For instance, any group with two elements is a copy of $\{1, -1\}$, the target of the sign of a permutation. The rotations of a heptagon, the seventh roots of unity and $\mathbb{Z}_7$ are one group up to isomorphism. A group of prime order has only the trivial subgroup and itself as subgroups, since no other orders are available.

### Euler's and Fermat's theorems

The group of units $U(n)$ consists of the classes modulo $n$ that are relatively prime to $n$, and has $\varphi(n)$ elements ([[definition-of-a-group]]).

**Corollary (Euler's theorem).** If $n \ge 2$ and $\gcd(a, n) = 1$, then $a^{\varphi(n)} \equiv 1 \pmod n$.

*Proof.* The class of $a$ lies in $U(n)$, a group of order $\varphi(n)$, so its $\varphi(n)$th power is the identity of $U(n)$, the class of 1, by the previous corollary. $\blacksquare$

**Corollary (Fermat's little theorem).** If $p$ is prime and $p \nmid a$, then $a^{p-1} \equiv 1 \pmod p$.

*Proof.* The greatest common divisor of $a$ and $p$ divides the prime $p$, so it is 1 or $p$, and it is not $p$ because $p \nmid a$. So $\gcd(a, p) = 1$, and Euler's theorem applies with $n = p$. Its exponent is $\varphi(p) = p - 1$, since each of the classes $1, \ldots, p - 1$ is relatively prime to $p$. $\blacksquare$

[[fermats-little-theorem|The article on Fermat's little theorem]] proved both by multiplying all the units together, an argument that uses commutativity. The proof by Lagrange's theorem needs only that the units form a group. It also says more: the order of each unit divides $\varphi(n)$.

**Example (the orders of the elements of $U(23)$).** $U(23)$ has order 22, so the order of each of its elements is one of the divisors of 22: 1, 2, 11 or 22. Lagrange's theorem allows these orders but does not promise that an element of each order exists. Here all four occur: the script finds one element of order 1, one of order 2, and 10 of each of the orders 11 and 22. Among the latter is 5, so $5^{22} \equiv 1 \pmod{23}$ with no smaller positive exponent.

In $U(45)$, of order $\varphi(45) = 24$, two allowed orders are missing. The script finds that the orders of its elements are 1, 2, 3, 4, 6 and 12, and that no element has order 8 or 24. Each of the orders that occur divides 12, so $a^{12} \equiv 1 \pmod{45}$ for every unit $a$, and Euler's exponent 24 is not the smallest that works. Lagrange's theorem gives a multiple of each order, not the order itself, a point the Fermat article made for $\mathbb{Z}_{21}$.

## The converse is false

A common misreading is "6 divides 12, so a group of order 12 has a subgroup of order 6." Lagrange's theorem says which orders a subgroup may have, not that each of them occurs.

For cyclic groups every divisor does occur, with exactly one subgroup of each order ([[subgroups-and-cyclic-groups]]). Every divisor also occurs in $D_8$ and in $U(45)$: in the table above, their subgroups take every order dividing 16 and 24. But not in every group.

**Proposition.** The alternating group $A_4$, of order 12, has no subgroup of order 6. So the converse of Lagrange's theorem is false: a divisor of the order of a finite group need not be the order of a subgroup.

The idea: a subgroup with only two cosets contains the square of every element, and in $A_4$ the squares include all eight 3-cycles, too many for a subgroup of order 6.

*Proof.* Suppose $H$ were a subgroup of $A_4$ of order 6. Its index is $12/6 = 2$, so it has exactly two left cosets. Let $g \in A_4$; we show that $g^2 \in H$. If $g \in H$, this is closure. If $g \notin H$, then $gH \neq H$, so the two left cosets are $H$ and $gH$, and $g^2$ lies in one of them. If $g^2$ were in $gH$, then $g^2 = gh$ for some $h \in H$, and cancelling $g$ on the left would give $g = h \in H$, which is false. So $g^2 \in H$.

Now let $\gamma = (x\;y\;z)$ be a 3-cycle on three of the four objects. It is even, since $(x\;y\;z) = (x\;z)(x\;y)$ is a product of two transpositions, so $\gamma \in A_4$. It has order 3, so $\gamma = \gamma^4 = (\gamma^2)^2$ is the square of the element $\gamma^2$ of $A_4$, and therefore $\gamma \in H$. There are eight 3-cycles on four objects: four choices of the object left fixed, and two cyclic orders of the other three. So $H$ would have at least eight elements, which contradicts $\lvert H \rvert = 6$. $\blacksquare$

The script confirms the proposition by exhaustive search. Of the 462 six-element subsets of $A_4$ that contain the identity, none is closed under multiplication. Its list of all subgroups of $A_4$ has orders 1, 2, 3, 4 and 12 only. Judson (2026, Proposition 6.2.7) gives another proof by hand. The [[normal-subgroups-and-quotient-groups|next article]] proves that a subgroup of index 2 is always normal, which is the key to many such arguments.

## Orbits and stabilizers

Lagrange's theorem counts more than subgroups. Many groups are groups of permutations of some set: $D_8$ permutes the eight vertices of the octagon, and the cube group permutes the 48 movable stickers. The same count tells how many places the symmetries can carry a given point to. For such a group $G$ acting on a set $X$ and a point $x \in X$:

- the **orbit** of $x$ is the set $G x = \{ g(x) : g \in G \}$ of points that $x$ can be carried to;
- the **stabilizer** of $x$ is $G_x = \{ g \in G : g(x) = x \}$, the elements that leave $x$ where it is.

The stabilizer is a subgroup: it contains the identity, if $g(x) = x$ and $h(x) = x$ then $gh(x) = g(x) = x$, and applying $g^{-1}$ to $g(x) = x$ gives $x = g^{-1}(x)$.

**Theorem (orbit-stabilizer).** If $G$ is a finite group of permutations of a set $X$ and $x \in X$, then

$$\lvert G \rvert = \lvert G x \rvert \cdot \lvert G_x \rvert.$$

Here is the idea in one sentence: two symmetries send $x$ to the same point exactly when they differ by a symmetry that fixes $x$, that is, when they lie in one left coset of the stabilizer.

*Proof.* For $g, h \in G$, $g(x) = h(x)$ holds exactly when $h^{-1}g(x) = x$, that is, when $h^{-1}g \in G_x$. By the coset test this means $gG_x = hG_x$. So the rule $gG_x \mapsto g(x)$ is well defined and one-to-one, and it is onto the orbit by the definition of the orbit. The left cosets of $G_x$ therefore correspond one to one with the points of the orbit. So $[G : G_x] = \lvert Gx \rvert$, and Lagrange's theorem gives the formula. $\blacksquare$

The proof shows more than the count: the symmetries sending $x$ to a given point $y$ form one left coset $gG_x$ of the stabilizer, for any $g$ with $g(x) = y$. A right coset need not be of this kind: in the example that follows, the right coset $\{1, s\}\,r^3 = \{r^3, r^5 s\}$ sends vertex 0 to 3 and to 5. Take $D_8$ acting on the vertex labels $0, \ldots, 7$. The orbit of vertex 0 is all eight vertices, and its stabilizer is $\{1, s\}$, the identity and the reflection in the mirror line through vertex 0. The formula reads $16 = 8 \cdot 2$, and the script confirms that the two symmetries taking vertex 0 to vertex 3 are $r^3$ and $r^3 s$, which form the left coset $r^3\{1, s\}$. Judson (2026, Theorem 14.1.11) states the theorem as $\lvert Gx \rvert = [G : G_x]$.

**Example (the stabilizer of an edge midpoint).** Exactly two symmetries of the octagon fix the midpoint of the edge from vertex 0 to vertex 1: the identity and the reflection $rs$. The rotation $r^k$ carries this midpoint to the midpoint of the edge from vertex $k$ to vertex $k + 1$, so its orbit is all eight edge midpoints, and its stabilizer has $16 / 8 = 2$ elements. The reflection $rs$ sends vertex $k$ to $1 - k$ and so exchanges vertices 0 and 1, which fixes the midpoint between them. The script confirms that the stabilizer is $\{1, rs\}$.

The relation explains the computation of the order of the cube group in [[rubiks-cube-group]]. The Schreier–Sims algorithm fixes a sticker, finds its orbit, and then works inside the stabilizer of that sticker. The first sticker can be carried to 24 positions, the stickers of the corner cubies, so its stabilizer has index 24 and order

$$\frac{43{,}252{,}003{,}274{,}489{,}856{,}000}{24} = 1{,}802{,}166{,}803{,}103{,}744{,}000.$$

Repeating the step inside each stabilizer, with a new sticker each time, until the stabilizer that remains is trivial, writes $\lvert G \rvert$ as the product of the eighteen orbit sizes that the cube article lists, the first 24 and the last 2.

## Worked problems

Problems 1 and 2 are from the course's assignments on groups, and Problems 3 to 5 are from the course's final exam. Each is solved in full from the results of this unit and of [[groups|Groups]].

**Problem 1.** Let $G = U(16)$ and $H = \langle 7 \rangle$. List the cosets of $H$ in $G$, and write the equation of Lagrange's theorem for them.

The units modulo 16 are the classes of the odd numbers, since $\gcd(a, 16) = 1$ exactly when $a$ is odd:

$$U(16) = \{1, 3, 5, 7, 9, 11, 13, 15\}, \qquad \lvert G \rvert = 8.$$

Since $7^2 = 49 = 3 \cdot 16 + 1$, the element 7 has order 2, and $H = \{1, 7\}$. The group $U(16)$ is abelian, so the left coset $gH$ and the right coset $Hg$ are the same set, $\{g, 7g\}$. We take $H$ first, and then each time the smallest element not yet listed as the next representative:

| Representative $g$ | $7g$ modulo 16 | Coset $gH$ |
|---|---|---|
| 1 | $7$ | $\{1, 7\}$ |
| 3 | $21 = 16 + 5$ | $\{3, 5\}$ |
| 9 | $63 = 3 \cdot 16 + 15$ | $\{9, 15\}$ |
| 11 | $77 = 4 \cdot 16 + 13$ | $\{11, 13\}$ |

The four cosets have two elements each, do not overlap, and together contain all eight elements of $G$, so the list is complete. The other four elements name the same cosets: $5H = 3H$, $7H = H$, $13H = 11H$ and $15H = 9H$, because each of 5, 7, 13 and 15 lies in the coset named. The coset test agrees. For example $3^{-1} = 11$ in $U(16)$, since $3 \cdot 11 = 33 = 2 \cdot 16 + 1$, and $3^{-1} \cdot 5 = 55 = 3 \cdot 16 + 7$, which is in $H$; so $3H = 5H$. The index is $[G : H] = 4$, and Lagrange's theorem reads

$$\lvert G \rvert = [G : H] \cdot \lvert H \rvert, \qquad 8 = 4 \cdot 2.$$

**Problem 2.** Let $G = S_5$ and $H = \langle \tau \rangle$ with $\tau = (1\;3\;5)(2\;4)$. Find the number of cosets of $H$ in $G$ without listing them, and write the equation of Lagrange's theorem.

$S_5$ has $5! = 120$ elements. The generator $\tau$ is a product of disjoint cycles of lengths 3 and 2, so its order is $\operatorname{lcm}(3, 2) = 6$ ([[symmetric-groups]]), and the cyclic subgroup $H$ has 6 elements, the powers of $\tau$. Since the two cycles commute, $\tau^k = (1\;3\;5)^k (2\;4)^k$:

$$\tau = (1\;3\;5)(2\;4), \quad \tau^2 = (1\;5\;3), \quad \tau^3 = (2\;4), \quad \tau^4 = (1\;3\;5), \quad \tau^5 = (1\;5\;3)(2\;4), \quad \tau^6 = e.$$

By Lagrange's theorem the number of left cosets of $H$ is

$$[G : H] = \frac{\lvert G \rvert}{\lvert H \rvert} = \frac{120}{6} = 20, \qquad \text{and} \qquad 120 = 20 \cdot 6.$$

$H$ has 20 right cosets as well, since a subgroup has as many right cosets as left cosets. The two families of 20 are different, although both partition $S_5$ into sets of 6. Being nonabelian does not by itself force this (the rotations of $D_8$ have equal left and right cosets), so it needs an example: $(1\;2)H \neq H(1\;2)$. Since $(1\;2)$ lies in both, and the right cosets are disjoint, $(1\;2)H$ is then not a right coset at all. The left coset contains $(1\;2)\tau$. If that element were $h(1\;2)$ for some $h \in H$, then $h = (1\;2)\,\tau\,(1\;2)^{-1} = (2\;3\;5)(1\;4)$, the permutation $\tau$ with 1 and 2 exchanged in its cycles ([[symmetric-groups]]). It sends 1 to 4, while every power of $\tau$ listed above sends 1 to 1, 3 or 5. So $(1\;2)\tau$ is not in $H(1\;2)$. The script counts 20 cosets on each side and finds that $gH = Hg$ for only 12 of the 120 elements $g$.

**Problem 3.** Let $G = \langle a \rangle$ be a cyclic group, written multiplicatively, whose generator $a$ has order 15. Nothing else about $G$ is given. Let $H = \langle a^3 \rangle$. List the distinct cosets of $H$ in $G$ with their elements, and write the equation of Lagrange's theorem for them.

The group is abstract, so the solution uses only the order of $a$ and the general theorems on powers. It holds in every cyclic group of order 15, whatever its elements are.

*The elements of $G$.* By the [[basic-properties-of-groups|theorem on orders]], an element of order 15 has exactly 15 different powers, $e, a, a^2, \ldots, a^{14}$, and $a^i = a^j$ exactly when $i \equiv j \pmod{15}$. Since $G = \langle a \rangle$ is the set of powers of $a$,

$$G = \{e, \; a, \; a^2, \; \ldots, \; a^{14}\}, \qquad \lvert G \rvert = 15,$$

and an exponent may be replaced by its remainder modulo 15.

*The subgroup $H$.* For $m \ge 1$, the power $(a^3)^m = a^{3m}$ is $e$ exactly when $15 \mid 3m$, that is, when $5 \mid m$. The least such $m$ is 5, so $a^3$ has order 5. The [[basic-properties-of-groups|formula for the order of a power]] agrees: $15/\gcd(15, 3) = 5$. So $H$ has the five elements

$$H = \{e, \; a^3, \; a^6, \; a^9, \; a^{12}\},$$

and the next power is $a^{15} = e$ again.

*The cosets.* A cyclic group is abelian ([[subgroups-and-cyclic-groups]]), so $a^i H = H a^i$, and left and right cosets are the same sets. Multiplying each element of $H$ by $a^i$ adds $i$ to its exponent:

$$a^i H = \{a^i, \; a^{i+3}, \; a^{i+6}, \; a^{i+9}, \; a^{i+12}\}.$$

For $i = 0, 1, 2$ this gives

| Coset | Elements |
|---|---|
| $H$ | $e, a^3, a^6, a^9, a^{12}$ |
| $aH$ | $a, a^4, a^7, a^{10}, a^{13}$ |
| $a^2 H$ | $a^2, a^5, a^8, a^{11}, a^{14}$ |

*The list is complete and has no repeats.* The exponents in the three rows are the numbers from 0 to 14 with remainders 0, 1 and 2 on division by 3. So each of the 15 elements of $G$ appears exactly once in the table, and the three cosets are different sets with no element in common. There is no fourth coset. A coset $gH$ contains $g$, the element $g$ lies in one of the three cosets listed, and two cosets with a common element are equal, by the corollary on equal cosets. So $[G : H] = 3$.

The coset test tells which powers of $a$ name the same coset: $a^i H = a^j H$ exactly when $a^{-i}a^j = a^{j-i}$ lies in $H$, and that happens exactly when $3 \mid j - i$. If $j - i = 3k$, then $a^{j-i} = (a^3)^k \in H$. Conversely, if $a^{j-i} \in H$, then $a^{j-i} = a^{3k}$ for some integer $k$, so $j - i \equiv 3k \pmod{15}$ by the theorem on orders. Then $j - i = 3k + 15q$ for some integer $q$, a multiple of 3. So the coset of $a^i$ is decided by the remainder of $i$ on division by 3. For example $a^{13}H = aH$, since $13 = 3 \cdot 4 + 1$, and the coset of $a^{-1} = a^{14}$ is $a^2 H$, since $14 = 3 \cdot 4 + 2$.

Lagrange's theorem reads

$$\lvert G \rvert = [G : H] \cdot \lvert H \rvert, \qquad 15 = 3 \cdot 5.$$

**Problem 4.** Let $G = \mathbb{Z}_6 \times D_3$, where $D_3$ is the group of the six symmetries of the equilateral triangle. Let $a = (3, r)$ and $H = \langle a \rangle$. Find the order of $G$, the order of $a$ and the number of cosets of $H$ in $G$. List the left cosets of $H$ with their elements, and write the equation of Lagrange's theorem.

*The group.* The elements of the [[definition-of-a-group|direct product]] are the pairs $(u, x)$ with $u \in \mathbb{Z}_6$ and $x \in D_3$. The first coordinates are added modulo 6 and the second coordinates are multiplied in $D_3$: $(u, x)(v, y) = (u + v, xy)$. The identity is $(0, 1)$. By [[dihedral-groups]],

$$D_3 = \{1, \; r, \; r^2, \; s, \; rs, \; r^2 s\}, \qquad r^3 = s^2 = 1, \qquad s r^k = r^{-k} s,$$

with $r$ the rotation through 120 degrees. So $\lvert G \rvert = \lvert \mathbb{Z}_6 \rvert \cdot \lvert D_3 \rvert = 6 \cdot 6 = 36$. The group is not abelian: $(0, r)(0, s) = (0, rs)$, while $(0, s)(0, r) = (0, sr) = (0, r^2 s)$.

*The order of $a$.* In $\mathbb{Z}_6$ the element 3 has order 2, since $3 \neq 0$ and $3 + 3 = 6 = 0$. In $D_3$ the rotation $r$ has order 3. By the [[basic-properties-of-groups|proposition on orders in a direct product]], $\lvert a \rvert = \operatorname{lcm}(2, 3) = 6$. The powers $a^k = (3k, r^k)$ confirm it, with $3k$ reduced modulo 6 and $r^3 = 1$:

$$a = (3, r), \quad a^2 = (0, r^2), \quad a^3 = (3, 1), \quad a^4 = (0, r), \quad a^5 = (3, r^2), \quad a^6 = (0, 1).$$

So $H$ consists of these six elements. In fact

$$H = \{0, 3\} \times \langle r \rangle = \{\,(u, x) : u \in \{0, 3\}, \; x \in \{1, r, r^2\}\,\}.$$

Each of the six powers has first coordinate 0 or 3 and a rotation as second coordinate, so $H$ is contained in the set on the right. That set has $2 \cdot 3 = 6$ pairs, as many as $H$ has elements, so the two sets are equal.

*The number of cosets.* By Lagrange's theorem, $[G : H] = \lvert G \rvert / \lvert H \rvert = 36/6 = 6$.

*When two elements lie in the same coset.* By the coset test, $(u, x)H = (v, y)H$ exactly when $(u, x)^{-1}(v, y) = (v - u, \; x^{-1}y)$ lies in $H$. By the description of $H$, that means two things. First, $v - u$ is 0 or 3 in $\mathbb{Z}_6$, that is, $u$ and $v$ have the same remainder on division by 3. Second, $x^{-1}y$ is a rotation. By the product rule of [[dihedral-groups]] the exponents of $s$ add modulo 2, and the inverse of a rotation is a rotation, while a reflection is its own inverse. So $x^{-1}y$ is a rotation exactly when $x$ and $y$ are both rotations or both reflections. Hence the coset of $(u, x)$ is decided by the remainder of $u$ modulo 3 and by whether $x$ is a rotation or a reflection.

There are $3 \cdot 2 = 6$ combinations, and the six elements $(0, 1)$, $(1, 1)$, $(2, 1)$, $(0, s)$, $(1, s)$, $(2, s)$ realize each once. So their cosets are six different cosets, and every element of $G$ lies in one of them. The list of representatives is complete and has no repeats.

*The cosets.* The coset $gH$ consists of $g, ga, ga^2, \ldots, ga^5$. For $g = (u, x)$ these are the pairs $(u + 3k, \; x r^k)$. In the rows of $s$, the relation $s r^k = r^{-k} s$ gives $sr = r^2 s$ and $sr^2 = rs$:

| $g$ | $g$, $ga$, $ga^2$, $ga^3$, $ga^4$, $ga^5$ |
|---|---|
| $(0, 1)$ | $(0, 1), \; (3, r), \; (0, r^2), \; (3, 1), \; (0, r), \; (3, r^2)$ |
| $(1, 1)$ | $(1, 1), \; (4, r), \; (1, r^2), \; (4, 1), \; (1, r), \; (4, r^2)$ |
| $(2, 1)$ | $(2, 1), \; (5, r), \; (2, r^2), \; (5, 1), \; (2, r), \; (5, r^2)$ |
| $(0, s)$ | $(0, s), \; (3, r^2 s), \; (0, rs), \; (3, s), \; (0, r^2 s), \; (3, rs)$ |
| $(1, s)$ | $(1, s), \; (4, r^2 s), \; (1, rs), \; (4, s), \; (1, r^2 s), \; (4, rs)$ |
| $(2, s)$ | $(2, s), \; (5, r^2 s), \; (2, rs), \; (5, s), \; (2, r^2 s), \; (5, rs)$ |

The first row is $H$ itself. Each row has six different elements, and the 36 entries are the 36 elements of $G$, once each, as the script confirms. In words, the coset of $(u, x)$ is the set of pairs whose first coordinate is $u$ or $u + 3$ and whose second coordinate is of the same kind as $x$: the three rotations or the three reflections.

Lagrange's theorem reads

$$\lvert G \rvert = [G : H] \cdot \lvert H \rvert, \qquad 36 = 6 \cdot 6.$$

*The right cosets.* The problem asks for left cosets, and $G$ is not abelian, so the right cosets could be different sets. Here they are not: $gH = Hg$ for every $g \in G$. Let $g = (u, x)$. Since $H = \{0, 3\} \times \langle r \rangle$ and addition in $\mathbb{Z}_6$ is commutative,

$$gH = \{u, u + 3\} \times x\langle r \rangle, \qquad Hg = \{u, u + 3\} \times \langle r \rangle x,$$

so it is enough to show that $x\langle r \rangle = \langle r \rangle x$ in $D_3$. If $x = r^b$ is a rotation, both sets consist of the products $r^{a+b}$, which are the three rotations. If $x = r^b s$ is a reflection, then $x r^a = r^{b-a}s$ and $r^a x = r^{a+b}s$. As $a$ runs over 0, 1, 2, both $b - a$ and $a + b$ run over all three exponents modulo 3, so both sets are the three reflections. The script lists the right cosets and finds the same six sets. The elements still do not commute with $a$ one by one: $(0, s)\,a = (3, sr) = (3, r^2 s)$, while $a\,(0, s) = (3, rs)$. Subgroups whose left and right cosets agree are the normal subgroups of the [[normal-subgroups-and-quotient-groups|next article]].

**Problem 5.** For cyclic groups the converse of Lagrange's theorem holds: every positive divisor of the order of the group is the order of a subgroup. For $G = \mathbb{Z}_{12}$, give the order of $G$, list the positive divisors of $\lvert G \rvert$, and for each of those divisors find a subgroup of $G$ of that order.

$\mathbb{Z}_{12}$ has 12 elements, the classes $0, 1, \ldots, 11$. A positive divisor of 12 is at most 12, and of the numbers from 1 to 12 exactly six divide 12:

$$1, \quad 2, \quad 3, \quad 4, \quad 6, \quad 12.$$

The others leave remainders: $12 = 2 \cdot 5 + 2 = 1 \cdot 7 + 5 = 1 \cdot 8 + 4 = 1 \cdot 9 + 3 = 1 \cdot 10 + 2 = 1 \cdot 11 + 1$.

The group is cyclic, generated by 1, and in additive notation the $k$th power of the generator is the multiple $k \cdot 1 = k$. By the [[subgroups-and-cyclic-groups|theorem on the subgroups of a cyclic group]], part (2), a cyclic group $\langle a \rangle$ of order $n$ has exactly one subgroup of each order $c$ dividing $n$, namely $\langle a^{n/c} \rangle$. Here that subgroup is $\langle 12/c \rangle$, the set of multiples of $d = 12/c$. It has $c$ elements, $0, d, 2d, \ldots, (c - 1)d$, since the next multiple is $cd = 12 = 0$.

| Order $c$ | Subgroup $\langle 12/c \rangle$ | Elements |
|---|---|---|
| 1 | $\langle 0 \rangle$ | 0 |
| 2 | $\langle 6 \rangle$ | 0, 6 |
| 3 | $\langle 4 \rangle$ | 0, 4, 8 |
| 4 | $\langle 3 \rangle$ | 0, 3, 6, 9 |
| 6 | $\langle 2 \rangle$ | 0, 2, 4, 6, 8, 10 |
| 12 | $\langle 1 \rangle$ | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11 |

For $c = 1$ the generator $12/1 = 12$ is the class 0. So every divisor of 12 is the order of a subgroup. The same theorem says more: each of these is the only subgroup of its order, and $\mathbb{Z}_{12}$ has no other subgroups, so it has exactly six. The script confirms this by testing all $2^{12} = 4096$ subsets of $\mathbb{Z}_{12}$.

Part (1) of the theorem tells which subgroup each element generates: $\langle k \rangle = \langle \gcd(12, k) \rangle$, of order $12/\gcd(12, k)$.

| Subgroup | Order | Its generators |
|---|---|---|
| $\langle 0 \rangle$ | 1 | 0 |
| $\langle 6 \rangle$ | 2 | 6 |
| $\langle 4 \rangle$ | 3 | 4, 8 |
| $\langle 3 \rangle$ | 4 | 3, 9 |
| $\langle 2 \rangle$ | 6 | 2, 10 |
| $\langle 1 \rangle$ | 12 | 1, 5, 7, 11 |

For example $\langle 8 \rangle = \{0, 8, 4\} = \langle 4 \rangle$, since $8 + 8 = 16 = 4$ and $8 + 8 + 8 = 24 = 0$. Each of the 12 elements appears once in the last column, $1 + 1 + 2 + 2 + 2 + 4 = 12$.

The order 12 is not what makes the converse hold. The alternating group $A_4$ also has 12 elements, and it has no subgroup of order 6, by the proposition above. The converse holds for $\mathbb{Z}_{12}$ because the group is cyclic.

## Where it leads

- When left and right cosets agree, the cosets can be multiplied, and they form a group: [[normal-subgroups-and-quotient-groups]].
- The cosets of the kernel of a homomorphism are the sets of elements with the same image. Counting them relates the sizes of a group, its kernel and its image: [[first-isomorphism-theorem-for-groups]].
- The [[rsa-cryptosystem|RSA cryptosystem]] rests on Euler's theorem, here a one-line consequence of Lagrange's theorem in the group $U(n)$.
- In statistics, an exact [[permutation-tests|permutation test]] compares a statistic over a finite group of transformations of the data. Its $N!$ relabelings of a pooled sample produce each split into groups of $n_1$ and $n_2$ exactly $n_1!\,n_2!$ times, which is the orbit-stabilizer count $N! = \binom{N}{n_1} \cdot n_1!\,n_2!$ for $S_N$ acting on the splits.

## What we have learned

The cosets of a subgroup $H$ split the group into pieces of $\lvert H \rvert$ elements, so $\lvert G \rvert = [G : H] \cdot \lvert H \rvert$. That one count limits the orders of subgroups and elements, makes groups of prime order cyclic, reproves Euler's and Fermat's theorems, and gives the orbit-stabilizer relation. It does not run backward, as $A_4$ shows.

The left and right cosets of the rotations in $D_8$ agreed, but those of $\langle r^4, s \rangle$ did not. The next article, [[normal-subgroups-and-quotient-groups|Normal Subgroups and Quotient Groups]], shows that the cosets of a subgroup can be multiplied exactly when its left and right cosets agree. The two cosets of the rotations then multiply like the signs $1$ and $-1$.

## References

- Hungerford, T. W. (2014). *Abstract Algebra: An Introduction* (3rd ed.), §8.1. Brooks/Cole, Cengage Learning. The course text: congruence modulo a subgroup, defined by $ab^{-1} \in K$, as an equivalence relation (Theorem 8.1) whose classes are the right cosets (Theorem 8.2), which are disjoint or identical (Corollary 8.3) and all of the same size (Theorem 8.4); the index; Lagrange's theorem (Theorem 8.5); the order of an element divides the order of the group, and $a^{\lvert G \rvert} = e$ (Corollary 8.6); groups of prime order are cyclic (Theorem 8.7).
- Judson, T. W. (2026). *Abstract Algebra: Theory and Applications* (annual edition, August 2026). Free online at judsonbooks.org. §6.1 (left and right cosets; Lemma 6.1.3, conditions for equal cosets; Theorem 6.1.4, cosets partition the group; Theorem 6.1.8, left and right cosets are equally many); §6.2 (Proposition 6.2.1, cosets have the size of the subgroup; Theorem 6.2.2, Lagrange's theorem; Corollaries 6.2.3 and 6.2.4; Proposition 6.2.7, $A_4$ has no subgroup of order 6); §6.3 (Euler's and Fermat's theorems from Lagrange's theorem); §14.1 (Theorem 14.1.11, orbits and stabilizers).
- Rokicki, T., Kociemba, H., Davidson, M., and Dethridge, J. (2013). The diameter of the Rubik's cube group is twenty. *SIAM Journal on Discrete Mathematics*, 27(2), 1082 to 1105. §4: the positions of the cube partitioned into cosets of the subgroup $\langle U, D, R2, L2, F2, B2 \rangle$ (as described in [[rubiks-cube-group]]).
