---
title: Congruence and Modular Arithmetic
summary: The second unit of a rings-first abstract algebra course. Equivalence relations and the partitions they make, congruence modulo n and its classes, the integers modulo n as a number system with well-defined addition and multiplication, and which of its elements can be inverted, proved in full, with the calendar, clock arithmetic and the numbers 1729 and 1001 as running examples.
tags: abstract algebra, number theory, congruence, modular arithmetic, equivalence relations, proofs
type: topic
course: mth-532
---

The weekday of a date depends only on the remainder when the number of days since a known date is divided by 7. Clock time depends only on the remainder on division by 12 or 24. In both cases, integers that differ by a multiple of a fixed number are treated as the same, and the arithmetic still works: adding 8 hours to 7 o'clock gives 3 o'clock whichever day it is. This unit turns that everyday practice into mathematics, and the result is the first number system in the course that is not part of the familiar chain of integers, rationals and reals.

Making "treated as the same" precise needs a general idea, the **equivalence relation**, which sorts a set into disjoint classes. **Congruence modulo $n$**, the relation of differing by a multiple of $n$, is the leading example; its classes are the $n$ remainder classes that the [[division-algorithm|division algorithm]] already produced. The classes can be added and multiplied by adding and multiplying any of their members, once it is proved that the choice of member does not matter. That proof makes the classes into the **integers modulo $n$**, written $\mathbb{Z}_n$, which obey nearly all the laws of ordinary arithmetic. The exception is division. Bezout's identity from the [[divisibility-and-the-euclidean-algorithm|previous unit]] shows exactly which classes have inverses, and the answer separates prime moduli, where every nonzero class can be inverted, from composite ones, where some nonzero classes multiply to zero.

The unit covers Chapter 2 of the course text (Hungerford, 2014), with the general theory of equivalence relations as in Judson (2026, §1.2). Every later unit uses it. The ring axioms are abstracted from the laws of $\mathbb{Z}_n$, the RSA cryptosystem computes in $\mathbb{Z}_n$, and the construction of $\mathbb{Z}_n$ from classes is repeated for polynomials, for ideals and for groups.

## Articles

- [[equivalence-relations-and-partitions|Equivalence Relations and Partitions]]: relations and the reflexive, symmetric and transitive properties, relations that have two of the three, equivalence classes and the proof that they partition the set, the correspondence between equivalence relations and partitions, functions that sort a set, fractions as classes of pairs of integers, and what it takes for a definition on classes to be well defined.
- [[congruence-modulo-n|Congruence Modulo n]]: the definition and its three equivalent forms, congruence as an equivalence relation, the $n$ congruence classes, the rules for adding and multiplying congruences, when a common factor can be cancelled, and applications to weekdays, digit checks on multiplication, and polynomials with no integer roots.
- [[modular-arithmetic|The Integers Modulo n]]: the set $\mathbb{Z}_n$, the proof that its addition and multiplication are well defined, operations that are not, the laws of arithmetic in $\mathbb{Z}_n$, addition and multiplication tables, a quadratic equation with eight solutions, fast powers by repeated squaring, and unsigned integers in computers.
- [[units-and-zero-divisors-in-zn|Units and Zero Divisors in the Integers Modulo n]]: inverses and the theorem that $[a]$ is invertible exactly when $\gcd(a, n) = 1$, inverses computed by the extended Euclidean algorithm, zero divisors, the proof that every nonzero class is one or the other, the characterization of prime moduli, linear equations $ax = b$ and their number of solutions, the group of units, and Wilson's theorem.

## Related topics

The unit builds on [[arithmetic-in-the-integers|Arithmetic in the Integers]]: the division algorithm supplies the remainders, and Bezout's identity supplies the inverses. The laws proved for $\mathbb{Z}_n$ become the axioms of a ring in [[definition-of-a-ring|the next unit]], and the distinction between prime and composite moduli becomes the distinction between [[integral-domains-and-fields|fields and rings with zero divisors]]. Powers in $\mathbb{Z}_p$ are the subject of [[fermats-little-theorem|Fermat's little theorem]], the basis of the [[rsa-cryptosystem|RSA cryptosystem]].

## References

- Gauss, C. F. (1801). *Disquisitiones Arithmeticae*, Section 1 (articles 1 to 12). Leipzig: Gerhard Fleischer. The definition of congruence and the notation $\equiv$.
- Hungerford, T. W. (2014). *Abstract Algebra: An Introduction* (3rd ed.), Chapter 2. Brooks/Cole, Cengage Learning. The course text.
- Judson, T. W. (2026). *Abstract Algebra: Theory and Applications* (annual edition, August 2026), §1.2.3 and §3.1.1. Free online at judsonbooks.org.
