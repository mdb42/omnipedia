---
title: Congruence in Polynomial Rings and Field Extensions
summary: The sixth unit of a rings-first abstract algebra course. Congruence modulo a polynomial, its classes and their arithmetic, proved in parallel with congruence modulo n; the ring F[x]/(p(x)), with the complex numbers and Q(sqrt 2) as examples; the theorem that it is a field exactly when p(x) is irreducible; Kronecker's theorem that every polynomial has a root in some extension field; and finite fields, with the nine-element field built twice and the 256-element field used in AES.
tags: abstract algebra, polynomials, congruence, quotient rings, fields, finite fields, extension fields, proofs
type: topic
course: mth-532
---

The second unit of the course turned the integers into new number systems by ignoring multiples of a fixed integer $n$: [[congruence-modulo-n|congruence modulo $n$]] sorted the integers into classes, the classes could be added and multiplied, and the result, $\mathbb{Z}_n$, was a field exactly when $n$ was prime. The previous unit showed that polynomials over a field have the same divisibility theory as the integers: a division algorithm, greatest common divisors with Bezout's identity, and unique factorization into irreducibles. This unit puts the two together. Ignoring multiples of a fixed polynomial $p(x)$ gives congruence modulo $p(x)$, its classes form a ring $F[x]/(p(x))$, and that ring is a field exactly when $p(x)$ is irreducible. The proofs are the integer proofs with polynomials in every place, and the articles set them out in the same order so that the parallel can be read line by line.

What is new is the payoff. The class of $x$ in $F[x]/(p(x))$ is a root of $p(x)$, so an irreducible polynomial with no root in $F$ acquires one in the larger field, built from nothing but $F[x]$ and congruence. The complex numbers arise this way, as $\mathbb{R}[x]/(x^2 + 1)$, and so does a field containing $\mathbb{Z}_3$ in which 2 has a square root. This is Kronecker's theorem, and with it every polynomial over a field has a root somewhere. Over $\mathbb{Z}_p$ the construction produces finite fields of $p^n$ elements, which have no counterpart among the integers modulo $n$ and are used in coding and cryptography.

The unit covers Chapter 5 of the course text (Hungerford, 2014), §§5.1 to 5.3, with Judson (2026, Chapters 21 and 22) as a free companion for extension fields and finite fields. The class sessions covered congruence modulo a polynomial, counted the classes over finite fields, computed in rings such as $\mathbb{Z}_3[t]/(t^2 + 2t + 2)$, built fields with four and nine elements, and introduced subrings, subfields and extension fields along the way.

## Articles

- [[congruence-modulo-a-polynomial|Congruence Modulo a Polynomial]]: the definition and its three equivalent forms, congruence as an equivalence relation, the classes and their unique remainders of degree less than $\deg p$ (and the count $q^d$ over a field with $q$ elements), sums, products and substitution, reduction of high powers with $x^{100}$ modulo $x^3 + x^2 + 1$ over $\mathbb{Z}_2$, and cancellation down to the modulus $p/\gcd(k, p)$.
- [[polynomial-quotient-rings|Congruence-Class Arithmetic in Polynomial Rings]]: the ring $F[x]/(p(x))$, the proof that its operations are well defined and rules that are not, the ring laws, the copy of $F$ inside it and the class $\alpha = [x]$ with $p(\alpha) = 0$, $\mathbb{R}[x]/(x^2 + 1)$ as $\mathbb{C}$ and $\mathbb{Q}[x]/(x^2 - 2)$ as $\mathbb{Q}(\sqrt 2)$ through evaluation at a root, units by Bezout's identity, zero divisors from a reducible modulus with the running quartic $f(x)$, and two rings with eight elements side by side.
- [[finite-fields-and-field-extensions|Building Fields from Irreducible Polynomials]]: $F[x]/(p(x))$ is a field if and only if $p(x)$ is irreducible, extension fields and Kronecker's theorem, the roots of $f(x)$ in extensions of $\mathbb{Q}$ and of $\mathbb{Z}_{11}$, two fields with nine elements and an isomorphism between them, a generator of the nonzero elements, $a^q = a$ and $x^9 - x$ as a product of all irreducibles of degree 1 and 2 over $\mathbb{Z}_3$, the prime-power sizes of finite fields, and $\mathbb{F}_{256}$ in AES.

## Parallels with the integers

| Modulo $n$ in $\mathbb{Z}$ | Modulo $p(x)$ in $F[x]$ |
|---|---|
| $a \equiv b$ when $n \mid a - b$ | $f \equiv g$ when $p(x) \mid f - g$ |
| classes $[0], \ldots, [n - 1]$, one per remainder | one class per remainder of degree less than $\deg p$; $q^{\deg p}$ classes over a field with $q$ elements |
| $\mathbb{Z}_n$, a commutative ring with identity | $F[x]/(p(x))$, a commutative ring with identity containing $F$ |
| $[a]$ a unit if and only if $\gcd(a, n) = 1$ | $[h]$ a unit if and only if $\gcd(h, p) = 1$ |
| $\mathbb{Z}_n$ a field if and only if $n$ is prime | $F[x]/(p(x))$ a field if and only if $p(x)$ is irreducible |
| $a^p = a$ in $\mathbb{Z}_p$ | $a^q = a$ in a field with $q$ elements |

The integer results are in [[congruence-modulo-n|congruence modulo $n$]], [[modular-arithmetic|the integers modulo $n$]] and [[units-and-zero-divisors-in-zn|units and zero divisors in $\mathbb{Z}_n$]], with Fermat's theorem in [[fermats-little-theorem]].

## Related topics

The unit applies [[polynomial-arithmetic|Polynomial Arithmetic]]: the division algorithm supplies the remainders that represent the classes, Bezout's identity supplies inverses, and [[irreducible-polynomials|irreducible polynomials]] play the part of primes; the running example $f(x) = x^4 + x^3 - x^2 - 2x - 2$ of that unit reappears as a modulus and as a polynomial that gains roots. It uses the vocabulary of [[rings|Rings]], in particular [[integral-domains-and-fields|integral domains and fields]] and [[subrings-and-direct-products|subrings and subfields]]. The next units generalize the construction: [[ring-homomorphisms-and-the-chinese-remainder-theorem|homomorphisms]] make "the same ring under different names" precise, and [[ideals-and-quotient-rings|Ideals and Quotient Rings]] replaces the multiples of $n$ or of $p(x)$ by any ideal of any ring.

## References

- Hungerford, T. W. (2014). *Abstract Algebra: An Introduction* (3rd ed.), Chapter 5. Brooks/Cole, Cengage Learning. The course text.
- Judson, T. W. (2026). *Abstract Algebra: Theory and Applications* (annual edition, August 2026), Chapters 21 and 22. Free online at judsonbooks.org.
