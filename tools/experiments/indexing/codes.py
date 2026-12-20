"""Integer codes used in /library/index-compression (pure functions, no data).

Variable byte follows Manning, Raghavan and Schuetze (2008, fig. 5.8): 7 data bits per byte,
high bit set to 1 on the LAST byte of a number. Gamma follows their section 5.3.2: unary
length (that many 1s, then a 0) followed by the offset (binary without its leading 1).
"""


def gaps(postings):
    out, prev = [], 0
    for d in postings:
        out.append(d - prev)
        prev = d
    return out


def ungaps(gs):
    out, s = [], 0
    for g in gs:
        s += g
        out.append(s)
    return out


def vb_encode_number(n):
    groups = []
    while True:
        groups.insert(0, n % 128)
        if n < 128:
            break
        n //= 128
    groups[-1] += 128
    return groups


def vb_encode(numbers):
    out = []
    for n in numbers:
        out.extend(vb_encode_number(n))
    return out


def vb_decode(bytestream):
    numbers, n = [], 0
    for b in bytestream:
        if b < 128:
            n = 128 * n + b
        else:
            numbers.append(128 * n + (b - 128))
            n = 0
    return numbers


def gamma_encode_number(g):
    assert g >= 1
    offset = bin(g)[3:]
    return "1" * len(offset) + "0" + offset


def gamma_encode(numbers):
    return "".join(gamma_encode_number(g) for g in numbers)


def gamma_decode(bits):
    numbers, i = [], 0
    while i < len(bits):
        length = 0
        while bits[i] == "1":
            length += 1
            i += 1
        i += 1  # the 0
        numbers.append(int("1" + bits[i:i + length], 2))
        i += length
    return numbers


def gamma_bits(g):
    return 2 * (g.bit_length() - 1) + 1


def vb_bytes(g):
    n = 1
    while g >= 128:
        g //= 128
        n += 1
    return n


def delta_bits(g):
    """Elias delta: gamma code of the length (bit_length), then the offset."""
    L = g.bit_length()
    return gamma_bits(L) + L - 1


if __name__ == "__main__":
    import random
    rng = random.Random(1)
    for _ in range(2000):
        xs = sorted(rng.sample(range(1, 10 ** 6), rng.randint(1, 50)))
        gs = gaps(xs)
        assert ungaps(gs) == xs
        assert vb_decode(vb_encode(gs)) == gs
        assert gamma_decode(gamma_encode(gs)) == gs
        assert all(len(gamma_encode_number(g)) == gamma_bits(g) for g in gs)
        assert all(len(vb_encode_number(g)) == vb_bytes(g) for g in gs)
    # textbook table 5.4 and 5.5 examples
    assert vb_encode_number(824) == [0b00000110, 0b10111000]
    assert vb_encode_number(214577) == [0b00001101, 0b00001100, 0b10110001]
    assert gamma_encode_number(13) == "1110101"
    assert gamma_encode_number(1025) == "111111111100000000001"
    print("codes ok")
