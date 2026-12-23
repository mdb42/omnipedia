---
title: The First Isomorphism Theorem for Groups
summary: The quotient of a group by the kernel of a homomorphism is isomorphic to the image, proved in full, with the counting rule |G| = |kernel| x |image| and a recipe for recognizing quotient groups. Worked cases: Z_36 modulo the multiples of 9 as Z_9, S_n/A_n, cyclic groups as quotients of Z, the reals modulo the integers as the circle group, and Cayley's theorem in one line. The Rubik's cube group mapped to the positions of its cubies, with its order as kernel times image. The ring theorem as a consequence.
tags: abstract algebra, groups, homomorphisms, kernels, first isomorphism theorem, quotient groups, normal subgroups, Rubik's cube, circle group, proofs
parent: cosets-and-quotient-groups
---

If $f: G \to H$ is a homomorphism of groups with kernel $K$, then $aK \mapsto f(a)$ is a well-defined isomorphism from $G/K$ onto the image $f(G)$, and $f$ is the natural map $G \to G/K$ followed by this isomorphism. For finite $G$, $\lvert G \rvert = \lvert \ker f \rvert \cdot \lvert f(G) \rvert$. So the images of a group are, up to isomorphism, its quotients by normal subgroups. The theorem identifies $\mathbb{Z}_{36}/\langle 9 \rangle \cong \mathbb{Z}_9$, $S_n/A_n \cong \{1, -1\}$, every cyclic group as $\mathbb{Z}_n$ or $\mathbb{Z}$, and $\mathbb{R}/\mathbb{Z}$ as the circle group, and gives Cayley's theorem in one line. It splits the order of the Rubik's cube group into $3^7 \cdot 2^{11}$ patterns of twists and flips (the kernel) times $8! \cdot 12!/2$ arrangements of the cubies (the image). The ring theorem follows by checking products.

Reducing modulo 9 sends each element of $\mathbb{Z}_{36}$ to an element of $\mathbb{Z}_9$, and it is a [[group-homomorphisms|homomorphism]] of additive groups. Each of the nine values is taken exactly four times: 0 by 0, 9, 18 and 27, the kernel $K = \langle 9 \rangle$; 1 by 1, 10, 19 and 28; and so on. The four elements with a given value form a coset $a + K$, because two elements have the same image exactly when their difference lies in the kernel. So the cosets of $K$ correspond one to one with the values. Adding cosets matches adding values: $(5 + K) + (7 + K) = 12 + K = \{3, 12, 21, 30\}$, the coset sent to $3 = 5 + 7$ in $\mathbb{Z}_9$. The quotient group $\mathbb{Z}_{36}/\langle 9 \rangle$ is $\mathbb{Z}_9$ with its elements renamed. Is that a special feature of reduction modulo 9, or does every homomorphism do the same? Every homomorphism does.

{{figure: z36-fibers.svg | Reduction modulo 9 from Z_36 onto Z_9, with Z_36 laid out in nine columns. Each column, such as 4, 13, 22, 31, is a coset a + K of the kernel K = {0, 9, 18, 27} (orange), and the whole column is sent to one element of Z_9. Notice that different columns go to different elements, so the cosets of the kernel match the values of the map one to one: that matching is the isomorphism of the first isomorphism theorem.}}

Nothing above used more than the fact that reduction is a homomorphism, and for every homomorphism the quotient by the kernel is isomorphic to the image. That is the **first isomorphism theorem**, already proved for [[first-isomorphism-theorem-for-rings|rings]], here with one operation. It is the standard way to recognize a quotient group: find a homomorphism with the right kernel and identify its image.

First we prove the theorem and its counting rule, $\lvert G \rvert = \lvert \ker f \rvert \cdot \lvert f(G) \rvert$ for finite $G$. Then we recognize quotients met earlier: parity, cyclic groups and angles. Next the counting rule splits the order of the [[rubiks-cube-group|Rubik's cube]] group into the arrangements of the cubies and the twists and flips that leave them in place. Finally we derive the ring theorem from the group theorem and look back over the course.

This is the third and last article of [[cosets-and-quotient-groups|Cosets, Normal Subgroups and Quotient Groups]], and the last article of the course. It covers §8.4 of the course text (Hungerford, 2014), with Judson (2026, §11.2) as a free companion. It uses [[group-homomorphisms|homomorphisms and kernels]], [[normal-subgroups-and-quotient-groups|quotient groups]] and [[lagranges-theorem|Lagrange's theorem]].

## The theorem

Recall two facts. The kernel $K$ of a homomorphism $f: G \to H$ is a normal subgroup ([[normal-subgroups-and-quotient-groups]]), so $G/K$ is a group. And by the kernel theorem of [[group-homomorphisms]], $f(a) = f(b)$ exactly when $a^{-1}b \in K$. By the [[lagranges-theorem|coset test]], that says $aK = bK$:

$$f(a) = f(b) \iff aK = bK.$$

The elements with a given image form one coset of the kernel, and each coset has a single image.

**Theorem (first isomorphism theorem).** Let $f: G \to H$ be a homomorphism of groups with kernel $K$. Then the rule

$$\bar f(aK) = f(a)$$

defines an isomorphism $\bar f$ from $G/K$ onto the image $f(G)$, and $f = \bar f \circ \pi$, where $\pi: G \to G/K$ is the natural homomorphism. In particular, if $f$ is onto, then $G/K \cong H$.

Here is the idea in one sentence: because equal values and equal cosets are the same condition, the rule $aK \mapsto f(a)$ is at once a function and one-to-one, and the homomorphism property of $f$ passes to it.

*Proof.* *Well defined and one-to-one.* By the displayed equivalence, read from right to left, the value $f(a)$ depends only on the coset $aK$, not on the representative $a$; so $\bar f$ is a function. Read from left to right, it says that cosets with the same value are equal; so $\bar f$ is one-to-one.

*A homomorphism.* For cosets $aK$ and $bK$,

$$\bar f\big((aK)(bK)\big) = \bar f(abK) = f(ab) = f(a)\,f(b) = \bar f(aK)\,\bar f(bK).$$

*Onto $f(G)$.* Every element of the image is $f(a) = \bar f(aK)$ for some $a$.

So $\bar f$ is a bijective homomorphism from $G/K$ to $f(G)$, an isomorphism. Finally $\bar f(\pi(a)) = \bar f(aK) = f(a)$ for every $a$. $\blacksquare$

The course text states the theorem for homomorphisms onto $H$ (Theorem 8.20). That loses nothing, since every homomorphism is onto its image. Judson (2026, Theorem 11.2.1) states it with the image, as here. He adds that $\bar f$ is the only map with $f = \bar f \circ \pi$. That holds because $\pi$ is onto: if a map $g$ on $G/K$ satisfies $g \circ \pi = f$, then $g(aK) = g(\pi(a)) = f(a) = \bar f(aK)$ for every coset $aK$. The proof is the [[first-isomorphism-theorem-for-rings|ring proof]] with the products of cosets in place of sums and without the second operation.

The factorization $f = \bar f \circ \pi$ describes every homomorphism in two steps. First $\pi$ collapses each coset of the kernel to a single element, which is all the information $f$ discards. Then $\bar f$ renames the result without losing anything more. In the opening, $\pi$ collapsed each column of the figure to a point, and $\bar f$ labeled the nine points $0, \ldots, 8$.

**Corollary.** If $G$ is finite and $f: G \to H$ is a homomorphism, then

$$\lvert G \rvert = \lvert \ker f \rvert \cdot \lvert f(G) \rvert,$$

and every element of the image is the image of exactly $\lvert \ker f \rvert$ elements of $G$.

The idea: each value is taken by one whole coset of the kernel, and Lagrange's theorem counts the cosets.

*Proof.* $\lvert G/\ker f \rvert = \lvert G \rvert / \lvert \ker f \rvert$ by Lagrange's theorem, and $G/\ker f$ has as many elements as $f(G)$ by the theorem. The elements sent to a given value form one coset of the kernel, which has $\lvert \ker f \rvert$ elements. $\blacksquare$

### How to use it

To show that $G/N \cong T$ for a normal subgroup $N$ and a known group $T$:

1. write down a homomorphism $f: G \to T$;
2. show that $f$ is onto;
3. show that $\ker f = N$.

The theorem then provides the isomorphism $aN \mapsto f(a)$, with nothing more to check. Step 3 also proves, as a by-product, that $N$ is normal. When the groups are finite, steps 2 and 3 can trade work through the corollary: if $\ker f = N$ and $\lvert G \rvert / \lvert N \rvert = \lvert T \rvert$, then $f$ is onto. The image then has $\lvert G \rvert / \lvert N \rvert = \lvert T \rvert$ elements, and a subset of the finite set $T$ with as many elements as $T$ is all of $T$.

## Quotients recognized

The recipe now identifies, in a line or two each, quotients that earlier articles met one at a time.

**Reduction modulo 9.** Let $f: \mathbb{Z}_{36} \to \mathbb{Z}_9$, $f([a]_{36}) = [a]_9$, the map of the opening, which [[group-homomorphisms]] lists with its kernel. It is well defined: if $[a]_{36} = [a']_{36}$, then 36 divides $a - a'$, and so does 9, because 9 divides 36; so $[a]_9 = [a']_9$. It is a homomorphism: $f([a]_{36} + [b]_{36}) = [a + b]_9 = [a]_9 + [b]_9$. It is onto: each $[a]_9$ is $f([a]_{36})$. Its kernel is the set of classes $[a]_{36}$ with $9 \mid a$, which is $\{0, 9, 18, 27\} = \langle 9 \rangle$. So $\mathbb{Z}_{36}/\langle 9 \rangle \cong \mathbb{Z}_9$, as in the opening and the figure, and the counting rule reads $36 = 4 \cdot 9$. The same change of modulus, read as a map of rings, recognized the quotient rings of $\mathbb{Z}_n$ in [[first-isomorphism-theorem-for-rings]]; here only its addition is used.

**Parity.** For $n \ge 2$ the sign $\operatorname{sgn}: S_n \to \{1, -1\}$ is a homomorphism, since $\operatorname{sgn}(\alpha\beta) = \operatorname{sgn}(\alpha)\operatorname{sgn}(\beta)$ ([[symmetric-groups]]). It is onto $\{1, -1\}$, since the identity has sign 1 and the transposition $(1\;2)$ has sign $-1$. Its kernel is the set of even permutations, which is $A_n$. So $S_n/A_n \cong \{1, -1\}$. The counting rule gives $n! = \lvert A_n \rvert \cdot 2$, a second proof that $\lvert A_n \rvert = n!/2$ ([[symmetric-groups]]). The script checks the theorem's maps for $S_4$ and $S_5$, where the kernels have 12 and 60 elements.

**Rotations and reflections.** Let $\delta: D_8 \to \{1, -1\}$ send the rotations $r^a$ to 1 and the reflections $r^a s$ to $-1$; that is, $\delta(r^a s^i) = (-1)^i$ for $i \in \{0, 1\}$. By the product rule of [[dihedral-groups]], $(r^a s^i)(r^b s^j) = r^{a + (-1)^i b} s^{i + j}$, with the exponent of $s$ read modulo 2. So $\delta$ sends the product to $(-1)^{i + j} = (-1)^i (-1)^j$, and $\delta$ is a homomorphism. It is onto, since $\delta(1) = 1$ and $\delta(s) = -1$. Its kernel is the set of rotations, $\langle r \rangle$. So $D_8/\langle r \rangle \cong \{1, -1\}$. Writing each symmetry as a $2 \times 2$ matrix ([[dihedral-groups]]), this map is the determinant: rotations have determinant 1 and reflections $-1$.

**Cyclic groups.** For an element $a$ of any group, $\exp_a: \mathbb{Z} \to G$, $k \mapsto a^k$, is a homomorphism from the additive group $\mathbb{Z}$, because $a^{j + k} = a^j a^k$ is a [[basic-properties-of-groups|law of exponents]]. It is onto $\langle a \rangle$, which is by definition the set of powers of $a$. Its kernel is the set of $k$ with $a^k = e$. By the [[basic-properties-of-groups|theorem on orders]], that is $n\mathbb{Z}$ if $a$ has order $n$, and $\{0\}$ if $a$ has infinite order, since the powers of such an element are all different. The theorem gives at once

$$\langle a \rangle \cong \mathbb{Z}/n\mathbb{Z} = \mathbb{Z}_n \qquad \text{or} \qquad \langle a \rangle \cong \mathbb{Z}/\{0\} \cong \mathbb{Z},$$

which is the classification of cyclic groups proved by hand in [[group-homomorphisms]]. The quotient $\mathbb{Z}/\{0\}$ is a copy of $\mathbb{Z}$: its cosets are the one-element sets $\{k\}$, and the natural homomorphism $k \mapsto \{k\}$ is onto with kernel $\{0\}$, so it is an isomorphism. For $\sigma = (1\;5\;2\;8)(3\;6\;7)$ in $S_8$, of order 12, the isomorphism $\mathbb{Z}/12\mathbb{Z} \to \langle \sigma \rangle$ sends $k + 12\mathbb{Z}$ to $\sigma^k$, so exponents of $\sigma$ can be reduced modulo 12; the script confirms, for example, that $\sigma^{30} = \sigma^6$.

**Angles.** The **circle group** $\mathbb{T} = \{ z \in \mathbb{C} : \lvert z \rvert = 1 \}$ is a group under multiplication of complex numbers. It is a subgroup of the group of nonzero complex numbers: it contains 1, and if $\lvert z \rvert = \lvert u \rvert = 1$, then $\lvert z u^{-1} \rvert = \lvert z \rvert / \lvert u \rvert = 1$, so the [[subgroups-and-cyclic-groups|one-step test]] applies. It contains the roots of unity of [[definition-of-a-group]]. Define

$$w: \mathbb{R} \to \mathbb{T}, \qquad w(t) = \cos 2\pi t + i \sin 2\pi t,$$

which wraps the real line around the unit circle, one full turn per unit. It is a homomorphism from the additive group $\mathbb{R}$: by the addition formulas for sine and cosine,

$$w(s)\,w(t) = \big(\cos 2\pi s \cos 2\pi t - \sin 2\pi s \sin 2\pi t\big) + i\big(\sin 2\pi s \cos 2\pi t + \cos 2\pi s \sin 2\pi t\big) = w(s + t).$$

It is onto, since every point of the unit circle has the form $\cos\theta + i\sin\theta$, and $\theta = 2\pi t$ for $t = \theta/2\pi$. Its kernel is the set of $t$ with $\cos 2\pi t = 1$ and $\sin 2\pi t = 0$. The cosine of $x$ is 1 exactly when $x$ is an integer multiple of $2\pi$, and the sine is then 0, so the kernel is $\mathbb{Z}$. So

$$\mathbb{R}/\mathbb{Z} \cong \mathbb{T}.$$

An element of $\mathbb{R}/\mathbb{Z}$ is a real number up to whole turns, that is, an angle measured in turns. The numbers $0.25$, $1.25$ and $-0.75$ lie in one coset, and the script confirms that $w$ sends all three to $i$, a quarter turn. Adding cosets adds angles and discards whole turns: $(0.3 + \mathbb{Z}) + (0.85 + \mathbb{Z}) = 0.15 + \mathbb{Z}$. Judson (2026, Examples 11.1.3 and 11.1.7) uses the same map with angles in radians, where the kernel is $2\pi\mathbb{Z}$.

**Example (the values of $w$ on one coset).** The script computes $w(0.6) \approx -0.8090 - 0.5878\,i$, and $w(-0.4)$ and $w(2.6)$ are the same point, with no further trigonometry. The numbers $-0.4$ and $2.6$ differ from $0.6$ by integers, so all three lie in the coset $0.6 + \mathbb{Z}$, and $w$ is constant on each coset of its kernel. The script returns $-0.8090 - 0.5878\,i$ for all three.

**Cayley's theorem.** The left regular representation $g \mapsto \lambda_g$ of [[cayleys-theorem]] is a homomorphism from $G$ to $\mathrm{Sym}(G)$, since $\lambda_{gh}(x) = ghx = \lambda_g(\lambda_h(x))$. Its kernel is trivial: if $\lambda_g$ is the identity permutation, then $g = ge = \lambda_g(e) = e$. So the theorem gives $G/\{e\} \cong \lambda(G)$, a group of permutations. The cosets of $\{e\}$ are the one-element sets $\{g\}$, and the natural homomorphism $g \mapsto \{g\}$ is an isomorphism from $G$ onto $G/\{e\}$, because its kernel is trivial. So $G$ is isomorphic to a group of permutations. The proof given in that article is this argument written out.

## The Rubik's cube: kernels and images

The counting rule is most striking on a group too large to list. Each move $M$ of the cube permutes the eight corner positions and the twelve edge positions. Let $c_M \in S_8$ and $e_M \in S_{12}$ be these permutations, with $c_M(x)$ the position to which $M$ carries the corner cubie at position $x$, and $e_M$ defined in the same way for the edges. The cube article reads products left to right, so $MN$ means $M$ first, while products in $S_n$ apply the right factor first ([[symmetric-groups]]). Then $c_{MN} = c_N \circ c_M = c_N c_M$: recording $c_M$ itself reverses products. Recording its inverse, which sends each position to the position its cubie came from, does not: $c_{MN}^{-1} = (c_N c_M)^{-1} = c_M^{-1} c_N^{-1}$. The same holds for the edges. So there are homomorphisms

$$p_c: G \to S_8, \quad p_c(M) = c_M^{-1}, \qquad p_e: G \to S_{12}, \quad p_e(M) = e_M^{-1}, \qquad p = (p_c, p_e): G \to S_8 \times S_{12}$$

from the cube group $G$ ([[rubiks-cube-group]]), recording where each cubie came from and ignoring how it is turned. Inverting changes neither the set of permutations that occur (the inverse of $c_M$ is $c_{M^{-1}}$), nor which moves give the identity, nor the sign. So the images, the kernels and the parities below can be read from $c_M$ and $e_M$ directly. The script confirms the product rule for $p_c$, $p_e$ and $p$ on 2,000 random pairs of moves, and finds pairs for which the maps without the inverses fail it. Their images are subgroups generated by the images of the six quarter turns. The script computes their orders with the Schreier–Sims algorithm of the cube article:

| Homomorphism | Order of the image | Order of the kernel, $\lvert G \rvert$ divided by it |
|---|---|---|
| $p_c$, corner positions | $8! = 40{,}320$ | 1,072,718,335,180,800 |
| $p_e$, edge positions | $12! = 479{,}001{,}600$ | 90,296,156,160 |
| $p$, all cubie positions | $8! \cdot 12!/2 = 9{,}656{,}672{,}256{,}000$ | $3^7 \cdot 2^{11} = 4{,}478{,}976$ |

So $p_c$ and $p_e$ are onto: every arrangement of the corners can be made, and every arrangement of the edges. By the corollary, each arrangement of the corners is made by exactly 1,072,718,335,180,800 moves, a coset of the kernel of $p_c$.

**Example (which kernels contain a move).** Of the three kernels in the table, only the kernel of $p_e$ contains the move $(R\,U\,R'\,U')^3$. The commutator $R\,U\,R'\,U'$ has order 6. The script finds that its cube $(R\,U\,R'\,U')^3$ moves four corner cubies but returns every edge cubie to its own position, unflipped. It moves corners, so it is not in the kernel of $p_c$, and not in the kernel of $p$ either. The square $(R\,U\,R'\,U')^2$, met in [[group-homomorphisms]], does the opposite: it leaves the corners in place and moves edges, so it lies in the kernel of $p_c$ only.

**The image of $p$.** Not every pair of arrangements can be made at once. Each quarter turn permutes the corners by one 4-cycle and the edges by one 4-cycle, both odd. The maps $\operatorname{sgn} \circ p_c$ and $\operatorname{sgn} \circ p_e$ are homomorphisms from $G$ to $\{1, -1\}$ that agree on the six quarter turns, which generate $G$, so they agree on every move ([[group-homomorphisms]]). For every move the two permutations therefore have the same sign: this is the first of the three invariants of the cube article. The pairs $(\alpha, \beta)$ in $S_8 \times S_{12}$ with $\operatorname{sgn}\alpha = \operatorname{sgn}\beta$ form the kernel of the map $(\alpha, \beta) \mapsto \operatorname{sgn}\alpha \cdot \operatorname{sgn}\beta$. This map is a homomorphism, because the sign is one and $\{1, -1\}$ is abelian: $\operatorname{sgn}(\alpha\alpha')\operatorname{sgn}(\beta\beta') = \operatorname{sgn}\alpha \operatorname{sgn}\beta \cdot \operatorname{sgn}\alpha' \operatorname{sgn}\beta'$. It is onto $\{1, -1\}$, because the pair of identities goes to 1 and the pair of $(1\;2)$ with the identity goes to $-1$. By the counting rule there are $8! \cdot 12!/2$ pairs in its kernel. The image of $p$ lies among these pairs and, by the computation, has exactly that many elements. So **the image of $p$ is the set of all pairs of arrangements with equal parities**, and by the theorem

$$G/\ker p \;\cong\; \{ (\alpha, \beta) \in S_8 \times S_{12} : \operatorname{sgn}\alpha = \operatorname{sgn}\beta \}.$$

**The kernel of $p$.** The kernel consists of the moves that return every cubie to its own position, possibly turned: they only twist corners and flip edges. Its order is $\lvert G \rvert$ divided by the order of the image,

$$\frac{43{,}252{,}003{,}274{,}489{,}856{,}000}{9{,}656{,}672{,}256{,}000} = 4{,}478{,}976 = 3^7 \cdot 2^{11},$$

and the division is exact, as the corollary requires. This number has a meaning. A move in the kernel is determined by how it turns each cubie in place: a twist of 0, 1 or 2 thirds for each corner and a flip of 0 or 1 for each edge. By the second and third invariants of the cube article, the twists add up to 0 modulo 3 and the flips to 0 modulo 2, so once seven twists and eleven flips are chosen, the last of each is forced, and at most $3^7 \cdot 2^{11}$ patterns are possible. The kernel has exactly that many elements. So **every pattern of twists and flips allowed by the invariants is produced by some move that leaves all cubies in place**. The superflip, which flips all twelve edges and moves nothing, is one of them; the script confirms that it lies in the kernel.

So the corollary splits the order of the cube group into what the moves do to positions and what they do to orientations:

$$\lvert G \rvert = \lvert \ker p \rvert \cdot \lvert p(G) \rvert = \big(3^7 \cdot 2^{11}\big) \cdot \frac{8! \cdot 12!}{2}.$$

This is the factorization found by counting in [[rubiks-cube-group]], now read as kernel times image. The argument does not replace the computer calculation of $\lvert G \rvert$ on which that article's count rests. It uses that number, with two smaller Schreier–Sims computations, to explain where its factors come from. The kernel is also normal, which a solver uses constantly: if a move $M$ only reorients cubies in place, so does every conjugate $X M X^{-1}$, which reorients the cubies that the setup move $X$ brought into $M$'s positions.

## Every image is a quotient

Which groups can $G$ be mapped onto? Up to isomorphism, exactly its quotients $G/N$ by normal subgroups. Every image $f(G)$ is isomorphic to $G/\ker f$, and every quotient $G/N$ is the image of the natural homomorphism. Finding the normal subgroups of a group therefore means finding all the ways of mapping it onto another group.

**Example (a normal subgroup and its quotient do not determine the group).** The groups $D_8$ and $\mathbb{Z}_{16}$ are not isomorphic, although each has a normal subgroup that is cyclic of order 8, with a quotient of order 2: the rotations $\langle r \rangle$ in $D_8$ and the even classes $\langle 2 \rangle$ in $\mathbb{Z}_{16}$. $\mathbb{Z}_{16}$ is abelian, while $D_8$ is not, since $sr = r^7 s \neq rs$, and an isomorphism preserves commutativity ([[group-homomorphisms]]); the script also finds that the largest order of an element is 16 in $\mathbb{Z}_{16}$ and 8 in $D_8$. A normal subgroup and its quotient do not determine the group. The theorem identifies the quotient, and says nothing about how the kernel and the quotient fit together.

The first isomorphism theorem has companions:

- the second: if $H$ is a subgroup and $N$ a normal subgroup of $G$, then $HN = \{hn : h \in H,\ n \in N\}$ is a subgroup of $G$, $H \cap N$ is a normal subgroup of $H$, and $H/(H \cap N) \cong HN/N$;
- the third: if $M$ and $N$ are normal subgroups of $G$ with $N \subseteq M$, then $M/N$ is a normal subgroup of $G/N$ and $(G/N)/(M/N) \cong G/M$;
- the correspondence theorem: for a normal subgroup $N$ of $G$, the rule $K \mapsto K/N$ matches the subgroups $K$ of $G$ that contain $N$ one to one with the subgroups of $G/N$, and normal subgroups with normal subgroups.

Judson (2026, Theorems 11.2.3 to 11.2.5) proves all three; this article states them without proof. The second and third are proved by applying the first isomorphism theorem to two homomorphisms. One is $h \mapsto hN$ from $H$ onto $HN/N$, whose kernel is $H \cap N$. The other is $aN \mapsto aM$ from $G/N$ onto $G/M$, which is well defined because $N \subseteq M$ and whose kernel is $M/N$. The correspondence theorem needs an argument of its own. The course text includes the third isomorphism theorem as an optional result (Theorem 8.22) and describes the subgroups of a quotient (Theorems 8.21 and 8.24); the course did not use them.

## The ring theorem from the group theorem

The course proved the ring theorem first. It can also be derived from the group theorem. A [[rings|ring]] $R$ is an abelian group under addition, and an ideal $I$ is a subgroup of it, normal because the group is abelian. A ring homomorphism $f: R \to S$ is in particular a homomorphism of additive groups, with the same kernel. The group theorem therefore already gives an isomorphism of additive groups $R/\ker f \to f(R)$, $a + \ker f \mapsto f(a)$. To obtain the ring theorem it remains only to check that this map, call it $\bar f$, also respects products, which is one line. With $K = \ker f$,

$$\bar f\big((a + K)(b + K)\big) = \bar f(ab + K) = f(ab) = f(a)\,f(b) = \bar f(a + K)\,\bar f(b + K).$$

Judson (2026, Theorem 16.3.12) proves the ring version in this way. The [[first-isomorphism-theorem-for-rings|ring article]] gave a self-contained proof. Read side by side, the two proofs differ only in the number of operations checked.

## Where it leads

- [[cosets-and-quotient-groups|The unit's topic page]] compares the two quotient constructions, rings by ideals and groups by normal subgroups, in one table.
- The Schreier–Sims computations behind the cube table are themselves built from cosets: each step counts the cosets of a stabilizer, by the orbit-stabilizer relation of [[lagranges-theorem]].

## What we have learned

Every homomorphism $f$ is the natural map onto $G/\ker f$ followed by an isomorphism onto the image. So the quotients of a group by its normal subgroups are, up to isomorphism, its images, and for finite groups $\lvert G \rvert = \lvert \ker f \rvert \cdot \lvert f(G) \rvert$. On the cube that rule split $\lvert G \rvert$ into $3^7 \cdot 2^{11}$ patterns of twists and flips times $8! \cdot 12!/2$ arrangements of the cubies.

That brings the course back to where it began. [[arithmetic-in-the-integers|Arithmetic in the Integers]] opened with the [[division-algorithm|division algorithm]], and [[congruence-modulo-n|congruence modulo $n$]] sorted the integers by remainder into classes that could be added and multiplied, $\mathbb{Z}_n$. The rings half of the course repeated that step with polynomials, $F[x]/(p(x))$, and with any ideal, $R/I$. This unit repeated it once more for groups, $G/N$, with conjugation in the role of absorption. Each time the work was the same three steps: an equivalence relation, its classes, and an operation on the classes that does not depend on the representatives. The first isomorphism theorem, for rings and now for groups, adds that these quotients are exactly the images of homomorphisms. Reduction modulo $n$, which sends each integer to its remainder, was the first of them.

## References

- Hungerford, T. W. (2014). *Abstract Algebra: An Introduction* (3rd ed.), §8.4. Brooks/Cole, Cengage Learning. The course text: kernels are normal subgroups (Theorem 8.16); a homomorphism is one-to-one exactly when its kernel is trivial (Theorem 8.17); the natural homomorphism onto $G/N$ has kernel $N$ (Theorem 8.18); equal images and equal cosets of the kernel (Lemma 8.19); the first isomorphism theorem for surjective homomorphisms (Theorem 8.20); subgroups of quotient groups (Theorems 8.21 and 8.24, Corollary 8.23); the third isomorphism theorem (Theorem 8.22, optional).
- Judson, T. W. (2026). *Abstract Algebra: Theory and Applications* (annual edition, August 2026). Free online at judsonbooks.org. §11.1 (Examples 11.1.3 and 11.1.7, the homomorphism from $\mathbb{R}$ onto the circle group and its kernel; Theorem 11.1.5, kernels are normal); §11.2 (the canonical homomorphism; Theorem 11.2.1, the first isomorphism theorem with the uniqueness of the induced map; Theorems 11.2.3, 11.2.4 and 11.2.5, the second isomorphism, correspondence and third isomorphism theorems); §16.3 (Theorem 16.3.12, the first isomorphism theorem for rings).
