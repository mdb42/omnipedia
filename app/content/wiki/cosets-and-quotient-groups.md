---
title: Cosets, Normal Subgroups and Quotient Groups
summary: The tenth and last unit of a rings-first abstract algebra course. The cosets of a subgroup split a group into pieces of equal size, which proves Lagrange's theorem that the order of a subgroup divides the order of a finite group, with Euler's and Fermat's theorems and the orbit-stabilizer relation as corollaries. Cosets can be multiplied exactly when the subgroup is normal, closed under conjugation, and then they form the quotient group G/N; the first isomorphism theorem identifies the quotient by a kernel with the image, and splits the order of the Rubik's cube group into cubie arrangements and orientations. The unit closes the course by comparing quotient rings and quotient groups.
tags: abstract algebra, groups, cosets, Lagrange's theorem, normal subgroups, quotient groups, first isomorphism theorem, proofs
type: topic
course: mth-532
---

A subgroup $H$ of a group $G$ can be moved around inside $G$: multiplying all its elements by a fixed $g$ gives the **coset** $gH$. The cosets of $H$ do not overlap and all have the size of $H$, so they cut $G$ into equal pieces, as the multiples of 4 and their translates cut $\mathbb{Z}_{36}$ into four sets of nine, or the rotations and the reflections cut the octagon's group $D_8$ into two halves. Counting the pieces gives **Lagrange's theorem**: the order of a subgroup divides the order of the group. Its consequences reach back through the course. The order of an element divides the order of the group, groups of prime order are cyclic, and Euler's theorem $a^{\varphi(n)} \equiv 1 \pmod n$, which the [[rsa-cryptosystem|RSA cryptosystem]] rests on, becomes a fact about the group $U(n)$.

The second question of the unit is whether cosets can be multiplied, as congruence classes of integers and cosets of ideals were. The rule $(aH)(bH) = abH$ is well defined exactly when $H$ is **normal**: closed under conjugation, or equivalently, with equal left and right cosets. Then the cosets form the **quotient group** $G/N$. Normal subgroups are exactly the kernels of homomorphisms, and the **first isomorphism theorem** identifies the quotient by a kernel with the image. That theorem gives the integers modulo $n$ as $\mathbb{Z}/n\mathbb{Z}$, the angles as $\mathbb{R}/\mathbb{Z}$, and, for the Rubik's cube, a factorization of the order of the cube group into the arrangements of the cubies and the twists and flips that leave them in place.

The unit covers Chapter 8 of the course text (Hungerford, 2014), §§8.1 to 8.4, with Judson (2026, Chapters 6, 10 and 11) as a free companion. The class sessions listed the cosets of a rotation subgroup of a dihedral group and counted them with Lagrange's theorem, showed with a reflection subgroup that multiplying cosets by representatives can fail, defined normal subgroups by conjugation, and pictured a quotient of the plane by a line as a family of parallel lines before proving that kernels are normal and stating the first isomorphism theorem. The articles use the course's running examples: $\mathbb{Z}_{36}$, $D_8$, the permutation $\sigma = (1\;5\;2\;8)(3\;6\;7)$ in $S_8$, $U(n)$ and the Rubik's cube group.

## Articles

- [[lagranges-theorem|Cosets and Lagrange's Theorem]]: left and right cosets, with a subgroup of $D_8$ whose left and right cosets differ, and the cosets of the multiples of 4 in $\mathbb{Z}_{36}$; congruence modulo a subgroup and the test $a^{-1}b \in H$ for equal cosets; cosets all have the same size; the index, and why left and right cosets are equally many; Lagrange's theorem checked on every subgroup of four groups and applied to the cube, including the 2,217,093,120 cosets of the proof that God's number is 20; the order of an element divides the order of the group; groups of prime order; Euler's and Fermat's theorems in $U(45)$ and $U(23)$; $A_4$, where the converse fails; and the orbit-stabilizer relation behind the Schreier-Sims count of the cube group.
- [[normal-subgroups-and-quotient-groups|Normal Subgroups and Quotient Groups]]: why multiplying cosets fails for $\langle r^4, s \rangle$ in $D_8$; three equivalent definitions of normality; abelian groups, kernels and subgroups of index 2; checking conjugates by generators only; non-normal subgroups in $D_8$, $S_8$ and the cube group; the coset product is well defined exactly for normal subgroups, with a figure of $D_8$'s Cayley table sorted by cosets; the quotient group and the natural homomorphism, so that normal subgroups are exactly kernels; $\mathbb{Z}/n\mathbb{Z}$, $S_n/A_n$, the rotations and reflections, and the parity of the cube, under which no position is reached by both an even and an odd number of quarter turns; normal subgroups beside ideals; simple groups.
- [[first-isomorphism-theorem-for-groups|The First Isomorphism Theorem for Groups]]: the theorem and its proof, the counting rule $\lvert G \rvert = \lvert \ker f \rvert \cdot \lvert f(G) \rvert$, and a recipe; $\mathbb{Z}_{36}/\langle 9 \rangle \cong \mathbb{Z}_9$ with a figure of the cosets as fibers; $S_n/A_n$ and $D_8/\langle r \rangle$; cyclic groups as quotients of $\mathbb{Z}$; $\mathbb{R}/\mathbb{Z}$ as the circle group of angles; Cayley's theorem; the cube group's homomorphisms onto the arrangements of its cubies, with image of order $8! \cdot 12!/2$ and kernel of order $3^7 \cdot 2^{11}$; images as quotients; and the ring theorem as a consequence of the group theorem.

## Looking back: rings and groups

The course began with the integers and their congruence classes and built three kinds of quotient along the way: $\mathbb{Z}_n$ from the integers, $F[x]/(p(x))$ from polynomials, and $R/I$ from any ring and ideal ([[ideals-and-quotient-rings|Ideals and Quotient Rings]]). This unit builds the fourth, $G/N$, and with it the two halves of the course meet. The constructions are one construction, applied with two operations or with one:

| | Rings | Groups |
|---|---|---|
| structure | two operations, addition abelian | one operation, often not commutative |
| substructure | [[subrings-and-direct-products|subring]] | [[subgroups-and-cyclic-groups|subgroup]] |
| what one can work modulo | [[ideals-and-principal-ideal-domains|ideal]]: absorbs products | [[normal-subgroups-and-quotient-groups|normal subgroup]]: absorbs conjugation |
| classes | [[quotient-rings|cosets]] $a + I$ | [[lagranges-theorem|cosets]] $aN$ |
| maps | [[ring-homomorphisms|ring homomorphisms]] | [[group-homomorphisms|group homomorphisms]] |
| kernels are | ideals | normal subgroups |
| image of $f$ | $\cong R/\ker f$ ([[first-isomorphism-theorem-for-rings|first isomorphism theorem]]) | $\cong G/\ker f$ ([[first-isomorphism-theorem-for-groups|first isomorphism theorem]]) |
| first example | $\mathbb{Z}/(n) = \mathbb{Z}_n$ | $\mathbb{Z}/n\mathbb{Z} = \mathbb{Z}_n$ |

Where the two settings differ is in what the quotient can tell. For rings, the kind of ideal decides the kind of quotient: prime ideals give integral domains and maximal ideals give fields, which is how the course built fields with 9 and 25 elements. For groups, the size of a subgroup already constrains the group, by Lagrange's theorem, a counting argument with no counterpart for ideals in the course; and because the operation need not be commutative, the side on which cosets are taken matters, and normality is a genuine condition where for the additive group of a ring it was automatic. Both theories rest on the same three steps from the first units: an equivalence relation, its classes, and an operation on the classes that does not depend on the representatives.

## Related topics

The unit uses [[groups|Groups]] throughout, in particular the subgroups of $\mathbb{Z}_{36}$ and $D_8$, homomorphisms and their kernels, conjugation, and the Rubik's cube group. Lagrange's theorem gives the group-theoretic proof of the theorems of Euler and Fermat from [[public-key-cryptography|Public-Key Cryptography]], and the quotient constructions repeat those of [[congruence-and-modular-arithmetic|Congruence and Modular Arithmetic]] and [[ideals-and-quotient-rings|Ideals and Quotient Rings]].

## References

- Hungerford, T. W. (2014). *Abstract Algebra: An Introduction* (3rd ed.), Chapter 8, §§8.1 to 8.4, with the simplicity of the alternating groups in §8.5. Brooks/Cole, Cengage Learning. The course text.
- Judson, T. W. (2026). *Abstract Algebra: Theory and Applications* (annual edition, August 2026), Chapters 6, 10 and 11, with §14.1. Free online at judsonbooks.org.
