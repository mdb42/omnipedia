---
title: Units and Zero Divisors in the Integers Modulo n
summary: Which classes in Z_n can be inverted. Units and their inverses, the theorem that [a] is a unit exactly when gcd(a, n) = 1, proved with Bezout's identity, inverses computed by the extended Euclidean algorithm, zero divisors and the proof that every nonzero class is a unit or a zero divisor and never both, the characterization of prime moduli, cancellation, the linear equation ax = b and its number of solutions, the group of units and Euler's phi function, and Wilson's theorem.
tags: abstract algebra, number theory, modular arithmetic, units, zero divisors, Bezout's identity, proofs
topic: congruence-and-modular-arithmetic
---

In $\mathbb{Z}_{21}$, the equation $10x = 1$ has a solution: $10 \cdot 19 = 190 = 21 \cdot 9 + 1$, so $x = 19$ works, and dividing by 10 in $\mathbb{Z}_{21}$ means multiplying by 19. The equation $14x = 1$ has none. The multiples of 14 in $\mathbb{Z}_{21}$ are only $0$, $7$ and $14$, since every multiple of 14 is a multiple of 7, and a multiple of 7 stays a multiple of 7 after subtracting multiples of 21. Worse, $14 \cdot 3 = 42 = 0$ in $\mathbb{Z}_{21}$: two nonzero elements multiply to zero.

In $\mathbb{Z}_{13}$ neither problem arises. The [[modular-arithmetic|multiplication table of $\mathbb{Z}_{13}$]] has exactly one 1 in every nonzero row, so every nonzero class can be inverted, and no two nonzero classes multiply to 0. This article explains the difference. The answer is a single condition, that $a$ and $n$ have no common factor, and the tool that proves it is Bezout's identity from [[divisibility-and-the-euclidean-algorithm|the previous unit]], which also computes the inverses.

This is the last article of [[congruence-and-modular-arithmetic|Congruence and Modular Arithmetic]]. It covers §2.3 of the course text (Hungerford, 2014). Throughout, $n \ge 2$, so that $[0] \neq [1]$, and elements of $\mathbb{Z}_n$ are written without brackets when the modulus is clear.

## Units

**Definition.** An element $a$ of $\mathbb{Z}_n$ is a **unit** if there is an element $b$ of $\mathbb{Z}_n$ with $ab = 1$. Such a $b$ is a (multiplicative) **inverse** of $a$.

Multiplication in $\mathbb{Z}_n$ is commutative, so $ab = 1$ also gives $ba = 1$. An inverse, when it exists, is unique: if $ab = 1$ and $ac = 1$, then

$$b = b \cdot 1 = b(ac) = (ba)c = 1 \cdot c = c,$$

using associativity and commutativity. So the inverse can be named $a^{-1}$. In the integers the only units are $1$ and $-1$, since $ab = 1$ forces $\lvert a \rvert = 1$. In $\mathbb{Z}_{13}$ every nonzero element is a unit. In $\mathbb{Z}_{21}$, 10 is a unit with inverse 19, and 14 is not.

### Which classes are units

**Theorem.** Let $n \ge 2$ and let $a$ be an integer. Then $[a]$ is a unit in $\mathbb{Z}_n$ if and only if $\gcd(a, n) = 1$.

*Proof.* Suppose $\gcd(a, n) = 1$. By Bezout's identity there are integers $u$ and $v$ with

$$au + nv = 1.$$

Then $au - 1 = n(-v)$ is a multiple of $n$, so $au \equiv 1 \pmod n$, and $[a][u] = [au] = [1]$. So $[a]$ is a unit with inverse $[u]$.

Conversely, suppose $[a]$ is a unit, say $[a][b] = [1]$. Then $[ab] = [1]$, so $ab \equiv 1 \pmod n$, that is, $ab - 1 = nk$ for some integer $k$. Rearranged, $ab + n(-k) = 1$, which writes 1 as a linear combination of $a$ and $n$. By the corollary on relatively prime integers in [[divisibility-and-the-euclidean-algorithm|the Euclidean algorithm article]], $\gcd(a, n) = 1$. $\blacksquare$

The theorem is Hungerford's Theorem 2.9, restated in the language of units as Theorem 2.10, and Judson's Proposition 3.1.4(6). A side consequence is that $\gcd(a, n)$ depends only on the class of $a$: two representatives $a$ and $a + nk$ of one class have the same common divisors with $n$, by the lemma behind the Euclidean algorithm, so the condition in the theorem does not depend on the representative chosen.

For $\mathbb{Z}_{21}$, with $21 = 3 \cdot 7$, the integers from 1 to 20 that are relatively prime to 21 are those divisible by neither 3 nor 7:

$$1, 2, 4, 5, 8, 10, 11, 13, 16, 17, 19, 20.$$

These 12 classes are the units, and the script confirms that they are exactly the classes with an inverse. Their inverses pair them up: $2 \cdot 11 = 22 = 1$, $4 \cdot 16 = 64 = 1$, $5 \cdot 17 = 85 = 1$ and $10 \cdot 19 = 190 = 1$, while 1, 8, 13 and 20 are their own inverses ($8 \cdot 8 = 64 = 1$, $13 \cdot 13 = 169 = 1$, and $20 = -1$).

### Computing inverses

The proof is constructive: the inverse of $a$ is the coefficient $u$ in Bezout's identity, and the [[divisibility-and-the-euclidean-algorithm|extended Euclidean algorithm]] computes it. To invert 100 in $\mathbb{Z}_{1729}$, run the algorithm on 1729 and 100, keeping each remainder as a combination $r_i = 1729\, s_i + 100\, t_i$. Each new row is the row two above minus $q_i$ times the row above:

| $i$ | $r_i$ | $s_i$ | $t_i$ | $q_i$ |
|---|---|---|---|---|
| 0 | 1729 | 1 | 0 | |
| 1 | 100 | 0 | 1 | 17 |
| 2 | 29 | 1 | $-17$ | 3 |
| 3 | 13 | $-3$ | 52 | 2 |
| 4 | 3 | 7 | $-121$ | 4 |
| 5 | 1 | $-31$ | 536 | 3 |
| 6 | 0 | 100 | $-1729$ | |

Row 5 reads $1 = 1729 \cdot (-31) + 100 \cdot 536$. Modulo 1729 the first term vanishes, leaving $100 \cdot 536 \equiv 1$. So $100^{-1} = 536$ in $\mathbb{Z}_{1729}$; as a check, $100 \cdot 536 = 53{,}600 = 1729 \cdot 31 + 1$. Only the $t$ column is needed, and the algorithm takes as many steps as the Euclidean algorithm itself, which by Lamé's bound is at most five per decimal digit of the smaller number. Python computes the same inverse with `pow(100, -1, 1729)`, which since version 3.8 accepts a negative exponent when the base is relatively prime to the modulus.

## Zero divisors

**Definition.** A nonzero element $a$ of $\mathbb{Z}_n$ is a **zero divisor** if there is a nonzero element $b$ of $\mathbb{Z}_n$ with $ab = 0$.

The integers have no zero divisors: a product of nonzero integers is nonzero. In $\mathbb{Z}_{21}$, $14 \cdot 3 = 42 = 0$, so 14 and 3 are both zero divisors. By convention 0 itself is not called a zero divisor, although $0 \cdot b = 0$ for every $b$; the term is meant to pick out nonzero elements that behave like 0 in some products.

For a composite example from the previous unit, recall that the Euclidean algorithm on 1729 and 1001 ended with the relation $1729 \cdot 11 = 1001 \cdot 19$. Read in $\mathbb{Z}_{1729}$, it says

$$1001 \cdot 19 = 0,$$

with both factors nonzero. The class 1001 is a zero divisor in $\mathbb{Z}_{1729}$, and $\gcd(1001, 1729) = 91$ is the reason: $19 = 1729/91$, and multiplying 1001 by $1729/91$ produces $(1001/91) \cdot 1729$, a multiple of 1729.

### Every nonzero class is one or the other

**Theorem.** Let $n \ge 2$. Every nonzero element of $\mathbb{Z}_n$ is either a unit or a zero divisor, and no element is both. Specifically, for $0 < a < n$, the class $a$ is a unit if $\gcd(a, n) = 1$ and a zero divisor if $\gcd(a, n) > 1$.

*Proof.* Let $0 < a < n$ and $d = \gcd(a, n)$. If $d = 1$, then $a$ is a unit by the previous theorem.

If $d > 1$, let $b = n/d$, an integer with $0 < b < n$, so $b$ is a nonzero class. Then

$$ab = a \cdot \frac{n}{d} = \frac{a}{d} \cdot n,$$

and $a/d$ is an integer, so $ab$ is a multiple of $n$ and $ab = 0$ in $\mathbb{Z}_n$. Since $a \neq 0$, it is a zero divisor.

No element is both. Suppose $a$ is a unit and $ab = 0$. Multiplying by $a^{-1}$,

$$b = 1 \cdot b = (a^{-1}a)b = a^{-1}(ab) = a^{-1} \cdot 0 = 0.$$

So the only $b$ with $ab = 0$ is $b = 0$, and $a$ is not a zero divisor. $\blacksquare$

In $\mathbb{Z}_{21}$ the zero divisors are therefore the eight nonzero classes divisible by 3 or 7, namely $3, 6, 7, 9, 12, 14, 15, 18$, and the proof supplies the partner $n/d$ for each, for example $6 \cdot 7 = 42$, $9 \cdot 7 = 63$, $14 \cdot 3 = 42$, $15 \cdot 7 = 105$ and $18 \cdot 7 = 126$, all multiples of 21. The script checks the theorem for every $n$ up to 120. In $\mathbb{Z}_{1729}$, with $1729 = 7 \cdot 13 \cdot 19$, it counts 1,296 units and 432 zero divisors.

{{figure: z21-table.svg | The multiplication table of the integers modulo 21. The 12 rows labelled u (the units) each contain every element exactly once, including exactly one 1, shaded blue, and no 0 except in column 0. The 8 rows labelled z (the zero divisors) contain a 0, shaded orange, outside column 0 and never contain a 1: rows divisible by 3 take only the values 0, 3, 6, ..., 18, and rows divisible by 7 only 0, 7 and 14.}}

The dichotomy is special to finite rings such as $\mathbb{Z}_n$. In $\mathbb{Z}$, the integer 2 is neither a unit nor a zero divisor. In $\mathbb{Z}_n$ the finiteness forces the choice: if $a$ is not a zero divisor, then $ax = ay$ implies $a(x - y) = 0$, hence $x = y$, so the $n$ products $a \cdot 0, a \cdot 1, \ldots, a \cdot (n - 1)$ are all different. Then they are all $n$ elements of $\mathbb{Z}_n$ in some order, and one of them is 1. This is the reason each unit row of the table is a rearrangement of $0, 1, \ldots, 20$.

## Prime moduli

When $n$ is prime, every integer from 1 to $n - 1$ is relatively prime to $n$, and the theorems above say that every nonzero element is a unit. The converse holds too.

**Theorem.** Let $n \ge 2$. The following are equivalent.

1. $n$ is prime.
2. Every nonzero element of $\mathbb{Z}_n$ is a unit.
3. $\mathbb{Z}_n$ has no zero divisors: whenever $ab = 0$ in $\mathbb{Z}_n$, $a = 0$ or $b = 0$.

*Proof.* (1) implies (2). Let $n = p$ be prime and let $a$ be a nonzero element, represented by an integer with $0 < a < p$. Then $p \nmid a$, and since the only positive divisors of $p$ are 1 and $p$, $\gcd(a, p) = 1$. By the theorem on units, $a$ is a unit.

(2) implies (3). If every nonzero element is a unit, then no nonzero element is a zero divisor, since no element is both. So if $ab = 0$ and $a \neq 0$, then $b = 0$.

(3) implies (1). Suppose $n$ is not prime. Since $n \ge 2$, it factors as $n = rs$ with $1 < r < n$ and $1 < s < n$. Then $r$ and $s$ are nonzero elements of $\mathbb{Z}_n$, and $rs = n = 0$ in $\mathbb{Z}_n$. So $\mathbb{Z}_n$ has zero divisors, and (3) fails. $\blacksquare$

This is Hungerford's Theorem 2.8. The proof of (3) implies (1) here uses a factorization of $n$ directly; the course text argues instead through the characterization of primes by Euclid's lemma. The script checks the equivalence for every $n$ up to 200. In the vocabulary of the [[integral-domains-and-fields|next unit]], the theorem says that $\mathbb{Z}_n$ is a field exactly when $n$ is prime. The fields $\mathbb{Z}_p$ are the first finite fields in the course, and the construction of [[finite-fields-and-field-extensions|other finite fields]], with $p^k$ elements, imitates them with polynomials in place of integers.

### Cancellation

Ordinary algebra cancels nonzero factors. In $\mathbb{Z}_n$ a unit can be cancelled: if $a$ is a unit and $ax = ay$, multiplying by $a^{-1}$ gives $x = y$. In $\mathbb{Z}_{21}$, $10 \cdot 4 = 40 = 19$ and $10 \cdot 25 = 250 = 19$, and cancelling the unit 10 correctly concludes $4 = 25$, which is true since $25 - 4 = 21$. A zero divisor cannot be cancelled: $14 \cdot 1 = 14$ and $14 \cdot 4 = 56 = 14$, but $1 \neq 4$. This is the rule for cancelling in congruences from [[congruence-modulo-n]], restated for classes, and in $\mathbb{Z}_p$ every nonzero factor can be cancelled.

## Linear equations

The equation $ax = b$ in $\mathbb{Z}_n$ is the linear congruence $ax \equiv b \pmod n$. If $a$ is a unit it has exactly one solution, $x = a^{-1}b$. In general the answer depends on $d = \gcd(a, n)$.

**Theorem.** Let $n \ge 2$, let $a$ and $b$ be integers, and let $d = \gcd(a, n)$. The equation $[a]x = [b]$ has a solution in $\mathbb{Z}_n$ if and only if $d \mid b$. In that case it has exactly $d$ solutions: if $x_0$ is one solution, the solutions are

$$x_0, \quad x_0 + \tfrac{n}{d}, \quad x_0 + 2\tfrac{n}{d}, \quad \ldots, \quad x_0 + (d - 1)\tfrac{n}{d}.$$

*Proof.* *Existence.* The class $[x]$ is a solution exactly when $ax \equiv b \pmod n$, that is, when $ax - b = ny$ for some integer $y$, or $b = ax + n(-y)$. So a solution exists exactly when $b$ is an integer linear combination of $a$ and $n$. By the theorem on combinations in [[divisibility-and-the-euclidean-algorithm|the Euclidean algorithm article]], the linear combinations of $a$ and $n$ are exactly the multiples of $d$. So a solution exists exactly when $d \mid b$.

*All solutions from one.* Let $x_0$ be a solution. If $z$ satisfies $az = 0$, then $a(x_0 + z) = b + 0 = b$, so $x_0 + z$ is a solution; and if $x$ is any solution, then $z = x - x_0$ satisfies $az = b - b = 0$. So the solutions are exactly the elements $x_0 + z$ with $az = 0$, and there are as many solutions as there are such $z$.

*Counting the $z$.* Write $a = da'$ and $n = dn'$; then $\gcd(a', n') = 1$, as in the cancellation proposition for congruences. For an integer $z$, $az \equiv 0 \pmod n$ means $da'z = dn'k$ for some integer $k$, that is, $n' \mid a'z$, and since $\gcd(n', a') = 1$ this holds exactly when $n' \mid z$. So the classes $z$ with $az = 0$ are the classes of the multiples of $n' = n/d$. Among $0, 1, \ldots, n - 1$, these are $0, n', 2n', \ldots, (d - 1)n'$, which are $d$ distinct classes. Adding $x_0$ to each gives the $d$ solutions listed. $\blacksquare$

**Example.** Solve $12x = 30$ in $\mathbb{Z}_{42}$. Here $d = \gcd(12, 42) = 6$, which divides 30, so there are six solutions, spaced $42/6 = 7$ apart. To find one, divide the congruence $12x \equiv 30 \pmod{42}$ through by 6 to get $2x \equiv 5 \pmod 7$; the inverse of 2 in $\mathbb{Z}_7$ is 4, so $x \equiv 20 \equiv 6 \pmod 7$. The solutions in $\mathbb{Z}_{42}$ are

$$6, \; 13, \; 20, \; 27, \; 34, \; 41.$$

By contrast $12x = 20$ has no solutions in $\mathbb{Z}_{42}$, since 6 does not divide 20: every multiple of 12 in $\mathbb{Z}_{42}$ is one of $0, 6, 12, \ldots, 36$.

The same theorem solves a congruence from the previous unit. The Diophantine equation $1729x + 1001y = 455$ was solved there, with $y = 35 - 19k$. Reading it modulo 1729 gives the equation $1001y = 455$ in $\mathbb{Z}_{1729}$, with $d = 91$, which divides $455 = 5 \cdot 91$. So there are 91 solutions, spaced $1729/91 = 19$ apart, and the script confirms that they are exactly the classes of $y \equiv 16 \pmod{19}$, which is $35 - 19$: the two descriptions agree.

The theorem is the modular form of the result on linear equations in integers, and the [[chinese-remainder-theorem|Chinese remainder theorem]] extends it to several congruences with different moduli.

## The group of units

**Proposition.** Let $n \ge 2$. The product of two units of $\mathbb{Z}_n$ is a unit, the inverse of a unit is a unit, and $(ab)^{-1} = a^{-1}b^{-1}$.

*Proof.* If $a$ and $b$ are units, then $(ab)(a^{-1}b^{-1}) = (aa^{-1})(bb^{-1}) = 1 \cdot 1 = 1$, using commutativity and associativity. So $ab$ is a unit with inverse $a^{-1}b^{-1}$. The inverse $a^{-1}$ is a unit because $a^{-1}a = 1$. $\blacksquare$

So the units of $\mathbb{Z}_n$ are closed under multiplication and inverses, and they contain 1. The set of units with this multiplication is called the **group of units** of $\mathbb{Z}_n$, written $U(n)$ by Judson (2026, §3.2) and often $\mathbb{Z}_n^\times$; it is one of the first examples of a [[definition-of-a-group|group]]. In $U(21)$, for instance, $4 \cdot 5 = 20$, and the inverse of 20 is $5^{-1} \cdot 4^{-1} = 17 \cdot 16 = 272 = 20$, consistent with $20 = -1$ being its own inverse.

The number of units of $\mathbb{Z}_n$ is the number of integers from 1 to $n$ that are relatively prime to $n$. It is **Euler's phi function** $\varphi(n)$. For $n = 1, \ldots, 12$ its values are

$$1, 1, 2, 2, 4, 2, 6, 4, 6, 4, 10, 4,$$

and $\varphi(p) = p - 1$ for a prime $p$, as the theorem on prime moduli says. For the running examples, $\varphi(13) = 12$, $\varphi(21) = 12$ and $\varphi(1729) = 1296 = 6 \cdot 12 \cdot 18$, where $6$, $12$ and $18$ are $\varphi$ of the prime factors 7, 13 and 19. That $\varphi$ multiplies over relatively prime factors is a consequence of the [[chinese-remainder-theorem|Chinese remainder theorem]].

The observation that ended the previous section, that multiplying by a fixed unit rearranges the elements of $\mathbb{Z}_n$, applies to the units themselves: multiplying each element of $U(n)$ by a fixed unit $a$ gives the same $\varphi(n)$ units in a new order. Comparing the products of the two lists gives Euler's theorem, $a^{\varphi(n)} = 1$ for every unit $a$; for example $5^{12} = 1$ in $\mathbb{Z}_{21}$. With $n$ prime this is [[fermats-little-theorem|Fermat's little theorem]], and both are proved in the unit on public-key cryptography.

## Wilson's theorem

The pairing of units with their inverses gives a classical result about factorials. In $\mathbb{Z}_{13}$ the nonzero elements pair off as

$$2 \cdot 7 = 1, \quad 3 \cdot 9 = 1, \quad 4 \cdot 10 = 1, \quad 5 \cdot 8 = 1, \quad 6 \cdot 11 = 1,$$

leaving 1 and 12 as their own inverses. Multiplying all twelve nonzero elements together, the five pairs contribute 1 each, so

$$12! = 1 \cdot 12 \cdot 1^5 = 12 = -1 \quad \text{in } \mathbb{Z}_{13}.$$

Indeed $12! = 479{,}001{,}600 = 13 \cdot 36{,}846{,}276 + 12$.

**Theorem (Wilson).** If $p$ is prime, then $(p - 1)! \equiv -1 \pmod p$.

*Proof.* For $p = 2$, $1! = 1 \equiv -1 \pmod 2$. Let $p$ be an odd prime. Every nonzero element of $\mathbb{Z}_p$ is a unit, and its inverse is unique, so the nonzero elements fall into pairs $\{a, a^{-1}\}$ with $a \neq a^{-1}$, together with the elements that are their own inverses. An element with $a = a^{-1}$ satisfies $a^2 = 1$, that is, $(a - 1)(a + 1) = 0$. Since $\mathbb{Z}_p$ has no zero divisors, $a - 1 = 0$ or $a + 1 = 0$, so $a = 1$ or $a = -1$, and these are different because $p > 2$. The product of all the nonzero elements is therefore $1 \cdot (-1)$ times a product of pairs each equal to 1, which is $-1$. That product is the class of $(p - 1)!$. $\blacksquare$

The proof used the absence of zero divisors exactly where the [[modular-arithmetic|integers modulo 24]] failed, in concluding from $(a - 1)(a + 1) = 0$ that one factor is zero. For composite moduli the theorem fails badly: the script finds $20! \equiv 0 \pmod{21}$, since 3 and 7 both appear among the factors.

## Where it leads

- The ring axioms abstract the arithmetic of $\mathbb{Z}$ and $\mathbb{Z}_n$, and the distinction drawn here becomes the distinction between [[integral-domains-and-fields|integral domains, fields]], and rings with zero divisors.
- Inverses modulo $n$, computed with the extended Euclidean algorithm, produce the decryption key in the [[rsa-cryptosystem|RSA cryptosystem]], and Euler's theorem shows that decryption works.
- Inverses modulo a polynomial, computed the same way, are how division is done in the [[finite-fields-and-field-extensions|finite fields built from irreducible polynomials]].
- $U(n)$ is a group, and Lagrange's theorem on the sizes of subgroups ([[lagranges-theorem]]) gives a second proof of Euler's theorem.

## References

- Hungerford, T. W. (2014). *Abstract Algebra: An Introduction* (3rd ed.), §2.3. Brooks/Cole, Cengage Learning. The course text: for $p > 1$, $p$ is prime if and only if every nonzero element of $\mathbb{Z}_p$ has an inverse, if and only if $\mathbb{Z}_p$ has no zero divisors (Theorem 2.8); $[a]x = [1]$ is solvable in $\mathbb{Z}_n$ if and only if $\gcd(a, n) = 1$ (Theorem 2.9), restated for units as Theorem 2.10; the definitions of unit and zero divisor.
- Judson, T. W. (2026). *Abstract Algebra: Theory and Applications* (annual edition, August 2026). Free online at judsonbooks.org. Proposition 3.1.4(6) (inverses modulo $n$ exist exactly for $a$ relatively prime to $n$); §3.2, the group of units $U(n)$; §6.3, Euler's phi function, $\lvert U(n) \rvert = \varphi(n)$ (Theorem 6.3.1) and Euler's theorem (Theorem 6.3.2); §16.2, units, zero divisors and fields in a general ring.
- Python Software Foundation. *The Python Standard Library*, Built-in Functions, `pow`. docs.python.org/3/library/functions.html. The three-argument form with a negative exponent returns a modular inverse (since Python 3.8).
