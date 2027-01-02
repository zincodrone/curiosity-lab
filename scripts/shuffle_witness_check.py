"""Exact check of a three-coordinate Gaussian for which shuffling the Gibbs order beats every fixed order on a quadratic quantity.
CC0. NumPy and fractions; writes no files.  A quantity x'Ax - E is stored as its symmetric matrix A.  If E[new x | x] = M x for one sweep, the
expected new quantity is x'(M'AM)x - E.  So G = A + avg M'GM is solved for G, and the long-run variance is 4 tr(G S A S) - 2 tr(A S A S).
"""
from fractions import Fraction as Fr
from itertools import permutations
import numpy as np

PAIRS = [(0, 0), (0, 1), (0, 2), (1, 1), (1, 2), (2, 2)]; ORDERS = list(permutations(range(3)))
mul = lambda A, B: [[sum(a * b for a, b in zip(r, c)) for c in zip(*B)] for r in A]; tr = lambda A: sum(A[i][i] for i in range(3)); T = lambda A: [list(r) for r in zip(*A)]


def solve(A, b):
    n = len(A); M = [list(r) + [x] for r, x in zip(A, b)]
    for i in range(n):
        p = next(k for k in range(i, n) if M[k][i] != 0); M[i], M[p] = M[p], M[i]; M[i] = [x / M[i][i] for x in M[i]]
        for k in range(n):
            if k != i and M[k][i] != 0: f = M[k][i]; M[k] = [x - f * y for x, y in zip(M[k], M[i])]
    return [r[-1] for r in M]


def form(c): A = [[Fr(0)] * 3 for _ in range(3)]; [A[i].__setitem__(j, c[k] / (1 if i == j else 2)) or A[j].__setitem__(i, c[k] / (1 if i == j else 2)) for k, (i, j) in enumerate(PAIRS)]; return A
def sweep(K, o):
    x = [[Fr(int(i == j)) for j in range(3)] for i in range(3)]
    for i in o: x[i] = [-sum(K[i][k] * x[k][j] for k in range(3) if k != i) / K[i][i] for j in range(3)]
    return x


def exact(K, c, orders):
    S = T([solve(K, [Fr(int(i == j)) for i in range(3)]) for j in range(3)]); A = form(c); Ms = [sweep(K, o) for o in orders]; cols = []
    for k in range(6):
        E = form([Fr(int(k == j)) for j in range(6)]); img = [mul(mul(T(M), E), M) for M in Ms]; cols.append([(E[i][j] - sum(g[i][j] for g in img) / len(Ms)) * (1 if i == j else 2) for i, j in PAIRS])
    G = form(solve(T(cols), list(c))); return 4 * tr(mul(mul(G, S), mul(A, S))) - 2 * tr(mul(mul(A, S), mul(A, S)))


def chain(p): return [[Fr(1), -p, Fr(0)], [-p, Fr(1), -p], [Fr(0), -p, Fr(1)]]


def matrices(K):
    """Floating point: V for each fixed order and for shuffling, with long-run variance c'Vc."""
    S = np.linalg.inv(K); E = []
    for i, j in PAIRS: e = np.zeros((3, 3)); e[i, j] += .5; e[j, i] += .5; E.append(e)
    E = np.array(E); rd = lambda A: np.array([A[i, j] * (1 if i == j else 2) for i, j in PAIRS]); C = np.array([[2 * np.trace(a @ S @ b @ S) for b in E] for a in E]); Ts = []
    for o in ORDERS:
        M = np.eye(3)
        for i in o: M[i] = -(K[i] @ M - K[i, i] * M[i]) / K[i, i]
        Ts.append(np.array([rd(M.T @ e @ M) for e in E]).T)
    V = lambda t: (lambda W: W + W.T - C)(np.linalg.solve(np.eye(6) - t, np.eye(6)).T @ C)
    return [V(t) for t in Ts], V(sum(Ts) / 6), C


if __name__ == '__main__':
    c = [Fr(n, 100) for n in (-6, -63, 100, 44, -63, -6)]; K = chain(Fr(3, 5)); fx = [exact(K, c, [o]) for o in ORDERS]; sh = exact(K, c, ORDERS)
    for o, v in zip(ORDERS, fx): print(''.join(str(i + 1) for i in o), v, float(v))
    print('shuffled', sh, float(sh), 'gain %', float(1 - sh / min(fx)) * 100, 'gap', min(fx) - sh)
    pr = {'only 123 and 321': [(0, 1, 2), (2, 1, 0)], 'only 132,231': [(0, 2, 1), (1, 2, 0)], 'only 213,312': [(1, 0, 2), (2, 0, 1)], '132,213,231,312': [o for o in ORDERS if o[1] != 1]}
    for n, o in pr.items(): print('   random choice,', n, float(exact(K, c, o)))
    print('same quantity, other links p:', [(str(p), round(float(1 - exact(chain(p), c, ORDERS) / min(exact(chain(p), c, [o]) for o in ORDERS)) * 100, 4)) for p in (Fr(1, 2), Fr(11, 20), Fr(57, 100), Fr(59, 100), Fr(3, 5), Fr(61, 100), Fr(63, 100), Fr(13, 20), Fr(17, 25))])
    Vf, Vs, C = matrices(np.array([[float(x) for x in r] for r in K])); cf = np.array([float(x) for x in c]); rad = 9
    for V in Vf:
        Q = V - Vs; g = cf @ Q @ cf; b = np.linalg.norm(Q @ cf); q = np.linalg.norm(Q, 2); rad = min(rad, (np.sqrt(b * b + q * g) - b) / q)
    print('p = 3/5: shuffling still wins for every change of the six coefficients with length below %.5f (length of c %.3f)' % (rad, np.linalg.norm(cf)))
    print('search for the largest gain: starts at the best direction for the average over the fixed orders, then hill climbing on the gain over the best one')
    rng = np.random.default_rng(11)
    def parts(v): a = v[:9].reshape(3, 3); k = a @ a.T; d = np.sqrt(np.diag(k)); return k / np.outer(d, d)
    def gain(v, floor):
        k = parts(v)
        if np.linalg.eigvalsh(k)[0] < floor: return -9
        f, s, _ = matrices(k); return 1 - (v[9:] @ s @ v[9:]) / min(v[9:] @ x @ v[9:] for x in f)
    def start(a):
        f, s, _ = matrices(parts(np.r_[a, np.zeros(6)])); L = np.linalg.cholesky(s); Li = np.linalg.inv(L); w, U = np.linalg.eigh(Li @ (sum(f) / 6) @ Li.T); return w[-1], np.r_[a, Li.T @ U[:, -1]]
    for floor in (.1, .02):
        pool = []
        while len(pool) < 300:
            a = rng.normal(size=9)
            if np.linalg.eigvalsh(parts(np.r_[a, np.zeros(6)]))[0] > floor: w, v = start(a); pool.append((gain(v, floor), w, v))
        print('smallest eigenvalue of K at least', floor, ': of 300 random K, shuffling beats the AVERAGE fixed order for some quantity in', sum(p[1] > 1 + 1e-9 for p in pool), '; beats the best for that same quantity in', sum(p[0] > 1e-9 for p in pool)); pool.sort(key=lambda p: -p[0]); res = []
        seeds = [p[2] for p in pool[:5]] + [np.r_[np.linalg.cholesky(K0 := np.array([[float(x) for x in r] for r in K])).ravel(), cf]]
        for v in seeds:
            b = gain(v, floor); h = .1
            for _ in range(2500):
                w = v + h * rng.normal(size=15) * (rng.random(15) < .4) * np.r_[np.ones(9), np.full(6, abs(v[9:]).max())]; g = gain(w, floor)
                if g > b: v, b, h = w, g, min(.5, h * 1.3)
                else: h = max(h * .97, 1e-4)
            res.append((b, v))
        res.sort(key=lambda t: -t[0]); b, v = res[0]; print('   end gains %', [round(float(r[0]) * 100, 3) for r in res], ' best K', parts(v).round(3).tolist(), 'c', (v[9:] / abs(v[9:]).max()).round(3).tolist())
