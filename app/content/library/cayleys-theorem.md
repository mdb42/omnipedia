---
title: Cayley's Theorem
summary: Every group is isomorphic to a group of permutations. Each row of a Cayley table is a permutation of the group's elements; the proof turns this observation into a one-to-one homomorphism g -> (x -> gx) from any group G into the symmetric group on G, so a group of order n is a subgroup of S_n. U(9) sits in S_6 as the powers of one 6-cycle; left multiplication by g splits the group into cycles all of length |g|, so it fixes nothing, its sign can be read off, and the cycle types of the octagon's group D_8 inside S_16 follow from the orders of its elements; translations for infinite groups; and smaller permutation representations, such as D_8 on 8 vertices and U(9) in S_5 but not S_4.
tags: abstract algebra, groups, Cayley's theorem, permutation groups, symmetric groups, regular representation, homomorphisms, proofs
parent: groups
---

Every group $G$, finite or infinite, is isomorphic to a group of permutations of its own elements: $g \mapsto \lambda_g$, with $\lambda_g(x) = gx$, is a one-to-one homomorphism into $\mathrm{Sym}(G)$, the left regular representation. So a group of order $n$ is isomorphic to a subgroup of $S_n$. In a finite group, if $g$ has order $m$, then $\lambda_g$ is $\lvert G \rvert / m$ disjoint $m$-cycles. It therefore fixes nothing when $g \neq e$, $m$ divides $\lvert G \rvert$, and $\operatorname{sgn}(\lambda_g) = (-1)^{(m-1)\lvert G \rvert / m}$. For example, $U(9)$ becomes the cyclic group of one 6-cycle in $S_6$, and $D_8$ lies in $A_{16}$. The representation is wasteful: a faithful action on a smaller set often suffices, as for $D_8$ in $S_8$, and $U(9)$ fits in $S_5$ but not in $S_4$.

Multiplying every element of $U(9)$ by 2 rearranges them:

$$1, 2, 4, 5, 7, 8 \quad \longmapsto \quad 2, 4, 8, 1, 5, 7.$$

This list is the row of 2 in the [[definition-of-a-group|Cayley table]] of $U(9)$. Every row of a Cayley table contains each element exactly once ([[basic-properties-of-groups]]), so the row is a permutation of the six elements, and so is the row of every other element. Multiplying first by 4 and then by 2 is the same as multiplying by $2 \cdot 4 = 8$, so the six permutations multiply exactly as the six units do. Up to the names of its elements, $U(9)$ is a group of permutations of a six-element set. The dihedral groups, the [[rubiks-cube-group|Rubik's cube group]] and the [[symmetric-groups|symmetric groups]] were also met as permutations, of vertices, stickers and labels. Is every group a group of permutations in disguise?

It is, and nothing in the argument above depends on $U(9)$. Every group acts on itself by multiplication, and the permutations it produces form a copy of the group. That is **Cayley's theorem**. It means that the permutation groups, where group theory began, include every group there is.

First we prove the theorem and see what the copy of $U(9)$ looks like. Then we find that each permutation's cycles all have one length, which describes the copy of the stop sign's group $D_8$ without writing it out. Finally we look at infinite groups, smaller representations, and what the theorem does not tell us.

This is the eighth and last article of [[groups|Groups]]. It covers the end of §7.4 of the course text (Hungerford, 2014, Theorem 7.21 and Corollary 7.22), with Judson (2026, §9.1.1) as a free companion. It uses [[symmetric-groups]] for cycle notation and [[group-homomorphisms]] for one-to-one homomorphisms.

## The theorem

For a set $X$, $\mathrm{Sym}(X)$ denotes the group of all permutations (bijections) of $X$ under composition ([[definition-of-a-group]]); products of permutations are composites with the right factor applied first, as in [[symmetric-groups]].

**Definition.** For an element $g$ of a group $G$, **left multiplication by $g$** is the function

$$\lambda_g: G \to G, \qquad \lambda_g(x) = gx.$$

**Lemma.** Each $\lambda_g$ is a permutation of $G$, and for all $g, h \in G$,

$$\lambda_g \circ \lambda_h = \lambda_{gh}, \qquad \lambda_e = \mathrm{id}_G.$$

The idea: multiplying by $h$ and then by $g$ is multiplying by $gh$, by associativity, and multiplying by $g^{-1}$ undoes multiplying by $g$.

*Proof.* For every $x$, $(\lambda_g \circ \lambda_h)(x) = g(hx) = (gh)x = \lambda_{gh}(x)$ by associativity, and $\lambda_e(x) = ex = x$. Then $\lambda_g \circ \lambda_{g^{-1}} = \lambda_{gg^{-1}} = \lambda_e$ and $\lambda_{g^{-1}} \circ \lambda_g = \lambda_{g^{-1}g} = \lambda_e$, so $\lambda_{g^{-1}}$ is an inverse function for $\lambda_g$, and $\lambda_g$ is a bijection. $\blacksquare$

The order of composition is what makes left multiplication the right choice. Multiplying on the right, $\rho_g(x) = xg$, also gives permutations, but $(\rho_g \circ \rho_h)(x) = (xh)g = x(hg)$. So $\rho_g \circ \rho_h = \rho_{hg}$: the order of the factors is reversed. So the map $g \mapsto \rho_g$ is a homomorphism exactly when $G$ is abelian. If it is one, then $\rho_g \circ \rho_h = \rho_{gh}$ means $\rho_{hg} = \rho_{gh}$, and applying both sides to $e$ gives $hg = gh$ for all $g$ and $h$; conversely, in an abelian group $\rho_{hg} = \rho_{gh}$. The map $g \mapsto \rho_{g^{-1}}$, by contrast, is a homomorphism in every group, since $\rho_{g^{-1}} \circ \rho_{h^{-1}} = \rho_{h^{-1}g^{-1}} = \rho_{(gh)^{-1}}$.

Here is the plan of the proof: the lemma already makes $g \mapsto \lambda_g$ a homomorphism, and its kernel shows that different elements give different permutations.

**Theorem (Cayley).** Every group $G$ is isomorphic to a group of permutations. Precisely, the map

$$\lambda: G \to \mathrm{Sym}(G), \qquad g \mapsto \lambda_g,$$

is a one-to-one homomorphism, and $G$ is isomorphic to its image $\{\lambda_g : g \in G\}$, a subgroup of $\mathrm{Sym}(G)$.

*Proof.* By the lemma, $\lambda$ takes values in $\mathrm{Sym}(G)$ and $\lambda(gh) = \lambda_{gh} = \lambda_g \circ \lambda_h = \lambda(g)\lambda(h)$, so $\lambda$ is a homomorphism. Its kernel is $\{e\}$: if $\lambda_g$ is the identity permutation, then in particular $ge = \lambda_g(e) = e$, so $g = e$. By the [[group-homomorphisms|kernel theorem]] $\lambda$ is one-to-one. The image of a homomorphism is a subgroup ([[group-homomorphisms|first properties]]), and $\lambda$, viewed as a map from $G$ onto its image, is a bijective homomorphism, hence an isomorphism. $\blacksquare$

The homomorphism $\lambda$ is the **left regular representation** of $G$ (Judson, 2026, §9.1.1). The proof is short because the work was done earlier: the lemma is the Latin square property of Cayley tables in another form, and the rest is the general fact, Theorem 7.20 of the course text, that a one-to-one homomorphism is an isomorphism onto its image.

For a finite group the permutations can be written in the notation of $S_n$.

**Corollary.** A finite group of order $n$ is isomorphic to a subgroup of $S_n$.

The idea: number the elements $1, \ldots, n$, and a permutation of the group becomes a permutation of the numbers.

*Proof.* Number the elements of $G$ as $g_1, \ldots, g_n$, and let $\beta: G \to \{1, \ldots, n\}$ be the numbering, $\beta(g_i) = i$. For a permutation $\pi$ of $G$, the function $\beta \circ \pi \circ \beta^{-1}$ is a permutation of $\{1, \ldots, n\}$: it sends $i$ to the number of $\pi(g_i)$. The map $\pi \mapsto \beta\pi\beta^{-1}$ from $\mathrm{Sym}(G)$ to $S_n$ is a homomorphism, since $\beta\pi\beta^{-1} \cdot \beta\pi'\beta^{-1} = \beta\pi\pi'\beta^{-1}$, and it is a bijection, with inverse $\tau \mapsto \beta^{-1}\tau\beta$. Composing it with $\lambda$ gives a one-to-one homomorphism $G \to S_n$, and $G$ is isomorphic to its image. $\blacksquare$

The renumbering changes nothing essential. It is the same idea as conjugation renaming the objects of a permutation ([[symmetric-groups]]), carried out between two different sets.

## $U(9)$ as permutations of six objects

Back to the opening. What does the theorem's copy of $U(9)$ look like? Following the row of 2 from the opening, multiplication by 2 sends $1 \to 2 \to 4 \to 8 \to 7 \to 5 \to 1$, so $\lambda_2$ is a single cycle through all six elements. The other five permutations need no further work. $U(9) = \langle 2 \rangle$ is cyclic, so every element is a power $2^k$, and the lemma gives $\lambda_{2^k} = \lambda_2^k$. The copy of $U(9)$ is therefore the cyclic group generated by one 6-cycle. Once the six elements are numbered, as in the corollary, it is the cyclic subgroup of $S_6$ generated by a 6-cycle, and the script confirms that $\lambda$ respects all 36 products.

The same argument applies to every finite cyclic group. If $G = \langle g \rangle$ has order $n$, its copy is generated by the single permutation $\lambda_g$, and the proposition in the next section shows that $\lambda_g$ is one cycle through all $n$ elements.

## The cycles of a left multiplication

In $U(9)$ the generator gave one long cycle. What happens for an element that does not generate? In $\mathbb{Z}_{12}$, adding 4 sends $0 \to 4 \to 8 \to 0$, $1 \to 5 \to 9 \to 1$, $2 \to 6 \to 10 \to 2$ and $3 \to 7 \to 11 \to 3$. That is four cycles, each of length 3, and 3 is the order of 4. Is every cycle of $\lambda_g$ always as long as the order of $g$? It is, in every finite group. Here is the idea of the proof: $x$ returns to itself after $k$ steps exactly when $g^k x = x$, and cancellation turns that into $g^k = e$.

**Proposition.** Let $G$ be a finite group and $g \in G$ of order $m$. Then $\lambda_g$ is a product of $\lvert G \rvert / m$ disjoint cycles, each of length $m$. In particular, for $g \neq e$, $\lambda_g$ moves every element of $G$.

*Proof.* By the theorem in [[symmetric-groups]], the cycles of a permutation $\pi$ are its orbits: the cycle containing $x$ is $x, \pi(x), \pi^2(x), \ldots$, and its length is the least $L \ge 1$ with $\pi^L(x) = x$. For $\pi = \lambda_g$, the lemma gives $\lambda_g^k = \lambda_{g^k}$, so $\lambda_g^k(x) = g^k x$. Now $g^k x = x$ holds exactly when $g^k = e$, by right cancellation, and the least $k \ge 1$ with $g^k = e$ is $m$. So the cycle through every $x$ has length exactly $m$. The cycles partition the $\lvert G \rvert$ elements, so there are $\lvert G \rvert / m$ of them. If $g \neq e$, then $m \ge 2$, so no element lies in a cycle of length 1. $\blacksquare$

{{figure: left-multiplication-z12.svg | Left multiplication in the additive group Z_12, drawn on its twelve elements placed in order around a circle, with an arrow from each x to g + x. Adding 2 (left) splits the elements into two 6-cycles, the even and the odd classes; adding 3 (middle) into three 4-cycles; adding 4 (right) into four 3-cycles. Notice that in each panel all the cycles have the same length, the order of g (6, 4 and 3), and that there are 12/|g| of them.}}

A permutation group is called **regular** if only the identity fixes a point and, as here, any element can be carried to any other (the element $yx^{-1}$ carries $x$ to $y$). That is the source of the name "regular representation". Two consequences of the proposition deserve notice.

**The order of an element divides the order of the group.** The $\lvert G \rvert$ elements fall into cycles of length $\lvert g \rvert$, so $\lvert g \rvert$ divides $\lvert G \rvert$. In $D_8$, the elements have orders 1, 2, 4 and 8, all dividing 16; in $U(9)$, orders 1, 2, 3 and 6, all dividing 6. The cycles of $\lambda_g$ are the sets $\{x, gx, g^2x, \ldots\} = \{hx : h \in \langle g \rangle\}$, written $\langle g \rangle x$; the next unit calls them the right cosets of $\langle g \rangle$. [[lagranges-theorem|Lagrange's theorem]], the subject of that unit, proves that the cosets of any subgroup split a finite group into pieces of equal size, so that the order of every subgroup divides the order of the group.

**The sign of $\lambda_g$ can be read off.** A cycle of length $m$ has sign $(-1)^{m-1}$ ([[symmetric-groups]]), so

$$\operatorname{sgn}(\lambda_g) = (-1)^{(m - 1)\,\lvert G \rvert / m}, \qquad m = \lvert g \rvert.$$

In $U(9)$ the elements 2 and 5 have order 6 and 8 has order 2, so for them the exponent is $5 \cdot 1$ or $1 \cdot 3$, both odd, and the sign is $-1$. The elements 4 and 7 have order 3, with exponent $2 \cdot 2$, and the identity has exponent 0, so their sign is $+1$. So the image of $U(9)$ in $S_6$ contains odd permutations, and it is not inside the alternating group $A_6$. In $D_8$, $\lvert G \rvert / m$ is even for every element (16 divided by 1, 2, 4 or 8). So every $\lambda_g$ is even, and the image of $D_8$ lies in $A_{16}$. The script checks the formula for every element of both groups.

**Example (a shape and a sign without writing the permutation out).** In $\mathbb{Z}_{36}$, the element 9 has order 4. So $\lambda_9$, the permutation $x \mapsto 9 + x$ of the 36 elements, is nine disjoint 4-cycles, such as $0 \to 9 \to 18 \to 27 \to 0$, and it is odd. Each 4-cycle has sign $-1$, and nine of them give $(-1)^9 = -1$, so $\lambda_9$ is odd. The script finds nine cycles of length 4 and sign $-1$.

## The octagon's group in $S_{16}$

The same construction works for a nonabelian group. The stop sign's group $D_8$ ([[dihedral-groups]]) has 16 elements, so once they are numbered the theorem places a copy of $D_8$ inside $S_{16}$. The shapes of its sixteen permutations can be found without tracing each one through sixteen objects: the proposition gives the cycle type of $\lambda_g$ from the order of $g$ alone. By the [[dihedral-groups|orders in $D_n$]], the rotation $r^k$ has order $8/\gcd(8, k)$ and every reflection has order 2.

**Example (the products of eight 2-cycles).** Nine of the sixteen permutations $\lambda_g$ are products of eight disjoint 2-cycles. By the proposition these are the $\lambda_g$ with $\lvert g \rvert = 2$. The eight reflections have order 2, and among the rotations only the half turn $r^4$ does, since $8/\gcd(8, k) = 2$ forces $\gcd(8, k) = 4$, that is, $k = 4$.

Sorting all the elements by order gives the shapes of all sixteen permutations:

| Elements $g$ of $D_8$ | $\lvert g \rvert$ | $\lambda_g$ | How many |
|---|---|---|---|
| $1$ | 1 | the identity | 1 |
| $r^4$ and the eight reflections | 2 | eight disjoint 2-cycles | 9 |
| $r^2$, $r^6$ | 4 | four disjoint 4-cycles | 2 |
| $r$, $r^3$, $r^5$, $r^7$ | 8 | two disjoint 8-cycles | 4 |

The script computes all sixteen permutations and confirms each shape. Cycle type does not determine the element, or even how it behaves in the group: $\lambda_{r^4}$ and $\lambda_s$ have the same shape, yet the half turn $r^4$ commutes with every element of $D_8$ and $s$ does not. Since $D_8 = \langle r, s \rangle$, the copy is the subgroup of $S_{16}$ generated by $\lambda_r$ and $\lambda_s$, and the script checks that $\lambda$ respects all 256 products.

The representation is wasteful. $S_{16}$ has $16! = 20{,}922{,}789{,}888{,}000$ elements, of which the image uses 16. The symmetries of the octagon already permute its eight vertices, which embeds $D_8$ in $S_8$, a group of $8! = 40{,}320$ elements ([[dihedral-groups]]). Cayley's theorem uses the one set that every group is guaranteed to act on, the group itself, and pays for that generality in size.

## Infinite groups

Does the theorem need finiteness? It makes no such assumption. For the additive group $\mathbb{Z}$, $\lambda_k$ is the translation $x \mapsto k + x$. Cayley's theorem identifies $\mathbb{Z}$ with the group of translations of the integers, a subgroup of the uncountable group $\mathrm{Sym}(\mathbb{Z})$. For the multiplicative group $\mathbb{R}^\times$, $\lambda_c$ is the scaling $x \mapsto cx$ of the nonzero real numbers. In each case the abstract group is matched with a group of transformations of a set, the setting in which the axioms were first [[definition-of-a-group|abstracted]].

## Smaller permutation representations

Cayley's theorem places a group of order $n$ inside $S_n$, but often a much smaller symmetric group will do. What is needed is a set on which the group acts **faithfully**: each element permutes the set, products act as composites, and different elements give different permutations. That is, a one-to-one homomorphism into the permutations of the set.

- **$D_8$** acts faithfully on the 8 vertices of the octagon, which gives a copy inside $S_8$ instead of $S_{16}$.
- **The Rubik's cube group**, of order 43,252,003,274,489,856,000, acts faithfully on the 48 movable stickers, which gives a copy inside $S_{48}$ ([[rubiks-cube-group]]). The regular representation would need the symmetric group on $4.3 \times 10^{19}$ objects.
- **$U(9)$**, a cyclic group of order 6, needs only five objects. The permutation $(1\;2)(3\;4\;5)$ in $S_5$ has order $\operatorname{lcm}(2, 3) = 6$ ([[symmetric-groups]]), so its cyclic subgroup has six elements. That subgroup is isomorphic to $\mathbb{Z}_6 \cong U(9)$ by the [[group-homomorphisms|classification of cyclic groups]], and the script confirms that $2^k \mapsto ((1\;2)(3\;4\;5))^k$ respects all 36 products. Four objects are too few. The orders of the elements of $S_4$ are 1, 2, 3 and 4, read from its cycle types $(1,1,1,1)$, $(2,1,1)$, $(2,2)$, $(3,1)$ and $(4)$. So $S_4$ has no element of order 6, and by the [[group-homomorphisms|preservation of orders]] no subgroup isomorphic to $U(9)$.

In each case the smaller representation comes from a set on which the group acts naturally, such as vertices, stickers, or (for $U(9)$) two separate cycles running at once. The regular representation comes from the group acting on itself.

**Example (an action that is not faithful).** The stop sign has four long diagonals, each joining two opposite corners, and every symmetry permutes them. This does not give a copy of $D_8$ inside $S_4$. The half turn $r^4$ swaps the ends of every diagonal, so it leaves all four in place, as the identity does. The script finds the kernel $\{1, r^4\}$ and an image of 8 elements. No action on four objects could be faithful. A one-to-one homomorphism is an isomorphism onto its image, so it preserves orders ([[group-homomorphisms]]); $r$ has order 8, and no element of $S_4$ has order more than 4. A second reason comes with [[lagranges-theorem|Lagrange's theorem]], which will show that a subgroup's order divides the group's: 16 does not divide $4! = 24$. Studying a group through the ways it acts on sets, and through the matrices it maps into, is the beginning of representation theory (Judson, 2026, §9.1.1).

## Why the theorem matters

Cayley's theorem settles a question about the definition. The axioms of a group were abstracted from groups of permutations and symmetries ([[definition-of-a-group]]). One might ask whether the abstraction admitted anything new, some group that is not a group of transformations in disguise. The answer is no: every group, given only by its Cayley table, is a group of permutations of its own elements. In that sense the abstract definition and the concrete examples describe the same class of objects, and $S_n$ contains every group of order $n$.

A natural misreading is that the theorem reduces group theory to the study of $S_n$. It does not make the symmetric groups an easy way to study groups. $S_n$ is enormous, and knowing that a group of order 16 sits somewhere among the $16!$ permutations of 16 objects says little about which subgroup it is. Its value is conceptual. It guarantees that facts proved for all permutation groups hold for all groups, and it gives every group a concrete model in which its elements can be computed with cycle notation. Arthur Cayley, born in 1821, gave his name to both the theorem and the tables. He wrote more than 900 papers, many of them while practicing law, before becoming a professor at Cambridge in 1863 (Judson, 2026, §9.1.2).

## Worked problems

These problems are from the course's assignment on Cayley's theorem. Each is solved in full from the results of this unit. In both, the elements of the group are numbered, and $\varphi(g)$ denotes the permutation $\lambda_g$ written on the numbers, as in the corollary: $\varphi(g)$ sends the number of $x$ to the number of $gx$. Products of permutations apply the right factor first.

**Problem 1.** Number the elements of $U(10) = \{1, 3, 7, 9\}$ as

$$1 = 1, \qquad 2 = 3, \qquad 3 = 7, \qquad 4 = 9$$

(number on the left, element on the right). Write out the left regular representation $\varphi: U(10) \to S_4$, give $\varphi(3)$, $\varphi(9)$ and $\varphi(7)$ in cycle notation, and check that $\varphi$ is a one-to-one homomorphism.

The answers are $\varphi(3) = (1\;2\;4\;3)$, $\varphi(9) = (1\;4)(2\;3)$ and $\varphi(7) = (1\;3\;4\;2)$.

*The table.* Modulo 10, $3 \cdot 3 = 9$, $3 \cdot 7 = 21 = 1$, $3 \cdot 9 = 27 = 7$, $7 \cdot 7 = 49 = 9$, $7 \cdot 9 = 63 = 3$ and $9 \cdot 9 = 81 = 1$. So the Cayley table, with the row of $g$ listing $g \cdot 1$, $g \cdot 3$, $g \cdot 7$, $g \cdot 9$, is

| $\cdot$ | 1 | 3 | 7 | 9 |
|---|---|---|---|---|
| **1** | 1 | 3 | 7 | 9 |
| **3** | 3 | 9 | 1 | 7 |
| **7** | 7 | 1 | 9 | 3 |
| **9** | 9 | 7 | 3 | 1 |

*The permutations.* Replacing each element in the row of $g$ by its number gives the images of 1, 2, 3, 4 under $\varphi(g)$:

| $g$ | Images of 1 2 3 4 | $\varphi(g)$ |
|---|---|---|
| 1 | 1 2 3 4 | identity |
| 3 | 2 4 1 3 | $(1\;2\;4\;3)$ |
| 7 | 3 1 4 2 | $(1\;3\;4\;2)$ |
| 9 | 4 3 2 1 | $(1\;4)(2\;3)$ |

For $g = 3$, in elements: $1 \to 3 \to 9 \to 7 \to 1$, which in numbers is $1 \to 2 \to 4 \to 3 \to 1$. For $g = 9$: 1 and 9 are exchanged, and so are 3 and 7, which in numbers is $(1\;4)(2\;3)$. For $g = 7$: $1 \to 7 \to 9 \to 3 \to 1$, in numbers $1 \to 3 \to 4 \to 2 \to 1$.

*The check.* The four permutations are different, so $\varphi$ is one-to-one. Put $c = \varphi(3) = (1\;2\;4\;3)$. Then $c^2$ sends $1 \to 4$, $4 \to 1$, $2 \to 3$ and $3 \to 2$, so $c^2 = (1\;4)(2\;3) = \varphi(9) = \varphi(3^2)$. And $c^3 = c \cdot c^2$ sends $1 \to 4 \to 3$, $3 \to 2 \to 4$, $4 \to 1 \to 2$ and $2 \to 3 \to 1$, so $c^3 = (1\;3\;4\;2) = \varphi(7) = \varphi(3^3)$; finally $c^4$ is the identity, as $3^4 = 1$, and $\varphi(3^0) = \varphi(1)$ is the identity $c^0$. So $\varphi(3^k) = c^k$ for $k = 0, 1, 2, 3$. Both sides depend only on $k$ modulo 4, because 3 has order 4 in $U(10)$ and $c$ has order 4 in $S_4$ ([[basic-properties-of-groups|theorem on orders]]), so $\varphi(3^k) = c^k$ for every integer $k$. Since every element of $U(10)$ is a power of 3,

$$\varphi(3^j \cdot 3^k) = \varphi(3^{j+k}) = c^{j+k} = c^j c^k = \varphi(3^j)\,\varphi(3^k).$$

So $\varphi$ is a homomorphism, and $U(10)$ is isomorphic to the cyclic subgroup $\langle (1\;2\;4\;3) \rangle$ of $S_4$. The shapes agree with the proposition on the cycles of a left multiplication: 3 and 7 have order 4 and give one 4-cycle, and 9 has order 2 and gives two 2-cycles.

**Problem 2.** Let $D_4 = \{1, r, r^2, r^3, s, sr, sr^2, sr^3\}$, with $r^4 = s^2 = 1$ and $rs = sr^3$, and number its elements

$$1 = 1, \quad 2 = r, \quad 3 = r^2, \quad 4 = r^3, \quad 5 = s, \quad 6 = sr, \quad 7 = sr^2, \quad 8 = sr^3.$$

Write out the left regular representation $\varphi: D_4 \to S_8$, give $\varphi(s)$, $\varphi(r)$ and $\varphi(sr)$ as products of disjoint cycles, and check that $\varphi$ is a one-to-one homomorphism.

The answers are

$$\varphi(s) = (1\;5)(2\;6)(3\;7)(4\;8), \qquad \varphi(r) = (1\;2\;3\;4)(5\;8\;7\;6), \qquad \varphi(sr) = (1\;6)(2\;7)(3\;8)(4\;5).$$

*The multiplication rules.* The problem writes the reflections as $sr^k$, where [[dihedral-groups]] writes $r^a s$; the group is the same, and $rs = sr^3 = sr^{-1}$ is the case $k = -1$ of that article's rule $sr^k = r^{-k}s$. From $rs = sr^{-1}$, induction on $j$ gives $r^j s = s r^{-j}$: if it holds for $j$, then $r^{j+1}s = r(r^j s) = (rs)r^{-j} = sr^{-1}r^{-j} = sr^{-(j+1)}$. So, with exponents read modulo 4,

$$r^j \cdot r^k = r^{j+k}, \qquad r^j \cdot sr^k = sr^{k-j}, \qquad sr^j \cdot r^k = sr^{j+k}, \qquad sr^j \cdot sr^k = s(r^j s)r^k = s\,s\,r^{-j}r^k = r^{k-j}.$$

*The three permutations.* Left multiplication by $s$ sends $r^k$ to $sr^k$ and $sr^k$ to $r^k$. So it exchanges the numbers $k + 1$ and $k + 5$ for $k = 0, 1, 2, 3$, which is $(1\;5)(2\;6)(3\;7)(4\;8)$.

Left multiplication by $r$ sends $r^k$ to $r^{k+1}$, which in numbers is $1 \to 2 \to 3 \to 4 \to 1$. It sends $sr^k$ to $sr^{k-1}$, so $s \to sr^3 \to sr^2 \to sr \to s$, which in numbers is $5 \to 8 \to 7 \to 6 \to 5$.

Left multiplication by $sr$ sends $r^k$ to $sr^{k+1}$, so $1 \to 6$, $2 \to 7$, $3 \to 8$ and $4 \to 5$. It sends $sr^k$ to $r^{k-1}$, so $5 \to 4$, $6 \to 1$, $7 \to 2$ and $8 \to 3$. Together these are the four 2-cycles $(1\;6)(2\;7)(3\;8)(4\;5)$.

*All eight.* The same rules give every row. Each row lists the images of $1, \ldots, 8$; it is the row of $g$ in the Cayley table with each element replaced by its number.

| $g$ | Images of 1 2 3 4 5 6 7 8 | $\varphi(g)$ |
|---|---|---|
| $1$ | 1 2 3 4 5 6 7 8 | identity |
| $r$ | 2 3 4 1 8 5 6 7 | $(1\;2\;3\;4)(5\;8\;7\;6)$ |
| $r^2$ | 3 4 1 2 7 8 5 6 | $(1\;3)(2\;4)(5\;7)(6\;8)$ |
| $r^3$ | 4 1 2 3 6 7 8 5 | $(1\;4\;3\;2)(5\;6\;7\;8)$ |
| $s$ | 5 6 7 8 1 2 3 4 | $(1\;5)(2\;6)(3\;7)(4\;8)$ |
| $sr$ | 6 7 8 5 4 1 2 3 | $(1\;6)(2\;7)(3\;8)(4\;5)$ |
| $sr^2$ | 7 8 5 6 3 4 1 2 | $(1\;7)(2\;8)(3\;5)(4\;6)$ |
| $sr^3$ | 8 5 6 7 2 3 4 1 | $(1\;8)(2\;5)(3\;6)(4\;7)$ |

*The check.* The eight rows begin with eight different numbers, because $\varphi(g)$ sends 1, the number of the identity, to the number of $g$. So $\varphi$ is one-to-one. It is a homomorphism by the lemma, $\lambda_{gh} = \lambda_g \circ \lambda_h$, and the script confirms $\varphi(gh) = \varphi(g)\varphi(h)$ for all 64 pairs. One instance by hand: applying $\varphi(r)$ and then $\varphi(s)$,

$$1 \to 2 \to 6, \quad 2 \to 3 \to 7, \quad 3 \to 4 \to 8, \quad 4 \to 1 \to 5, \quad 5 \to 8 \to 4, \quad 6 \to 5 \to 1, \quad 7 \to 6 \to 2, \quad 8 \to 7 \to 3,$$

which is $(1\;6)(2\;7)(3\;8)(4\;5)$, so $\varphi(s)\varphi(r) = \varphi(sr)$. In the other order, $\varphi(r)\varphi(s) = \varphi(rs) = \varphi(sr^3)$, a different permutation, as it must be in a nonabelian group.

The shapes agree with the proposition on the cycles of a left multiplication. The elements $r$ and $r^3$ have order 4 and give two 4-cycles. The five elements of order 2, which are $r^2$ and the four reflections, give four 2-cycles each. No permutation other than the identity fixes a number.

## Where it leads

- The cycles of $\lambda_g$ are right cosets of $\langle g \rangle$. Cosets of an arbitrary subgroup, and the theorem that the order of a subgroup divides the order of the group, are in [[lagranges-theorem]].
- The next unit, [[cosets-and-quotient-groups|Cosets, Normal Subgroups and Quotient Groups]], continues with [[normal-subgroups-and-quotient-groups]] and the [[first-isomorphism-theorem-for-groups]].
- The homomorphisms used in the proof, and the preservation of orders that rules out $U(9)$ inside $S_4$, are in [[group-homomorphisms]].

## What we have learned

Left multiplication by $g$ permutes the elements of any group, and $g \mapsto \lambda_g$ is a one-to-one homomorphism. So every group is a group of permutations, and a group of order $n$ lies in $S_n$. Each $\lambda_g$ splits the group into cycles of length $\lvert g \rvert$, which fixes its sign and shows that $\lvert g \rvert$ divides $\lvert G \rvert$. A natural action, such as $D_8$ on the vertices or $U(9)$ in $S_5$, usually needs far fewer objects.

The cycles of $\lambda_g$ were right cosets of the subgroup $\langle g \rangle$, and they all had the same size. The first article of the next unit, [[lagranges-theorem|Cosets and Lagrange's Theorem]], proves that the cosets of every subgroup cut a group into equal pieces.

## References

- Hungerford, T. W. (2014). *Abstract Algebra: An Introduction* (3rd ed.), §7.4. Brooks/Cole, Cengage Learning. The course text: a one-to-one homomorphism is an isomorphism onto its image (Theorem 7.20); Cayley's theorem, every group is isomorphic to a group of permutations (Theorem 7.21); a finite group of order $n$ is isomorphic to a subgroup of $S_n$ (Corollary 7.22).
- Judson, T. W. (2026). *Abstract Algebra: Theory and Applications* (annual edition, August 2026). Free online at judsonbooks.org. §9.1.1 (Cayley's theorem as a representation theorem; Theorem 9.1.12, Cayley's theorem, with the left regular representation $g \mapsto \lambda_g$); §9.1.2 (historical note on Arthur Cayley).
