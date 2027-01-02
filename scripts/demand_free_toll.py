"""One toll that gives the best routing at every demand, when it exists.  Edge time a x^k + b, fixed demand d.
CC0. NumPy and SciPy; writes no files.  Selfish flow minimises the sum of integrals; best flow minimises total time.
"""
from fractions import Fraction as F
from itertools import combinations
import numpy as np
from scipy.optimize import minimize


def solve(P, a, b, k, d, best=False, toll=0.):
    """P: edges x paths.  Returns edge flows and average time (tolls are not counted as time)."""
    m = P.shape[1]; c = np.ones_like(a) if best else 1 / (k + 1); q0 = np.full(m, 1 / m)
    f = lambda q: (lambda x: (c * a * x ** (k + 1) + (b + toll) * x).sum() / d)(P @ q * d); g = lambda q: P.T @ (c * (k + 1) * a * (P @ q * d) ** k + b + toll)
    r = minimize(f, q0, jac=g, bounds=[(0, 1)] * m, constraints={'type': 'eq', 'fun': lambda q: q.sum() - 1, 'jac': lambda q: np.ones(m)}, method='SLSQP', options={'ftol': 1e-14, 'maxiter': 500}); x = P @ r.x * d; return x, ((a * x ** k + b) * x).sum() / d


def random_network(rng, n=5):
    """Random one-way network on ordered nodes 0..n-1 with at least 4 routes."""
    while True:
        E = [e for e in combinations(range(n), 2) if e != (0, n-1) and rng.random() < .75]; R = [[]]; done = []
        while R:
            r = R.pop(); at = E[r[-1]][1] if r else 0
            if at == n - 1: done.append(r)
            else: R += [r + [i] for i, e in enumerate(E) if e[0] == at]
        if len(done) >= 4: return E, np.array([[i in r for r in done] for i in range(len(E))], float)


def nonnegative(E, t, n=5):
    """Same route comparisons, no negative toll: shift by node levels (longest route by -t)."""
    u = np.zeros(n)
    for v in range(1, n): u[v] = max([u[i] - t[j] for j, (i, w) in enumerate(E) if w == v], default=0.)
    return np.array([t[j] + u[w] - u[i] for j, (i, w) in enumerate(E)])


if __name__ == '__main__':
    P = np.array([[1, 0, 1], [1, 0, 0], [0, 1, 0], [0, 1, 1], [0, 0, 1]], float); a = np.array([1, 0, 0, 1, 0.]); b = np.array([0, 1, 1, 0, 0.]); k = np.ones(5); cut = np.array([0, 0, 0, 0, 1.]); print('Four-node network: no shortcut, free shortcut, shortcut with toll 1/2, best possible')
    for d in (.25, .5, .75, 1, 1.25, 1.5, 2, 2.5): print('  d %.2f' % d, '%.4f %.4f %.4f %.4f' % (1 + d / 2, solve(P, a, b, k, d)[1], solve(P, a, b, k, d, toll=cut / 2)[1], solve(P, a, b, k, d, True)[1]))
    D = np.linspace(.05, 2.5, 50); best = np.array([solve(P, a, b, k, d, True)[1] for d in D]); print('  worst excess over best for wrong tolls:', {t: round(max(solve(P, a, b, k, d, toll=cut * t)[1] / s - 1 for d, s in zip(D, best)), 4) for t in (0, .25, .4, .5, .6, .75, 1)})
    s = .3; print('  shortcut time .3: harmful demand from, to', [round(float(v), 2) for v in (lambda h: (h.min(), h.max()))(np.array([d for d in np.linspace(.01, 2.5, 250) if solve(P, a, b + s * cut, k, d)[1] > 1 + d / 2 + 1e-6]))], 'formula', 2 * (1 - s) / 3, 2 * (1 - s))
    rng = np.random.default_rng(4)
    for name in ('all k = 1', 'all k = 4', 'k mixed 1 and 4'):
        free, tolled, least = [], [], 9
        for _ in range(40):
            E, R = random_network(rng); m = len(E); A, B = rng.uniform(.1, 2, m), rng.uniform(0, 2, m); K = np.full(m, 1.) if '= 1' in name else np.full(m, 4.) if '= 4' in name else rng.choice([1., 4.], m)
            T = nonnegative(E, -B * K / (K + 1)); least = min(least, T.min())
            for d in (.3, 1., 3.): o = solve(R, A, B, K, d, True)[1]; free.append(solve(R, A, B, K, d)[1] / o - 1); tolled.append(solve(R, A, B, K, d, toll=T)[1] / o - 1)
        print('random networks,', name, ': excess over best, free worst %.4f mean %.4f | fixed tolls worst %.2e mean %.2e | smallest toll %.1e' % (max(free), np.mean(free), max(tolled), np.mean(tolled), least))
    print('indivisible drivers, d = 1, toll 1/2: average time over all stable patterns (best possible)')
    for N in (2, 4, 8, 16, 32):
        cost = lambda c: (lambda q: [1 + q[0] + q[2], 1 + q[1] + q[2], q[0] + q[1] + 2 * q[2]])([F(v, N) for v in c]); tot = lambda c: sum(F(v, N) * w for v, w in zip(c, cost(c))); every = [(i, j, N - i - j) for i in range(N + 1) for j in range(N + 1 - i)]; out = {}
        for tau in (F(0), F(1, 2)):
            def stable(c):
                now = cost(c)
                for i in range(3):
                    for j in range(3):
                        if c[i] and i != j:
                            e = list(c); e[i] -= 1; e[j] += 1
                            if cost(e)[j] + tau * (j == 2) < now[i] + tau * (i == 2): return False
                return True
            v = [tot(c) for c in every if stable(c)]; out[str(tau)] = (float(min(v)), float(max(v)))
        print('  N', N, out, 'best', float(min(map(tot, every))))
