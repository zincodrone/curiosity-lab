"""A four-state counterexample: the slow mode is strictly ordered by energy, every pair of states is joined, and the
hotter start is still nearer to equilibrium for a while.  Detailed balance, bath temperature 1.
CC0. NumPy, SciPy and mpmath; writes no files.  States 2 and 4 swap quickly, 3 joins them less quickly, 1 is slowest.
"""
import mpmath as mp
import numpy as np
from scipy.linalg import expm

E = [0, .01, 4, 60]; T1, T2 = 20, 1000; PAIRS = [(0, 1), (0, 2), (0, 3), (1, 2), (1, 3), (2, 3)]


def rates(k24=1000., k23=1., k21=.01, share=.9995, k41=1e-4, k43=1e-4, num=float, exp=np.exp):
    """Jump rates out of the higher state of each pair; the lower state's rate follows from detailed balance."""
    down = {(0, 1): k21, (0, 2): None, (0, 3): k41, (1, 2): k23, (1, 3): k24, (2, 3): k43}
    w = [exp(-num(e)) for e in E]; down[(0, 2)] = share * k21  # nearly the same leak to state 1 from states 2 and 3, so the slow mode is almost flat on 2, 3, 4
    Q = [[num(0)] * 4 for _ in E]
    for (i, j), k in down.items(): Q[j][i] = num(k); Q[i][j] = num(k) * w[j] / w[i]
    for i in range(4): Q[i][i] = -sum(Q[i])
    return Q, w


def start(T, num=float, exp=np.exp):
    p = [exp(-num(e) / num(T)) for e in E]; z = sum(p); return [q / z for q in p]


def report(**kw):
    Q, w = rates(**kw); Q = np.array(Q); pi = np.array(w) / sum(w); s = np.sqrt(pi); H = s[:, None] * Q / s; lam, V = np.linalg.eigh((H + H.T) / 2)
    f = V[:, -2] / s; f = f / f[0] * -1; return Q, pi, lam[::-1], f


if __name__ == '__main__':
    Q, pi, lam, f = report(); print('rates', lam); print('slow mode', f, 'steps', np.diff(f)); print('all joined', (Q[~np.eye(4, dtype=bool)] > 0).all())
    a, b = np.array(start(T1)), np.array(start(T2)); tv = lambda p, t: abs(p @ expm(Q * t) - pi).sum() / 2
    for t in [0, .0005, .001, .002, .005, .01, .1, .5, 1, 2, 5, 20, 100, 300]: print('t %8.4f cold %.6f hot %.6f %s' % (t, tv(a, t), tv(b, t), 'HOT NEARER' if tv(b, t) < tv(a, t) else ''))
    mp.mp.dps = 50; M, w = rates(num=mp.mpf, exp=mp.exp); z = sum(w); K = mp.expm(mp.matrix(M) * mp.mpf('0.01'))  # 50-digit check
    for T in (T1, T2): p = start(T, mp.mpf, mp.exp); print('50 digits, t 0.01, T', T, mp.nstr(sum(abs(sum(p[i] * K[i, j] for i in range(4)) - w[j] / z) for j in range(4)) / 2, 12))
    S = mp.matrix(4, 4)
    for i in range(4):
        for j in range(4): S[i, j] = mp.sqrt(w[i] / w[j]) * M[i][j]
    ev, U = mp.eigsy((S + S.T) / 2); g = [U[i, 2] / mp.sqrt(w[i]) for i in range(4)]; print('50-digit slow mode', [mp.nstr(-x / g[0], 14) for x in g], 'rates', [mp.nstr(x, 8) for x in ev])
