---
title: Abstract Algebra
summary: A first course in abstract algebra taught rings first, from arithmetic in the integers through congruence, rings, public-key cryptography, polynomials and the fields built from them, homomorphisms and the Chinese remainder theorem, ideals and quotient rings, to groups, Lagrange's theorem and quotient groups, with complete proofs and examples checked by published scripts.
tags: abstract algebra, rings, groups, number theory, proofs
type: topic
order: 5
---

Abstract algebra studies sets equipped with operations that obey a few stated rules, and asks what follows from the rules alone. The integers with addition and multiplication are the model. Many other systems obey the same rules or a subset of them: the remainders on division by 12, polynomials, matrices, the symmetries of a square, the moves of a Rubik's cube. A theorem proved from the rules holds in all of them at once. Two kinds of structure dominate a first course. A **ring** has an addition and a multiplication that behave much like those of the integers. A **group** has a single operation that can always be undone, as a symmetry can be reversed.

This collection follows the order of a course that starts with rings. It opens with the arithmetic of the integers, because nearly every idea in ring theory is first an idea about whole numbers: division with remainder, greatest common divisors, primes and unique factorization, and arithmetic with remainders. Rings are then defined to capture what those arguments used, and the theory is applied to public-key cryptography and to polynomials, where the same ideas build new number systems such as the finite fields. Groups come last, with the symmetries of polygons and the Rubik's cube as examples, and the course ends with quotient groups and the first isomorphism theorem, the group version of a result already seen for rings.

## The course

The articles grew from the course notes for MTH 532, Abstract Algebra, in Fall 2024. The course text was Hungerford, *Abstract Algebra: An Introduction* (3rd ed., 2014), which takes the rings-first approach, and the topics below follow the order in which the course covered them. Each article says which sections of the text it corresponds to.

## How these articles are written

The articles are written for a reader meeting proofs in algebra for the first time. Every result that the course proved is stated precisely and proved in full, with each step justified and each symbol defined, and the proofs and examples are our own rather than the textbook's. Each article carries one example of its own from beginning to end, so that the reader can follow a single case through every definition and theorem. The first unit, for instance, follows the numbers 1729 and 1001 from the Euclidean algorithm to their prime factorizations.

Every computed example is checked by a script in the site's repository (`tools/experiments/abstract-algebra/`, one per article), which prints the numbers that the article uses: quotients and remainders, gcd tables, the elements of $\mathbb{Z}_n$, Cayley tables, subgroup lists, and the small-number RSA computations. Figures are drawn by scripts from the same data. Definitions and theorems are cited to the course text, for which results the course covers, and to Judson's free textbook *Abstract Algebra: Theory and Applications*, which the reader can consult online; historical claims are cited to the original sources.

The articles do not work the textbook's exercises. Where an exercise establishes a result that later material needs, the result is stated as a proposition and proved with different numbers.

Articles not yet written appear below as plain text.

## Arithmetic in the Integers

The division algorithm, the greatest common divisor and the Euclidean algorithm that computes it, and the factorization of integers into primes. These are the facts about $\mathbb{Z}$ that the rest of the course generalizes, and their proofs introduce the main tools of the subject: the well-ordering principle, induction, and linear combinations.

- [[division-algorithm|The Division Algorithm]]
- [[divisibility-and-the-euclidean-algorithm|Divisibility and the Euclidean Algorithm]]
- [[fundamental-theorem-of-arithmetic|Primes and the Fundamental Theorem of Arithmetic]]

## Congruence and Modular Arithmetic

Sorting the integers by remainder turns into a new number system. Equivalence relations and their classes make the sorting precise; congruence modulo $n$ is the equivalence relation of having the same remainder, and its classes can be added and multiplied, giving the integers modulo $n$. Whether $n$ is prime decides whether every nonzero class can be inverted.

- [[equivalence-relations-and-partitions|Equivalence Relations and Partitions]]
- [[congruence-modulo-n|Congruence Modulo n]]
- [[modular-arithmetic|The Integers Modulo n]]
- [[units-and-zero-divisors-in-zn|Units and Zero Divisors in the Integers Modulo n]]

## Rings

The definition of a ring abstracts the arithmetic of $\mathbb{Z}$ and $\mathbb{Z}_n$, and the first results show which familiar rules survive in general and which do not, such as cancellation. Integral domains and fields are the rings in which cancellation and division work. Subrings and direct products build new rings from old ones.

- [[definition-of-a-ring|Rings: Definition and Examples]]
- [[basic-properties-of-rings|Basic Properties of Rings]]
- [[integral-domains-and-fields|Integral Domains and Fields]]
- [[subrings-and-direct-products|Subrings and Direct Products of Rings]]

## Public-Key Cryptography

An application of modular arithmetic. Fermat's little theorem describes powers modulo a prime, and the RSA cryptosystem uses it, with Bezout's identity, to let anyone encrypt a message that only the holder of a private key can read.

- [[fermats-little-theorem|Fermat's Little Theorem]]
- [[rsa-cryptosystem|The RSA Cryptosystem]]

## Polynomial Arithmetic

Polynomials with coefficients in a ring form a ring of their own. Over a field they have a division algorithm, greatest common divisors and unique factorization into irreducible polynomials, in close parallel with the integers.

- [[polynomial-rings|Polynomial Rings]]
- [[polynomial-division-algorithm|Polynomial Division over a Field]]
- [[irreducible-polynomials|Irreducible Polynomials and Roots]]

## Congruence in Polynomial Rings and Field Extensions

Congruence modulo a polynomial copies congruence modulo an integer, and its classes form a ring. When the modulus is irreducible that ring is a field, which gives a way to construct new fields, such as a field with nine elements, or a field containing $\mathbb{Z}_3$ in which 2 has a square root.

- [[congruence-modulo-a-polynomial|Congruence Modulo a Polynomial]]
- [[polynomial-quotient-rings|Congruence-Class Arithmetic in Polynomial Rings]]
- [[finite-fields-and-field-extensions|Building Fields from Irreducible Polynomials]]

## Homomorphisms and the Chinese Remainder Theorem

A homomorphism is a map between rings that respects both operations, and an isomorphism shows that two rings are the same up to renaming. The Chinese remainder theorem is the leading example: arithmetic modulo 45 is arithmetic modulo 5 and modulo 9 carried out side by side.

- [[ring-homomorphisms|Ring Homomorphisms and Isomorphisms]]
- [[chinese-remainder-theorem|The Chinese Remainder Theorem]]

## Ideals and Quotient Rings

Ideals are the subsets of a ring that one can "work modulo". Congruence modulo an ideal produces quotient rings, which include both $\mathbb{Z}_n$ and the polynomial quotient rings of the previous topics. Every ideal of $\mathbb{Z}$ is generated by one number, and the kernel of a homomorphism is an ideal, which leads to the first isomorphism theorem.

- [[ideals-and-principal-ideal-domains|Ideals and Principal Ideal Domains]]
- [[quotient-rings|Congruence Modulo an Ideal and Quotient Rings]]
- [[first-isomorphism-theorem-for-rings|Kernels and the First Isomorphism Theorem for Rings]]

## Groups

A group has one operation, associative, with an identity and inverses. The examples come from symmetry: the dihedral groups of the regular polygons, the Rubik's cube group, and the symmetric groups of all permutations, which by Cayley's theorem contain a copy of every finite group. The basic theory covers the order of an element, subgroups, cyclic groups, and homomorphisms.

- [[definition-of-a-group|Groups: Definition and First Examples]]
- [[dihedral-groups|Dihedral Groups]]
- [[rubiks-cube-group|The Rubik's Cube Group]]
- [[symmetric-groups|Symmetric Groups and Permutations]]
- [[basic-properties-of-groups|Basic Properties of Groups]]
- [[subgroups-and-cyclic-groups|Subgroups and Cyclic Groups]]
- [[group-homomorphisms|Group Homomorphisms and Isomorphisms]]
- [[cayleys-theorem|Cayley's Theorem]]

## Cosets, Normal Subgroups and Quotient Groups

The cosets of a subgroup partition a group into pieces of equal size, which proves Lagrange's theorem that the order of a subgroup divides the order of the group. When the subgroup is normal, the cosets themselves form a group, and the first isomorphism theorem identifies these quotient groups with the images of homomorphisms.

- [[lagranges-theorem|Cosets and Lagrange's Theorem]]
- [[normal-subgroups-and-quotient-groups|Normal Subgroups and Quotient Groups]]
- [[first-isomorphism-theorem-for-groups|The First Isomorphism Theorem for Groups]]

## References

- Hungerford, T. W. (2014). *Abstract Algebra: An Introduction* (3rd ed.). Brooks/Cole, Cengage Learning. The course text.
- Judson, T. W. (2026). *Abstract Algebra: Theory and Applications* (annual edition, August 2026). Free online at judsonbooks.org.
