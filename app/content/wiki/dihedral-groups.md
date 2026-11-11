---
title: Dihedral Groups
summary: The symmetries of a regular polygon with n sides form the dihedral group D_n of order 2n, n rotations and n reflections. Labelling the vertices by the integers modulo n turns every symmetry into a map x -> x + k or x -> k - x, which proves the count, gives the relations r^n = s^2 = 1 and sr = r^(-1) s, and reduces every calculation to arithmetic modulo n; worked products in D_8, the octagon's group, its Cayley table, orders of rotations and reflections, which mirror lines pass through vertices, products of reflections, matrices, and D_n as permutations of the vertices.
tags: abstract algebra, groups, dihedral groups, symmetry, rotations, reflections, generators and relations, Cayley tables, proofs
topic: groups
---

A stop sign is a regular octagon. Take one that has been unbolted from its post, lift it, move it about, and lay it back in its outline. The motions that end with the sign covering the outline exactly, regarded only for where they leave it, are its symmetries. Turning it through any multiple of 45 degrees works, which gives eight. Flipping it over about a line through the centre also works, provided the line passes through two opposite corners or through the midpoints of two opposite sides, which gives eight more. These sixteen motions can be combined, one after another, and each can be undone, so by [[definition-of-a-group|the definition]] they form a group. It is the dihedral group $D_8$, and the regular polygon with $n$ sides has in the same way a dihedral group $D_n$ with $2n$ elements.

The dihedral groups are the simplest nonabelian groups to picture, and they are also the simplest to compute in, because a single idea does all the work: number the corners $0, 1, \ldots, n - 1$ around the polygon and treat the numbers as elements of $\mathbb{Z}_n$. Every rotation then adds a constant, every reflection subtracts from a constant, and composing symmetries becomes arithmetic modulo $n$. This article proves that there are exactly $2n$ symmetries, derives the rules for multiplying them, and uses the octagon as its running example.

This is the second article of [[groups|Groups]]. The course text introduces the symmetries of the square and the dihedral groups among the examples of §7.1 (Hungerford, 2014); Judson (2026, §5.2) treats them as permutation groups.

## Symmetries of a regular polygon

Fix $n \ge 3$ and let $P$ be the regular $n$-gon centred at the origin of the plane with vertices

$$v_k = \left(\cos \tfrac{2\pi k}{n}, \; \sin \tfrac{2\pi k}{n}\right), \qquad k = 0, 1, \ldots, n - 1,$$

numbered counterclockwise. Vertex labels are read modulo $n$, so that vertex $n$ is vertex 0 and vertex $-1$ is vertex $n - 1$; the neighbours of vertex $k$ are $k + 1$ and $k - 1$. A **symmetry** of $P$ is a distance-preserving map of the plane onto itself that carries $P$ onto $P$. The symmetries of $P$ form a group under composition (see [[definition-of-a-group|groups of transformations]]), called the **dihedral group** $D_n$. The product $fg$ of two symmetries is the composite $f \circ g$: first $g$, then $f$.

Two kinds of symmetry are visible at once.

- **Rotations** about the origin through the angles $2\pi k/n$, for $k = 0, 1, \ldots, n - 1$. The rotation through $2\pi k/n$ moves each vertex $k$ places counterclockwise, so it sends vertex $x$ to vertex $x + k$.
- **Reflections** in the lines through the origin at the angles $\pi k/n$, for $k = 0, 1, \ldots, n - 1$. Reflection in the line at angle $\alpha$ sends the point at angle $\theta$ on the unit circle to the point at angle $2\alpha - \theta$; with $\alpha = \pi k/n$ it sends $v_x$, at angle $2\pi x/n$, to the point at angle $2\pi(k - x)/n$, which is $v_{k - x}$.

These are $2n$ maps, and each carries the set of vertices onto itself, hence the polygon onto itself. The theorem below shows that there are no others.

The proof needs one fact from plane geometry, which is taken as known: every distance-preserving map of the plane has the form $y \mapsto Ay + c$ for an invertible $2 \times 2$ matrix $A$ and a vector $c$, and one that fixes the origin is linear (Judson, 2026, §12.2 and Lemma 12.2.2). Such a map carries line segments onto line segments. The vertices of $P$ are its corners, the points of $P$ that do not lie strictly inside a segment joining two other points of $P$, so a symmetry of $P$, which carries $P$ onto $P$ and segments onto segments, carries vertices to vertices. A further consequence is that every symmetry $f$ of $P$ fixes the centre: $f$ permutes the vertices, and a map of the form $y \mapsto Ay + c$ sends the average of points to the average of their images, so it sends the average of the vertices, which is the origin, to the average of the same vertices in another order, which is again the origin. So $f$ is linear, and a linear map of the plane is determined by its values on two vectors that are not multiples of each other, such as $v_0$ and $v_1$. **A symmetry is therefore determined by where it sends vertices 0 and 1.**

A symmetry also preserves adjacency: two vertices are neighbours exactly when their distance is the side length of $P$, the smallest distance between distinct vertices, and distances are preserved.

**Theorem.** For $n \ge 3$ the dihedral group $D_n$ has exactly $2n$ elements. Each symmetry acts on the vertex labels by one of the maps

$$x \mapsto x + k \quad \text{or} \quad x \mapsto k - x \qquad (\text{modulo } n),$$

for some $k$ in $\{0, 1, \ldots, n - 1\}$; the first is the rotation through $2\pi k/n$ and the second is the reflection in the line at angle $\pi k/n$.

*Proof.* Let $f$ be a symmetry and let $\phi$ be the permutation of $\mathbb{Z}_n$ it induces, $f(v_x) = v_{\phi(x)}$. Put $k = \phi(0)$. Since vertex 1 is a neighbour of vertex 0, $\phi(1)$ is a neighbour of $k$, so $\phi(1) = k + 1$ or $\phi(1) = k - 1$; these are different vertices because $n \ge 3$.

Suppose $\phi(1) = k + 1$. Then $\phi$ agrees with the map $x \mapsto x + k$ at 0 and at 1, and so $f$ agrees with the rotation through $2\pi k/n$ at $v_0$ and $v_1$. Both are symmetries, so by the observation in bold above they are equal. If instead $\phi(1) = k - 1$, then $f$ agrees with the reflection $x \mapsto k - x$ at $v_0$ and $v_1$, and so $f$ is that reflection.

So every symmetry is one of the $2n$ rotations and reflections listed above. These $2n$ maps are different from each other, because they differ in where they send vertex 0 or vertex 1: the rotation $x \mapsto x + k$ sends $(0, 1)$ to $(k, k + 1)$ and the reflection $x \mapsto k - x$ sends $(0, 1)$ to $(k, k - 1)$, and the $2n$ pairs $(k, k \pm 1)$ are distinct. Hence $\lvert D_n \rvert = 2n$. $\blacksquare$

The count has a simple reading: a symmetry may put vertex 0 at any of the $n$ vertices, and vertex 1 at either neighbour of that one, after which there is no further freedom. The script for this article confirms the theorem's combinatorial core for $n = 3, \ldots, 10$ by listing every permutation of $\mathbb{Z}_n$ that preserves adjacency: there are exactly $2n$, and they are exactly the maps $x \mapsto \pm x + k$.

## Two generators and their relations

Let $r$ be the rotation through $2\pi/n$ and $s$ the reflection in the horizontal axis (the line through vertex 0). On labels,

$$r(x) = x + 1, \qquad s(x) = -x.$$

The rotation $x \mapsto x + k$ is $r^k$, since applying $r$ $k$ times adds $k$. The reflection $x \mapsto k - x$ is $r^k s$, since $r^k(s(x)) = -x + k$. So

$$D_n = \{\, 1, r, r^2, \ldots, r^{n-1}, \; s, rs, r^2 s, \ldots, r^{n-1} s \,\},$$

with every element written uniquely as $r^a$ or $r^a s$ for $0 \le a \le n - 1$. Here $1$ denotes the identity.

Every computation in $D_n$ follows from the formula for composing two maps of the form $x \mapsto \varepsilon x + k$, where $\varepsilon = \pm 1$. If $f(x) = \varepsilon_1 x + k_1$ and $g(x) = \varepsilon_2 x + k_2$, then

$$(fg)(x) = f(\varepsilon_2 x + k_2) = \varepsilon_1 \varepsilon_2 \, x + (\varepsilon_1 k_2 + k_1).$$

**Proposition.** In $D_n$,

$$r^n = 1, \qquad s^2 = 1, \qquad s r = r^{-1} s,$$

and more generally $s r^k = r^{-k} s$ for every integer $k$. Every product of the form $(r^a s^i)(r^b s^j)$, with $i, j \in \{0, 1\}$, equals

$$r^{\,a + (-1)^i b} \, s^{\,i + j},$$

where the exponent of $r$ is read modulo $n$ and that of $s$ modulo 2.

*Proof.* $r^n(x) = x + n = x$ in $\mathbb{Z}_n$, and $s^2(x) = -(-x) = x$. For the third relation, $(s r^k)(x) = s(x + k) = -x - k$, while $(r^{-k} s)(x) = r^{-k}(-x) = -x - k$; with $k = 1$ this is $sr = r^{-1}s$. For the product rule: if $i = 0$, then $r^a r^b s^j = r^{a + b} s^j$. If $i = 1$, then $r^a s r^b s^j = r^a r^{-b} s \, s^j = r^{a - b} s^{1 + j}$, using $s r^b = r^{-b} s$. In both cases the exponent of $r$ is $a + (-1)^i b$. Finally $s^{i + j}$ depends only on $i + j$ modulo 2, because $s^2 = 1$. $\blacksquare$

The relation $s r = r^{-1} s$ is the whole content of the group's multiplication: an $s$ can be moved past a power of $r$ from left to right at the cost of inverting the power. Combined with $r^n = 1$ and $s^2 = 1$ it reduces any word in $r$ and $s$ to the form $r^a$ or $r^a s$, and the script checks the product rule for all $4n^2$ products in $D_8$. For this reason $D_n$ is often described by the **presentation**

$$D_n = \langle\, r, s \mid r^n = s^2 = 1, \; s r s = r^{-1} \,\rangle,$$

meaning that $D_n$ is generated by $r$ and $s$ and that every relation between them follows from these three. Judson (2026, Theorem 5.2.3) describes $D_n$ by the same generators and relations.

### Worked products in the octagon's group

In $D_8$, with exponents of $r$ reduced modulo 8:

- $r^3 s \, r^5 s = r^3 r^{-5} s s = r^{-2} = r^6$.
- $s r^2 s = r^{-2} s s = r^6$. Flipping, rotating through 90 degrees and flipping back is a rotation through 90 degrees the other way.
- $r s r = r \, r^{-1} s = s$.
- $r^6 s \, r^3 s \, r = r^6 r^{-3} s s \, r = r^3 r = r^4$.
- $s r^3 s \, r^3 = r^{-3} r^3 = 1$, so $s r^3 s$ is the inverse of $r^3$, namely $r^5$.

Inverses follow the same pattern. A rotation $r^a$ has inverse $r^{-a} = r^{n - a}$. A reflection is its own inverse: $(r^a s)(r^a s) = r^{a - a} s^2 = 1$.

### $D_n$ is not abelian

**Proposition.** For $n \ge 3$, $rs \neq sr$; so $D_n$ is nonabelian.

*Proof.* $rs$ is the map $x \mapsto 1 - x$ and $sr = r^{-1} s$ is the map $x \mapsto -1 - x$. They differ at $x = 0$, since $1 \neq -1$ in $\mathbb{Z}_n$ when $n \ge 3$. $\blacksquare$

Geometrically, $rs$ and $sr$ are both reflections, but in different lines: $rs = r^1 s$ reflects in the line at angle $\pi/n$, and $sr = r^{n-1} s$ in the line at angle $-\pi/n$.

{{figure: rs-versus-sr.svg | An asymmetric marker on the octagon (left) moved by rs, which applies s and then r (middle), and by sr, which applies r and then s (right). Here r turns the plane through 45 degrees counterclockwise and s reflects it in the dotted horizontal line. The dashed outline is the original marker. The two results are mirror images of the marker in different lines, at 22.5 and -22.5 degrees, so rs and sr are different symmetries.}}

### The Cayley table

The product rule produces the whole Cayley table of $D_8$ at once. Its structure is visible when the rotations are listed first and the reflections second: a product of two rotations or of two reflections is a rotation, and a product of a rotation and a reflection, in either order, is a reflection. This is the product rule's statement that the exponent of $s$ adds modulo 2, and it says that the map sending rotations to $+1$ and reflections to $-1$ turns products into products, the first example in this unit of a [[group-homomorphisms|homomorphism]].

{{figure: cayley-d8.svg | The Cayley table of the dihedral group D_8 of the octagon, entry = row element times column element, with the column element applied first. Blue entries are rotations and orange entries reflections, shaded by the power of r. The four 8 x 8 blocks show that rotation times rotation and reflection times reflection are rotations, while mixed products are reflections. The upper left block is the addition table of Z_8 in disguise; the lower right block runs the other way, since (r^a s)(r^b s) = r^(a - b).}}

## Orders of elements

**Proposition.** In $D_n$ the rotation $r^k$ has order $n/\gcd(n, k)$, and every reflection has order 2.

*Proof.* Let $d = \gcd(n, k)$. For a positive integer $m$, $(r^k)^m = r^{km}$ is the identity exactly when $n$ divides $km$. Write $n = d n'$ and $k = d k'$, where $\gcd(n', k') = 1$. Then $n \mid km$ means $n' \mid k' m$, and since $n'$ and $k'$ are relatively prime this happens exactly when $n' \mid m$ (by the theorem in [[divisibility-and-the-euclidean-algorithm]] that $a \mid bc$ and $\gcd(a, b) = 1$ imply $a \mid c$). The smallest such positive $m$ is $n' = n/d$. For a reflection, $(r^a s)^2 = 1$ was shown above, and $r^a s \neq 1$, so its order is 2. $\blacksquare$

In particular $r$ itself has order $n$, and the rotations of order $n$ are the powers $r^k$ with $\gcd(k, n) = 1$, of which there are $\varphi(n)$, the number of [[units-and-zero-divisors-in-zn|units of $\mathbb{Z}_n$]]. For the octagon:

| Element | Order | How many |
|---|---|---|
| $1$ | 1 | 1 |
| $r^4$ (half turn) | 2 | 1 |
| $r^2$, $r^6$ (quarter turns) | 4 | 2 |
| $r$, $r^3$, $r^5$, $r^7$ | 8 | 4 |
| the eight reflections $r^a s$ | 2 | 8 |

So $D_8$ has nine elements of order 2 and no element of order 16. This settles a question raised in [[definition-of-a-group]]: $D_8$ and the additive group $\mathbb{Z}_{16}$ have the same order but are different groups, because $\mathbb{Z}_{16}$ has an element of order 16 (the class of 1) and an abelian table, and $D_8$ has neither.

## The mirror lines

Which reflections pass through vertices? The reflection $r^k s$ is $x \mapsto k - x$, and it fixes vertex $x$ exactly when $k - x = x$, that is, when

$$2x \equiv k \pmod n.$$

This is a linear congruence, and [[units-and-zero-divisors-in-zn|the theory of $ax = b$ in $\mathbb{Z}_n$]] counts its solutions: there are $\gcd(2, n)$ of them if $\gcd(2, n)$ divides $k$, and none otherwise.

- **$n$ odd.** Then $\gcd(2, n) = 1$, so 2 is a unit modulo $n$ and every reflection fixes exactly one vertex. Its mirror line runs from that vertex through the centre to the midpoint of the opposite side. In the heptagon, for example, $r s$ fixes vertex 4, since $2 \cdot 4 = 8 \equiv 1 \pmod 7$.
- **$n$ even.** Then $\gcd(2, n) = 2$. For even $k$ the reflection $r^k s$ fixes the two opposite vertices $k/2$ and $k/2 + n/2$; for odd $k$ it fixes no vertex, and its mirror line joins the midpoints of two opposite sides. So half of the $n$ reflections are of each kind.

{{figure: reflection-axes.svg | The mirror lines of the regular heptagon (left) and octagon (right), with vertices numbered counterclockwise from 0. The reflection r^k s is reflection in the line at angle 180k/n degrees. With n = 7 odd, each of the 7 lines passes through one vertex and the midpoint of the opposite side. With n = 8 even, the lines for even k pass through two opposite vertices (solid) and those for odd k through the midpoints of two opposite sides (dashed), four of each.}}

### Two reflections make a rotation

The product rule gives $(r^a s)(r^b s) = r^{a - b}$. The first factor reflects in the line at angle $\pi a/n$, the second in the line at angle $\pi b/n$, and the product rotates through $2\pi(a - b)/n$, which is twice the angle from the second mirror line to the first. This is the classical fact that reflecting in two lines through a point, one after the other, rotates about that point through twice the angle between the lines. In the octagon, $(r^3 s)(r s) = r^2$: the mirror lines at $67.5$ and $22.5$ degrees are 45 degrees apart, and the product is the quarter turn. In the other order, $(r s)(r^3 s) = r^{-2} = r^6$, the quarter turn the other way.

A consequence is that $D_n$ is generated by its reflections alone: $r = (rs)s$ is the product of two reflections, so every rotation is too.

## Matrices

Every symmetry is linear, so it has a matrix. The rotation $r$ and the reflection $s$ are

$$R = \begin{pmatrix} \cos \frac{2\pi}{n} & -\sin \frac{2\pi}{n} \\ \sin \frac{2\pi}{n} & \cos \frac{2\pi}{n} \end{pmatrix}, \qquad S = \begin{pmatrix} 1 & 0 \\ 0 & -1 \end{pmatrix},$$

and composing symmetries multiplies their matrices. The $2n$ matrices $R^a$ and $R^a S$ form a group of order $2n$ inside [[definition-of-a-group|$GL_2(\mathbb{R})$]], a copy of $D_n$. For the square, $n = 4$, the rotation matrix is $\begin{pmatrix} 0 & -1 \\ 1 & 0 \end{pmatrix}$, which is the matrix $A$ of [[definition-of-a-ring]], and $S$ is its matrix $B$. The calculation there that $AB \neq BA$ was a calculation in $D_4$: $AB = rs$ is the reflection in the line $y = x$ (at angle $\pi/4$), and $BA = sr = r^3 s$ is the reflection in the line $y = -x$.

## Symmetries as permutations of the vertices

The proof of the theorem identified each symmetry with the permutation of the vertex labels that it induces. Writing these permutations in the cycle notation of [[symmetric-groups]], where $(a \; b \; c)$ sends $a$ to $b$, $b$ to $c$ and $c$ to $a$, the octagon's group contains

| Symmetry | Map on labels | Permutation of the vertices |
|---|---|---|
| $r$ | $x \mapsto x + 1$ | $(0 \; 1 \; 2 \; 3 \; 4 \; 5 \; 6 \; 7)$ |
| $r^2$ | $x \mapsto x + 2$ | $(0 \; 2 \; 4 \; 6)(1 \; 3 \; 5 \; 7)$ |
| $r^4$ | $x \mapsto x + 4$ | $(0 \; 4)(1 \; 5)(2 \; 6)(3 \; 7)$ |
| $s$ | $x \mapsto -x$ | $(1 \; 7)(2 \; 6)(3 \; 5)$ |
| $rs$ | $x \mapsto 1 - x$ | $(0 \; 1)(2 \; 7)(3 \; 6)(4 \; 5)$ |
| $r^2 s$ | $x \mapsto 2 - x$ | $(0 \; 2)(3 \; 7)(4 \; 6)$ |

The reflections through vertices ($s$ and $r^2 s$) fix two labels and swap the other six in pairs; those through side midpoints ($rs$) fix none. Only 16 of the $8! = 40{,}320$ permutations of eight labels arise, since a symmetry must preserve adjacency. The assignment of a permutation to each symmetry respects composition and sends different symmetries to different permutations, so $D_n$ appears as a group of permutations of $n$ objects. Maps of this kind are [[group-homomorphisms|homomorphisms]], and [[cayleys-theorem|Cayley's theorem]] shows that every group can be realized as a group of permutations in a similar way.

## Rotations alone, and other figures

The $n$ rotations $1, r, \ldots, r^{n-1}$ form a group by themselves: products and inverses of rotations are rotations. It is a group inside $D_n$ of half its size, all of whose elements are powers of the single element $r$, a **cyclic** group; groups inside groups are the subject of [[subgroups-and-cyclic-groups]]. It is the full symmetry group of a figure that can be turned but not flipped, such as a pinwheel with $n$ identical bent blades.

Polygons and pinwheels exhaust the possibilities: every finite group of symmetries of a figure in the plane is either a group of $n$ rotations or a dihedral group $D_n$ (Judson, 2026, Theorem 12.2.4), and Judson's historical note credits Leonardo da Vinci as probably the first to know all of these groups. Snowflakes, starfish and the floor plans of many buildings have dihedral symmetry. A figure in three dimensions can have more varied symmetry; the rotations of a cube, for example, form a group of order 24 (Judson, 2026, Proposition 5.2.8), and its layers, when they can be turned separately, generate the far larger [[rubiks-cube-group|Rubik's cube group]].

## Where it leads

- The first theorems about groups, including the facts about orders used informally here, are in [[basic-properties-of-groups]].
- The rotations form a cyclic subgroup of $D_n$, and the reflections each generate a subgroup of order 2; subgroups and cyclic groups are in [[subgroups-and-cyclic-groups]].
- The rotation/reflection sign and the vertex permutations are homomorphisms ([[group-homomorphisms]]).
- Permutations and their cycle notation are developed in [[symmetric-groups]], and every group is a permutation group by [[cayleys-theorem]].
- The rotations of $D_n$ make up half of the group, and the two halves, rotations and reflections, are the cosets of the rotation subgroup in [[lagranges-theorem]].

## References

- Hungerford, T. W. (2014). *Abstract Algebra: An Introduction* (3rd ed.), §7.1. Brooks/Cole, Cengage Learning. The course text: the group of symmetries of the square as a first nonabelian group, and the dihedral group $D_n$ of a regular polygon with $n$ sides.
- Judson, T. W. (2026). *Abstract Algebra: Theory and Applications* (annual edition, August 2026). Free online at judsonbooks.org. §5.2 (the dihedral groups: Theorem 5.2.2, $D_n$ has order $2n$; Theorem 5.2.3, $D_n$ consists of products of $r$ of order $n$ and $s$ of order 2 with $srs = r^{-1}$; Proposition 5.2.8, the rigid motions of a cube); §12.2 (isometries of the plane: Lemma 12.2.2, an isometry fixing the origin is linear; Theorem 12.2.4, the only finite symmetry groups in the plane are the cyclic and dihedral groups; §12.2.2, historical note on Leonardo da Vinci).
