"""Hand-built CPPNs: images from coordinate functions, and one CPPN read as a substrate.

Article: cppns-and-hyperneat.

Part 1. Images. A compositional pattern-producing network (Stanley, 2007) is a network
whose nodes may use different activation functions, queried once per point of a
coordinate grid. Five small CPPNs, written by hand (not evolved), are rendered at
96 x 96 pixels over x, y in [-1, 1] and saved as 8-bit grayscale PNGs in out/ (the
output in [-1, 1] maps linearly to grey levels 0..255). For each image the script
prints the CPPN as a formula, and checks the regularity it should have:
  mirror error   max |f(x, y) - f(-x, y)| over the grid (0 means exact left-right symmetry)
  period error   max |f(x, y) - f(x + p, y)| over the grid points where x + p is also
                 on the grid, for the stated period p (0 means exact repetition along x)

Part 2. Substrates (Stanley, D'Ambrosio and Gauci, 2009; Gauci and Stanley, 2007). A
connective CPPN takes the coordinates of two nodes and returns the weight of the
connection between them. Here the substrate is a one-dimensional "retina" of n input
nodes at x1 in [-1, 1] above a row of n output nodes at x2 in [-1, 1], and the CPPN is

    w(x1, x2) = 1.4 * gauss(2.5 (x1 - x2)) - 0.4,   gauss(z) = exp(-z^2)

(local excitation, weak inhibition elsewhere). Following Gauci and Stanley (2007), an
output of magnitude <= 0.2 is not expressed, and larger magnitudes are rescaled from
(0.2, 1] to (0, 3] keeping the sign. The same CPPN is queried for n = 5, 9, 17, 33 and
65 (nested grids: every coordinate of a coarser grid is also on every finer one). The
script prints the 5 x 5 weight matrix, connection counts at each resolution, the weight
between the same two coordinates at every resolution, and a scaling test: a large
object on [-0.75, -0.25] and a small object a third as wide centred at 0.5 are placed
on the retina, the input activation is scaled by 8 / (n - 1) so the total input does
not grow with resolution (Gauci and Stanley scaled input activation for the same
reason), and the output node with the highest activation is reported. The task, as in their visual discrimination experiment, is
to pick the centre of the larger object. Deterministic: no random numbers are used.

Run:  python tools/experiments/evolution/cppn_patterns.py
"""
import os
import struct
import zlib

import numpy as np

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")


def gauss(z):
    return np.exp(-z * z)


def sigmoid(z):
    return 2.0 / (1.0 + np.exp(-z)) - 1.0  # signed sigmoid, range (-1, 1)


def write_png(path, img):
    """Write a 2-D array of values in [-1, 1] as an 8-bit grayscale PNG (stdlib only)."""
    g = np.clip(np.round((img + 1.0) * 127.5), 0, 255).astype(np.uint8)
    h, w = g.shape
    raw = b"".join(b"\x00" + g[r].tobytes() for r in range(h))

    def chunk(tag, data):
        c = struct.pack(">I", len(data)) + tag + data
        return c + struct.pack(">I", zlib.crc32(tag + data) & 0xFFFFFFFF)

    png = b"\x89PNG\r\n\x1a\n"
    png += chunk(b"IHDR", struct.pack(">IIBBBBB", w, h, 8, 0, 0, 0, 0))
    png += chunk(b"IDAT", zlib.compress(raw, 9))
    png += chunk(b"IEND", b"")
    with open(path, "wb") as f:
        f.write(png)


# ---------------------------------------------------------------- part 1: images
RES = 96
xs = np.linspace(-1.0, 1.0, RES)
X, Y = np.meshgrid(xs, -xs)  # row 0 is the top of the image (y = +1)
D = np.sqrt(X * X + Y * Y)

# Each entry: file name, formula, function of (x, y, d), period along x to check (or None)
CPPNS = [
    ("cppn_symmetry.png",
     "sigmoid(3 gauss(2.5 x) + 2 y - 1)",
     lambda x, y, d: sigmoid(3 * gauss(2.5 * x) + 2 * y - 1), None),
    ("cppn_repetition.png",
     "sin(4 pi x) * gauss(2 y)",
     lambda x, y, d: np.sin(4 * np.pi * x) * gauss(2 * y), 0.5),
    ("cppn_symmetry_into_repetition.png",
     "sin(6 pi |x|) * sigmoid(4 y)",
     lambda x, y, d: np.sin(6 * np.pi * np.abs(x)) * sigmoid(4 * y), None),
    ("cppn_repetition_with_variation.png",
     "sin(4 pi x) * gauss(2 y - x)",
     lambda x, y, d: np.sin(4 * np.pi * x) * gauss(2 * y - x), 0.5),
    ("cppn_radial.png",
     "sin(5 pi d) * gauss(1.5 d)",
     lambda x, y, d: np.sin(5 * np.pi * d) * gauss(1.5 * d), None),
]


def mirror_error(img):
    return float(np.max(np.abs(img - img[:, ::-1])))


def period_error(f, p):
    # compare f(x, y) with f(x + p, y) on the same y rows, at exact coordinates
    xa = xs[xs + p <= 1.0 + 1e-12]
    XA, YA = np.meshgrid(xa, -xs)
    a = f(XA, YA, np.sqrt(XA ** 2 + YA ** 2))
    b = f(XA + p, YA, np.sqrt((XA + p) ** 2 + YA ** 2))
    return float(np.max(np.abs(a - b)))


def part1():
    os.makedirs(OUT, exist_ok=True)
    print("Part 1. Hand-built CPPNs rendered at %d x %d, x and y in [-1, 1]" % (RES, RES))
    print("%-36s %-48s %8s %8s %8s" % ("file", "CPPN", "mirror", "period", "range"))
    for name, formula, f, p in CPPNS:
        img = f(X, Y, D)
        write_png(os.path.join(OUT, name), img)
        per = "%.3f" % period_error(f, p) if p else "-"
        rng = "%.2f..%.2f" % (img.min(), img.max())
        print("%-36s %-48s %8.3f %8s %8s" % (name, formula, mirror_error(img), per, rng))
    # the variation in pattern 4: each bright bump is a copy of the same motif, shifted
    # vertically by an amount that depends on x. Report the y of the brightest pixel in
    # the pixel column nearest each crest of sin(4 pi x) (x = -0.875, -0.375, 0.125, 0.625).
    img = CPPNS[3][2](X, Y, D)
    ys = []
    for x0 in (-0.875, -0.375, 0.125, 0.625):
        col = int(np.argmin(np.abs(xs - x0)))
        ys.append((xs[col], -xs[int(np.argmax(img[:, col]))]))
    print("repetition with variation: (x, y) of the brightest pixel in the column of each crest:",
          ", ".join("(%.3f, %.3f)" % v for v in ys))
    print("PNG files written to", OUT)


# ---------------------------------------------------------------- part 2: substrates
def connective_cppn(x1, x2):
    return 1.4 * gauss(2.5 * (x1 - x2)) - 0.4


def express(raw, wmin=0.2, wmax=3.0):
    """HyperNEAT convention of Gauci and Stanley (2007): |w| <= wmin is not expressed;
    larger magnitudes are rescaled from (wmin, 1] to (0, wmax], keeping the sign."""
    mag = np.abs(raw)
    out = np.where(mag > wmin, np.sign(raw) * (mag - wmin) / (1.0 - wmin) * wmax, 0.0)
    return out


def substrate(n):
    coords = np.linspace(-1.0, 1.0, n)
    raw = connective_cppn(coords[:, None], coords[None, :])  # rows: input x1, cols: output x2
    return coords, raw, express(raw)


def scene(coords, n):
    """Large object on [-0.75, -0.25] (centre -0.5), small object on [0.4167, 0.5833]
    (centre 0.5, a third of the width). Input activation is scaled by 8 / (n - 1), so
    that the total input stays comparable as the resolution grows (n = 9 has scale 1)."""
    a = np.zeros(n)
    a[np.abs(coords - (-0.5)) <= 0.25 + 1e-9] = 1.0
    a[np.abs(coords - 0.5) <= 0.25 / 3 + 1e-9] = 1.0
    return a * 8.0 / (n - 1)


def part2():
    print()
    print("Part 2. One connective CPPN, w(x1, x2) = 1.4 gauss(2.5 (x1 - x2)) - 0.4,")
    print("queried on 1-D substrates of n inputs and n outputs (threshold 0.2, max weight 3)")
    coords, raw, w = substrate(5)
    print("n = 5, coordinates", ", ".join("%.1f" % c for c in coords))
    print("raw CPPN output (row = input x1, column = output x2):")
    for r in raw:
        print("   " + " ".join("%7.3f" % v for v in r))
    print("expressed weights:")
    for r in w:
        print("   " + " ".join("%7.3f" % v for v in r))
    print()
    print("%5s %10s %10s %9s %10s %13s %13s %10s %10s %10s" % (
        "n", "potential", "expressed", "positive", "w(0 -> 0)", "w(-0.5 -> 0)",
        "2-D potential", "winner x2", "out(-0.5)", "out(0.5)"))
    # grids with n = 2^k + 1 points are nested, so every coordinate of a coarse grid
    # (including 0 and -0.5) is also a coordinate of every finer one
    for n in (5, 9, 17, 33, 65):
        coords, raw, w = substrate(n)
        expressed = int(np.count_nonzero(w))
        positive = int(np.count_nonzero(w > 0))
        i0 = int(np.argmin(np.abs(coords - 0.0)))
        im = int(np.argmin(np.abs(coords - (-0.5))))
        same0 = "%.4f" % w[i0, i0]
        samem = "%.4f" % w[im, i0]
        a = scene(coords, n)
        out = a @ w
        win = coords[int(np.argmax(out))]
        o_big = out[int(np.argmin(np.abs(coords + 0.5)))]
        o_small = out[int(np.argmin(np.abs(coords - 0.5)))]
        print("%5d %10d %10d %9d %10s %13s %13d %10.3f %10.3f %10.3f" % (
            n, n * n, expressed, positive, same0, samem, n ** 4, win, o_big, o_small))
    print("(2-D potential: connections between two n x n sheets, n^4; 'winner x2' is the")
    print(" coordinate of the most active output; out(-0.5) and out(0.5) are the activations of")
    print(" the outputs at the two object centres; the large object is centred at -0.5, the")
    print(" small one at 0.5. At n = 5 the small object covers only the node at 0.5 and the")
    print(" large one only the node at -0.5, so the two are the same size on that grid.)")
    print("Two-sheet connection counts for the resolutions of Gauci and Stanley (2007):",
          ", ".join("%d x %d: %d" % (n, n, n ** 4) for n in (11, 33, 55)))


if __name__ == "__main__":
    part1()
    part2()
