---
title: Cayley's Theorem
summary: Every group is isomorphic to a group of permutations. Each row of a Cayley table is a permutation of the group's elements; the proof turns this observation into a one-to-one homomorphism g -> (x -> gx) from any group G into the symmetric group on G, so a group of order n is a subgroup of S_n. Worked out for U(9) in S_6 and the octagon's group D_8 in S_16; left multiplication by g splits the group into cycles all of length |g|, so it fixes nothing and its sign can be read off; translations for infinite groups; and smaller permutation representations, such as D_8 on 8 vertices and U(9) in S_5 but not S_4.
tags: abstract algebra, groups, Cayley's theorem, permutation groups, symmetric groups, regular representation, homomorphisms, proofs
topic: groups
---

Multiplying every element of $U(9)$ by 2 rearranges them:

$$1, 2, 4, 5, 7, 8 \quad \longmapsto \quad 2, 4, 8, 1, 5, 7.$$

This list is the row of 2 in the [[definition-of-a-group|Cayley table]] of $U(9)$, and since every row of a Cayley table contains each element exactly once ([[basic-properties-of-groups]]), it is a permutation of the six elements. The same holds for the row of every element, so each element of $U(9)$ gives a permutation of $U(9)$ itself. Doing two of these permutations one after the other, multiplying first by 4 and then by 2, is the same as multiplying by $2 \cdot 4 = 8$. So the six permutations multiply exactly as the six units do. $U(9)$ is, up to the names of its elements, a group of permutations of a six-element set.

Nothing in this argument depends on $U(9)$. Every group acts on itself by multiplication, and the permutations it produces form a copy of the group. That is **Cayley's theorem**, and it means that the permutation groups, which are where group theory began, include every group there is. The dihedral groups, the [[rubiks-cube-group|Rubik's cube group]] and the [[symmetric-groups|symmetric groups]] were met as groups of permutations of vertices, stickers and labels; the theorem says that this was no accident of the examples.

This is the eighth and last article of [[groups|Groups]]. It covers the end of §7.4 of the course text (Hungerford, 2014, Theorem 7.21 and Corollary 7.22), with Judson (2026, §9.1.1) as a free companion. It uses [[symmetric-groups]] for cycle notation and [[group-homomorphisms]] for one-to-one homomorphisms.

## The theorem

For a set $X$, $\mathrm{Sym}(X)$ denotes the group of all permutations (bijections) of $X$ under composition ([[definition-of-a-group]]); products of permutations are composites with the right factor applied first, as in [[symmetric-groups]].

**Definition.** For an element $g$ of a group $G$, **left multiplication by $g$** is the function

$$\lambda_g: G \to G, \qquad \lambda_g(x) = gx.$$

**Lemma.** Each $\lambda_g$ is a permutation of $G$, and for all $g, h \in G$,

$$\lambda_g \circ \lambda_h = \lambda_{gh}, \qquad \lambda_e = \mathrm{id}_G.$$

*Proof.* For every $x$, $(\lambda_g \circ \lambda_h)(x) = g(hx) = (gh)x = \lambda_{gh}(x)$ by associativity, and $\lambda_e(x) = ex = x$. Then $\lambda_g \circ \lambda_{g^{-1}} = \lambda_{gg^{-1}} = \lambda_e$ and likewise $\lambda_{g^{-1}} \circ \lambda_g = \lambda_e$, so $\lambda_{g^{-1}}$ is an inverse function for $\lambda_g$, and $\lambda_g$ is a bijection. $\blacksquare$

The order of composition is what makes left multiplication the right choice. Multiplying on the right, $\rho_g(x) = xg$, also gives permutations, but $(\rho_g \circ \rho_h)(x) = (xh)g = x(hg)$, so $\rho_g \circ \rho_h = \rho_{hg}$: the order of the factors is reversed, and $g \mapsto \rho_g$ respects products only when the group is abelian.

**Theorem (Cayley).** Every group $G$ is isomorphic to a group of permutations. Precisely, the map

$$\lambda: G \to \mathrm{Sym}(G), \qquad g \mapsto \lambda_g,$$

is a one-to-one homomorphism, and $G$ is isomorphic to its image $\{\lambda_g : g \in G\}$, a subgroup of $\mathrm{Sym}(G)$.

*Proof.* By the lemma, $\lambda$ takes values in $\mathrm{Sym}(G)$ and $\lambda(gh) = \lambda_{gh} = \lambda_g \circ \lambda_h = \lambda(g)\lambda(h)$, so $\lambda$ is a homomorphism. Its kernel is $\{e\}$: if $\lambda_g$ is the identity permutation, then in particular $ge = \lambda_g(e) = e$, so $g = e$. By the [[group-homomorphisms|kernel theorem]] $\lambda$ is one-to-one. The image of a homomorphism is a subgroup ([[group-homomorphisms|first properties]]), and $\lambda$, viewed as a map from $G$ onto its image, is a bijective homomorphism, hence an isomorphism. $\blacksquare$

The homomorphism $\lambda$ is the **left regular representation** of $G$ (Judson, 2026, §9.1.1). The proof is short because the work was done earlier: the lemma is the Latin square property of Cayley tables in another form, and the rest is the general fact, Theorem 7.20 of the course text, that a one-to-one homomorphism is an isomorphism onto its image.

For a finite group the permutations can be written in the notation of $S_n$.

**Corollary.** A finite group of order $n$ is isomorphic to a subgroup of $S_n$.

*Proof.* Number the elements of $G$ as $g_1, \ldots, g_n$, and let $\beta: G \to \{1, \ldots, n\}$ be the numbering, $\beta(g_i) = i$. For a permutation $\pi$ of $G$, the function $\beta \circ \pi \circ \beta^{-1}$ is a permutation of $\{1, \ldots, n\}$: it sends $i$ to the number of $\pi(g_i)$. The map $\pi \mapsto \beta\pi\beta^{-1}$ from $\mathrm{Sym}(G)$ to $S_n$ is a homomorphism, since $\beta\pi\beta^{-1} \cdot \beta\pi'\beta^{-1} = \beta\pi\pi'\beta^{-1}$, and it is a bijection, with inverse $\tau \mapsto \beta^{-1}\tau\beta$. Composing it with $\lambda$ gives a one-to-one homomorphism $G \to S_n$, and $G$ is isomorphic to its image. $\blacksquare$

The renumbering changes nothing essential: it is the same idea as conjugation renaming the objects of a permutation ([[symmetric-groups]]), carried out between two different sets.

## $U(9)$ as permutations of six objects

Number the elements of $U(9)$ in increasing order, $1, 2, 4, 5, 7, 8 \to 1, 2, 3, 4, 5, 6$. The row of 2 in the Cayley table sends $1 \mapsto 2$, $2 \mapsto 4$, $4 \mapsto 8$, $5 \mapsto 1$, $7 \mapsto 5$ and $8 \mapsto 7$; in the numbering, $1 \mapsto 2$, $2 \mapsto 3$, $3 \mapsto 6$, $4 \mapsto 1$, $5 \mapsto 4$ and $6 \mapsto 5$. Following $1 \to 2 \to 3 \to 6 \to 5 \to 4 \to 1$ gives a single 6-cycle. The script computes all six permutations:

| $g$ | $\lvert g \rvert$ | $\lambda_g$ in $S_6$ | Sign |
|---|---|---|---|
| 1 | 1 | identity | $+1$ |
| 2 | 6 | $(1\;2\;3\;6\;5\;4)$ | $-1$ |
| 4 | 3 | $(1\;3\;5)(2\;6\;4)$ | $+1$ |
| 5 | 6 | $(1\;4\;5\;6\;3\;2)$ | $-1$ |
| 7 | 3 | $(1\;5\;3)(2\;4\;6)$ | $+1$ |
| 8 | 2 | $(1\;6)(2\;5)(3\;4)$ | $-1$ |

By the theorem these six permutations form a subgroup of $S_6$ isomorphic to $U(9)$. Products can be checked in either form: $2 \cdot 4 = 8$ in $U(9)$, and in $S_6$, following each number through $(1\;3\;5)(2\;6\;4)$ and then $(1\;2\;3\;6\;5\;4)$ gives $(1\;6)(2\;5)(3\;4) = \lambda_8$, which the script confirms. Since $U(9) = \langle 2 \rangle$ is cyclic, its image is the cyclic subgroup of $S_6$ generated by the 6-cycle $\lambda_2$, and the other five permutations are the powers of $\lambda_2$: $\lambda_4 = \lambda_2^2$, $\lambda_8 = \lambda_2^3$, and so on.

The cycles look tidier with a numbering adapted to the group. Listing $U(9)$ as the powers of 2, $1, 2, 4, 8, 7, 5 \to 1, \ldots, 6$, turns $\lambda_2$ into $(1\;2\;3\;4\;5\;6)$, $\lambda_4$ into $(1\;3\;5)(2\;4\;6)$ and $\lambda_8$ into $(1\;4)(2\;5)(3\;6)$, the powers of the standard 6-cycle. Left multiplication by a generator of any cyclic group is a single cycle through all its elements, as the proposition below on the cycles of $\lambda_g$ shows.

{{figure: left-multiplication-u9.svg | Left multiplication in U(9) drawn as permutations of its six elements, placed around a circle in the order 1, 2, 4, 8, 7, 5 of the powers of 2, with an arrow from each x to gx. Multiplying by 2 (left) moves every element one step round a single 6-cycle; multiplying by 4 (middle) splits the elements into two 3-cycles; multiplying by 8 = -1 (right) swaps them in three pairs. In each case the cycles all have length equal to the order of g, which is 6, 3 and 2.}}

## The octagon's group in $S_{16}$

The dihedral group $D_8$ of the octagon ([[dihedral-groups]]) has 16 elements. Number the rotations $r^a$ as $a + 1$ (so $1, r, \ldots, r^7$ become $1, \ldots, 8$) and the reflections $r^a s$ as $a + 9$ (so $s, rs, \ldots, r^7 s$ become $9, \ldots, 16$). Left multiplication by $r$ sends $r^a \mapsto r^{a+1}$ and $r^a s \mapsto r^{a+1}s$, and left multiplication by $s$ sends $r^a \mapsto sr^a = r^{-a}s$ and $r^a s \mapsto sr^a s = r^{-a}$, by the rule $sr^a = r^{-a}s$. In cycle notation the script finds

$$\lambda_r = (1\;2\;3\;4\;5\;6\;7\;8)(9\;10\;11\;12\;13\;14\;15\;16),$$

$$\lambda_s = (1\;9)(2\;16)(3\;15)(4\;14)(5\;13)(6\;12)(7\;11)(8\;10),$$

and $\lambda_{r^2} = (1\;3\;5\;7)(2\;4\;6\;8)(9\;11\;13\;15)(10\;12\;14\;16)$. Since $D_8 = \langle r, s \rangle$, the image of $\lambda$ is the subgroup of $S_{16}$ generated by $\lambda_r$ and $\lambda_s$, and the script checks that $\lambda$ respects all 256 products.

The representation is wasteful. $S_{16}$ has $16! = 20{,}922{,}789{,}888{,}000$ elements, of which the image uses 16. The symmetries of the octagon already permute its eight vertices, which embeds $D_8$ in $S_8$, a group of $8! = 40{,}320$ elements ([[dihedral-groups]]). Cayley's theorem uses the one set that every group is guaranteed to act on, the group itself, and pays for that generality in size.

## The cycles of a left multiplication

The tables above show a pattern: every cycle of $\lambda_g$ has the same length, the order of $g$.

**Proposition.** Let $G$ be a finite group and $g \in G$ of order $m$. Then $\lambda_g$ is a product of $\lvert G \rvert / m$ disjoint cycles, each of length $m$. In particular, for $g \neq e$, $\lambda_g$ moves every element of $G$.

*Proof.* By the theorem in [[symmetric-groups]], the cycles of a permutation $\pi$ are its orbits: the cycle containing $x$ is $x, \pi(x), \pi^2(x), \ldots$, and its length is the least $L \ge 1$ with $\pi^L(x) = x$. For $\pi = \lambda_g$, the lemma gives $\lambda_g^k = \lambda_{g^k}$, so $\lambda_g^k(x) = g^k x$. Now $g^k x = x$ holds exactly when $g^k = e$, by right cancellation, and the least $k \ge 1$ with $g^k = e$ is $m$. So the cycle through every $x$ has length exactly $m$. The cycles partition the $\lvert G \rvert$ elements, so there are $\lvert G \rvert / m$ of them. If $g \neq e$, then $m \ge 2$, so no element lies in a cycle of length 1. $\blacksquare$

A permutation group in which only the identity fixes a point and in which, as here, any element can be carried to any other (the element $yx^{-1}$ carries $x$ to $y$) is called **regular**, which is the source of the name "regular representation". Two consequences of the proposition deserve notice.

**The order of an element divides the order of the group.** The $\lvert G \rvert$ elements fall into cycles of length $\lvert g \rvert$, so $\lvert g \rvert$ divides $\lvert G \rvert$. In $D_8$, the elements have orders 1, 2, 4 and 8, all dividing 16; in $U(9)$, orders 1, 2, 3 and 6, all dividing 6. The cycles of $\lambda_g$ are the sets $\{x, gx, g^2x, \ldots\}$, which are the cosets $\langle g \rangle x$ of the cyclic subgroup $\langle g \rangle$. That cosets of any subgroup split a group into pieces of equal size, so that the order of every subgroup divides the order of the group, is [[lagranges-theorem|Lagrange's theorem]], the subject of the next unit.

**The sign of $\lambda_g$ can be read off.** A cycle of length $m$ has sign $(-1)^{m-1}$ ([[symmetric-groups]]), so

$$\operatorname{sgn}(\lambda_g) = (-1)^{(m - 1)\,\lvert G \rvert / m}, \qquad m = \lvert g \rvert.$$

In $U(9)$ this gives $-1$ for the elements 2, 5 and 8 and $+1$ for 1, 4 and 7, as in the table: the image of $U(9)$ in $S_6$ contains odd permutations, so it is not inside the alternating group $A_6$. In $D_8$, $\lvert G \rvert / m$ is even for every element (16 divided by 1, 2, 4 or 8), so every $\lambda_g$ is even and the image of $D_8$ lies in $A_{16}$. The script checks the formula for every element of both groups.

## Infinite groups

The theorem makes no assumption of finiteness. For the additive group $\mathbb{Z}$, $\lambda_k$ is the translation $x \mapsto k + x$, and Cayley's theorem identifies $\mathbb{Z}$ with the group of translations of the integers, a subgroup of the uncountable group $\mathrm{Sym}(\mathbb{Z})$. For the multiplicative group $\mathbb{R}^\times$, $\lambda_c$ is the scaling $x \mapsto cx$ of the nonzero real numbers. In each case the abstract group is matched with a group of transformations of a set, the setting in which the axioms were first [[definition-of-a-group|abstracted]].

## Smaller permutation representations

Cayley's theorem places a group of order $n$ inside $S_n$, but often a much smaller symmetric group will do.

- **$D_8$** acts faithfully on the 8 vertices of the octagon, which gives a copy inside $S_8$ instead of $S_{16}$.
- **The Rubik's cube group**, of order 43,252,003,274,489,856,000, acts faithfully on the 48 movable stickers, which gives a copy inside $S_{48}$ ([[rubiks-cube-group]]). The regular representation would need the symmetric group on $4.3 \times 10^{19}$ objects.
- **$U(9)$**, a cyclic group of order 6, needs only five objects. The permutation $(1\;2)(3\;4\;5)$ in $S_5$ has order $\operatorname{lcm}(2, 3) = 6$ ([[symmetric-groups]]), so its cyclic subgroup has six elements and is isomorphic to $\mathbb{Z}_6 \cong U(9)$ by the [[group-homomorphisms|classification of cyclic groups]]; the script confirms that $2^k \mapsto ((1\;2)(3\;4\;5))^k$ respects all 36 products. Four objects are too few: the orders of the elements of $S_4$ are 1, 2, 3 and 4, read from its cycle types $(1,1,1,1)$, $(2,1,1)$, $(2,2)$, $(3,1)$ and $(4)$, so $S_4$ has no element of order 6, and by the [[group-homomorphisms|preservation of orders]] no subgroup isomorphic to $U(9)$.

In each case the smaller representation comes from a set on which the group acts naturally, such as vertices, stickers, or (for $U(9)$) two separate cycles running at once, while the regular representation comes from the group acting on itself. Studying a group through the ways it acts on sets, and through the matrices it maps into, is the beginning of representation theory (Judson, 2026, §9.1.1).

## Why the theorem matters

Cayley's theorem settles a question about the definition. The axioms of a group were abstracted from groups of permutations and symmetries ([[definition-of-a-group]]), and one might ask whether the abstraction admitted anything new, some group that is not a group of transformations in disguise. The answer is no: every group, given only by its Cayley table, is a group of permutations of its own elements. In that sense the abstract definition and the concrete examples describe the same class of objects, and $S_n$ contains every group of order $n$.

The theorem does not make the symmetric groups an easy way to study groups. $S_n$ is enormous, and knowing that a group of order 16 sits somewhere among the $16!$ permutations of 16 objects says little about which subgroup it is. Its value is conceptual: it guarantees that facts proved for all permutation groups hold for all groups, and it gives every group a concrete model in which its elements can be computed with cycle notation. Arthur Cayley, born in 1821, after whom both the theorem and the tables are named, wrote more than 900 papers, many of them while practicing law, before becoming a professor at Cambridge in 1863 (Judson, 2026, §9.1.2).

## Where it leads

- The cycles of $\lambda_g$ are cosets of $\langle g \rangle$; cosets of an arbitrary subgroup, and the theorem that the order of a subgroup divides the order of the group, are in [[lagranges-theorem]].
- The next unit, [[cosets-and-quotient-groups|Cosets, Normal Subgroups and Quotient Groups]], continues with [[normal-subgroups-and-quotient-groups]] and the [[first-isomorphism-theorem-for-groups]].
- The homomorphisms used in the proof, and the preservation of orders that rules out $U(9)$ inside $S_4$, are in [[group-homomorphisms]].

## References

- Hungerford, T. W. (2014). *Abstract Algebra: An Introduction* (3rd ed.), §7.4. Brooks/Cole, Cengage Learning. The course text: a one-to-one homomorphism is an isomorphism onto its image (Theorem 7.20); Cayley's theorem, every group is isomorphic to a group of permutations (Theorem 7.21); a finite group of order $n$ is isomorphic to a subgroup of $S_n$ (Corollary 7.22).
- Judson, T. W. (2026). *Abstract Algebra: Theory and Applications* (annual edition, August 2026). Free online at judsonbooks.org. §9.1.1 (Cayley's theorem as a representation theorem; Theorem 9.1.12, Cayley's theorem, with the left regular representation $g \mapsto \lambda_g$); §9.1.2 (historical note on Arthur Cayley).
