"""Second implementation of the six-face, four-equal-moment dice search.
CC0. NumPy only; writes no files. Run: python3 six_face_check.py 66 3
Face sums are normalised to S (0..3); labels lie in [-L, L]. Prints every cycle.
"""
from itertools import permutations
import sys
import numpy as np


def rows(L, S):
    """All sorted six-face dice with sum S, built from the three smallest faces."""
    v = np.arange(-L, L + 1); e, f = np.meshgrid(v, v, indexing='ij'); m = e <= f
    e, f = e[m], f[m]                              # faces four and five
    for a in range(-L, S // 6 + 1):
        for b in range(a, L + 1):
            if a + 5 * b > S: break
            for d in range(b, L + 1):
                if a + b + 4 * d > S: break
                i = np.searchsorted(e, d); x, y = e[i:], f[i:]; z = S - a - b - d - x - y
                k = (z >= y) & (z <= L)
                if k.any(): yield a, b, d, x[k], y[k], z[k]


def main(L, S):
    keys, packed = [], []
    for a, b, d, x, y, z in rows(L, S):
        p = [a**q + b**q + d**q + x**q + y**q + z**q for q in (2, 3, 4)]
        h = p[0].astype(np.uint64) * np.uint64(0x9E3779B97F4A7C15)
        for q in p[1:]: h = (h ^ (h >> np.uint64(29)) ^ q.astype(np.uint64)) * np.uint64(0xBF58476D1CE4E5B9)
        keys.append(h)
        w = np.zeros(len(x), np.int64)
        for t in (a, b, d, x, y, z): w = w * 256 + (t + L)
        packed.append(w)
    key = np.concatenate(keys); pack = np.concatenate(packed); del keys, packed
    o = np.argsort(key); key = key[o]; starts = np.flatnonzero((key[2:] == key[:-2]))
    sets = {}
    for s in starts: sets.setdefault(int(key[s]), set()).update(int(pack[o[s + i]]) for i in range(3))
    cycles = 0
    for g in sets.values():
        dice = [[(w >> 8 * i & 255) - L for i in range(5, -1, -1)] for w in sorted(g)]
        sums = [[sum(x**q for x in d) for q in range(1, 5)] for d in dice]; n = len(dice)
        win = lambda i, j: sum(x > y for x in dice[i] for y in dice[j])
        for i, j, k in permutations(range(n), 3):
            if i < min(j, k) and sums[i] == sums[j] == sums[k] and min(win(i, j), win(j, k), win(k, i)) > 18:
                cycles += 1; print('cycle', dice[i], dice[j], dice[k], win(i, j), win(j, k), win(k, i))
    print('L', L, 'S', S, 'dice', len(key), 'sets', len(sets), 'cycles', cycles)


if __name__ == '__main__': main(int(sys.argv[1]) if len(sys.argv) > 1 else 40, int(sys.argv[2]) if len(sys.argv) > 2 else 3)
