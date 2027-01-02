"""Why a fixed Gibbs order is slow on the equal-link Gaussian: near q = 1 each sweep passes the coordinates round a ring.
CC0. NumPy; writes no files.  Precision 1 on the diagonal, q = 1 - eps elsewhere.  Multiplier = long-run variance / independent-draw variance.
"""
from itertools import permutations
import numpy as np


def parts(d, eps):
    K = np.full((d, d), 1 - eps) + eps * np.eye(d); M = np.eye(d)
    for i in range(d): M[i] = -(K[i] @ M - M[i])
    return M, (np.linalg.inv(K) if eps > 0 else None)


def fixed(d, eps, A):
    """Quantity x'Ax: solves G = A + M'GM by doubling."""
    M, S = parts(d, eps); G = A.copy(); P = M.copy()
    for _ in range(60):
        N = P.T @ G @ P; G = G + N; P = P @ P
        if abs(N).max() < 1e-15 * abs(G).max(): break
    AS = A @ S; return 2 * np.trace(G @ S @ AS) / np.trace(AS @ AS) - 1


def shuffled_squares(d, eps):
    """Sum of squares under shuffling: two invariants, trace and total."""
    M, S = parts(d, eps); J = np.ones((d, d)); ab = lambda A: np.array([(d * np.trace(A) - A.sum()) / (d * (d - 1)), (A.sum() - np.trace(A)) / (d * (d - 1))])
    T = np.array([ab(M.T @ M), ab(M.T @ J @ M)]); g = np.linalg.solve(np.eye(2) - T.T, [1., 0]); G = g[0] * np.eye(d) + g[1] * J; return 2 * np.trace(G @ S @ S) / np.trace(S @ S) - 1


if __name__ == '__main__':
    for d in (3, 5, 12):
        h = 1e-6; Q = parts(d, 0.)[0]; D = (parts(d, h)[0] - Q) / h; P = np.eye(d) - 1 / d; R = np.roll(np.eye(d), 1, axis=0); print('d', d, " largest entry of Q M'(0) P - (R - I)P:", '%.1e' % abs(Q @ D @ P - (R - np.eye(d)) @ P).max())
    d, eps = 6, 1e-4; M, S = parts(d, eps); perms = [list(p) for p in permutations(range(d))]; L = np.zeros((d * d, d * d)); m1 = np.zeros((d, d))
    for p in perms: N = M[np.ix_(p, p)]; L += np.kron(N.T, N.T) / len(perms); m1 += N / len(perms)
    def shuf(A): G = np.linalg.solve(np.eye(d * d) - L, A.ravel()).reshape(d, d); AS = A @ S; return 2 * np.trace(G @ S @ AS) / np.trace(AS @ AS) - 1
    lin = lambda T, c: 2 * c @ np.linalg.solve(np.eye(d) - T, S @ c) / (c @ S @ c) - 1
    th = 2 * np.pi * np.arange(d) / d; print('d = 6, eps = 1e-4, eps x multiplier: fixed (ring formula), shuffled')
    for j in (1, 2, 3): a, b = np.cos(j * th), np.sin(j * th); print('  squared size of wave', j, '%.4f (%.4f) %.4f' % (eps * fixed(d, eps, np.outer(a, a) + np.outer(b, b)), 1 / (1 - np.cos(2 * np.pi * j / d)), eps * shuf(np.outer(a, a) + np.outer(b, b))))
    for k in range(1, 4): c = np.zeros(d); c[0], c[k] = 1, -1; print('  (x1 - x%d): %.4f %.4f ; squared: %.4f %.4f' % (k + 1, eps * lin(M, c), eps * lin(m1, c), eps * fixed(d, eps, np.outer(c, c)), eps * shuf(np.outer(c, c))))
    print('  sum of squares %.4f %.4f ; formulas linear 1 and 2d/(d+1) = %.4f, quadratic shuffled d/(d+1) = %.4f' % (eps * fixed(d, eps, np.eye(d)), eps * shuf(np.eye(d)), 2 * d / (d + 1), d / (d + 1)))
    print('joint limit, sum of squares: eps x fixed / ((d+1)/6) and eps x shuffled / (d/(d+1))')
    for d in (10, 30, 100, 300): print('  d', d, ' '.join('| eps*d %-5g %.4f %.4f' % (t, t / d * fixed(d, t / d, np.eye(d)) * 6 / (d + 1), t / d * shuffled_squares(d, t / d) * (d + 1) / d) for t in (.01, .1, 1, 3, 9)))
    print('fixed q, growing d:'); [print('  q', q, ' '.join('| d %d: %.2f %.2f' % (d, fixed(d, 1 - q, np.eye(d)), shuffled_squares(d, 1 - q)) for d in (10, 30, 100, 300))) for q in (.5, .9, .99)]
    print('guess for fixed order: (q^2 d + 1)/(6(1-q)) + 5/6; for shuffled: 1/(1-q).  Differences, computed minus guess')
    for q in (.3, .5, .9, .99): print('  q', q, ' '.join('| d %d: %.6f %.5f' % (d, fixed(d, 1 - q, np.eye(d)) - (q * q * d + 1) / (6 * (1 - q)) - 5 / 6, shuffled_squares(d, 1 - q) - 1 / (1 - q)) for d in (2, 5, 10, 20, 40, 80, 160, 320)))
