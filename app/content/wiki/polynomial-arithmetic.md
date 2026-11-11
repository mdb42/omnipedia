---
title: Polynomial Arithmetic
summary: The fifth unit of a rings-first abstract algebra course. Polynomials with coefficients in a ring form a ring; over a field they have a division algorithm, greatest common divisors computed by the Euclidean algorithm, Bezout's identity and unique factorization into irreducible polynomials, each proved in parallel with the integers. Roots and linear factors, and tests for irreducibility over finite fields, the rationals, the reals and the complex numbers, with one quartic followed through every field.
tags: abstract algebra, polynomials, polynomial rings, division algorithm, irreducible polynomials, unique factorization, proofs
type: topic
course: mth-532
---

The first unit of the course proved three facts about the integers: division leaves a unique remainder smaller than the divisor, two integers have a greatest common divisor that the Euclidean algorithm computes and Bezout's identity expresses as a combination of them, and every integer factors into primes in essentially one way. This unit proves the same three facts for polynomials with coefficients in a field. The proofs follow the integer proofs step by step, and the articles set them out in the same order so that the parallel can be read line by line. Wherever the integers used the size of a number, polynomials use the degree; the units $\pm 1$ become the nonzero constants, positive integers become monic polynomials, and primes become **irreducible polynomials**, the ones that cannot be written as a product of polynomials of lower degree.

The unit begins one level down, with polynomials over any ring. Defining them as sequences of coefficients shows that they form a ring of their own, and the coefficient ring then decides how they behave: over an integral domain the degree of a product is the sum of the degrees and the only invertible polynomials are constants, while over $\mathbb{Z}_{12}$ or $\mathbb{Z}_{25}$ neither is true. Over a field, division with remainder works for every nonzero divisor, and the theory of divisibility of [[arithmetic-in-the-integers|Arithmetic in the Integers]] carries over. One difference stands out: whether a polynomial is irreducible depends on the field. The unit follows one quartic, $x^4 + x^3 - x^2 - 2x - 2$, through all of them. It has no rational roots yet factors over the rationals, splits further over the reals, completely over the complex numbers, and differently again modulo each small prime.

The unit covers Chapter 4 of the course text (Hungerford, 2014), §§4.1 to 4.6, with Judson (2026, Chapter 17) as a free companion. The class sessions treated polynomial rings and the division algorithm (§4.1) before moving to congruence modulo a polynomial; the rest of the chapter, divisibility, unique factorization and the irreducibility tests, is used throughout the later units and is developed here in full.

## Articles

- [[polynomial-rings|Polynomial Rings]]: polynomials as sequences with finitely many nonzero terms, a full proof that they form a ring, degree and leading coefficients, the degree of a product over an integral domain and how it fails over $\mathbb{Z}_{12}$, the units of $R[x]$ and why $F[x]$ is never a field, a unit of degree 1 in $\mathbb{Z}_{25}[x]$, power series by contrast, evaluation and why it needs commutative coefficients, polynomials in several indeterminates, and $x^5 - x$, a nonzero polynomial that is the zero function on $\mathbb{Z}_5$.
- [[polynomial-division-algorithm|Polynomial Division over a Field]]: the division algorithm for divisors with invertible leading coefficient, with existence and uniqueness proved as for integers, long division as the proof run as a procedure, why $\mathbb{Z}[x]$ has no general division, divisibility and associates, the greatest common divisor through the Euclidean algorithm, Bezout's identity and the extended algorithm, relatively prime polynomials and cancellation, and why enlarging the field never changes a gcd while reducing modulo a prime can.
- [[irreducible-polynomials|Irreducible Polynomials and Roots]]: irreducibles, Euclid's lemma and unique factorization in $F[x]$, the remainder and factor theorems, at most $n$ roots and its failure in $\mathbb{Z}_{15}$, $x^p - x$ as the product of all linear factors over $\mathbb{Z}_p$ with Wilson's theorem as a corollary, the root test in degrees 2 and 3, the rational root test, Gauss's lemma, Eisenstein's criterion, reduction modulo a prime, counts of irreducibles over $\mathbb{Z}_2$ and $\mathbb{Z}_3$, and the irreducibles over $\mathbb{R}$ and $\mathbb{C}$ from the fundamental theorem of algebra.

## Parallels with the integers

| In $\mathbb{Z}$ | In $F[x]$ |
|---|---|
| division algorithm: $a = bq + r$, $0 \le r < b$ | division algorithm: $a = bq + r$, $r = 0$ or $\deg r < \deg b$ |
| Euclidean algorithm and Bezout's identity | the same algorithm and identity, with the last remainder made monic |
| Euclid's lemma and unique factorization into primes | Euclid's lemma and unique factorization into irreducibles |
| units $\pm 1$; positive integers | nonzero constants; monic polynomials |

The integer results are in [[division-algorithm|the division algorithm]], [[divisibility-and-the-euclidean-algorithm|divisibility and the Euclidean algorithm]] and [[fundamental-theorem-of-arithmetic|the fundamental theorem of arithmetic]].

## Related topics

The unit applies the language of [[rings|Rings]]: polynomial rings are new rings built from old ones, and whether the coefficients form an [[integral-domains-and-fields|integral domain or a field]] decides which theorems hold. The previous unit, [[public-key-cryptography|Public-Key Cryptography]], supplies [[fermats-little-theorem|Fermat's little theorem]], which explains why $x^p - x$ vanishes on $\mathbb{Z}_p$. The next unit, [[polynomial-congruence-and-field-extensions|congruence in polynomial rings and field extensions]], does for polynomials what [[congruence-and-modular-arithmetic|congruence modulo $n$]] did for integers: an irreducible polynomial plays the part of a prime modulus, and the classes modulo it form a new field.

## References

- Hungerford, T. W. (2014). *Abstract Algebra: An Introduction* (3rd ed.), Chapter 4. Brooks/Cole, Cengage Learning. The course text.
- Judson, T. W. (2026). *Abstract Algebra: Theory and Applications* (annual edition, August 2026), Chapter 17. Free online at judsonbooks.org.
