---
title: Fermat's Little Theorem
summary: Powers modulo a prime. Fermat's little theorem with the proof that multiplying by a unit rearranges the units, the form a^p = a for every integer, reducing exponents modulo p - 1, inverses as powers, the order of an element, square roots of -1, Euler's theorem for any modulus, combining congruences for relatively prime moduli, phi(pq), and the theorem as a primality test, with pseudoprimes, Carmichael numbers such as 1729, Korselt's criterion, and the strong test that repairs it, with worked problems from the course's assignment.
tags: abstract algebra, number theory, modular arithmetic, Fermat's little theorem, Euler's theorem, primality testing, Carmichael numbers, proofs
parent: public-key-cryptography
---

If $p$ is prime and $p \nmid a$, then $a^{p-1} \equiv 1 \pmod p$ (Fermat's little theorem), and $a^p \equiv a \pmod p$ for every integer $a$. If $n \ge 2$ and $\gcd(a, n) = 1$, then $a^{\varphi(n)} \equiv 1 \pmod n$ (Euler's theorem). Both follow from one lemma: multiplying by a unit rearranges the units. The article also proves that exponents reduce modulo $p - 1$, that $a^{-1} = a^{p-2}$ in $\mathbb{Z}_p$, that orders divide $p - 1$, that $\varphi(pq) = (p - 1)(q - 1)$, and that congruences modulo relatively prime moduli combine. Read backwards, the theorem is a fast test for compositeness. Carmichael numbers such as 561 and 1729 pass it for every base prime to them, as one direction of Korselt's criterion proves. The strong test catches them: by a theorem of Rabin and of Monier, no odd composite passes it for more than a quarter of the bases.

Raise each nonzero element of $\mathbb{Z}_{13}$ to the powers $1, 2, \ldots, 12$ and reduce modulo 13. The rows of the resulting table look irregular: the powers of 2 run through every nonzero element, the powers of 3 cycle through only $3, 9, 1$, and those of 12 alternate between 12 and 1. Yet every row ends in the same place. The twelfth power of every nonzero element is 1. That is not a property of 13 alone.

{{figure: powers-mod-13.svg | The powers a^k modulo 13 for a = 1 to 12 and k = 1 to 12, with entries equal to 1 shaded. Notice that the last column is all 1s, as Fermat's little theorem says. Each row repeats with a period, its order, and the orders that occur (1, 2, 3, 4, 6 and 12) all divide 12. Rows 2, 6, 7 and 11 pass through every nonzero element before reaching 1.}}

The same happens for every prime: if $p$ is prime, then $a^{p-1} = 1$ for every nonzero $a$ in $\mathbb{Z}_p$. This is **Fermat's little theorem**.

First we prove it: multiplying by a unit rearranges the units. Then we use it on exponents, inverses and orders. Next we extend it to every modulus as **Euler's theorem**. Finally we turn it into a fast test for compositeness, whose gap, the Carmichael numbers, includes the running example 1729.

The article opens [[public-key-cryptography|Public-Key Cryptography]], whose second article, the [[rsa-cryptosystem|RSA cryptosystem]], rests on these theorems. It is the home of Fermat's and Euler's theorems and of the order of an element, which later units build on. It assumes the [[units-and-zero-divisors-in-zn|units of $\mathbb{Z}_n$]], their inverses and Euler's function $\varphi(n)$, and [[modular-arithmetic|repeated squaring]] for computing powers. The course text proves Fermat's theorem as Lemma 13.2 (Hungerford, 2014, Chapter 13). Judson (2026, §6.3) proves both theorems with Lagrange's theorem from group theory. Elements of $\mathbb{Z}_n$ are written without brackets when the modulus is clear. Throughout this unit, a prime means a positive prime.

## Powers modulo a prime

The table of powers modulo 13 shows more than its last column.

- Every row is periodic. The powers of 5 are $5, 12, 8, 1$ and then repeat, because once $5^4 = 1$, each further power is 1 times an earlier one: $5^5 = 5^4 \cdot 5 = 5$.
- The periods are 1 (for $a = 1$), 2 (for 12), 3 (for 3 and 9), 4 (for 5 and 8), 6 (for 4 and 10) and 12 (for 2, 6, 7 and 11). Every period divides 12.
- In a row of period 12, the twelve powers are all different and so they are all twelve nonzero elements. Powers of 2 alone produce every nonzero element of $\mathbb{Z}_{13}$.

The same pattern appeared in the article on [[modular-arithmetic|the integers modulo $n$]], where the powers of 2 modulo 5 ran $2, 4, 3, 1$ with period 4, and the exponent of a power could be treated as a class modulo 4 but not modulo 5. Fermat's theorem explains both observations: exponents modulo a prime $p$ behave as classes modulo $p - 1$. The next section proves that the last column is all 1s.

## The theorem

**Theorem (Fermat's little theorem).** Let $p$ be a prime and $a$ an integer with $p \nmid a$. Then

$$a^{p-1} \equiv 1 \pmod p.$$

In the language of $\mathbb{Z}_p$: $a^{p-1} = 1$ for every nonzero element $a$ of $\mathbb{Z}_p$.

The proof rests on one observation about units, which holds in every $\mathbb{Z}_n$ and will be reused for Euler's theorem.

### Multiplying by a unit rearranges the units

Recall from [[units-and-zero-divisors-in-zn]] that $U(n)$ denotes the set of units of $\mathbb{Z}_n$, that a product of units is a unit, and that each unit $u$ has a unique inverse $u^{-1}$.

**Lemma.** Let $n \ge 2$ and let $u$ be a unit of $\mathbb{Z}_n$. The function $f \colon U(n) \to U(n)$ defined by $f(x) = ux$ is a bijection. Consequently, if $u_1, u_2, \ldots, u_m$ is a list of the units of $\mathbb{Z}_n$, each appearing once, then $uu_1, uu_2, \ldots, uu_m$ is the same list in some order.

Here is the idea. A unit is never a zero divisor, so it can be canceled, and multiplying by $u$ never sends two units to the same place. Then counting finishes the job: $m$ different units in a set of only $m$ units must be all of them.

*Proof.* If $x$ is a unit, then $ux$ is a product of two units and so a unit; hence $f$ does map $U(n)$ into $U(n)$. It is one-to-one: if $ux = uy$, then $u(x - y) = 0$. A nonzero class of $\mathbb{Z}_n$ is a unit or a zero divisor and [[units-and-zero-divisors-in-zn|never both]], so $u$ is not a zero divisor, and therefore $x - y = 0$, that is, $x = y$. It is onto by counting: $U(n)$ is a finite set with $m$ elements, and the one-to-one function $f$ takes $m$ different values in it, which must be all $m$ elements. So $f$ is a bijection. In particular the list $uu_1, \ldots, uu_m$, which consists of the values $f(u_1), \ldots, f(u_m)$, contains every unit exactly once. $\blacksquare$

In $\mathbb{Z}_{11}$, where the units are the ten nonzero elements, multiplying $1, 2, \ldots, 10$ by 5 gives

$$5, \; 10, \; 4, \; 9, \; 3, \; 8, \; 2, \; 7, \; 1, \; 6,$$

which is $1, \ldots, 10$ in a new order. This is the observation, made in the [[units-and-zero-divisors-in-zn|article on units]], that the row of a unit in the multiplication table of $\mathbb{Z}_n$ contains every element once.

### Proof of Fermat's little theorem

Here is the plan of the proof. Multiply every nonzero element of $\mathbb{Z}_p$ by $a$. The lemma says the result is the same elements in a new order, so the two lists have the same product. One product carries $p - 1$ extra factors of $a$, and canceling the common part leaves $a^{p-1} = 1$.

*Proof.* Let $p$ be prime and $p \nmid a$. Then the class of $a$ in $\mathbb{Z}_p$ is nonzero, and since $p$ is prime, every nonzero element of $\mathbb{Z}_p$ is a unit ([[units-and-zero-divisors-in-zn|prime moduli]]). So $U(p) = \{1, 2, \ldots, p - 1\}$, and $a$ is a unit. By the lemma, the elements

$$a \cdot 1, \; a \cdot 2, \; \ldots, \; a \cdot (p - 1)$$

are the elements $1, 2, \ldots, p - 1$ in some order. Two lists with the same entries in different orders have the same product, because multiplication in $\mathbb{Z}_p$ is commutative and associative. Multiply each list out, collecting the $p - 1$ factors of $a$ on the left:

$$a^{p-1} \cdot \bigl(1 \cdot 2 \cdots (p - 1)\bigr) = 1 \cdot 2 \cdots (p - 1).$$

Write $P = 1 \cdot 2 \cdots (p - 1)$, an element of $\mathbb{Z}_p$. It is a product of units, so it is a unit, and multiplying both sides of $a^{p-1} P = P$ by $P^{-1}$ gives $a^{p-1} = 1$ in $\mathbb{Z}_p$. Read as a statement about integers, this says $a^{p-1} \equiv 1 \pmod p$. $\blacksquare$

The proof never needed the value of $P$. [[units-and-zero-divisors-in-zn|Wilson's theorem]] supplies it, $P = (p - 1)! = -1$. In $\mathbb{Z}_{11}$ with $a = 5$, the two sides of the proof's equation are both $10! = 3{,}628{,}800 \equiv 10 = -1$, while $5^{10} = 9{,}765{,}625 \equiv 1 \pmod{11}$. The course text gives the same rearrangement argument in the language of congruences, canceling the product $P$ with a cancellation lemma for primes (Hungerford, 2014, Lemmas 13.1 and 13.2). The script for this article checks the theorem for every prime below 200 and every $a$ not divisible by it.

**Example (where primality is used).** The proof used that $p$ is prime at exactly one point, and for the composite modulus 21 the conclusion fails: $2^{20} \equiv 4 \pmod{21}$, not 1. Primality was used only to know that every nonzero element of $\mathbb{Z}_p$ is a unit, so that the lemma applies to the whole list $1, \ldots, p - 1$. In $\mathbb{Z}_{21}$ that fails, since $3, 6, 7, 9, 12, 14, 15, 18$ are zero divisors, and the conclusion fails with it. The value 4 comes from $2^6 = 64 = 3 \cdot 21 + 1$: since $20 = 6 \cdot 3 + 2$, we get $2^{20} = (2^6)^3 \cdot 2^2 \equiv 4 \pmod{21}$, which the script confirms.

### A form for every integer

The hypothesis $p \nmid a$ cannot be dropped from the statement $a^{p-1} \equiv 1$: if $p \mid a$, then $a^{p-1} \equiv 0$. With one more factor of $a$ there are no exceptions, and that version has a proof of its own, independent of the lemma on units.

**Proposition.** If $p$ is prime, then $a^p \equiv a \pmod p$ for every integer $a$.

Here is the idea. The statement holds for $a = 0$. Expanding $(a + 1)^p$ by the binomial theorem, every term except $a^p$ and 1 carries a binomial coefficient divisible by $p$, so if the statement holds for $a$ it holds for $a + 1$. It climbs from 0 to every positive integer, and congruence carries it to the negative ones. For $p = 7$ the middle coefficients are $7, 21, 35, 35, 21, 7$, all multiples of 7.

*Proof.* First, $p$ divides $\binom{p}{k}$ whenever $0 < k < p$. Count the ways to choose a committee of $k$ people from $p$ and then a chair from the committee. Choosing the committee first gives $k\binom{p}{k}$; choosing the chair first, from all $p$ people, and then the other $k - 1$ members from the remaining $p - 1$ gives $p\binom{p-1}{k-1}$. So

$$k\binom{p}{k} = p\binom{p - 1}{k - 1},$$

and $p$ divides $k\binom{p}{k}$. Since $0 < k < p$, the prime $p$ does not divide $k$, and [[fundamental-theorem-of-arithmetic|Euclid's lemma]] gives $p \mid \binom{p}{k}$. For $p = 7$ and $k = 3$ the identity reads $3 \cdot 35 = 105 = 7 \cdot 15$.

Next, induction on $a \ge 0$. For $a = 0$, $0^p = 0$. Suppose $a^p \equiv a \pmod p$. By the binomial theorem,

$$(a + 1)^p = a^p + \sum_{k=1}^{p-1} \binom{p}{k} a^k + 1 \equiv a^p + 1 \equiv a + 1 \pmod p,$$

since every term of the sum is a multiple of $p$. So $a^p \equiv a$ for every $a \ge 0$. Finally, an arbitrary integer $a$ leaves a remainder $r$ with $0 \le r < p$ on [[division-algorithm|division]] by $p$, so $a \equiv r$, and by the rule for powers of [[congruence-modulo-n|congruences]] $a^p \equiv r^p \equiv r \equiv a \pmod p$. $\blacksquare$

The proposition also gives Fermat's theorem a second time. If $p \nmid a$, then $a$ is a unit of $\mathbb{Z}_p$, and canceling it from $a \cdot a^{p-1} = a \cdot 1$ leaves $a^{p-1} = 1$. So the two forms say the same thing about units, and the second adds only that 0 is fixed. Euler's first published proof of the theorem also proceeded by induction on $a$ (see the history below). The divisibility of $\binom{p}{k}$ returns in [[ring-homomorphisms|ring homomorphisms]], where it makes $a \mapsto a^p$ respect sums.

This is the form the [[rsa-cryptosystem|RSA cryptosystem]] needs, because a message there may be any number at all, including one divisible by $p$. Judson (2026, Theorem 6.3.3) states both forms.

## Using the theorem

What does the theorem buy? Smaller exponents, inverses as powers, and a limit on the period of each row.

### Reducing exponents

**Corollary.** Let $p$ be prime, $p \nmid a$, and let $m$ and $m'$ be nonnegative integers with $m \equiv m' \pmod{p - 1}$. Then $a^m \equiv a^{m'} \pmod p$.

*Proof.* The hypothesis and the conclusion are unchanged when $m$ and $m'$ are exchanged, so we may suppose $m \ge m'$. Then $m - m' = (p - 1)t$ for an integer $t \ge 0$, and

$$a^m = a^{m'} \bigl(a^{p-1}\bigr)^t \equiv a^{m'} \cdot 1^t = a^{m'} \pmod p. \qquad \blacksquare$$

So modulo a prime $p$, exponents may be reduced modulo $p - 1$. To find $3^{100}$ modulo 13, divide 100 by 12: $100 = 12 \cdot 8 + 4$, so $3^{100} \equiv 3^4 = 81 \equiv 3 \pmod{13}$. This settles the puzzle of the powers of 2 modulo 5: by the corollary, $5 - 1 = 4$ is a period of the powers of every nonzero element modulo 5, and for 2 it is the smallest, since $2^1, 2^2, 2^3$ are $2, 4, 3$, none of them 1. The corollary does not say that $p - 1$ is the smallest period; in the table, $3^3$ is already 1 modulo 13, and the true period of a row is the subject of the next section.

The theorem also gives a formula for inverses. If $p \nmid a$, then $a \cdot a^{p-2} = a^{p-1} = 1$ in $\mathbb{Z}_p$, so

$$a^{-1} = a^{p-2} \quad \text{in } \mathbb{Z}_p.$$

In $\mathbb{Z}_{13}$, $5^{-1} = 5^{11}$, which the script reduces to 8; and indeed $5 \cdot 8 = 40 = 3 \cdot 13 + 1$. With repeated squaring this costs about $2 \log_2 p$ multiplications. That is comparable to the [[divisibility-and-the-euclidean-algorithm|extended Euclidean algorithm]], which has the advantage of working for every modulus, prime or not.

### The order of an element

**Definition.** Let $n \ge 2$ and let $a$ be a unit of $\mathbb{Z}_n$. The **order** of $a$ is the smallest positive integer $k$ with $a^k = 1$.

Such a $k$ exists. The powers $a, a^2, a^3, \ldots$ lie in the finite set $\mathbb{Z}_n$, so two of them coincide, say $a^i = a^j$ with $i < j$; multiplying by $(a^{-1})^i$ gives $a^{j-i} = 1$. For a prime modulus, Fermat's theorem gives the exponent $p - 1$ directly.

**Proposition.** Let $a$ be a unit of $\mathbb{Z}_n$ of order $k$. For an integer $m \ge 0$, $a^m = 1$ if and only if $k \mid m$.

Here is the idea. The powers of $a$ cycle with period $k$, so $a^m$ depends only on the remainder of $m$ on division by $k$, and the only remainder that gives 1 is 0.

*Proof.* If $m = kt$, then $a^m = (a^k)^t = 1$. Conversely, suppose $a^m = 1$, and divide $m$ by $k$ with the [[division-algorithm|division algorithm]]: $m = kt + r$ with $0 \le r < k$. Then

$$1 = a^m = (a^k)^t a^r = a^r.$$

Since $r < k$ and $k$ is the smallest positive exponent giving 1, $r$ cannot be positive, so $r = 0$ and $k \mid m$. $\blacksquare$

**Corollary.** If $p$ is prime and $p \nmid a$, the order of $a$ modulo $p$ divides $p - 1$.

*Proof.* $a^{p-1} = 1$ by Fermat's theorem, so the order divides $p - 1$ by the proposition. $\blacksquare$

This is why every period in the table divides 12. The orders modulo 13 are

| order | 1 | 2 | 3 | 4 | 6 | 12 |
|---|---|---|---|---|---|---|
| elements | 1 | 12 | 3, 9 | 5, 8 | 4, 10 | 2, 6, 7, 11 |

An element whose order is $p - 1$, such as 2 modulo 13, is called a **primitive root** modulo $p$: its powers $a, a^2, \ldots, a^{p-1}$ are all the nonzero elements. They are distinct: if $a^i = a^j$ with $1 \le i < j \le p - 1$, multiplying by $(a^{-1})^i$ gives $a^{j-i} = 1$ with $0 < j - i < p - 1$, which contradicts the order. Each power of the unit $a$ is a unit, hence nonzero, and $p - 1$ distinct nonzero elements of $\mathbb{Z}_p$ are all of them. Every prime has a primitive root. That fact is not proved in this article; it is usually proved in a course on fields. Judson (2026, Corollary 22.1.11) proves that the nonzero elements of any finite field are the powers of a single element. Primitive roots reappear in the [[rsa-cryptosystem|key exchange of Diffie and Hellman]].

### Square roots of $-1$

The article on [[integral-domains-and-fields]] proved that for an odd prime $p$, the equation $x^2 = -1$ has a solution in $\mathbb{Z}_p$ exactly when $p \equiv 1 \pmod 4$, and showed that a square root of $-1$ forces $p \equiv 1 \pmod 4$ by partitioning the nonzero elements into blocks of four. Fermat's theorem gives a two-line proof of that direction.

**Proposition.** Let $p$ be an odd prime. If $x^2 \equiv -1 \pmod p$ for some integer $x$, then $p \equiv 1 \pmod 4$.

Here is the idea. Raise $x^2 = -1$ to the power $(p - 1)/2$. Fermat's theorem makes the left side 1, so $(-1)^{(p-1)/2}$ must be 1 as well, and that needs an even exponent.

*Proof.* Here $p \nmid x$, since otherwise $x^2 \equiv 0 \not\equiv -1$. Since $p$ is odd, $(p - 1)/2$ is an integer, and

$$x^{p-1} = \bigl(x^2\bigr)^{(p-1)/2} \equiv (-1)^{(p-1)/2} \pmod p.$$

By Fermat's theorem the left side is congruent to 1. If $(p - 1)/2$ were odd, the right side would be $-1$, giving $1 \equiv -1$, that is, $p \mid 2$, impossible for an odd prime. So $(p - 1)/2$ is even, which says $4 \mid p - 1$. $\blacksquare$

For $p = 13$, $x = 5$ satisfies $5^2 = 25 \equiv -1$, and $5^{12} = (5^2)^6 = (-1)^6 = 1$, as the proof requires. For $p = 7$, 11 and 19, which are $3 \bmod 4$, the script finds no square root of $-1$, and it confirms the full statement for every prime below 1000.

## Euler's theorem

For a composite modulus, $a^{n-1} = 1$ usually fails, as $2^{20} \equiv 4 \pmod{21}$ showed. But the rearrangement argument still works if we keep only the units. Here is the idea: run the proof of Fermat's theorem on the list of units alone, which has $\varphi(n)$ entries in place of $p - 1$.

**Theorem (Euler).** Let $n \ge 2$ and let $a$ be an integer with $\gcd(a, n) = 1$. Then

$$a^{\varphi(n)} \equiv 1 \pmod n,$$

where $\varphi(n)$, Euler's phi function, is the number of integers from 1 to $n$ that are relatively prime to $n$.

*Proof.* By [[units-and-zero-divisors-in-zn|the theorem on units]], the class of $a$ is a unit of $\mathbb{Z}_n$. The units are the classes of the integers from 1 to $n$ relatively prime to $n$, so there are $m = \varphi(n)$ of them; list them as $u_1, \ldots, u_m$. By the lemma, $au_1, \ldots, au_m$ is the same list in another order, so the two lists have the same product:

$$a^{m} \cdot (u_1 u_2 \cdots u_m) = u_1 u_2 \cdots u_m.$$

The product $Q = u_1 \cdots u_m$ is a unit, and multiplying by $Q^{-1}$ gives $a^m = 1$ in $\mathbb{Z}_n$, which is the congruence claimed. $\blacksquare$

When $n = p$ is prime, $\varphi(p) = p - 1$ and Euler's theorem is Fermat's. In $\mathbb{Z}_{21}$ the units are $1, 2, 4, 5, 8, 10, 11, 13, 16, 17, 19, 20$, so $\varphi(21) = 12$, and multiplying them by 2 gives

$$2, \; 4, \; 8, \; 10, \; 16, \; 20, \; 1, \; 5, \; 11, \; 13, \; 17, \; 19,$$

the same twelve units rearranged. The theorem predicts $2^{12} \equiv 1 \pmod{21}$, and indeed $2^{12} = 4096 = 21 \cdot 195 + 1$. The hypothesis $\gcd(a, n) = 1$ is necessary. If $\gcd(a, n) > 1$, the class of $a$ is not a unit, so it is 0 or a zero divisor ([[units-and-zero-divisors-in-zn|every nonzero class is one or the other]]). Every positive power of 0 is 0, which is not 1 because $n \ge 2$. A zero divisor $a$ satisfies $ab = 0$ for some nonzero $b$, so $a^k = 1$ with $k \ge 1$ would give $b = a^k b = a^{k-1}(ab) = 0$, a contradiction. So no positive power of such an $a$ is 1.

{{figure: powers-mod-21.svg | The powers a^k modulo 21 for a = 1 to 20 and k = 1 to 12, with entries equal to 1 shaded. Notice that the 12 units reach 1 at k = 12, as Euler's theorem says, and in fact already at k = 6, with orders 1, 2, 3 and 6. The 8 zero divisors (orange labels) never reach 1: the powers of 7 are all 7, and those of 15 are all 15.}}

Euler published the generalization in 1763 (Euler, E271). The proof via group theory is short once Lagrange's theorem is available. $U(n)$ is a group with $\varphi(n)$ elements, and the order of an element of a finite group divides the number of elements (Judson, 2026, Theorems 6.3.1 and 6.3.2; see [[lagranges-theorem|Lagrange's theorem]]).

**Example (Euler's exponent need not be the smallest).** No unit of $\mathbb{Z}_{21}$ has order 4, though 4 divides 12. Euler's theorem gives $a^{12} = 1$ for every unit of $\mathbb{Z}_{21}$, so by the proposition on orders the order of a unit divides 12. But every unit reaches 1 by the sixth power, as the next subsection proves, so every order divides 6, and 4 does not divide 6. The script finds only the orders 1, 2, 3 and 6. Euler's exponent is a guarantee, not always the smallest one.

### Combining congruences for relatively prime moduli

Why does every unit of $\mathbb{Z}_{21}$ satisfy $a^6 = 1$, half of Euler's exponent? The reason is that 21 splits into 3 and 7, and congruences modulo relatively prime numbers can be checked separately.

**Lemma.** Let $m$ and $k$ be relatively prime integers. If $m \mid c$ and $k \mid c$, then $mk \mid c$. Consequently, when $m$ and $k$ are positive, for all integers $a$ and $b$,

$$a \equiv b \pmod{mk} \quad \Longleftrightarrow \quad a \equiv b \pmod m \text{ and } a \equiv b \pmod k.$$

Here is the idea. Bezout's identity writes 1 as a combination of $m$ and $k$. Multiplying it by $c$ writes $c$ as a sum of two terms, each of which visibly contains both $m$ and $k$.

*Proof.* A divisor is nonzero by [[divisibility-and-the-euclidean-algorithm|definition]], so the hypotheses $m \mid c$ and $k \mid c$ include $m \neq 0$ and $k \neq 0$, and then $mk \neq 0$. Since $\gcd(m, k) = 1$, [[divisibility-and-the-euclidean-algorithm|Bezout's identity]] gives integers $x$ and $y$ with $mx + ky = 1$. Multiplying by $c$,

$$c = c\,mx + c\,ky.$$

Write $c = ks$ and $c = mt$, which is possible because $k \mid c$ and $m \mid c$, and substitute the first into the first term and the second into the second term: $c = ks \cdot mx + mt \cdot ky = mk(sx + ty)$. So $mk \mid c$.

For the equivalence, recall that $a \equiv b \pmod n$ means $n \mid a - b$. If $mk \mid a - b$, then $m \mid a - b$ and $k \mid a - b$, because $m \mid mk$ and $k \mid mk$ and [[divisibility-and-the-euclidean-algorithm|divisibility is transitive]]. Conversely, if $m \mid a - b$ and $k \mid a - b$, the first statement with $c = a - b$ gives $mk \mid a - b$. $\blacksquare$

Both statements of the lemma were set as problems in the course's assignment on §13.1. The first is also Problem 4 among the worked problems on [[divisibility-and-the-euclidean-algorithm|divisibility]], proved there by the cancellation theorem.

For example, with $m = 4$ and $k = 9$, Bezout's identity reads $4 \cdot (-2) + 9 \cdot 1 = 1$. Any $c$ divisible by both 4 and 9 then splits as $c = -8c + 9c$, and both $-8c$ and $9c$ are multiples of 36.

Distinct primes $p$ and $q$ are relatively prime: $\gcd(p, q)$ is a positive divisor of $p$, so it is 1 or $p$, and $p$ does not divide $q$, whose only positive divisors are 1 and $q$. So the lemma applies to them, and it extends to any number of distinct primes.

**Corollary (distinct primes).** If $p_1, \ldots, p_r$ are distinct primes, each dividing $c$, then $p_1 p_2 \cdots p_r$ divides $c$.

*Proof.* By induction on $r$. For $r = 1$ there is nothing to prove. Let $r \ge 2$. The primes $p_1, \ldots, p_{r-1}$ are distinct and each divides $c$, so by the induction hypothesis $P = p_1 \cdots p_{r-1}$ divides $c$. If $p_r$ divided $P$, then by [[fundamental-theorem-of-arithmetic|Euclid's lemma for a product of several factors]] it would divide some $p_i$ with $i < r$. The only positive divisors of $p_i$ are 1 and $p_i$, so $p_r = p_i$, which is excluded. Hence $p_r \nmid P$, and so $\gcd(p_r, P) = 1$, because a prime either divides an integer or is [[fundamental-theorem-of-arithmetic|relatively prime to it]]. The lemma, applied to $P$ and $p_r$, gives $P p_r \mid c$. $\blacksquare$

Back to $\mathbb{Z}_{21}$. For a unit $a$, $\gcd(a, 21) = 1$, so neither 3 nor 7 divides $a$. By Fermat, $a^2 \equiv 1 \pmod 3$ and $a^6 \equiv 1 \pmod 7$. Raising the first to the third power gives $a^6 \equiv 1$ modulo both 3 and 7, and the lemma gives $a^6 \equiv 1 \pmod{21}$.

The same steps prove a general statement. Let $p$ and $q$ be distinct primes, let $L = \operatorname{lcm}(p - 1, q - 1)$, and let $\gcd(a, pq) = 1$. Then $p \nmid a$ and $q \nmid a$. Write $L = (p - 1)s = (q - 1)t$ with positive integers $s$ and $t$. By Fermat's theorem, $a^L = (a^{p-1})^s \equiv 1 \pmod p$ and $a^L = (a^{q-1})^t \equiv 1 \pmod q$, and the lemma gives $a^L \equiv 1 \pmod{pq}$. So the exponent $\operatorname{lcm}(p - 1, q - 1)$ works modulo a product $pq$ of distinct primes. The original RSA paper notes it as an alternative to $(p - 1)(q - 1)$ (Rivest, Shamir and Adleman, 1978, §IX-C).

The same reasoning explains a number met in the [[modular-arithmetic|article on modular arithmetic]]: the powers of 3 modulo $1001 = 7 \cdot 11 \cdot 13$ repeat with period 30. The orders of 3 modulo 7, 11 and 13 are 6, 5 and 3. Since 7, 11 and 13 divide 1001, $3^m \equiv 1 \pmod{1001}$ implies $3^m \equiv 1$ modulo each of them, and conversely, by the corollary on distinct primes, $3^m \equiv 1$ modulo each of 7, 11 and 13 implies $3^m \equiv 1 \pmod{1001}$. By the proposition on orders, that happens exactly when 6, 5 and 3 all divide $m$, that is, when $\operatorname{lcm}(6, 5, 3) = 30$ divides $m$. (Since 6 and 5 are relatively prime, both divide $m$ exactly when 30 does, by the lemma, and then 3 divides $m$ as well.) Euler's theorem guarantees only the exponent $\varphi(1001) = 720$, which is a multiple of 30, as it must be.

### The phi function of a product of two primes

RSA needs the number of units of $\mathbb{Z}_{pq}$.

**Proposition.** If $p$ and $q$ are distinct primes, then $\varphi(pq) = (p - 1)(q - 1)$.

Here is the idea. Count the complement: the numbers that share a factor with $pq$ are the multiples of $p$ and the multiples of $q$, and the two lists overlap only in $pq$ itself.

*Proof.* Count the integers $a$ from 1 to $pq$ with $\gcd(a, pq) > 1$. Such a common divisor greater than 1 has a prime factor, which divides $pq$ and so, by [[fundamental-theorem-of-arithmetic|Euclid's lemma]], is $p$ or $q$. So these are the integers in the range divisible by $p$ or by $q$. The multiples of $p$ are $p, 2p, \ldots, qp$, which is $q$ numbers, and the multiples of $q$ are $p$ numbers. An integer divisible by both is divisible by $pq$ by the lemma, which leaves only $pq$ itself, counted twice. So $p + q - 1$ integers share a factor with $pq$, and

$$\varphi(pq) = pq - p - q + 1 = (p - 1)(q - 1). \qquad \blacksquare$$

For example $\varphi(21) = 2 \cdot 6 = 12$, and for the primes 43 and 71 used in the [[rsa-cryptosystem|RSA article]], $\varphi(3053) = 42 \cdot 70 = 2940$. More generally $\varphi(mk) = \varphi(m)\varphi(k)$ whenever $\gcd(m, k) = 1$, which is a consequence of the [[chinese-remainder-theorem|Chinese remainder theorem]]; it gives $\varphi(1001) = 6 \cdot 10 \cdot 12 = 720$.

## A test for primality

The theorems so far describe numbers we already know to be prime. Fermat's theorem can also show that a number is not prime. A prime $n$ divides no $a$ with $1 \le a < n$, so the theorem gives $a^{n-1} \equiv 1 \pmod n$ for each of them. The contrapositive is a statement about composites: if $n \ge 2$, $1 \le a < n$ and

$$a^{n-1} \not\equiv 1 \pmod n,$$

then $n$ is not prime. The test proves that $n$ is composite without producing a factor.

Take the running number $n = 1001$ and $a = 2$. Repeated squaring computes $2^{1000} \bmod 1001$ with nine squarings and five further multiplications, since $1000 = 512 + 256 + 128 + 64 + 32 + 8$. The script finds $2^{1000} \equiv 562 \pmod{1001}$. Since $562 \neq 1$, 1001 is composite. The factor 7 accounts for the failure: 2 has order 3 modulo 7, and $1000 = 3 \cdot 333 + 1$, so $2^{1000} \equiv 2 \pmod 7$, not 1. For $n = 1013$, which [[fundamental-theorem-of-arithmetic|trial division]] showed to be prime, $2^{1012} \equiv 1 \pmod{1013}$, as the theorem requires.

**Example (which prime factors a failed test exposes).** Of the prime factors 7, 11 and 13 of 1001, only 11 divides $2^{1000} - 1$. The orders of 2 modulo 7, 11 and 13 are 3, 10 and 12, and of these only 10 divides 1000, so the proposition on orders gives $2^{1000} \equiv 1$ modulo 11 and not modulo 7 or 13. So $562 \equiv 1 \pmod{11}$, and the script confirms $\gcd(562 - 1, 1001) = 11$. Here the failed test happens to expose a factor. The test does not promise one; it shows only that some prime factor misbehaves.

The cost is the point. Trial division needs up to $\sqrt{n}$ divisions, which for a number of 300 digits is about $10^{150}$. The Fermat test needs about $\log_2 n$ squarings, roughly a thousand for the same number. This is what makes it possible to find the large primes that the [[rsa-cryptosystem|RSA cryptosystem]] needs.

### Pseudoprimes

A composite number can pass the test. An odd composite $n$ with $2^{n-1} \equiv 1 \pmod n$ is called a **pseudoprime to the base 2**. The script finds 22 of them below 10,000, against 1,229 primes; the smallest is $341 = 11 \cdot 31$, and the next are 561, 645, 1105 and 1387. A second base often exposes them: $3^{340} \equiv 56 \pmod{341}$, so 341 fails the test to the base 3. One might hope that trying a few bases always catches a composite. It does not.

### Carmichael numbers

**Definition.** A **Carmichael number** is a composite integer $n$ such that $a^{n-1} \equiv 1 \pmod n$ for every integer $a$ with $\gcd(a, n) = 1$.

A Carmichael number passes the Fermat test for every base that does not share a factor with it. A base $a$ with $1 \le a < n$ that does share a factor fails the test, since no power of it is 1 modulo $n$. But then $\gcd(a, n)$ is a factor of $n$ greater than 1 and less than $n$, so finding such a base amounts to finding a factor. The number 1729 from the first unit is one. The following criterion shows why.

**Proposition (Korselt's criterion, one direction).** Let $n = p_1 p_2 \cdots p_r$ be a product of $r \ge 2$ distinct primes, and suppose that $p_i - 1$ divides $n - 1$ for each $i$. Then $n$ is a Carmichael number.

Here is the idea. Modulo each prime factor $p_i$, Fermat's theorem makes $a^{p_i - 1} = 1$, and since $p_i - 1$ divides $n - 1$, also $a^{n-1} = 1$. The lemma on relatively prime moduli then combines the primes.

*Proof.* $n$ is composite since $r \ge 2$. Let $\gcd(a, n) = 1$. For each $i$, $p_i \nmid a$, since otherwise $p_i$ would be a common divisor of $a$ and $n$. Write $n - 1 = (p_i - 1)t_i$ with $t_i$ a positive integer. By Fermat's theorem,

$$a^{n-1} = \bigl(a^{p_i - 1}\bigr)^{t_i} \equiv 1 \pmod{p_i}.$$

So each of the distinct primes $p_1, \ldots, p_r$ divides $a^{n-1} - 1$, and by the corollary on distinct primes their product $n$ divides it. $\blacksquare$

For $1729 = 7 \cdot 13 \cdot 19$, the numbers $p - 1$ are 6, 12 and 18, and

$$1728 = 6 \cdot 288 = 12 \cdot 144 = 18 \cdot 96.$$

So every base relatively prime to 1729 passes the Fermat test. That is 1,296 of the 1,728 bases from 1 to 1728 (the units, $\varphi(1729) = 6 \cdot 12 \cdot 18$); the other 432 are the bases sharing a factor with 1729. The smallest Carmichael number is $561 = 3 \cdot 11 \cdot 17$, with $560 = 2 \cdot 280 = 10 \cdot 56 = 16 \cdot 35$. By contrast $1001 = 7 \cdot 11 \cdot 13$ fails the criterion, since 6 does not divide 1000, and the base 2 exposed it above.

The condition cannot hold for a product of two distinct primes. If $n = pq$ with primes $p < q$, then $n - 1 = p(q - 1) + (p - 1)$. So $q - 1$ divides $n - 1$ only if it divides $p - 1$, and that is impossible because $0 < p - 1 < q - 1$.

The converse of the proposition also holds: every Carmichael number is a product of distinct primes satisfying the divisibility condition, and therefore of at least three. The converse is not proved here; its proof needs primitive roots and the Chinese remainder theorem (Conrad, n.d.-a, Theorem 2, which proves both directions; Theorem 5 deduces that there are at least three prime factors). The criterion is due to Korselt (1899), and the numbers carry the name of Carmichael (1910); the smallest is 561 (Judson, 2026, §7.5). The script finds the Carmichael numbers below 20,000 by brute force,

$$561, \; 1105, \; 1729, \; 2465, \; 2821, \; 6601, \; 8911, \; 10585, \; 15841,$$

and confirms that they are exactly the numbers meeting Korselt's condition in that range. Counting with the condition, there are 1, 7, 16 and 43 below $10^3$, $10^4$, $10^5$ and $10^6$. They are rare, but there are infinitely many, as Alford, Granville and Pomerance proved (Judson, 2026, §7.5, records the result).

### The strong test

The test can be repaired. The Fermat test checks only the last step of a calculation that carries more information. If $p$ is an odd prime, then $\mathbb{Z}_p$ has no zero divisors, so the only square roots of 1 in it are $1$ and $-1$: $x^2 = 1$ means $(x - 1)(x + 1) = 0$, and one factor must be 0. This is the step used in the proof of [[units-and-zero-divisors-in-zn|Wilson's theorem]], and the [[modular-arithmetic|integers modulo 24]] showed how it fails for a composite modulus.

**Proposition.** Let $p$ be an odd prime, write $p - 1 = 2^s t$ with $t$ odd, and let $p \nmid a$. Then either $a^t \equiv 1 \pmod p$, or $a^{2^j t} \equiv -1 \pmod p$ for some $j$ with $0 \le j < s$.

Here is the idea. Squaring $a^t$ repeatedly reaches $a^{p-1} = 1$, and the term just before the first 1 is a square root of 1 other than 1, so it is $-1$.

*Proof.* Consider the sequence $a^t, a^{2t}, a^{4t}, \ldots, a^{2^s t}$ in $\mathbb{Z}_p$, in which each term is the square of the one before. Its last term is $a^{p-1} = 1$ by Fermat's theorem. Let $a^{2^j t}$ be the first term equal to 1. If $j = 0$, then $a^t = 1$. Otherwise the term $x = a^{2^{j-1} t}$ before it satisfies $x^2 = 1$ and $x \neq 1$, so $x = -1$, with $0 \le j - 1 < s$. $\blacksquare$

An odd number $n > 1$ for which this conclusion fails for some base $a$ between 1 and $n - 1$ is certainly composite. If the sequence of squares reaches 1 without passing through $-1$, the term before the first 1 is a square root of 1 other than $\pm 1$. For $n = 561$, write $560 = 2^4 \cdot 35$. With $a = 2$, the script computes

$$2^{35} \equiv 263, \quad 263^2 \equiv 166, \quad 166^2 \equiv 67, \quad 67^2 \equiv 1 \pmod{561}.$$

The first 1 is preceded by 67, not by $-1 = 560$. So 561 is composite, even though it passes the Fermat test for every base relatively prime to it. The witness 67 does more. $67^2 - 1 = 66 \cdot 68$ is divisible by 561 while neither factor is, and $\gcd(66, 561) = 33$ and $\gcd(68, 561) = 17$ are proper factors.

Back to the running number. For 1729, with $1728 = 2^6 \cdot 27$, the base 2 gives $2^{27} \equiv 645$, then $645^2 \equiv 1065$ and $1065^2 \equiv 1$. The square root 1065 of 1 gives $\gcd(1064, 1729) = 133 = 7 \cdot 19$ and $\gcd(1066, 1729) = 13$. The strong test catches 1729 at the first base. For the prime 1013, $1012 = 2^2 \cdot 253$, and the sequence $2^{253} \equiv 45$, $45^2 \equiv 1012 = -1$, then 1, is exactly as the proposition requires.

Unlike the Fermat test, the strong test has no Carmichael numbers to fear. Among the 1,728 bases for 1729, only 162 pass it, and for 561 only 10 of 560. The script finds that no odd composite below 5,000 passes for more than a quarter of the bases (the maximum, exactly one quarter, is at $n = 9$). The bound holds for every odd composite, a theorem proved independently by Rabin (1980) and by Monier (1980) (Conrad, n.d.-b, Theorem 2.9 and §5). Repeating the test with independently chosen random bases therefore makes an error astronomically unlikely.

The **Miller–Rabin test** built on this proposition is the test the U.S. federal digital signature standard prescribes for generating RSA primes (NIST, 2023, Appendix B.3). It is named for Rabin, who devised it, and for Miller, on whose ideas it draws. The original RSA paper recommended a different probabilistic test of the same kind, due to Solovay and Strassen (Rivest, Shamir and Adleman, 1978, §VII-B).

## History

The theorem is named for Pierre de Fermat, who stated it in the seventeenth century without publishing a proof. It is a different statement from Fermat's last theorem, that $x^n + y^n = z^n$ has no solution in positive integers when $n \ge 3$; the library's note on [[formalizing-fermats-last-theorem|its formalization in Lean]] describes how Wiles's proof of that theorem was checked by machine. The first published proof is Euler's, written in 1736 and printed in 1741, which proceeds by induction on $a$ (Euler, E54). Euler returned to the theorem several times, and a paper printed in 1763 counted the residues relatively prime to a modulus, the number now written $\varphi(n)$, and proved the general theorem for any modulus (Euler, E271). The rearrangement proof given here is the one usually taught today, in the course text and elsewhere. More than three centuries after Fermat, the theorem became the mathematical core of public-key cryptography.

## Worked problems

These problems are from the course's assignment on §13.1. Each is solved in full from the results of this unit. The assignment also set the two statements of the lemma on relatively prime moduli, which are proved above, and an RSA computation, which is worked in [[rsa-cryptosystem|the next article]].

**Problem 1.** Illustrate Fermat's little theorem, in both of its forms, with an example computed by hand.

Take $p = 17$ and $a = 3$. Since $17 \nmid 3$, the theorem says $3^{16} \equiv 1 \pmod{17}$. Four squarings, each reduced modulo 17, check it.

| Power | Computation | Value in $\mathbb{Z}_{17}$ |
|---|---|---|
| $3^2$ | $9$ | 9 |
| $3^4$ | $9^2 = 81 = 4 \cdot 17 + 13$ | 13 |
| $3^8$ | $13^2 = 169 = 9 \cdot 17 + 16$ | 16 |
| $3^{16}$ | $16^2 = 256 = 15 \cdot 17 + 1$ | 1 |

So $3^{16} \equiv 1 \pmod{17}$, as the theorem says. The second form, $a^p \equiv a$, follows by one more multiplication: $3^{17} = 3^{16} \cdot 3 \equiv 3 \pmod{17}$. For a multiple of 17 the first form does not apply and the second still holds: $34 \equiv 0$, so $34^{16} \equiv 0 \not\equiv 1$, while $34^{17} \equiv 0 \equiv 34 \pmod{17}$.

The table also gives the order of 3 modulo 17. The order divides 16, so it is 1, 2, 4, 8 or 16. Each of these except 16 divides 8, and $3^8 \equiv 16 = -1 \neq 1$, so by the proposition on orders the order does not divide 8. Hence the order is 16, and 3 is a primitive root modulo 17.

**Problem 2.** Let $R$ be a commutative ring with identity and let $u$ be a unit of $R$. Then $f(x) = ux$ defines a function from $R \setminus \{0\}$ to $R \setminus \{0\}$, and $f$ is a bijection.

The statement includes a claim that is easy to miss: that $ux$ is nonzero when $x$ is, so that $f$ does take its values in $R \setminus \{0\}$. The proof uses only the inverse of $u$, as [[basic-properties-of-rings|defined for any ring with identity]], associativity, and the rule $a \cdot 0 = 0$ proved in the same article.

*Proof.* Let $u^{-1}$ be the inverse of $u$, so that $u^{-1}u = uu^{-1} = 1$.

*The values are nonzero.* Let $x \in R$ with $ux = 0$. Then

$$x = 1 \cdot x = (u^{-1}u)x = u^{-1}(ux) = u^{-1} \cdot 0 = 0.$$

So if $x \neq 0$, then $ux \neq 0$, and $f$ maps $R \setminus \{0\}$ into $R \setminus \{0\}$.

*One-to-one.* Let $x$ and $y$ be nonzero with $ux = uy$. Multiplying by $u^{-1}$ on the left gives $u^{-1}(ux) = u^{-1}(uy)$, that is, $(u^{-1}u)x = (u^{-1}u)y$, so $x = y$.

*Onto.* Let $y \in R \setminus \{0\}$ and put $x = u^{-1}y$. Then $ux = u(u^{-1}y) = (uu^{-1})y = y$. Also $x \neq 0$, because $x = 0$ would give $y = ux = u \cdot 0 = 0$. So $x$ lies in $R \setminus \{0\}$ and $f(x) = y$. $\blacksquare$

Three remarks. First, the proof never used commutativity, so the statement holds in any ring with identity, and it never counted, so it holds for infinite rings, where the counting step of the lemma on units is not available. Second, in the zero ring $1 = 0$ and 0 is a unit, but $R \setminus \{0\}$ is empty and the statement holds with nothing to check. Third, the hypothesis that $u$ is a unit is needed. In $\mathbb{Z}_{21}$ the element 3 is not a unit, and $3 \cdot 7 = 0$, so $x \mapsto 3x$ does not even map nonzero elements to nonzero elements.

With $R = \mathbb{Z}_p$ and $u = a$ a nonzero element, the problem says that $a \cdot 1, a \cdot 2, \ldots, a \cdot (p - 1)$ are the nonzero elements of $\mathbb{Z}_p$ in some order. That is the rearrangement on which the proof of Fermat's little theorem rests.

## Where it leads

- The [[rsa-cryptosystem|RSA cryptosystem]] encrypts and decrypts by powers modulo $n = pq$; $a^p \equiv a$ modulo $p$ and $q$, combined by the lemma on relatively prime moduli, proves that decryption recovers every message.
- [[lagranges-theorem|Lagrange's theorem]] proves that the order of an element divides the order of a finite group, with Euler's theorem as the case $U(n)$.
- The [[chinese-remainder-theorem|Chinese remainder theorem]] turns the lemma on relatively prime moduli into $\mathbb{Z}_{mk} \cong \mathbb{Z}_m \times \mathbb{Z}_k$, from which $\varphi(mk) = \varphi(m)\varphi(k)$ follows.
- In a finite field with $q$ elements, the same rearrangement argument gives $a^{q-1} = 1$ for every nonzero $a$; the [[finite-fields-and-field-extensions|finite fields built from irreducible polynomials]] are the setting.

## What we have learned

The last column modulo 13 is no accident. Multiplying by a unit rearranges the units, which gives $a^{p-1} = 1$ modulo a prime and $a^{\varphi(n)} = 1$ for every unit modulo $n$. Exponents reduce, inverses are powers, and orders divide $p - 1$. Read backwards, the theorem tests for compositeness: 1001 fails at once, while the Carmichael number 1729 passes until the strong test exposes it.

Raising to the thirteenth power modulo $3053 = 43 \cdot 71$ rearranges the numbers from 0 to 3052, and raising to the power 1357 puts them back. The next article, [[rsa-cryptosystem|The RSA Cryptosystem]], proves both statements and shows that knowing the two primes is what makes the second power easy to find.

## References

- Carmichael, R. D. (1910). Note on a new number theory function. *Bulletin of the American Mathematical Society*, 16(5), 232–238. Cited for attribution only: the paper for which the numbers are named.
- Conrad, K. (n.d.-a). Carmichael numbers and Korselt's criterion. Expository note, University of Connecticut, kconrad.math.uconn.edu. Theorem 2: Korselt's criterion in both directions, proved with the Chinese remainder theorem and a primitive root; Theorem 5(ii): a Carmichael number has at least three different prime factors.
- Conrad, K. (n.d.-b). The Miller–Rabin test. Expository note, University of Connecticut, kconrad.math.uconn.edu. Theorem 2.9, proved in §5: for an odd composite $n$, fewer than a quarter of the integers from 2 to $n - 2$ are nonwitnesses (bases passing the strong test), due independently to Monier and to Rabin.
- Euler, L. (1741). Theorematum quorundam ad numeros primos spectantium demonstratio (E54, written 1736). *Commentarii academiae scientiarum Petropolitanae*, 8, 141–146. The Euler Archive's record describes it as the first proof of Fermat's little theorem, by induction on $a$; cited from that record.
- Euler, L. (1763). Theoremata arithmetica nova methodo demonstrata (E271, written 1758). *Novi Commentarii academiae scientiarum Petropolitanae*, 8, 74–104. Cited from the Euler Archive's record: the generalization to any modulus, with the count of residues prime to $N$.
- Hungerford, T. W. (2014). *Abstract Algebra: An Introduction* (3rd ed.), Chapter 13. Brooks/Cole, Cengage Learning. The course text: a cancellation lemma for primes (Lemma 13.1) and Fermat's little theorem (Lemma 13.2), proved by the rearrangement argument in the language of congruences.
- Judson, T. W. (2026). *Abstract Algebra: Theory and Applications* (annual edition, August 2026). Free online at judsonbooks.org. §6.3: $\lvert U(n) \rvert = \varphi(n)$ (Theorem 6.3.1), Euler's theorem (Theorem 6.3.2) and Fermat's little theorem in both forms (Theorem 6.3.3), proved with Lagrange's theorem; §7.5: pseudoprimes, Carmichael numbers, 561 as the smallest, and the theorem of Alford, Granville and Pomerance that there are infinitely many; Corollary 22.1.11: the multiplicative group of a finite field is cyclic.
- Korselt, A. (1899). Problème chinois. *L'Intermédiaire des mathématiciens*, 6, 142–143. Cited for priority only: the criterion for Carmichael numbers.
- Monier, L. (1980). Evaluation and comparison of two efficient probabilistic primality testing algorithms. *Theoretical Computer Science*, 12, 97–108. Cited for attribution only, through Conrad (n.d.-b).
- National Institute of Standards and Technology (2023). *Digital Signature Standard (DSS)*, FIPS 186-5. Appendix B.3: the Miller–Rabin probabilistic primality test, "due to M.O. Rabin, based in part on ideas from Gary L. Miller", is required when generating the primes of an RSA key.
- Rabin, M. O. (1980). Probabilistic algorithm for testing primality. *Journal of Number Theory*, 12(1), 128–138. Cited for attribution only, through Conrad (n.d.-b): the bound of one quarter on the proportion of bases that an odd composite passes.
- Rivest, R. L., Shamir, A., and Adleman, L. (1978). A method for obtaining digital signatures and public-key cryptosystems. *Communications of the ACM*, 21(2), 120–126. §VII-B recommends the Solovay–Strassen probabilistic test for finding primes; §IX-C notes that $\varphi(n)$ may be replaced by $\operatorname{lcm}(p - 1, q - 1)$.
