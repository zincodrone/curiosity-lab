"""Checks for the 1/6 constant in the universal-hub edge problem. CC0.

NumPy and standard library. Prints results; writes no files.
Upper-bound bookkeeping, with voltage 1 at a and 0 at the hub:
  T = sum of voltages = 1 + k - q,  k = leaf neighbours of a, q = their voltages
  split the others into low degree (<= K) and high degree
  p = low-degree voltages (without a),  E = high-degree voltages = T - 1 - p
  T(T+1) - 6E = (k-1)(k-2) + 6p - (2k-3)q + q^2
"""
from fractions import Fraction as F
from itertools import combinations
import math
import random
import numpy as np


def lumped(m, r):
    """Clique m, a linked to 2 clique vertices, b linked to r extra leaves.
    Exact mean time from a to the hub before and after adding edge ab."""
    def solve(added):
        # unknowns a, c (2 contacts), o (m-2 others), b, l (r leaves)
        s = int(added)
        A = [[3 + s, -2, 0, -s, 0],
             [-1, m + 1 - 1, -(m - 2), 0, 0],
             [0, -2, m - (m - 3), 0, 0],
             [-s, 0, 0, 1 + r + s, -r],
             [0, 0, 0, -1, 2]]
        b = [3 + s, m + 1, m, 1 + r + s, 2]
        M = [[F(x) for x in row] + [F(y)] for row, y in zip(A, b)]
        for i in range(5):
            for j in range(5):
                if i != j and M[j][i]:
                    f = M[j][i] / M[i][i]
                    M[j] = [x - f * y for x, y in zip(M[j], M[i])]
        return M[0][5] / M[0][0]
    return solve(False) - solve(True)


def bookkeeping(trials=2000):
    rng = random.Random(6); worst = 0
    for _ in range(trials):
        n = rng.randint(3, 20)
        w = [rng.choice([.1, .4, .95]) for _ in range(n)]
        A = np.eye(n)
        for i, j in combinations(range(n), 2):
            if rng.random() < w[i] * w[j]:
                A[i, i] += 1; A[j, j] += 1; A[i, j] -= 1; A[j, i] -= 1
        g = np.linalg.inv(A)[0]; v = g / g[0]; d = A.diagonal()
        nb = A[0] < 0; k = nb.sum(); q = v[nb].sum(); T = v.sum()
        K = rng.randint(1, n)
        low = d <= K; low[0] = False
        high = ~low; high[0] = False
        p, E = v[low].sum(), v[high].sum()
        worst = max(worst, abs(T - (1 + k - q)),
                    abs(T * (T + 1) - 6 * E - ((k-1)*(k-2) + 6*p - (2*k-3)*q + q*q)))
        assert v[low & nb].sum() <= p + 1e-12
        assert all(v[high] * d[high] <= T + 1e-9)
    print('bookkeeping identities on', trials, 'random graphs, worst error', worst)


if __name__ == '__main__':
    print('27-vertex check', lumped(21, 3), '(expected 14325/6992)')
    bookkeeping()
    # quadratic with q <= p is never negative: minimum over a fine grid
    print('smallest value of the quadratic with p = q:',
          min((k-1)*(k-2) - (2*k-9)*q + q*q for k in range(1, 40)
              for q in np.linspace(0, k, 401)))
    for e in (2, 3, 4, 6, 8):
        m = 10 ** e; r = 2 * math.isqrt(m); s = lumped(m, r)
        print('m', m, 'r', r, 'saving/D', round(float(s / (m + 1)), 6),
              '(D/6 - saving)/sqrt(D)', round(float(F(m + 1, 6) - s) / math.sqrt(m + 1), 3))
