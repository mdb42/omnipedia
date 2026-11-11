---
title: Homomorphisms and the Chinese Remainder Theorem
summary: The seventh unit of a rings-first abstract algebra course. Ring homomorphisms, maps that respect addition and multiplication, with reduction modulo n, evaluation, a map from the Gaussian integers onto Z_5 and the Frobenius map as examples; isomorphisms and the properties they preserve, which tell apart three rings with nine elements; the characteristic of a ring; and the Chinese remainder theorem, that Z_mn is isomorphic to Z_m x Z_n exactly when gcd(m, n) = 1, with simultaneous congruences, idempotents, square roots of 1, RSA decryption, Euler's phi and the version for polynomials.
tags: abstract algebra, rings, homomorphisms, isomorphisms, Chinese remainder theorem, congruences, proofs
type: topic
course: mth-532
---

The earlier units built many rings and kept finding the same ring twice. The complex numbers reappeared as $\mathbb{R}[x]/(x^2 + 1)$; the field with nine elements was constructed from $\mathbb{Z}_3[i]$ and twice more from polynomials over $\mathbb{Z}_3$; and the [[subrings-and-direct-products|direct product]] $\mathbb{Z}_3 \times \mathbb{Z}_7$ behaved, element for element, like $\mathbb{Z}_{21}$. This unit gives "the same ring under different names" a precise meaning. A **homomorphism** is a function between rings that respects addition and multiplication, and an **isomorphism** is a homomorphism that is also a one-to-one correspondence. Isomorphic rings share every property that can be stated in terms of their operations, so a result proved for one holds for the other, and a single differing property, such as the number of units, proves that two rings are not isomorphic.

The leading example is the **Chinese remainder theorem**. When $m$ and $n$ are relatively prime, sending a number modulo $mn$ to its pair of remainders modulo $m$ and modulo $n$ is an isomorphism $\mathbb{Z}_{mn} \cong \mathbb{Z}_m \times \mathbb{Z}_n$: arithmetic modulo 45 is arithmetic modulo 5 and modulo 9 carried out side by side. In the older language of congruences, any system of congruences to pairwise relatively prime moduli has a solution, unique modulo their product, and Bezout's identity finds it. The theorem accounts for several facts met earlier: why $\varphi(mn) = \varphi(m)\varphi(n)$, why $x^2 = 1$ has eight solutions in $\mathbb{Z}_{24}$, and how the holder of an RSA key decrypts one prime at a time.

The unit covers §3.3 of the course text (Hungerford, 2014), with the Chinese remainder theorem as the class sessions presented it, and Judson (2026, §§16.2, 16.3 and 16.5) as a free companion. The class sessions defined homomorphisms and isomorphisms, tested candidate maps, proved that homomorphisms send 0 to 0 and that an onto homomorphism carries the identity along, and proved the Chinese remainder theorem for two moduli, with a worked solution of a pair of congruences and the use of the theorem to split large computations.

## Articles

- [[ring-homomorphisms|Ring Homomorphisms and Isomorphisms]]: the definitions, two rings with four elements that are one ring, reduction and change of modulus, evaluation, the Gaussian integers onto $\mathbb{Z}_5$ by $i \mapsto 2$, maps that respect only one operation (determinant, transpose), the Frobenius map and conjugation in $\mathbb{Z}_3[i]$, the first properties of homomorphisms, the identity and units, the homomorphisms out of $\mathbb{Z}$ and the characteristic of a ring, composites and inverses, the properties isomorphisms preserve, three rings with nine elements that are pairwise not isomorphic, and the dual numbers $\mathbb{R}[x]/(x^2)$ as a ring of matrices.
- [[chinese-remainder-theorem|The Chinese Remainder Theorem]]: Sunzi's puzzle, two congruences solved through Bezout's identity, moduli with a common factor, the isomorphism $\mathbb{Z}_{mn} \cong \mathbb{Z}_m \times \mathbb{Z}_n$ and why it fails when $\gcd(m, n) > 1$, idempotents, computing a power and a product through the isomorphism, square roots of 1, RSA decryption in the form of the PKCS #1 standard, Euler's $\varphi$ as a product, any number of moduli, and the theorem for polynomials as Lagrange interpolation.

## Isomorphisms met so far

| Rings | Isomorphism | Where |
|---|---|---|
| $\mathbb{R}[x]/(x^2 + 1)$ and $\mathbb{C}$ | $[a + bx] \mapsto a + bi$ | [[polynomial-quotient-rings]] |
| $\mathbb{Q}[x]/(x^2 - 2)$ and $\mathbb{Q}(\sqrt 2)$ | $[a + bx] \mapsto a + b\sqrt 2$ | [[polynomial-quotient-rings]] |
| $\mathbb{Z}_3[x]/(x^2 - 2)$ and $\mathbb{Z}_3[x]/(x^2 + x + 2)$ | a square root of 2 to a square root of 2 | [[finite-fields-and-field-extensions]] |
| $\mathbb{Z}_2[x]/(x^2 + x + 1)$ and four matrices over $\mathbb{Z}_2$ | $[x] \mapsto A$ with $A^2 = A + I$ | [[ring-homomorphisms]] |
| $\mathbb{R}[x]/(x^2)$ and the matrices $\begin{pmatrix} a & b \\ 0 & a \end{pmatrix}$ | $[a + bx] \mapsto \begin{pmatrix} a & b \\ 0 & a \end{pmatrix}$ | [[ring-homomorphisms]] |
| $\mathbb{Z}_{mn}$ and $\mathbb{Z}_m \times \mathbb{Z}_n$, $\gcd(m, n) = 1$ | $[a] \mapsto ([a]_m, [a]_n)$ | [[chinese-remainder-theorem]] |

## Related topics

The unit names what the [[rings|Rings]] unit and [[polynomial-congruence-and-field-extensions|Congruence in Polynomial Rings and Field Extensions]] were already doing when they compared rings, and it rests on [[congruence-and-modular-arithmetic|Congruence and Modular Arithmetic]] and on Bezout's identity from [[arithmetic-in-the-integers|Arithmetic in the Integers]]. The Chinese remainder theorem completes the computations of [[public-key-cryptography|Public-Key Cryptography]], where [[fermats-little-theorem|Fermat's little theorem]] and the [[rsa-cryptosystem|RSA cryptosystem]] combined results modulo two primes. The next unit, [[ideals-and-quotient-rings|Ideals and Quotient Rings]], studies the elements a homomorphism sends to 0: they form an ideal, the kernel, and the [[first-isomorphism-theorem-for-rings|first isomorphism theorem]] identifies the image of any homomorphism with a quotient ring. Groups have homomorphisms of their own, in [[group-homomorphisms]].

## References

- Hungerford, T. W. (2014). *Abstract Algebra: An Introduction* (3rd ed.), §3.3, with the Chinese remainder theorem in Chapter 14. Brooks/Cole, Cengage Learning. The course text.
- Judson, T. W. (2026). *Abstract Algebra: Theory and Applications* (annual edition, August 2026), §§16.2, 16.3 and 16.5. Free online at judsonbooks.org.
