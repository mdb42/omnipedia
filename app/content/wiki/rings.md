---
title: Rings
summary: The third unit of a rings-first abstract algebra course. The definition of a ring, abstracted from the integers and the integers modulo n; the rules that hold in every ring; units and zero divisors in general; integral domains and fields, with the theorem that every finite integral domain is a field; and subrings and direct products, with matrices, functions, the Gaussian and Eisenstein integers and the Gaussian integers modulo n as examples, all proved in full.
tags: abstract algebra, rings, integral domains, fields, subrings, direct products, proofs
type: topic
course: mth-532
---

In $\mathbb{Z}_{21}$ the class 20 is $-1$, and $20 \cdot 20 = 400 = 21 \cdot 19 + 1$, so $(-1)(-1) = 1$ there just as in the integers. The same holds for $2 \times 2$ matrices, where $(-I)(-I) = I$. Yet for matrices $(A + B)^2$ is not always $A^2 + 2AB + B^2$. Some rules of algebra hold in every number system with an addition and a multiplication, and others belong to particular systems.

This unit separates the two kinds with one definition. A **ring** is any set with an addition and a multiplication that obey a short list of laws. The list is the laws that the first two units proved for the integers and for $\mathbb{Z}_n$, minus a few that important examples lack, such as commutativity of multiplication. Polynomials, square matrices and real-valued functions are rings too, although their elements are not numbers. Every theorem proved from the ring axioms holds in all of these systems at once.

The route has four steps, one per article. Every article ends with worked problems from the course's assignments, solved completely.

1. First, the definition and a catalog of examples, with systems that fail to be rings and the axiom each one breaks.
2. Then the first theorems. Rules such as $a \cdot 0 = 0$ and $(-1)(-1) = 1$ are not axioms; proving them shows exactly which laws they rest on. The **units** and **zero divisors** of the [[units-and-zero-divisors-in-zn|integers modulo $n$]] are defined in every ring.
3. Next, the rings where algebra works as in the integers or the rationals get names. In **integral domains** a product of nonzero elements is never zero. In **fields** every nonzero element can be inverted. Every finite integral domain is a field, and the Gaussian integers modulo 3 give a field with nine elements.
4. Finally, rings found inside other rings (**subrings**) and rings built side by side (**direct products**). Comparing $\mathbb{Z}_3 \times \mathbb{Z}_7$ with $\mathbb{Z}_{21}$ previews the Chinese remainder theorem.

The running examples carry over from [[congruence-and-modular-arithmetic|Congruence and Modular Arithmetic]]: the ring $\mathbb{Z}_{21}$ and the pair 1729 and 1001. Two new ones run through the unit: the Gaussian integers $a + bi$, and a rotation and a reflection of the plane, written as $2 \times 2$ matrices, that do not commute. Every number comes from a script in the site's repository.

The unit covers Sections 3.1 and 3.2 of the course text (Hungerford, 2014), with Judson (2026, Chapter 16) as a free companion. The isomorphisms of §3.3 are taken up later, in the unit on [[ring-homomorphisms-and-the-chinese-remainder-theorem|homomorphisms and the Chinese remainder theorem]].

## Articles

- [[definition-of-a-ring|Rings: Definition and Examples]]: the laws that the integers, $\mathbb{Z}_n$, polynomials, matrices and functions have in common. The eight ring axioms and what they leave out, commutative rings and rings with identity, and the zero ring. Examples from number systems, the multiples of $n$, the Gaussian integers, polynomials, $2 \times 2$ matrices (a rotation and a reflection that do not commute) and functions under pointwise operations. Systems that fail to be rings, and the axiom each breaks. Worked problems: a ring on the integers with unusual operations, whose zero is 1 and whose identity is 2.
- [[basic-properties-of-rings|Basic Properties of Rings]]: the familiar rules that follow from the axioms alone. Uniqueness of the zero, negatives and identity, additive cancellation, $a \cdot 0 = 0$, and the rules of signs. Multiples and powers, and which rules need commutativity. The zero ring as the only ring with $1 = 0$. Units and the uniqueness of inverses, the units of the Gaussian integers by the norm, the group of units and the reversed order of $(ab)^{-1}$, and zero divisors among matrices and functions. Worked problems: in a commutative ring, a product of zero divisors is zero or a zero divisor; the expansions of $(a + b)^2$ and $(a - b)(a + b)$ without commutativity.
- [[integral-domains-and-fields|Integral Domains and Fields]]: the rings in which the school method for solving $x^2 = 1$ works. Definitions and a table of examples, every field is an integral domain, subrings of fields, and cancellation as a characterization of integral domains. The rings $\mathbb{Z}_n[i]$, the theorem that every finite integral domain is a field, a field with nine elements, and the theorem that $\mathbb{Z}_p[i]$ is a field exactly when $-1$ has no square root modulo $p$. For odd $p$ that means $p \equiv 3 \pmod 4$. Worked problems: the units and zero divisors of $\mathbb{Z}$, $\mathbb{Q}$, $\mathbb{Z}_7$, $\mathbb{Z}_8$ and $\mathbb{Z}_{12}$; canceling an element that is not a zero divisor; examples of each kind of ring.
- [[subrings-and-direct-products|Subrings and Direct Products of Rings]]: new rings found inside old ones, and built from them. Subrings and the subring test, the Eisenstein integers, a commutative ring of matrices, rings of functions, the identity of a subring, and subfields. Direct products with their identities, units and zero divisors. $\mathbb{Z}_3 \times \mathbb{Z}_7$ compared with $\mathbb{Z}_{21}$, and $\mathbb{Z}_4 \times \mathbb{Z}_6$ with $\mathbb{Z}_{24}$. Worked problems: intersections and unions of subrings, the subring of multiples of one element, and the tables, units and zero divisors of $\mathbb{Z}_2 \times \mathbb{Z}_3$.

## Related topics

The unit abstracts [[congruence-and-modular-arithmetic|Congruence and Modular Arithmetic]]. The laws proved for $\mathbb{Z}_n$ in [[modular-arithmetic]] become the ring axioms. The theorem that $\mathbb{Z}_n$ is a field exactly when $n$ is prime becomes the first classification of rings into fields and others. The next units apply the language:

- [[fermats-little-theorem|Fermat's little theorem]] and the [[rsa-cryptosystem|RSA cryptosystem]] compute in the field $\mathbb{Z}_p$ and the ring $\mathbb{Z}_n$;
- [[polynomial-rings]] are rings built from a coefficient ring;
- [[finite-fields-and-field-extensions]] constructs new fields as quotients of polynomial rings.

## References

- Hungerford, T. W. (2014). *Abstract Algebra: An Introduction* (3rd ed.), Chapter 3, §§3.1 and 3.2. Brooks/Cole, Cengage Learning. The course text.
- Judson, T. W. (2026). *Abstract Algebra: Theory and Applications* (annual edition, August 2026), Chapter 16. Free online at judsonbooks.org.
