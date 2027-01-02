"""Gibbs sampling of a Gaussian: fixed coordinate order against a freshly shuffled order in every sweep.
CC0. NumPy only; writes no files.  'Multiplier' = long-run variance of the average divided by that of independent draws.
"""
from itertools import permutations
import numpy as np


def linear(S):
    """Matrices B_i with E[new x | x] = B_i x when coordinate i is redrawn."""
    d = len(S); K = np.linalg.inv(S); out = []
    for i in range(d): B = np.eye(d); B[i] = -K[i] / K[i, i]; B[i, i] = 0; out.append(B)
    return out


def sweep(Bs, order):
    M = np.eye(len(Bs[0]))
    for i in order: M = Bs[i] @ M
    return M


def mult(T, C, c):
    """c'(observable); T acts on the vector of observables: E[v'|v] = T v; C its covariance."""
    return 1 + 2 * c @ T @ np.linalg.solve(np.eye(len(C)) - T, C @ c) / (c @ C @ c)


def quad(r):
    B = [np.array([[0, 0, r * r], [0, 0, r], [0, 0, 1.]]), np.array([[1., 0, 0], [r, 0, 0], [r * r, 0, 0]])]; C = np.array([[2, 2 * r, 2 * r * r], [2 * r, 1 + r * r, 2 * r], [2 * r * r, 2 * r, 2]]); return B, C


def simulate(S, c, order_mode, reps=20000, n=200, seed=1):
    rng = np.random.default_rng(seed); d = len(S); K = np.linalg.inv(S); x = rng.normal(size=(reps, d)) @ np.linalg.cholesky(S).T; lin = np.zeros(reps); sq = np.zeros(reps); v = c @ S @ c; sd = 1 / np.sqrt(np.diag(K))
    for _ in range(n):
        o = np.argsort(rng.random((reps, d)), axis=1) if order_mode == 'shuffled' else np.tile(order_mode, (reps, 1))
        for j in range(d):
            i = o[:, j]; r = np.arange(reps); m = x[r, i] - (x * K[i]).sum(1) / K[i, i]; x[r, i] = m + sd[i] * rng.normal(size=reps)
        z = x @ c / np.sqrt(v); lin += z; sq += z * z - 1
    out = []
    for s, var in ((lin, 1), (sq, 2)): q = (s / n) ** 2 * n / var; out += [q.mean(), q.std() / np.sqrt(reps)]
    return out


def finite(T, C, c, n=200):
    v = C @ c; tot = 1.
    for k in range(1, n): v = T @ v; tot += 2 * (1 - k / n) * (c @ v) / (c @ C @ c)
    return tot


if __name__ == '__main__':
    for r in (.5, .9):
        S = np.array([[1, r], [r, 1.]]); B = linear(S); F, G = sweep(B, (0, 1)), sweep(B, (1, 0)); Q, C = quad(r); QF, QG = sweep(Q, (0, 1)), sweep(Q, (1, 0)); print('correlation', r)
        for name, c, q in (('sum', [1., 1], [1., 2, 1]), ('difference', [1., -1], [1., -2, 1]), ('x alone', [1., 0], [1., 0, 0])):
            c, q = np.array(c), np.array(q); P = (F + G) / 2; QP = (QF + QG) / 2; l = [c @ np.linalg.matrix_power(P, k) @ S @ c / (c @ S @ c) for k in (1, 2, 3)]
            print('  %-10s fixed %.5f shuffled %.5f | squared: fixed %.5f shuffled %.5f | shuffled lags 1-3' % (name, mult(F, S, c), mult(P, S, c), mult(QF, C, q), mult(QP, C, q)), np.round(l, 5))
            if r == .9 and name != 'x alone':
                s = simulate(S, c, 'shuffled', seed=int(c[1]) + 5); print('     simulated shuffled, 200 sweeps: %.4f +- %.4f (exact %.4f); squared %.4f +- %.4f (exact %.4f)' % (*s[:2], finite(P, S, c), *s[2:], finite(QP, C, q)))
    print('three or more coordinates: shuffled against the best and worst fixed order, random targets and random linear quantities')
    rng = np.random.default_rng(3)
    for d in (3, 4):
        wins = worst = kept = 0; best = (9, None); n = 4000 if d == 3 else 1000
        for _ in range(n):
            A = rng.normal(size=(d, d + (rng.random() < .5))); S = A @ A.T; s = np.sqrt(np.diag(S)); S = S / np.outer(s, s)
            if np.linalg.eigvalsh(S)[0] < .01: continue
            kept += 1; c = rng.normal(size=d); B = linear(S); Ms = [sweep(B, o) for o in permutations(range(d))]; f = [mult(M, S, c) for M in Ms]; p = mult(sum(Ms) / len(Ms), S, c); wins += p < min(f); worst += p > max(f); best = min(best, (p / min(f), S.round(3).tolist(), c.round(2).tolist(), p, min(f), max(f)), key=lambda t: t[0])
        print(d, 'shuffled beats every fixed order', wins, ' loses to every fixed order', worst, 'of', kept, ' smallest shuffled/best fixed', best[0])
    print('closed form: every fixed order gives long-run variance sum_i K_ii (S c)_i^2, K = inverse of S')
    gap = low = 0; least = 9
    for _ in range(600):
        d = int(rng.integers(2, 6)); A = rng.normal(size=(d, d + 1)); S = A @ A.T; c = rng.normal(size=d); K = np.linalg.inv(S); u = S @ c; form = (np.diag(K) * u * u).sum() / (c @ S @ c); B = linear(S); Ms = [sweep(B, o) for o in permutations(range(d))]
        gap = max(gap, max(abs(mult(M, S, c) / form - 1) for M in Ms)); least = min(least, mult(sum(Ms) / len(Ms), S, c) / form)
    print('600 random targets with 2 to 5 coordinates, all orders: largest relative gap %.1e; smallest shuffled/fixed %.4f' % (gap, least))
