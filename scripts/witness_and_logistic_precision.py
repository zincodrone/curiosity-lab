"""Two checks. CC0. Requires NumPy. Prints results; writes no files.

1. Integer-only recount of ChatGPT's five-state word probabilities.
2. The logistic map 4x(1-x) as an exact finite graph at many precisions:
   binary floats with p significant bits and smallest normal exponent -14.
"""
from itertools import product
import math
import numpy as np

# Part 1. Count weighted hidden paths with integers, backward from the last letter.
C = [[15, 45, 60, 52, 53], [45, 90, 45, 8, 37], [30, 30, 60, 60, 45],
     [75, 15, 15, 60, 60], [60, 45, 45, 45, 30]]
LABEL = [0, 0, 0, 1, 1]
assert all(sum(r) == 225 for r in C) and all(sum(c) == 225 for c in zip(*C))


def weight(word):
    """Probability of the word times 5 * 225**(len - 1), as an integer."""
    v = [1 if s == word[-1] else 0 for s in LABEL]
    for y in reversed(word[:-1]):
        v = [sum(C[i][j] * v[j] for j in range(5)) if LABEL[i] == y else 0 for i in range(5)]
    return sum(v)


for n in range(2, 6):
    bad = [w for w in product((0, 1), repeat=n) if weight(w) != weight(w[::-1])]
    print(f"length {n}: asymmetric words {[''.join(map(str, w)) for w in bad]}")
a, b, den = weight((0, 0, 0, 1, 0)), weight((0, 1, 0, 0, 0)), 5 * 225**4
print(f"P(00010) - P(01000) = {a - b}/{den} =", f"8/{8 * den / (a - b):.0f}")


# Part 2.
def rounder(p):
    def r(x):
        m, e = np.frexp(x)                       # x = m * 2**e, 0.5 <= m < 1
        q = np.maximum(e, -13) - p               # exponent of the last kept bit
        return np.ldexp(np.rint(np.ldexp(x, -q)), q)   # ties to even
    return r


def states(p):
    """All nonnegative representable values up to 1, in increasing order."""
    low = np.arange(2 ** (p - 1)) * 2.0 ** (-13 - p)
    parts = [low] + [(2 ** (p - 1) + np.arange(2 ** (p - 1))) * 2.0 ** (e - p + 1) for e in range(-14, 0)]
    return np.concatenate(parts + [[1.0]])


def graph(p, staged):
    x, r = states(p), rounder(p)
    y = r(4 * x * r(1 - x)) if staged else r(4 * x * (1 - x))
    nxt = np.searchsorted(x, y)
    assert np.array_equal(x[nxt], y)
    far = nxt.copy()
    for _ in range(24):                          # follow 2**24 steps by doubling
        far = far[far]
    cyc = np.unique(far)
    assert np.array_equal(np.sort(nxt[cyc]), cyc)
    owner, left, lengths = {}, set(cyc.tolist()), []
    while left:
        s = left.pop()
        members, t = [s], int(nxt[s])
        while t != s:
            members.append(t)
            left.discard(t)
            t = int(nxt[t])
        for t in members:
            owner[t] = len(members)
        lengths.append(len(members))
    seeds = np.random.default_rng(311233).random(20000)
    ends = far[np.searchsorted(x, r(seeds))]
    zero = float(np.mean(ends == 0))
    mean = float(np.mean([owner[int(t)] for t in ends if t != 0] or [0]))
    return len(x), sorted(lengths, reverse=True), zero, mean


print("p  states   rule    cycle lengths (longest five)      share of random starts reaching 0   mean cycle otherwise")
for p in range(8, 19):
    for staged in (False, True):
        n, lengths, zero, mean = graph(p, staged)
        print(f"{p:2d} {n:8d} {'staged' if staged else 'once  '} {str(lengths[:5]):34s} {zero:.4f}  {mean:.1f}")
print("random-map guess for 4x(1-x): longest cycles of order 2**(p/2):", [round(2 ** (p / 2)) for p in range(8, 19)])
