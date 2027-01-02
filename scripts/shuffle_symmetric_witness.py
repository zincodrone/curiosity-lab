"""Shuffled against fixed Gibbs order when both the Gaussian and the quantity treat all coordinates alike, so that every fixed order ties by symmetry.
CC0. NumPy; writes no files.  Precision K: 1 on the diagonal, q elsewhere.  Quantity: a*sum x_i^2 + sum_{i<j} x_i x_j.
"""
from fractions import Fraction as Fr
import numpy as np
from shuffle_witness_check import ORDERS, exact


def both(d, q):
    """V matrices on the span of (sum of squares, sum of products): c'Vc is the long-run variance, c = (a, 1)."""
    K = np.full((d, d), q) + (1 - q) * np.eye(d); S = np.linalg.inv(K); M = np.eye(d)
    for i in range(d): M[i] = -(K[i] @ M - M[i])
    E = [np.eye(d), (np.ones((d, d)) - np.eye(d)) / 2]; vec = lambda A: A.ravel(); L = np.eye(d * d) - np.kron(M.T, M.T)
    def sym(A): t = np.trace(A) / d; o = (A.sum() - np.trace(A)) / (d * (d - 1)); return np.array([t, 2 * o])
    R = np.array([sym(M.T @ e @ M) for e in E]).T; W = np.linalg.inv(np.eye(2) - R)
    Gf = [np.linalg.solve(L, vec(e)).reshape(d, d) for e in E]; Gs = [W[0, k] * E[0] + W[1, k] * E[1] for k in range(2)]
    f = lambda G: np.array([[4 * np.trace(G[i] @ S @ E[j] @ S) - 2 * np.trace(E[i] @ S @ E[j] @ S) for j in range(2)] for i in range(2)]); g = lambda A: (A + A.T) / 2
    return g(f(Gf)), g(f(Gs)), 2 * np.array([[np.trace(a @ S @ b @ S) for b in E] for a in E])


def best(d, q):
    F, S, _ = both(d, q); L = np.linalg.cholesky(S); Li = np.linalg.inv(L); w, U = np.linalg.eigh(Li @ F @ Li.T); c = Li.T @ U[:, -1]; return 1 - 1 / w[-1], c[0] / (c[1] or 1e-300)


if __name__ == '__main__':
    print('d  best q  gain %  a  multiplier fixed, shuffled')
    for d in (2, 3, 4, 5, 6, 8, 10, 12):
        out = []
        for lo, hi, n in ((-1 / (d - 1) + .01, 0, '-'), (.001, .99, '+')):
            qs = np.linspace(lo, hi, 400); g = [best(d, q)[0] for q in qs]; q = qs[int(np.argmax(g))]; x, a = best(d, q); F, S, C = both(d, q); c = np.array([a, 1]); out.append('q%s %.3f: %.4f%% a=%.3f (%.3f, %.3f)' % (n, q, x * 100, a, c @ F @ c / (c @ C @ c), c @ S @ c / (c @ C @ c)))
        print(d, ' | '.join(out))
    q, a = Fr(3, 5), None
    for q in (Fr(1, 2), Fr(3, 5), Fr(2, 3), Fr(7, 10), Fr(4, 5)):
        x, a = best(3, float(q)); a = Fr(round(a * 20), 20); K = [[Fr(1) if i == j else q for j in range(3)] for i in range(3)]; c = [a, Fr(1), Fr(1), a, Fr(1), a]; f = [exact(K, c, [o]) for o in ORDERS]; s = exact(K, c, ORDERS)
        print('exact d=3 q', q, 'a', a, 'all fixed tie', len(set(f)) == 1, 'fixed', f[0], 'shuffled', s, 'gain %.4f%%' % (float(1 - s / f[0]) * 100))
    print('plain sum of squares: multipliers fixed, shuffled, ratio shuffled/fixed')
    for d in (2, 3, 4, 5, 6, 8, 12):
        print(d, ' | '.join('q %.3f: %.2f %.2f %.4f' % ((q,) + (lambda F, S, C: (F[0, 0] / C[0, 0], S[0, 0] / C[0, 0], S[0, 0] / F[0, 0]))(*both(d, q))) for q in (.5, .8, .9, .99, .999)))
    print('simulation, d = 8, q = 0.9, sum of squares, 20000 stationary chains')
    d, q, n, reps = 8, .9, 400, 20000; K = np.full((d, d), q) + (1 - q) * np.eye(d); Sg = np.linalg.inv(K); ch = np.linalg.cholesky(Sg); var = 2 * np.trace(Sg @ Sg)
    for name in ('fixed', 'shuffled'):
        rng = np.random.default_rng(8); x = rng.normal(size=(reps, d)) @ ch.T; tot = np.zeros(reps); rows = np.arange(reps)
        for _ in range(n):
            o = np.argsort(rng.random((reps, d)), axis=1) if name == 'shuffled' else np.tile(np.arange(d), (reps, 1))
            for j in range(d): i = o[:, j]; x[rows, i] = -q * (x.sum(1) - x[rows, i]) + rng.normal(size=reps)
            tot += (x * x).sum(1) - np.trace(Sg)
        z = tot ** 2 / n / var; M = np.eye(d)
        for i in range(d): M[i] = -(K[i] @ M - M[i])
        A = np.eye(d); ex = 1.
        for k in range(1, n):
            A = M.T @ A @ M
            if name == 'shuffled': t, o2 = np.trace(A) / d, (A.sum() - np.trace(A)) / (d * (d - 1)); A = np.full((d, d), o2) + (t - o2) * np.eye(d)
            ex += 2 * (1 - k / n) * 2 * np.trace(A @ Sg @ Sg) / var
        print('  %-9s simulated %.3f +- %.3f  exact for %d sweeps %.3f' % (name, z.mean(), z.std() / np.sqrt(reps), n, ex))
