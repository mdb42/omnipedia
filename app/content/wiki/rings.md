---
title: Rings
summary: The third unit of a rings-first abstract algebra course. The definition of a ring, abstracted from the integers and the integers modulo n; the rules that hold in every ring; units and zero divisors in general; integral domains and fields, with the theorem that every finite integral domain is a field; and subrings and direct products, with matrices, functions, the Gaussian and Eisenstein integers and the Gaussian integers modulo n as examples, all proved in full.
tags: abstract algebra, rings, integral domains, fields, subrings, direct products, proofs
type: topic
course: mth-532
---

The first two units studied two number systems, the integers and the integers modulo $n$, and proved for each that its addition and multiplication obey a familiar list of laws. The same laws hold for polynomials, for square matrices and for real-valued functions, although their elements are not numbers at all. This unit names the common structure. A **ring** is any set with an addition and a multiplication that obey the laws used in the first two units, minus a few that some important examples lack, such as commutativity of multiplication. Every theorem proved from the ring axioms then holds in all of these systems at once.

The first results are rules that look too obvious to need proof, such as $a \cdot 0 = 0$ and $(-1)(-1) = 1$. In a ring they are not axioms, and proving them from the axioms shows exactly which laws they depend on; the rules that need commutativity, such as $(a + b)^2 = a^2 + 2ab + b^2$, fail for matrices. The **units** and **zero divisors** of the [[units-and-zero-divisors-in-zn|integers modulo $n$]] are defined in every ring, and the rings in which nonzero elements behave as they do in the integers, or as they do in the rationals, receive names: **integral domains**, where a product of nonzero elements is never zero, and **fields**, where every nonzero element can be inverted. Every finite integral domain is a field, which produces a field with nine elements from the Gaussian integers modulo 3. Finally, rings are found inside other rings (**subrings**) and built side by side (**direct products**), and the comparison of $\mathbb{Z}_3 \times \mathbb{Z}_7$ with $\mathbb{Z}_{21}$ previews the Chinese remainder theorem.

The unit covers Sections 3.1 and 3.2 of the course text (Hungerford, 2014), with Judson (2026, Chapter 16) as a free companion. The isomorphisms of §3.3 are taken up later, in the unit on [[ring-homomorphisms-and-the-chinese-remainder-theorem|homomorphisms and the Chinese remainder theorem]].

## Articles

- [[definition-of-a-ring|Rings: Definition and Examples]]: the eight ring axioms and what they leave out, commutative rings and rings with identity, the zero ring, and examples from number systems, the multiples of $n$, the Gaussian integers, polynomials, $2 \times 2$ matrices (a rotation and a reflection that do not commute) and functions under pointwise operations, with systems that fail to be rings and the axiom each breaks.
- [[basic-properties-of-rings|Basic Properties of Rings]]: uniqueness of the zero, negatives and identity, additive cancellation, $a \cdot 0 = 0$, the rules of signs, multiples and powers and what needs commutativity, the zero ring as the only ring with $1 = 0$, units and the uniqueness of inverses, the units of the Gaussian integers by the norm, the group of units and the reversed order of $(ab)^{-1}$, and zero divisors among matrices and functions.
- [[integral-domains-and-fields|Integral Domains and Fields]]: definitions and a table of examples, every field is an integral domain, subrings of fields, cancellation as a characterization of integral domains, the rings $\mathbb{Z}_n[i]$, every finite integral domain is a field, a field with nine elements, and the theorem that $\mathbb{Z}_p[i]$ is a field exactly when $-1$ has no square root modulo $p$, which for odd $p$ means $p \equiv 3 \pmod 4$.
- [[subrings-and-direct-products|Subrings and Direct Products of Rings]]: subrings and the subring test, the Eisenstein integers, a commutative ring of matrices, rings of functions, the identity of a subring, subfields, direct products with their identities, units and zero divisors, and $\mathbb{Z}_3 \times \mathbb{Z}_7$ compared with $\mathbb{Z}_{21}$ and $\mathbb{Z}_4 \times \mathbb{Z}_6$ with $\mathbb{Z}_{24}$.

## Related topics

The unit abstracts [[congruence-and-modular-arithmetic|Congruence and Modular Arithmetic]]: the laws proved for $\mathbb{Z}_n$ in [[modular-arithmetic]] become the ring axioms, and the theorem that $\mathbb{Z}_n$ is a field exactly when $n$ is prime becomes the first classification of rings into fields and others. The next units apply the language: [[fermats-little-theorem|Fermat's little theorem]] and the [[rsa-cryptosystem|RSA cryptosystem]] compute in the field $\mathbb{Z}_p$ and the ring $\mathbb{Z}_n$, [[polynomial-rings]] are rings built from a coefficient ring, and [[finite-fields-and-field-extensions]] constructs new fields as quotients of polynomial rings.

## References

- Hungerford, T. W. (2014). *Abstract Algebra: An Introduction* (3rd ed.), Chapter 3, §§3.1 and 3.2. Brooks/Cole, Cengage Learning. The course text.
- Judson, T. W. (2026). *Abstract Algebra: Theory and Applications* (annual edition, August 2026), Chapter 16. Free online at judsonbooks.org.
