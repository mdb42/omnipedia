---
title: Public-Key Cryptography
summary: The fourth unit of a rings-first abstract algebra course, an application of modular arithmetic. Fermat's little theorem and Euler's theorem with full proofs, primality testing and the Carmichael numbers that defeat the Fermat test, and the RSA cryptosystem, with a worked key of our own, a proof that decryption recovers every message, and an account of why it is believed secure.
tags: abstract algebra, number theory, cryptography, RSA, Fermat's little theorem, Euler's theorem, proofs
type: topic
course: mth-532
---

Until the 1970s, two parties who wanted to communicate in secret had to share a secret key first, delivered by courier or agreed in person. Diffie and Hellman (1976) proposed a different arrangement, in which each person publishes a key for encrypting messages to them and keeps private a different key for decrypting, so that strangers can communicate privately over an open network. The proposal needed a function that is easy to compute and easy to invert only with secret information. Rivest, Shamir and Adleman (1978) found one in the arithmetic of the integers modulo $n$, using nothing beyond what the first three units of this course prove.

The unit has two articles. The first proves **Fermat's little theorem**, that $a^{p-1} \equiv 1 \pmod p$ for a prime $p$ not dividing $a$, by showing that multiplication by a unit rearranges the units of $\mathbb{Z}_p$; the same argument proves **Euler's theorem** for any modulus. Read backwards, Fermat's theorem becomes a fast test that can prove a number composite without factoring it, and the first unit's running example 1729 turns out to be a Carmichael number, a composite that passes the test for every base relatively prime to it. The second article builds the **RSA cryptosystem**: a public modulus $n = pq$ and exponent $e$, a private exponent $d$ found as an inverse with the extended Euclidean algorithm, encryption and decryption by repeated squaring, and a complete proof, with Fermat's theorem applied to each prime separately, that decryption recovers every message. It ends with what is known, and what is not, about why RSA is secure.

The unit covers Chapter 13 of the course text (Hungerford, 2014), which the course took up after the rings of Chapter 3, with Judson (2026, §§6.3 and 7.2) as a free companion, and the original papers of Diffie and Hellman (1976) and of Rivest, Shamir and Adleman (1978).

## Articles

- [[fermats-little-theorem|Fermat's Little Theorem]]: powers modulo a prime, the lemma that multiplying by a unit rearranges the units, Fermat's theorem and the form $a^p \equiv a$ for every integer, reducing exponents modulo $p - 1$, inverses as powers, orders of elements and primitive roots, square roots of $-1$, Euler's theorem, combining congruences for relatively prime moduli, $\varphi(pq) = (p - 1)(q - 1)$, the Fermat test, pseudoprimes, Carmichael numbers and Korselt's criterion, and the strong test that repairs it.
- [[rsa-cryptosystem|The RSA Cryptosystem]]: the key-distribution problem and Diffie–Hellman key exchange, key generation with a worked key ($n = 3053$, $e = 13$, $d = 1357$), encryption and decryption by repeated squaring and prime by prime, a full proof that decryption works for every message, including those sharing a factor with $n$, why the primes must be distinct, signatures, how keys are made in practice, and the evidence for and limits of RSA's security.

## Related topics

The unit applies [[congruence-and-modular-arithmetic|Congruence and Modular Arithmetic]]: the [[units-and-zero-divisors-in-zn|units of $\mathbb{Z}_n$]], their inverses and Euler's $\varphi$ function, and [[modular-arithmetic|repeated squaring]]. It uses the field $\mathbb{Z}_p$ from [[rings|Rings]] and Bezout's identity from [[arithmetic-in-the-integers|Arithmetic in the Integers]]. Later units return to its themes: the [[chinese-remainder-theorem|Chinese remainder theorem]] explains decryption prime by prime, [[lagranges-theorem|Lagrange's theorem]] gives Euler's theorem a second proof through group theory, and [[finite-fields-and-field-extensions|Finite Fields and Field Extensions]] constructs the other finite fields in which the same theorems hold.

## References

- Diffie, W., and Hellman, M. E. (1976). New directions in cryptography. *IEEE Transactions on Information Theory*, IT-22(6), 644–654.
- Hungerford, T. W. (2014). *Abstract Algebra: An Introduction* (3rd ed.), Chapter 13. Brooks/Cole, Cengage Learning. The course text.
- Judson, T. W. (2026). *Abstract Algebra: Theory and Applications* (annual edition, August 2026), §6.3 and Chapter 7. Free online at judsonbooks.org.
- Rivest, R. L., Shamir, A., and Adleman, L. (1978). A method for obtaining digital signatures and public-key cryptosystems. *Communications of the ACM*, 21(2), 120–126.
