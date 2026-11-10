---
title: Arithmetic in the Integers
summary: The first unit of a rings-first abstract algebra course. Division with remainder, the greatest common divisor and the Euclidean algorithm, Bezout's identity, primes and unique factorization, proved in full from the well-ordering principle, with the numbers 1729 and 1001 followed from the Euclidean algorithm to their prime factorizations.
tags: abstract algebra, number theory, integers, proofs
type: topic
course: mth-532
---

Abstract algebra studies sets with operations that obey a few stated rules, and the integers with addition and multiplication are the model for nearly all of them. A course that teaches rings first therefore begins with the integers themselves, and asks what the familiar facts of school arithmetic rest on: why division always leaves exactly one remainder, why two numbers have a greatest common divisor that can be computed quickly, and why every integer factors into primes in essentially one way.

The answers introduce the tools used for the rest of the course. The **well-ordering principle**, that every nonempty set of nonnegative integers has a smallest element, proves that remainders exist. Repeated division gives the **Euclidean algorithm** for the greatest common divisor, and running it backwards writes the gcd as a combination of the two numbers, which is **Bezout's identity**. Bezout's identity proves **Euclid's lemma**, that a prime dividing a product divides one of the factors, and Euclid's lemma proves that factorization into primes is unique. Each step is proved in full, and the numbers 1729 and 1001 are followed from the Euclidean algorithm to their prime factorizations.

The unit covers Chapter 1 of the course text (Hungerford, 2014). Later units reuse every result in it: remainders become the elements of the integers modulo $n$, Bezout's identity finds inverses in them and makes the RSA cryptosystem work, and the whole chain of arguments is repeated for polynomials, with degree in place of size.

## Articles

- [[division-algorithm|The Division Algorithm]]: the well-ordering principle, a full proof that every integer divided by a positive integer leaves exactly one quotient and one remainder, the floor formula, why programming languages disagree about negative remainders, and how remainders sort the integers into classes, with an application to last digits.
- [[divisibility-and-the-euclidean-algorithm|Divisibility and the Euclidean Algorithm]]: divisibility and its laws, the greatest common divisor, Euclid's algorithm with proofs that it stops and is correct, Bezout's identity through the extended Euclidean algorithm, relatively prime integers and cancellation, linear equations in integers, and Lamé's bound on the number of steps.
- [[fundamental-theorem-of-arithmetic|Primes and the Fundamental Theorem of Arithmetic]]: primes and Euclid's lemma, existence and uniqueness of prime factorizations, a number system in which uniqueness fails, divisibility and gcds read from prime exponents, Euclid's proof that the primes never run out, and the sieve of Eratosthenes.

## Related topics

The next unit of the course, congruence and modular arithmetic, turns the classes of integers with a common remainder into a number system of their own: [[congruence-modulo-n|congruence modulo n]] and [[modular-arithmetic|the integers modulo n]]. The same arguments return for polynomials in [[polynomial-division-algorithm|polynomial division over a field]] and in [[irreducible-polynomials|irreducible polynomials]], which play the part of the primes.

## References

- Hungerford, T. W. (2014). *Abstract Algebra: An Introduction* (3rd ed.), Chapter 1. Brooks/Cole, Cengage Learning. The course text.
- Judson, T. W. (2026). *Abstract Algebra: Theory and Applications* (annual edition, August 2026), Chapter 2. Free online at judsonbooks.org.
