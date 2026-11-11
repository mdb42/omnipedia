"""Plain-Python polynomial arithmetic for the Polynomial Arithmetic unit of the MTH 532 notes.

Shared by polynomial-rings.py, polynomial-division-algorithm.py and irreducible-polynomials.py.
No third-party packages, no randomness.

A polynomial is a tuple of coefficients from the constant term up, with no trailing zeros, so
(-2, -2, -1, 1, 1) is x^4 + x^3 - x^2 - 2x - 2 and () is the zero polynomial. Every function
takes a coefficient ring object:

    QQ      the rationals (coefficients are fractions.Fraction)
    ZZ      the integers (division only by units +-1)
    Zmod(n) the integers modulo n (coefficients 0..n-1)
"""
from fractions import Fraction
from itertools import product


class _Q:
    name = 'Q'

    def norm(self, a):
        return Fraction(a)

    def inv(self, a):
        if a == 0:
            raise ZeroDivisionError('0 has no inverse')
        return 1 / Fraction(a)

    def elements(self):
        raise ValueError('Q is infinite')


class _Z:
    name = 'Z'

    def norm(self, a):
        if Fraction(a).denominator != 1:
            raise ValueError(f'{a} is not an integer')
        return int(a)

    def inv(self, a):
        if a in (1, -1):
            return a
        raise ZeroDivisionError(f'{a} is not a unit of Z')

    def elements(self):
        raise ValueError('Z is infinite')


class Zmod:
    def __init__(self, n):
        self.n = n
        self.name = f'Z_{n}'

    def norm(self, a):
        a = Fraction(a)
        if a.denominator != 1:  # a rational number p/q maps to p * q^{-1} when q is a unit
            return (a.numerator * pow(a.denominator, -1, self.n)) % self.n
        return int(a) % self.n

    def inv(self, a):
        try:
            return pow(a % self.n, -1, self.n)
        except ValueError:
            raise ZeroDivisionError(f'{a} is not a unit of Z_{self.n}')

    def elements(self):
        return range(self.n)


QQ, ZZ = _Q(), _Z()


def P(K, coeffs):
    """Polynomial from coefficients listed constant term first, reduced into K and trimmed."""
    c = [K.norm(a) for a in coeffs]
    while c and c[-1] == 0:
        c.pop()
    return tuple(c)


def deg(f):
    """Degree; None for the zero polynomial (which has no degree)."""
    return len(f) - 1 if f else None


def lc(f):
    return f[-1]


def add(K, f, g):
    n = max(len(f), len(g))
    return P(K, [(f[i] if i < len(f) else 0) + (g[i] if i < len(g) else 0) for i in range(n)])


def neg(K, f):
    return P(K, [-a for a in f])


def sub(K, f, g):
    return add(K, f, neg(K, g))


def scal(K, c, f):
    return P(K, [c * a for a in f])


def mul(K, f, g):
    if not f or not g:
        return ()
    out = [0] * (len(f) + len(g) - 1)
    for i, a in enumerate(f):
        for j, b in enumerate(g):
            out[i + j] += a * b
    return P(K, out)


def power(K, f, k):
    out = P(K, [1])
    for _ in range(k):
        out = mul(K, out, f)
    return out


def ev(K, f, c):
    """Value f(c), by Horner's rule."""
    v = 0
    for a in reversed(f):
        v = v * c + a
    return K.norm(v)


def divmod_poly(K, f, g, trace=None):
    """Quotient and remainder of f by g; the leading coefficient of g must be a unit of K.

    If trace is a list, each step of long division is appended as (term_coeff, term_deg, remainder).
    """
    if not g:
        raise ZeroDivisionError('division by the zero polynomial')
    u = K.inv(lc(g))
    q, r = (), f
    while r and deg(r) >= deg(g):
        c, e = K.norm(lc(r) * u), deg(r) - deg(g)
        term = P(K, [0] * e + [c])
        q = add(K, q, term)
        r = sub(K, r, mul(K, term, g))
        if trace is not None:
            trace.append((c, e, r))
    return q, r


def monic(K, f):
    return scal(K, K.inv(lc(f)), f)


def euclid(K, a, b):
    """Rows (r_i, s_i, t_i, q_i) of the extended Euclidean algorithm, r_i = a s_i + b t_i."""
    rows = [[a, P(K, [1]), (), None], [b, (), P(K, [1]), None]]
    while rows[-1][0]:
        r0, s0, t0, _ = rows[-2]
        r1, s1, t1, _ = rows[-1]
        q, r = divmod_poly(K, r0, r1)
        rows[-1][3] = q
        rows.append([r, sub(K, s0, mul(K, q, s1)), sub(K, t0, mul(K, q, t1)), None])
    return rows


def gcd(K, a, b):
    """Monic greatest common divisor, with Bezout coefficients: (d, u, v), d = a u + b v."""
    rows = euclid(K, a, b)
    r, s, t, _ = rows[-2]
    c = K.inv(lc(r))
    return scal(K, c, r), scal(K, c, s), scal(K, c, t)


def all_monic(K, n):
    """All monic polynomials of degree n over a finite K."""
    for tail in product(K.elements(), repeat=n):
        yield P(K, list(tail) + [1])


def roots(K, f):
    return [c for c in K.elements() if ev(K, f, c) == 0]


def is_irreducible_fp(K, f):
    """Irreducibility over a finite field by trial division by every monic polynomial of degree
    1..deg(f)//2 (a reducible f has a factor of degree at most deg(f)/2)."""
    if deg(f) is None or deg(f) < 1:
        return False
    for d in range(1, deg(f) // 2 + 1):
        for g in all_monic(K, d):
            if not divmod_poly(K, f, g)[1]:
                return False
    return True


def factor_fp(K, f):
    """Monic irreducible factors of f over a finite field with multiplicity, by trial division."""
    out, f = [], monic(K, f)
    d = 1
    while deg(f) > 0:
        if d > deg(f) // 2:
            out.append(f)
            break
        found = False
        for g in all_monic(K, d):
            q, r = divmod_poly(K, f, g)
            if not r:
                out.append(g)
                f, found = q, True
                break
        if not found:
            d += 1
    return out


def fmt(f, var='x'):
    """LaTeX-style string, highest power first: x^4 + x^3 - x^2 - 2x - 2."""
    if not f:
        return '0'
    parts = []
    for e in range(len(f) - 1, -1, -1):
        a = f[e]
        if a == 0:
            continue
        a = Fraction(a)
        sign = '-' if a < 0 else '+'
        m = abs(a)
        if m.denominator != 1:
            ms = f'({m.numerator}/{m.denominator})'
        else:
            ms = str(m.numerator)
        if e == 0:
            body = ms
        else:
            xs = var if e == 1 else f'{var}^{e}'
            body = xs if m == 1 else ms + xs
        parts.append((sign, body))
    s = ('-' if parts[0][0] == '-' else '') + parts[0][1]
    for sign, body in parts[1:]:
        s += f' {sign} {body}'
    return s
