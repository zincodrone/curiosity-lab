"""SIS infection (R = 2, recovery rate 1): rare importation, and two towns that mix a little.
CC0. NumPy and SciPy; writes no files.
"""
from fractions import Fraction as F
import numpy as np
from scipy.sparse import lil_matrix
from scipy.sparse.linalg import spsolve


def t_one(n, R=2):
    """Exact mean extinction time from one case, and the occupancy of each state on the way."""
    w = [F(1)]
    for i in range(1, n): w.append(w[-1] * F(R) * i * (1 - F(i, n)) / (i + 1))   # mean time in state i+1 over time in state 1
    return sum(w), w


def stationary(n, e, R=2):
    """Outside infections reach each healthy person at rate e/n (total e when nobody is infected)."""
    w = [1.]
    for i in range(n): w.append(w[-1] * (R * i * (1 - i/n) + e * (1 - i/n)) / (i + 1))
    w = np.array(w); return w / w.sum()


def qsd(n, R=2):
    i = np.arange(1, n + 1.); A = np.diag(-R*i*(1-i/n) - i) + np.diag((R*i*(1-i/n))[:-1], 1) + np.diag(i[1:], -1)
    v = np.full(n, 1. / n)
    for _ in range(60): v = np.linalg.solve(-A.T, v); v /= v.sum()
    return v


def towns(n, m, R=2):
    """Mean time until both towns are clear; a share m of each person's contacts is in the other town. Starts: both half infected, one half infected, one case."""
    N = n + 1; A = lil_matrix((N*N, N*N)); b = -np.ones(N*N); A[0, 0] = 1; b[0] = 0
    for i in range(N):
        for j in range(N):
            s = i*N + j
            if s == 0: continue
            r = [(R*(1-i/n)*((1-m)*i + m*j), s+N), (R*(1-j/n)*((1-m)*j + m*i), s+1), (i, s-N), (j, s-1)]
            for x, k in r:
                if x > 0: A[s, k] = x; A[s, s] -= x
    t = spsolve(A.tocsr(), b); return t[n//2*N + n//2], t[n//2*N], t[1]


if __name__ == '__main__':
    print('N, T1, T from QSD, ratio, state-1 shares (rare importation, QSD), total variation, means')
    for n in (10, 20, 40, 60, 80):
        T, w = t_one(n); q = qsd(n); p = np.array([float(x / T) for x in w])
        print(n, round(float(T), 3), round(1/q[0], 3), round(1/q[0]/float(T), 4), '%.3g %.3g' % (p[0], q[0]), round(abs(p-q).sum()/2, 4), round(p @ np.arange(1, n+1), 3), round(q @ np.arange(1, n+1), 3))
    print('N=20: importation e, share of time clear, prediction 1/(1+e T1), mean infected while present')
    T = float(t_one(20)[0])
    for e in (.001, .01, 1/T, .1, 1): p = stationary(20, e); print(round(e, 4), round(p[0], 4), round(1/(1+e*T), 4), round(p[1:] @ np.arange(1, 21) / (1-p[0]), 3))
    print('size at which the infection is present half the time, importation c per head')
    for c in (1e-2, 1e-3, 1e-4, 1e-5, 1e-6, 1e-7): print(c, next(n for n in range(2, 400) if stationary(n, c*n)[0] < .5))
    rng = np.random.default_rng(3); e = .03; n = 20; K = 400; i = np.full(K, 0); t = np.zeros(K); z = np.zeros(K); END = 3000.
    while (t < END).any():
        up = (2*i + e)*(1 - i/n); tot = up + i; d = np.minimum(rng.exponential(1/tot), END - t); d = np.maximum(d, 0); z += d*(i == 0); t += d; go = t < END
        i = np.where(go, i + np.where(rng.random(K) < up/tot, 1, -1), i)
    print('simulation e=.03: share clear', round(z.mean()/END, 4), '+-', round(z.std()/END/K**.5, 4), 'exact', round(stationary(20, e)[0], 4))
    print('two towns of n: m, mean time to clear from (half, half), (half, 0), one case')
    for n in (20, 30):
        for m in (0, .001, .003, .01, .03, .1, .3, .5): print(n, m, [round(float(x), 2) for x in towns(n, m)], flush=True)
        T, w = t_one(2*n); print('one town of', 2*n, 'from one case', round(float(T), 2))
