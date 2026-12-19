---
title: Normal Subgroups and Quotient Groups
summary: The subgroups a group can be worked modulo. Multiplying cosets by representatives fails for some subgroups of the octagon's group D_8 and works exactly when the subgroup is normal, closed under conjugation. Three equivalent forms of normality, with examples and non-examples in D_8, S_8 and the Rubik's cube group. The quotient group G/N, its order and the natural homomorphism, which makes normal subgroups exactly the kernels; Z/nZ, S_n/A_n and the parity of the Rubik's cube; normal subgroups beside ideals, and simple groups. Worked problems on the subgroups of S_3 and on the quotient of D_6 by its half turn, a copy of D_3.
tags: abstract algebra, groups, normal subgroups, quotient groups, factor groups, conjugation, cosets, Rubik's cube, proofs
parent: cosets-and-quotient-groups
---

A subgroup $N$ of a group $G$ is normal when $gNg^{-1} \subseteq N$ for every $g \in G$, which is equivalent to $gNg^{-1} = N$ and to $gN = Ng$ for every $g$. The coset product $(aN)(bN) = abN$ is well defined exactly when $N$ is normal. The cosets then form the quotient group $G/N$, of order $\lvert G \rvert / \lvert N \rvert$ when $G$ is finite, and $a \mapsto aN$ is a homomorphism onto it with kernel $N$. So the normal subgroups are exactly the kernels of homomorphisms. Every subgroup of an abelian group, and every subgroup of index 2, is normal; $\{1, r^4, s, r^4 s\}$ in $D_8$ is not. Examples include $\mathbb{Z}/n\mathbb{Z} = \mathbb{Z}_n$, $S_n/A_n$ of order 2, and the even moves of the Rubik's cube: a scramble of 25 quarter turns needs an odd number of quarter turns to solve.

The integers modulo $n$ were built by adding congruence classes through their representatives: $[a] + [b] = [a + b]$. The rule makes sense because the answer does not depend on which representatives are chosen. The [[quotient-rings|quotient ring]] $R/I$ was built the same way from the cosets of an ideal. For a group $G$ and a subgroup $H$, the cosets $aH$ of [[lagranges-theorem|the previous article]] invite the same construction, with the rule

$$(aH)(bH) = abH.$$

Does this rule make sense for every subgroup? It does not: it works for some subgroups and fails for others.

Sometimes it works. In the stop sign's group [[dihedral-groups|$D_8$]], take the rotation subgroup $\langle r \rangle$. Its two cosets are the rotations and the reflections. The rule says that a rotation times a rotation is a rotation, a rotation times a reflection is a reflection, and a reflection times a reflection is a rotation. All three are true whichever rotations and reflections are chosen, so the cosets multiply like the two elements of $\{1, -1\}$.

Sometimes it fails. Take instead $H = \langle r^4, s \rangle = \{1, r^4, s, r^4 s\}$. Since $s \in H$, the cosets $1H$ and $sH$ are the same set, $H$ itself. Multiplying that coset by $rH$ should therefore give one answer, but the representatives disagree. The product $1 \cdot r = r$ lies in $rH$, while $s \cdot r = r^{-1}s = r^7 s$ lies in $r^3 H$. The script confirms that $rH = \{r, r^5, rs, r^5 s\}$ and $r^3 H = \{r^3, r^7, r^3 s, r^7 s\}$ are different cosets, so the product of the two cosets is not defined.

The difference between the two subgroups is that the left and right cosets of $\langle r \rangle$ agree, while those of $H$ do not ([[lagranges-theorem]]). This article shows that the rule works exactly for the **normal subgroups**, those closed under conjugation. Their cosets then form a group, the **quotient group** $G/N$.

First we define normal subgroups and test examples in $D_8$, $S_8$ and the cube group. Then we prove that the coset product is well defined exactly for normal subgroups, and build the quotient group. Finally we meet the first quotients, among them the parity of the cube, and set normal subgroups beside ideals.

This is the second article of [[cosets-and-quotient-groups|Cosets, Normal Subgroups and Quotient Groups]], and the home of normal subgroups and quotient groups. It covers §§8.2 and 8.3 of the course text (Hungerford, 2014), with Judson (2026, §10.1) as a free companion. It uses [[lagranges-theorem|cosets]] and, from [[groups|Groups]], [[group-homomorphisms|conjugation and kernels]].

## Normal subgroups

The property of $\langle r \rangle$ that makes its left and right cosets agree is closure under conjugation. For elements $g$ and $x$ of a group $G$, the element $gxg^{-1}$ is the **conjugate** of $x$ by $g$. Conjugation by a fixed $g$ is an automorphism of $G$ ([[group-homomorphisms]]). Restricted to a subgroup $H$, it is a one-to-one homomorphism from $H$ into $G$, and the image of a homomorphism is a subgroup. So $gHg^{-1} = \{ ghg^{-1} : h \in H \}$ is a subgroup of $G$ with as many elements as $H$. In the [[symmetric-groups|symmetric groups]] conjugation renames the objects being permuted, and on the [[rubiks-cube-group|cube]] it does the work of a move on other pieces.

**Definition.** A subgroup $N$ of a group $G$ is **normal**, written $N \trianglelefteq G$, if $gng^{-1} \in N$ for every $g \in G$ and every $n \in N$; that is, if $gNg^{-1} \subseteq N$ for every $g \in G$.

The course text defines a normal subgroup by the condition $Na = aN$ for every $a$, and Judson by $gN = Ng$. The next theorem shows that these definitions agree with this one. The idea: $gn = n'g$ and $gng^{-1} = n'$ are the same equation, rearranged.

**Theorem.** For a subgroup $N$ of a group $G$, the following are equivalent:

1. $gNg^{-1} \subseteq N$ for every $g \in G$;
2. $gNg^{-1} = N$ for every $g \in G$;
3. $gN = Ng$ for every $g \in G$.

*Proof.* (1) implies (2). Let $g \in G$; one inclusion is (1). For the other, let $n \in N$. Applying (1) to the element $g^{-1}$ gives $g^{-1} n g \in N$, and then $n = g(g^{-1}ng)g^{-1}$ is an element of $gNg^{-1}$.

(2) implies (3). Let $n \in N$. By (2), $gng^{-1} = n'$ for some $n' \in N$, and then $gn = n'g \in Ng$; so $gN \subseteq Ng$. Statement (2) for the element $g^{-1}$, whose inverse is $g$, reads $g^{-1}Ng = N$. So $g^{-1}ng = n''$ for some $n'' \in N$, so $ng = gn'' \in gN$; so $Ng \subseteq gN$.

(3) implies (1). Let $n \in N$. Then $gn \in gN = Ng$, so $gn = n'g$ for some $n' \in N$, and $gng^{-1} = n' \in N$. $\blacksquare$

This is the course text's Theorem 8.11 and Judson's Theorem 10.1.3. A common misreading of condition (3) is that $g$ must commute with each element of $N$. It says only that $g$ commutes with $N$ as a whole: moving $g$ past an element of $N$ costs a change of that element. In $D_8$, $s r = r^7 s$: the reflection does not commute with the rotation $r$, but it carries it to another rotation, which is all that normality of $\langle r \rangle$ asks.

### Examples

**Abelian groups.** In an abelian group $gng^{-1} = n$, so every subgroup is normal. All nine subgroups of $\mathbb{Z}_{36}$, all subgroups of $U(n)$ and every $n\mathbb{Z}$ in $\mathbb{Z}$ are normal. In every group, $\{e\}$ and $G$ are normal: $geg^{-1} = e$, and every conjugate of an element of $G$ is an element of $G$.

**Kernels.** If $f: G \to K$ is a homomorphism, its kernel is normal: for $k$ in the kernel, $f(gkg^{-1}) = f(g)\,e\,f(g)^{-1} = e$. This was observed in [[group-homomorphisms]], and it is the course text's Theorem 8.16. Three kernels met earlier are therefore normal:

- the alternating group $A_n$, the kernel of the sign, in $S_n$;
- the rotation subgroup $\langle r \rangle$, the kernel of the map $D_8 \to \{1, -1\}$ that tells rotations from reflections, in $D_8$;
- the moves of the Rubik's cube that leave every corner cubie in its own position, the kernel of the homomorphism that records the permutation of the eight corner positions (written with inverses so that it respects the cube's left-to-right products, as in [[first-isomorphism-theorem-for-groups]]); the direct argument below proves its normality without it.

The last has a direct meaning. If $M$ leaves the corners in place, then so does the conjugate $X M X^{-1}$ for any move $X$. The setup $X$ moves the corners somewhere, $M$ leaves them there, and $X^{-1}$ brings them back.

**Subgroups of index 2.**

**Proposition.** A subgroup of index 2 is normal.

The idea: with only two cosets on each side, the coset other than $N$ must be everything outside $N$, on the left and on the right alike.

*Proof.* Let $[G : N] = 2$ and $g \in G$. If $g \in N$, then $gN = N = Ng$. If $g \notin N$, then $gN \neq N$, because $g = ge$ lies in $gN$ and not in $N$. Since the two left cosets $N$ and $gN$ cover $G$ without overlap, $gN$ is the complement $G \setminus N$. On the right, $N$ also has exactly two right cosets, because a subgroup has as many right cosets as left cosets ([[lagranges-theorem]]). The right coset $Ng$ contains $g = eg$, which is not in $N$, so $Ng \neq N$. The two right cosets $N$ and $Ng$ cover $G$ without overlap, so $Ng$ is the complement $G \setminus N$ as well. So $gN = Ng$ for every $g$, and $N$ is normal by the theorem. $\blacksquare$

So in a group of order 16 every subgroup of order 8 is normal, without a single conjugate being computed. In $D_8$ these are the rotations $\langle r \rangle$ and the two subgroups $\langle r^2, s \rangle$ and $\langle r^2, rs \rangle$. The script checks all three, and confirms that $A_4$, of index 2 in $S_4$, is normal as well. The same reasoning applies to $A_n$ in $S_n$, half of $S_n$ ([[symmetric-groups]]).

### Checking generators is enough

Must a test of normality conjugate by every element of $G$? In a finite group, conjugating by a generating set suffices.

**Proposition.** Let $N$ be a subgroup of a finite group $G$, and let $S$ be a set of generators of $G$. If $sNs^{-1} \subseteq N$ for every $s \in S$, then $N$ is normal.

The idea: the elements that conjugate $N$ into itself are closed under products, so they form a subgroup, and a subgroup that contains the generators is all of $G$.

*Proof.* Let $T$ be the set of elements $g \in G$ with $gNg^{-1} \subseteq N$. It is closed under products: if $g, h \in T$, then $(gh)N(gh)^{-1} = g(hNh^{-1})g^{-1} \subseteq gNg^{-1} \subseteq N$. It contains $e$, since $eNe^{-1} = N$. Since $G$ is finite, $T$ is a nonempty finite subset closed under products, hence a subgroup by the [[subgroups-and-cyclic-groups|finite subgroup test]]. It contains $S$ by hypothesis, so it contains the subgroup generated by $S$, which is $G$. $\blacksquare$

Without finiteness the conclusion still holds if the hypothesis is required for the inverses of the generators too. Then the set $T$ of the proof contains every element of $S$ and the inverse of each. It contains $e$ and is closed under products, as the proof showed. Every element of $G = \langle S \rangle$ is a finite product of elements of $S$ and their inverses ([[subgroups-and-cyclic-groups]]), so it lies in $T$, and $N$ is normal.

The inverses cannot be dropped. In the group of bijections of $\mathbb{R}$, let $g(x) = 2x$ and $t(x) = x + 1$, let $G = \langle g, t \rangle$, and let $N = \langle t \rangle = \{x \mapsto x + n : n \in \mathbb{Z}\}$. Then $g\,t^n g^{-1}$ is $x \mapsto 2(x/2 + n) = x + 2n$, and $t\,t^n t^{-1} = t^n$, so conjugation by both generators keeps $N$ inside itself. But $g^{-1} t\, g$ is $x \mapsto (2x + 1)/2 = x + \tfrac12$, which is not in $N$, so $N$ is not normal in $G$.

For $D_8 = \langle r, s \rangle$ the two conjugations are

$$r \, r^a \, r^{-1} = r^a, \qquad s \, r^a \, s^{-1} = r^{-a}\, s \, s^{-1} = r^{-a},$$

by the relation $s r^a = r^{-a} s$. So conjugation by either generator carries every rotation to a rotation in the same cyclic subgroup. (The subgroup $\langle r^d \rangle$ contains $r^{-a}$ whenever it contains $r^a$.) Hence each rotation subgroup $\langle r \rangle$, $\langle r^2 \rangle$, $\langle r^4 \rangle$ is normal in $D_8$. The script confirms this, and checks that for all 19 subgroups of $D_8$ the test with $r$ and $s$ alone gives the same answer as conjugating by all sixteen elements.

### Subgroups that are not normal

How is a subgroup shown not to be normal? A single conjugate that leaves the subgroup is enough. A single conjugate that stays inside proves nothing.

**In $D_8$.** For $H = \langle r^4, s \rangle$, conjugation by $r$ sends a reflection $r^a s$ to $r^{a+2}s$, turning its mirror line through 45 degrees ([[group-homomorphisms]]). The computation is $r \cdot r^a s \cdot r^{-1} = r^{a+1} \, s r^{-1} = r^{a+1} \, r s = r^{a+2} s$, by the relation $s r^{-1} = r s$. So $r s r^{-1} = r^2 s$, which is not in $H$. The four conjugates are $r 1 r^{-1} = 1$, $r r^4 r^{-1} = r^4$, $r s r^{-1} = r^2 s$ and $r (r^4 s) r^{-1} = r^6 s$, so $rHr^{-1} = \{1, r^4, r^2 s, r^6 s\}$ is a different subgroup. This is the subgroup whose left and right cosets differ in the [[lagranges-theorem|previous article's figure]].

**In $S_8$.** Let $\sigma = (1\;5\;2\;8)(3\;6\;7)$, the running example of [[symmetric-groups]], with the cyclic subgroup $\langle \sigma \rangle$ of order 12. Conjugating by a permutation renames the objects in the cycles. Conjugating by $(1\;2)$ gives $(1\;8\;2\;5)(3\;6\;7)$, which the script finds is $\sigma^7$, inside $\langle \sigma \rangle$.

**Example (one conjugate inside proves nothing).** That conjugate does not show that $\langle \sigma \rangle$ is normal in $S_8$, and in fact it is not normal. Normality needs every conjugate inside, and one conjugate inside settles nothing. Conjugating $\sigma$ by $(1\;3)$ gives $(1\;6\;7)(2\;8\;3\;5)$, which sends 3 to 5. Every power of $\sigma$ sends 3 into the cycle $\{3, 6, 7\}$, so this conjugate lies outside, and $\langle \sigma \rangle$ is not normal.

**On the cube.** The 16 moves of the subgroup $\langle U, D \rangle$ turn only the top and bottom layers. The conjugate $R\,U\,R'$ of $U$ moves the two stickers of the front-right edge, which lies in the middle layer, so the script confirms that it is not in $\langle U, D \rangle$, and this subgroup is not normal in the cube group.

## Multiplying cosets

Back to the rule $(aN)(bN) = abN$ of the opening. The next theorem says exactly which subgroups it makes sense for.

**Theorem.** Let $N$ be a subgroup of $G$. The rule $(aN)(bN) = abN$ is well defined, meaning that $aN = a'N$ and $bN = b'N$ always imply $abN = a'b'N$, if and only if $N$ is normal.

Here is the plan of the proof. For normal $N$, a change of representative adds a factor from $N$, which conjugation moves past $b$. Conversely, the two names $nN$ and $eN$ of one coset must give equal products, and that forces conjugates into $N$.

*Proof.* Suppose $N$ is normal, and let $aN = a'N$ and $bN = b'N$. Then $a' = an_1$ and $b' = bn_2$ for some $n_1, n_2 \in N$, and

$$a'b' = a\,n_1\,b\,n_2 = ab\,(b^{-1}n_1 b)\,n_2.$$

The element $b^{-1}n_1 b$ is a conjugate of $n_1$ (by $b^{-1}$), so it lies in $N$ because $N$ is normal. This is the only step of the proof that uses normality: it moves the factor $n_1$ past $b$. The product $(b^{-1}n_1 b)\,n_2$ is then in $N$ as well. Hence $a'b' \in abN$, and $a'b'N = abN$ by the [[lagranges-theorem|coset test]].

Conversely, suppose the rule is well defined, and let $g \in G$ and $n \in N$. Since $nN = N = eN$, the rule gives the same coset for the products $(nN)(g^{-1}N)$ and $(eN)(g^{-1}N)$, that is, $ng^{-1}N = g^{-1}N$. By the coset test, $(g^{-1})^{-1} n g^{-1} = gng^{-1}$ lies in $N$. So $N$ is normal. $\blacksquare$

The course text proves the first half as Theorem 8.12, in the language of congruence: for normal $N$, congruence modulo $N$ respects products (Theorem 8.10), just as congruence modulo $n$ respects products of integers. The second half explains why normal subgroups are the right ones to work modulo: no other subgroup allows the construction at all.

{{figure: coset-tables-d8.svg | The Cayley table of D_8 with rows and columns sorted into left cosets, each cell shaded by the coset that contains the product. Notice that for the normal subgroup N of rotations (left), every block of rows from one coset against columns from another has a single shade: the coset of ab depends only on the cosets of a and b. For $H = \langle r^4, s \rangle$ (right), which is not normal, look at the columns of rH and r^3 H: their blocks are split in two, so products from the same pair of cosets land in different cosets, and no multiplication of cosets is possible.}}

For a normal subgroup the coset $abN$ is also the product of the two cosets as sets: every product $xy$ with $x \in aN$ and $y \in bN$ lies in $abN$, by the computation in the proof, and every element $abn$ of $abN$ is such a product, $a \cdot bn$.

**Example (the products of two cosets of a subgroup that is not normal).** For $H = \langle r^4, s \rangle$, the right panel of the figure, the sixteen products $xy$ with $x \in H$ and $y \in rH$ take eight different values, which fill the two left cosets $rH$ and $r^3 H$. Each row of the table multiplies one $x$ by the four elements of $rH = \{r, r^5, rs, r^5 s\}$, using $s r^a = r^{-a} s$ and $s^2 = 1$:

| $x$ | $x \cdot r$ | $x \cdot r^5$ | $x \cdot rs$ | $x \cdot r^5 s$ |
|---|---|---|---|---|
| $1$ | $r$ | $r^5$ | $rs$ | $r^5 s$ |
| $r^4$ | $r^5$ | $r$ | $r^5 s$ | $rs$ |
| $s$ | $r^7 s$ | $r^3 s$ | $r^7$ | $r^3$ |
| $r^4 s$ | $r^3 s$ | $r^7 s$ | $r^3$ | $r^7$ |

The first two rows fill $rH$, and the last two fill $r^3 H = \{r^3, r^7, r^3 s, r^7 s\}$, as the script confirms. The opening found one product in each: $1 \cdot r$ in $rH$ and $s \cdot r$ in $r^3 H$. So the coset $H$, under its names $1H$ and $r^4 H$, gives products in $rH$, and under its names $sH$ and $r^4 s H$ it gives products in $r^3 H$. No single left coset can be called the product of $H$ and $rH$. For a normal subgroup the products of two cosets fill exactly one coset, as shown above.

## The quotient group

When $N$ is normal, the cosets can be multiplied, and they form a group.

**Theorem.** Let $N$ be a normal subgroup of $G$, and let $G/N$ be the set of left cosets of $N$. With the operation $(aN)(bN) = abN$, $G/N$ is a group. Its identity is $N = eN$, and the inverse of $aN$ is $a^{-1}N$. If $G$ is finite, then $\lvert G/N \rvert = [G : N] = \lvert G \rvert / \lvert N \rvert$. If $G$ is abelian, so is $G/N$.

The idea: each group axiom for cosets is the same axiom in $G$, read through representatives.

*Proof.* The operation is well defined by the previous theorem, and its values are cosets. Associativity is inherited from $G$:

$$\big((aN)(bN)\big)(cN) = (ab)c\,N = a(bc)\,N = (aN)\big((bN)(cN)\big).$$

The coset $eN$ is an identity: $(eN)(aN) = eaN = aN = aeN = (aN)(eN)$. The coset $a^{-1}N$ is an inverse of $aN$: $(aN)(a^{-1}N) = aa^{-1}N = eN = a^{-1}aN = (a^{-1}N)(aN)$. The number of cosets is the index, which is $\lvert G \rvert / \lvert N \rvert$ by [[lagranges-theorem|Lagrange's theorem]]. If $ab = ba$ for all $a, b$, then $(aN)(bN) = abN = baN = (bN)(aN)$. $\blacksquare$

$G/N$ is the **quotient group**, or **factor group**, of $G$ by $N$, read "$G$ mod $N$". This is the course text's Theorem 8.13 and Judson's Theorem 10.1.4. Computing in $G/N$ means computing in $G$ and then ignoring factors that lie in $N$: two elements of $G$ become equal in $G/N$ when they differ by a factor from $N$. In particular $(aN)^k = a^k N$ for every $k \ge 1$, by applying the rule $k - 1$ times, so the power $(aN)^k$ is the identity of $G/N$ exactly when $a^k \in N$.

A quotient group is not a subgroup of $G$. Its elements are subsets of $G$, and its identity is the whole of $N$. In $D_8/\langle r \rangle$, the eight rotations together are one element. What connects $G/N$ back to $G$ is a homomorphism.

**Theorem.** If $N$ is a normal subgroup of $G$, the map $\pi: G \to G/N$, $\pi(a) = aN$, is a homomorphism of $G$ onto $G/N$ whose kernel is $N$.

The idea: the rule for multiplying cosets is exactly the statement that $\pi$ respects products.

*Proof.* $\pi(ab) = abN = (aN)(bN) = \pi(a)\pi(b)$, and every coset $aN$ is $\pi(a)$. The kernel consists of the $a$ with $aN = eN$, which by the coset test are the elements of $N$. $\blacksquare$

$\pi$ is the **natural homomorphism** (the course text's Theorem 8.18). With the observation that kernels are normal, it gives a characterization: **the normal subgroups of $G$ are exactly the kernels of homomorphisms out of $G$**. Every kernel is normal, and every normal subgroup is the kernel of its natural homomorphism. The [[first-isomorphism-theorem-for-groups|first isomorphism theorem]] completes the picture by identifying the quotient by a kernel with the image of the homomorphism.

## Examples of quotient groups

The course has already met several quotient groups without the name.

**The integers modulo $n$.** In the additive group $\mathbb{Z}$, the subgroup $n\mathbb{Z}$ is normal, and its cosets $a + n\mathbb{Z}$ are the congruence classes $[a]$. The quotient operation $(a + n\mathbb{Z}) + (b + n\mathbb{Z}) = (a + b) + n\mathbb{Z}$ is the addition of [[modular-arithmetic|$\mathbb{Z}_n$]]. So $\mathbb{Z}/n\mathbb{Z}$ is $\mathbb{Z}_n$, and the course's first construction of a new number system was the first quotient group. The natural homomorphism is reduction modulo $n$.

**Even and odd permutations.** For $n \ge 2$, $A_n$ has $n!/2$ elements ([[symmetric-groups]]), so its index in $S_n$ is 2, and $S_n/A_n$ has two elements. They are $A_n$ and the coset $(1\;2)A_n$. Since $(1\;2)$ is odd, it is not in $A_n$, and the proof of the index-2 proposition showed that the left coset of an element outside a subgroup of index 2 is the subgroup's complement; so $(1\;2)A_n$ is the set of odd permutations. Each has $n!/2$ elements. The script checks $n = 4$ and $n = 5$. Its table is the familiar parity rule:

| | even | odd |
|---|---|---|
| **even** | even | odd |
| **odd** | odd | even |

**Rotations and reflections.** $D_8/\langle r \rangle$ has the two elements $\langle r \rangle$ and $s\langle r \rangle$ with the same table, rotations in the role of even and reflections in the role of odd, as in the opening. Judson (2026, Example 10.1.7) treats every $D_n$ this way. Both quotients have order 2 and so are copies of $\mathbb{Z}_2$, by [[lagranges-theorem|the corollary on groups of prime order]].

### The parity of the Rubik's cube

A quarter turn of any face moves 20 stickers in five 4-cycles:

- the four stickers on the turned face that sit on corners;
- the four on edges;
- three 4-cycles of stickers on the sides of the layer.

The script checks this for all six quarter turns. A 4-cycle is odd, and five odd permutations multiply to an odd one ([[symmetric-groups]]), so **each quarter turn is an odd permutation of the 48 stickers**. Since the sign is a homomorphism, a move made of $k$ quarter turns, counting a half turn as two, permutes the stickers with sign $(-1)^k$.

The kernel $G^{+}$ of this sign, the moves that permute the stickers evenly, is a normal subgroup of index 2, of order

$$\frac{43{,}252{,}003{,}274{,}489{,}856{,}000}{2} = 21{,}626{,}001{,}637{,}244{,}928{,}000.$$

The quotient $G/G^{+}$ has two elements: the positions reachable with an even number of quarter turns and those reachable with an odd number. That makes a fact about every sequence of moves: **no position can be reached both by an even number of quarter turns and by an odd number**, because the parity of the count is the sign of the resulting permutation of the stickers, which depends only on the position. The commutator $R\,U\,R'\,U'$ (4 quarter turns) and the move $R\,U2\,D'\,B\,D'$ (6) lie in $G^{+}$; $R\,U2$ (3) does not.

**Example (a scramble of 25 quarter turns).** A cube scrambled with 25 quarter turns cannot be solved by any sequence of exactly 30 quarter turns. A solving sequence is a move $Y$ with $XY = e$, where $X$ is the scramble, so $Y = X^{-1}$ has the sign of $X$, which is $(-1)^{25} = -1$. A sequence of 30 quarter turns has sign $+1$. Every solution of this scramble uses an odd number of quarter turns. The script confirms the sign $-1$ for one fixed scramble of 25 quarter turns and for its inverse.

The script also finds that each quarter turn permutes the eight corner cubies by a single 4-cycle, an odd permutation. The sign of the sticker permutation and the sign of the corner permutation are both homomorphisms from the cube group to $\{1, -1\}$: the cube's product $MN$ composes the two permutations in the order opposite to that of $S_n$, but the sign of a composite is the product of the two signs in either order. Two homomorphisms that agree on a set of generators agree everywhere ([[group-homomorphisms]]), so the sign of the sticker permutation equals the sign of the corner permutation for every move, and $G^{+}$ consists of the moves that permute the corners evenly. By the first invariant of the [[rubiks-cube-group|cube article]], these are also the moves that permute the edges evenly.

## Normal subgroups and ideals

The construction is the one that produced [[quotient-rings|quotient rings]], with one operation instead of two. In [[rings]] the role of normality was played by absorption.

| | Rings | Groups |
|---|---|---|
| work modulo | an ideal $I$ | a normal subgroup $N$ |
| closure condition | $ra, ar \in I$ for $a \in I$, $r \in R$ | $gng^{-1} \in N$ for $n \in N$, $g \in G$ |
| classes | cosets $a + I$ | cosets $aN$ |
| same class when | $a - b \in I$ | $a^{-1}b \in N$ |
| quotient | $R/I$ | $G/N$ |
| natural map | $a \mapsto a + I$, kernel $I$ | $a \mapsto aN$, kernel $N$ |
| kernels are | ideals | normal subgroups |

**Example (why ideals were never called normal).** The course's work on rings never asked whether an ideal was "normal," because for the addition of a ring the answer is always yes. The additive group of a ring is abelian, so every additive subgroup is normal, and the cosets $a + I$ can always be added. What that work asked for instead was absorption: the absorption condition on an ideal is what makes the products of cosets well defined. In a group the single operation is usually not commutative, and conjugation takes over the part of absorption. The two proofs split the same way: well-definedness forces the condition, and the condition makes the quotient a structure of the same kind.

## Simple groups

Some groups cannot be divided by any normal subgroup other than the two that every group has. A group $G \neq \{e\}$ whose only normal subgroups are $\{e\}$ and $G$ is **simple**. It has no proper quotients other than the trivial one, so it cannot be broken into smaller pieces by this construction. Groups of prime order are simple, since by Lagrange's theorem they have no other subgroups at all. These are the only simple abelian groups (the course text, Theorem 8.25).

*Proof that a simple abelian group has prime order.* Let $G$ be abelian and simple. Every subgroup of an abelian group is normal, so the only subgroups of $G$ are $\{e\}$ and $G$. Pick $a \neq e$ in $G$. The cyclic subgroup $\langle a \rangle$ is not $\{e\}$, so $\langle a \rangle = G$. Suppose $a$ had infinite order. Then $a^2 \neq e$, so $\langle a^2 \rangle \neq \{e\}$. And $a \notin \langle a^2 \rangle$, because $a = a^{2k}$ would make two different powers of $a$ equal, which cannot happen for an element of infinite order ([[basic-properties-of-groups]]). So $\langle a^2 \rangle$ would be a third subgroup, which is impossible. Hence $a$ has finite order $n$, with $n \ge 2$, and $\lvert G \rvert = n$. If $n = dm$ with $1 < d < n$, then $a^d$ has order $n/\gcd(n, d) = n/d = m$ ([[basic-properties-of-groups]]), and $\langle a^d \rangle$ would be a subgroup of order $m$ with $1 < m < n$, again a third subgroup. So $n$ has no divisor strictly between 1 and $n$, and $n$ is prime. $\blacksquare$

Nonabelian simple groups are rarer. The course text (§8.5) and Judson (2026, Theorem 10.2.4) prove that the alternating group $A_n$ is simple for every $n \ge 5$, so $A_5$, of order 60, cannot be divided by any normal subgroup, although it has many subgroups. Ruffini and Abel found that the general equation of degree 5 cannot be solved by a formula in radicals, and Galois explained which equations can be solved through their groups of permutations of the roots. In that theory the simplicity of $A_5$ is what makes $S_5$ fail the test (Judson, 2026, Chapter 23 and §23.3).

## Worked problems

These problems are from the course's final exam. Each is solved in full from the results of this unit and of [[groups|Groups]].

**Problem 1.** In $G = S_3$, let $H = \{1, (1\;2)\}$ and $K = \{1, (1\;2\;3), (1\;3\;2)\}$. Both are subgroups, and exactly one of them is normal in $S_3$. Decide which, and prove both answers.

$K$ is normal and $H$ is not. The group $S_3$ has $3! = 6$ elements: the identity, the three transpositions $(1\;2)$, $(1\;3)$, $(2\;3)$, and the two 3-cycles $(1\;2\;3)$ and $(1\;3\;2)$. Products are composites with the right factor applied first ([[symmetric-groups]]). Both sets are cyclic subgroups: $H = \langle (1\;2) \rangle$, since $(1\;2)^2 = 1$, and $K = \langle (1\;2\;3) \rangle$, since $(1\;2\;3)^2 = (1\;3\;2)$ and $(1\;2\;3)^3 = 1$.

*$H$ is not normal.* One conjugate that leaves $H$ is enough. Conjugate $(1\;2)$ by $(1\;3)$, which is its own inverse, and follow each object through the three factors of $(1\;3)(1\;2)(1\;3)$ from right to left:

- $1 \mapsto 3 \mapsto 3 \mapsto 1$;
- $2 \mapsto 2 \mapsto 1 \mapsto 3$;
- $3 \mapsto 1 \mapsto 2 \mapsto 2$.

So

$$(1\;3)\,(1\;2)\,(1\;3)^{-1} = (2\;3),$$

which is not in $H$. The relabeling rule of [[symmetric-groups]] gives the same answer at once: conjugating by $\rho = (1\;3)$ renames 1 as 3 and leaves 2 alone, so $(1\;2)$ becomes $(3\;2) = (2\;3)$. Hence $H$ is not normal.

The cosets show the same failure. The left coset of $(1\;3)$ contains $(1\;3)(1\;2)$, which sends $1 \mapsto 2 \mapsto 2$, $2 \mapsto 1 \mapsto 3$ and $3 \mapsto 3 \mapsto 1$; it is $(1\;2\;3)$. The right coset contains $(1\;2)(1\;3)$, which sends $1 \mapsto 3 \mapsto 3$, $3 \mapsto 1 \mapsto 2$ and $2 \mapsto 2 \mapsto 1$; it is $(1\;3\;2)$. So

$$(1\;3)H = \{(1\;3), \; (1\;2\;3)\}, \qquad H(1\;3) = \{(1\;3), \; (1\;3\;2)\},$$

and $(1\;3)H \neq H(1\;3)$. So condition (3) of the theorem on normality fails for $H$.

The complete picture, by the relabeling rule $\rho\,(1\;2)\,\rho^{-1} = (\rho(1)\;\rho(2))$:

| $\rho$ | $\rho\,(1\;2)\,\rho^{-1}$ | $\rho H \rho^{-1}$ |
|---|---|---|
| $1$ | $(1\;2)$ | $H$ |
| $(1\;2)$ | $(2\;1) = (1\;2)$ | $H$ |
| $(1\;3)$ | $(3\;2) = (2\;3)$ | $\{1, (2\;3)\}$ |
| $(2\;3)$ | $(1\;3)$ | $\{1, (1\;3)\}$ |
| $(1\;2\;3)$ | $(2\;3)$ | $\{1, (2\;3)\}$ |
| $(1\;3\;2)$ | $(3\;1) = (1\;3)$ | $\{1, (1\;3)\}$ |

Only the two elements of $H$ itself conjugate $H$ into $H$. The table shows that $H$ is conjugate to the other two subgroups generated by transpositions, $\{1, (1\;3)\}$ and $\{1, (2\;3)\}$. Neither of those is normal either. By the relabeling rule, conjugating by $(1\;2)$ sends $(1\;3)$ to $(2\;3)$ and $(2\;3)$ to $(1\;3)$. So it sends $\{1, (1\;3)\}$ to $\{1, (2\;3)\}$ and $\{1, (2\;3)\}$ to $\{1, (1\;3)\}$, and each has a conjugate different from itself. The three subgroups are conjugates of each other, and none of them is normal.

*$K$ is normal.* Here are two proofs. First, by index: $\lvert S_3 \rvert = 6$ and $\lvert K \rvert = 3$, so $[S_3 : K] = 6/3 = 2$ by [[lagranges-theorem|Lagrange's theorem]], and a subgroup of index 2 is normal by the proposition above.

Second, by conjugates. By the relabeling rule, a conjugate of a 3-cycle is a 3-cycle. $S_3$ has only two 3-cycles, and both are in $K$. The conjugate of the identity is the identity. So $\rho K \rho^{-1} \subseteq K$ for every $\rho \in S_3$, which is the definition of a normal subgroup. In full, with $\rho\,(1\;2\;3)\,\rho^{-1} = (\rho(1)\;\rho(2)\;\rho(3))$ and $\rho\,(1\;3\;2)\,\rho^{-1} = (\rho(1)\;\rho(3)\;\rho(2))$:

| $\rho$ | $\rho\,(1\;2\;3)\,\rho^{-1}$ | $\rho\,(1\;3\;2)\,\rho^{-1}$ |
|---|---|---|
| $1$ | $(1\;2\;3)$ | $(1\;3\;2)$ |
| $(1\;2)$ | $(2\;1\;3) = (1\;3\;2)$ | $(2\;3\;1) = (1\;2\;3)$ |
| $(1\;3)$ | $(3\;2\;1) = (1\;3\;2)$ | $(3\;1\;2) = (1\;2\;3)$ |
| $(2\;3)$ | $(1\;3\;2)$ | $(1\;2\;3)$ |
| $(1\;2\;3)$ | $(2\;3\;1) = (1\;2\;3)$ | $(2\;1\;3) = (1\;3\;2)$ |
| $(1\;3\;2)$ | $(3\;1\;2) = (1\;2\;3)$ | $(3\;2\;1) = (1\;3\;2)$ |

Each transposition exchanges the two 3-cycles, and each element of $K$ leaves them alone. The script computes all the conjugates in both tables.

$K$ is the alternating group $A_3$. A 3-cycle is even, since $(x\;y\;z) = (x\;z)(x\;y)$, the identity is even, and a transposition is odd. So $K$ is the set of even permutations of three objects, the kernel of the sign, which gives a third proof that it is normal. Its two cosets are $K$ and the set of transpositions:

$$(1\;2)K = \{(1\;2), \; (1\;2)(1\;2\;3), \; (1\;2)(1\;3\;2)\} = \{(1\;2), \; (2\;3), \; (1\;3)\} = K(1\;2).$$

Here $(1\;2)(1\;2\;3)$ sends $1 \mapsto 2 \mapsto 1$, $2 \mapsto 3 \mapsto 3$ and $3 \mapsto 1 \mapsto 2$, so it is $(2\;3)$. And $(1\;2)(1\;3\;2)$ sends $1 \mapsto 3 \mapsto 3$, $3 \mapsto 2 \mapsto 1$ and $2 \mapsto 1 \mapsto 2$, so it is $(1\;3)$. The right coset $K(1\;2)$ is the same set. It contains $(1\;2)$, so it is not $K$, and $K$ has only two right cosets, which split $S_3$ between them; so $K(1\;2)$ is everything outside $K$. The quotient $S_3/K$ has two elements and the parity table of the section on examples.

**Problem 2.** Let $G = D_6$, the group of the twelve symmetries of the regular hexagon, and let $H = \langle r^3 \rangle$, a normal subgroup of $G$. (a) Find the number of cosets of $H$ in $G$; (b) list the elements of $G/H$, with one representative fixed for each; (c) write out the Cayley table of $G/H$; (d) find the order of every element of $G/H$; (e) decide whether $G/H$ is abelian; (f) decide whether $G/H$ is cyclic.

The exam takes the normality of $H$ as given; we prove it first. After part (f), beyond what the exam asks, we identify $G/H$ with a known group.

By [[dihedral-groups]],

$$D_6 = \{1, r, r^2, r^3, r^4, r^5, \; s, rs, r^2 s, r^3 s, r^4 s, r^5 s\}, \qquad r^6 = s^2 = 1, \qquad s r^k = r^{-k} s,$$

with $r$ the rotation through 60 degrees. The rotation $r^3$ is the half turn. It has order $6/\gcd(6, 3) = 2$, so $H = \{1, r^3\}$.

*$H$ is normal.* The half turn commutes with every element of $D_6$. It commutes with each rotation, since powers of $r$ commute. It commutes with $s$: $s r^3 = r^{-3} s = r^3 s$, because $r^{-3} = r^3$ when $r^6 = 1$. So it commutes with each reflection $r^a s$ as well: $r^3 \cdot r^a s = r^a \cdot r^3 s = r^a s \cdot r^3$. Hence $g r^3 g^{-1} = r^3 g g^{-1} = r^3$ for every $g \in G$, and $g 1 g^{-1} = 1$. Every conjugate of an element of $H$ is in $H$, so $H$ is normal. In the words of [[subgroups-and-cyclic-groups]], $r^3$ lies in the center of $D_6$.

**(a)** By [[lagranges-theorem|Lagrange's theorem]], $H$ has $[G : H] = \lvert G \rvert / \lvert H \rvert = 12/2 = 6$ cosets.

**(b)** The coset of $g$ is $gH = \{g, \; g r^3\}$. For a rotation, $r^a \cdot r^3 = r^{a+3}$. For a reflection, $r^a s \cdot r^3 = r^a r^{-3} s = r^{a+3} s$, since $r^{-3} = r^3$. With the representatives $1, r, r^2, s, rs, r^2 s$:

| Element of $G/H$ | Representative | The coset as a set |
|---|---|---|
| $H$ | $1$ | $1, r^3$ |
| $rH$ | $r$ | $r, r^4$ |
| $r^2 H$ | $r^2$ | $r^2, r^5$ |
| $sH$ | $s$ | $s, r^3 s$ |
| $rsH$ | $rs$ | $rs, r^4 s$ |
| $r^2 sH$ | $r^2 s$ | $r^2 s, r^5 s$ |

The six cosets contain each of the twelve elements of $D_6$ exactly once, so they are different and there are no others. The other six elements name the same cosets: $r^{a+3}H = r^a H$ and $r^{a+3}sH = r^a sH$. So exponents of $r$ may be reduced modulo 3 when a coset is named.

**(c)** The product of two cosets is $(aH)(bH) = abH$. By the product rule of [[dihedral-groups]], $(r^a s^i)(r^b s^j) = r^{a + (-1)^i b} s^{i+j}$, so

$$(r^a H)(r^b H) = r^{a+b}H, \qquad (r^a H)(r^b sH) = r^{a+b}sH, \qquad (r^a sH)(r^b H) = r^{a-b}sH, \qquad (r^a sH)(r^b sH) = r^{a-b}H,$$

with the exponent of $r$ reduced modulo 3, by part (b). Three entries in full, each reduced to its fixed representative:

- $(rH)(r^2 H) = r^3 H = H$, since $r^3 \in H$;
- $(sH)(rH) = srH = r^{-1}sH = r^5 sH = r^2 sH$, by the relation $sr = r^{-1}s$ and then $r^5 s = r^2 s \cdot r^3$;
- $(rsH)(r^2 sH) = (rs)(r^2 s)H = r \cdot r^{-2} s \cdot sH = r^{-1}H = r^5 H = r^2 H$.

The whole table, with the entry in the row of $aH$ and the column of $bH$ equal to $(aH)(bH)$:

| $\cdot$ | $H$ | $rH$ | $r^2 H$ | $sH$ | $rsH$ | $r^2 sH$ |
|---|---|---|---|---|---|---|
| $H$ | $H$ | $rH$ | $r^2 H$ | $sH$ | $rsH$ | $r^2 sH$ |
| $rH$ | $rH$ | $r^2 H$ | $H$ | $rsH$ | $r^2 sH$ | $sH$ |
| $r^2 H$ | $r^2 H$ | $H$ | $rH$ | $r^2 sH$ | $sH$ | $rsH$ |
| $sH$ | $sH$ | $r^2 sH$ | $rsH$ | $H$ | $r^2 H$ | $rH$ |
| $rsH$ | $rsH$ | $sH$ | $r^2 sH$ | $rH$ | $H$ | $r^2 H$ |
| $r^2 sH$ | $r^2 sH$ | $rsH$ | $sH$ | $r^2 H$ | $rH$ | $H$ |

The script reads this table from the page and compares all 36 entries with the products computed in $D_6$. Each coset appears once in every row and every column, as it must in the Cayley table of a group ([[basic-properties-of-groups]]).

**(d)** The power $(aH)^k = a^k H$ is the identity $H$ exactly when $a^k \in H$, so the order of $aH$ is the least $k \ge 1$ with $a^k \in H$.

| Element | Powers of the representative | Order |
|---|---|---|
| $H$ | $1 \in H$ | 1 |
| $rH$ | $r \notin H$, $r^2 \notin H$, $r^3 \in H$ | 3 |
| $r^2 H$ | $r^2 \notin H$, $r^4 \notin H$, $r^6 = 1 \in H$ | 3 |
| $sH$ | $s \notin H$, $s^2 = 1 \in H$ | 2 |
| $rsH$ | $rs \notin H$, $(rs)^2 = 1 \in H$ | 2 |
| $r^2 sH$ | $r^2 s \notin H$, $(r^2 s)^2 = 1 \in H$ | 2 |

So $G/H$ has one element of order 1, three of order 2 and two of order 3. The order of a coset can be smaller than the order of its representative: $r$ has order 6 in $D_6$, while $rH$ has order 3. Each order divides $\lvert G/H \rvert = 6$, as the corollary of Lagrange's theorem requires.

**(e)** $G/H$ is not abelian. From the table,

$$(rH)(sH) = rsH, \qquad (sH)(rH) = r^2 sH,$$

and these are different cosets, $\{rs, r^4 s\}$ and $\{r^2 s, r^5 s\}$. The table is not symmetric about its diagonal.

**(f)** $G/H$ is not cyclic. A cyclic group of order 6 has an element of order 6, and by part (d) the orders in $G/H$ are 1, 2 and 3 only. Part (e) gives a second reason: every cyclic group is abelian ([[subgroups-and-cyclic-groups]]).

*Which group $G/H$ is (beyond the exam).* $G/H$ is isomorphic to $D_3$, the group of the triangle. To keep the two groups apart, write $\bar r$ and $\bar s$ for the generators of $D_3$, so that $\bar r^3 = \bar s^2 = 1$ and $\bar s \bar r^k = \bar r^{-k} \bar s$. Define

$$F: D_6 \to D_3, \qquad F(r^a s^i) = \bar r^a \bar s^i \qquad (i \in \{0, 1\}).$$

This is a function: each element of $D_6$ is $r^a s^i$ for exactly one $i \in \{0, 1\}$ and one $a$ modulo 6, and $\bar r^a$ depends only on $a$ modulo 3, which is determined by $a$ modulo 6 because 3 divides 6. It is a homomorphism, because the product rule has the same form in both groups:

$$F\big((r^a s^i)(r^b s^j)\big) = F\big(r^{a + (-1)^i b} s^{i+j}\big) = \bar r^{a + (-1)^i b} \bar s^{i+j} = (\bar r^a \bar s^i)(\bar r^b \bar s^j) = F(r^a s^i)\,F(r^b s^j).$$

When $i = j = 1$, the factor $s^{i+j} = s^2$ is 1 in $D_6$ and $\bar s^{i+j} = \bar s^2$ is 1 in $D_3$. So the product is then the rotation $r^{a-b}$, and $F$ sends it to $\bar r^{a-b}$, which is what the third expression says. It is onto, since every element of $D_3$ is $\bar r^a \bar s^i$ for some $a \in \{0, 1, 2\}$ and $i \in \{0, 1\}$. And $F(r^a s^i) = F(r^b s^j)$ exactly when $i = j$ and $a \equiv b \pmod 3$, because the six elements $\bar r^a \bar s^i$ of $D_3$ are different. Modulo 6 that leaves $b = a$ or $b = a + 3$, so $F(g) = F(g')$ exactly when $g' \in \{g, g r^3\} = gH$, by part (b). By the coset test, that is the condition $gH = g'H$.

So the rule $\varphi(gH) = F(g)$ defines a function from $G/H$ to $D_3$, and it is one-to-one. It is onto because $F$ is. It is a homomorphism: $\varphi\big((gH)(g'H)\big) = \varphi(gg'H) = F(gg') = F(g)F(g') = \varphi(gH)\,\varphi(g'H)$. Hence

$$\varphi: D_6/\langle r^3 \rangle \to D_3, \qquad \varphi(r^a s^i H) = \bar r^a \bar s^i,$$

is an isomorphism. It sends the fixed representatives $1, r, r^2, s, rs, r^2 s$ to the elements of $D_3$ with the same names, and the table of part (c) is the Cayley table of $D_3$. The script checks $\varphi$ on all 36 pairs of cosets. Parts (d) to (f) agree with what is known of $D_3$: three reflections of order 2, two rotations of order 3, and $rs \neq sr$.

The map has a geometric meaning. A symmetry of the hexagon acts on the vertex labels in $\mathbb{Z}_6$ by $x \mapsto \pm x + k$, and $F$ reads the same formula modulo 3. Two opposite vertices $x$ and $x + 3$ have the same label modulo 3, so $F(g)$ records how $g$ moves the three diagonals that join opposite vertices. The half turn exchanges the two ends of each diagonal and so moves no diagonal, which is why it is the element that $F$ forgets. The argument for $\varphi$ is a special case of the [[first-isomorphism-theorem-for-groups|first isomorphism theorem]] of the next article, which gives $G/\ker F \cong F(G)$ for every homomorphism $F$.

## Where it leads

- The quotient by the kernel of a homomorphism is isomorphic to its image, which identifies quotients without listing cosets: [[first-isomorphism-theorem-for-groups]], with the cube group's kernels and images worked out.
- The quotient rings of [[ideals-and-quotient-rings|Ideals and Quotient Rings]] are, as additive groups, quotient groups of abelian groups, with a multiplication added.

## What we have learned

Cosets can be multiplied through representatives exactly when the subgroup is normal, closed under conjugation. They then form the quotient group $G/N$, and the natural map $a \mapsto aN$ is a homomorphism with kernel $N$, so the normal subgroups are exactly the kernels. The rotations in $D_8$, $A_n$ in $S_n$ and the even moves of the cube are kernels of a sign.

Each of those quotients was recognized by hand, by matching its two cosets with $1$ and $-1$. The next article, [[first-isomorphism-theorem-for-groups|The First Isomorphism Theorem for Groups]], gives a general way to tell which group a quotient is: find a homomorphism with the given kernel, and the quotient is isomorphic to its image.

## References

- Hungerford, T. W. (2014). *Abstract Algebra: An Introduction* (3rd ed.), §§8.2 to 8.5. Brooks/Cole, Cengage Learning. The course text: normal subgroups defined by $Na = aN$; congruence modulo a normal subgroup respects products (Theorem 8.10); equivalent conditions for normality (Theorem 8.11); the coset product is well defined (Theorem 8.12); the quotient group, its order, and quotients of abelian groups (Theorem 8.13); kernels are normal (Theorem 8.16); the natural homomorphism (Theorem 8.18); simple abelian groups (Theorem 8.25); the simplicity of $A_n$ for $n \ge 5$ (§8.5).
- Judson, T. W. (2026). *Abstract Algebra: Theory and Applications* (annual edition, August 2026). Free online at judsonbooks.org. §10.1 (normal subgroups by $gN = Ng$; Theorem 10.1.3, equivalent conditions; Theorem 10.1.4, the factor group; Example 10.1.7, the rotations of $D_n$); §10.2 (Theorem 10.2.4, $A_n$ is simple for $n \ge 5$); Chapter 23 (the history of the quintic, from Ruffini and Abel to Galois) and §23.3 ($S_5$ is not solvable, by Theorem 10.2.4, so some quintics are not solvable by radicals).
