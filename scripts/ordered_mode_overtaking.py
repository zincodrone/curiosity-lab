"""Directed search for temporary overtaking when the slow mode is ordered by energy.  Detailed balance, bath temperature 1.
CC0. NumPy and SciPy; writes no files.  Parameters: energy gaps, log conductances, two hot preparations; minimise
the lowest value over time of g = (distance of the hotter start) / (distance of the colder start) - 1, as a share of
the smaller of its first and last values.  Below zero means temporary overtaking; 1 means no dip at all.
"""
import sys
import numpy as np
from scipy.linalg import expm

S = np.r_[0, np.geomspace(1e-5, 15, 90)]


def build(x, n):
    """x: (k, n-1 + n(n-1)/2 + 2)."""
    k = len(x); E = np.c_[np.zeros(k), np.cumsum(np.exp(x[:, :n-1]), 1)]; C = np.zeros((k, n, n)); iu = np.triu_indices(n, 1)
    C[:, iu[0], iu[1]] = np.exp(x[:, n-1:-2]); C += C.transpose(0, 2, 1); pi = np.exp(-E); pi /= pi.sum(1, keepdims=True)
    T1 = 1 + 3 / (1 + np.exp(-x[:, -2])); T2 = T1 / (.02 + .48 / (1 + np.exp(-x[:, -1]))); return E, C, pi, T1, T2


def score(x, n):
    E, C, pi, T1, T2 = build(x, n); sp = np.sqrt(pi); H = C / (sp[:, :, None] * sp[:, None, :])
    H[:, range(n), range(n)] = -C.sum(2) / pi; w, V = np.linalg.eigh(H); f = V[:, :, -2] / sp; f *= np.sign(f[:, -1:] - f[:, :1])
    order = np.diff(f, axis=1).min(1) / np.ptp(f, axis=1); P = np.exp(-E[:, None] / np.stack([T1, T2], 1)[:, :, None]); P /= P.sum(2, keepdims=True)
    a = np.einsum('kti,ki,kij->ktj', P, 1/sp, V); a[:, :, -1] = 0
    D = np.exp(np.minimum((w[:, None] / -w[:, -2][:, None, None] + 1) * S[None, :, None], 0)); D[:, :, -1] = 0
    tv = abs(np.einsum('ktj,ksj,kij->ktsi', a, D, V) * sp[:, None, None]).sum(3) / 2; g = tv[:, 1] / tv[:, 0] - 1; r = g.min(1) / np.minimum(np.minimum(g[:, 0], g[:, -1]), 1)
    return np.where(order > 1e-3, r, 5 - 100 * np.minimum(order, 0) + 1), r, order


def climb(n, rng, chains=300, steps=1200):
    m = n - 1 + n*(n-1)//2 + 2; x = np.c_[rng.uniform(-2, 1.5, (chains, n-1)), rng.uniform(-10, 0, (chains, m - n - 1)), rng.uniform(-2, 2, (chains, 2))]
    lo = np.r_[np.full(n-1, -4.), np.full(m-n-1, -16.), -4, -4]; hi = np.r_[np.full(n-1, 2.), np.full(m-n-1, 2.), 4, 4]; s = score(x, n)[0]
    for t in range(steps):
        y = np.clip(x + rng.normal(size=x.shape) * (rng.random(x.shape) < .4) * rng.choice([2, .5, .1, .02], (chains, 1)), lo, hi); q = score(y, n)[0]; b = q < s; x[b] = y[b]; s[b] = q[b]
    return x, s


if __name__ == '__main__':
    n = int(sys.argv[1]) if len(sys.argv) > 1 else 4; x, s = climb(n, np.random.default_rng(11), steps=int(sys.argv[2]) if len(sys.argv) > 2 else 1200); i = s.argmin()
    print(n, 'states: chains', len(s), 'with overtaking', int((s < -1e-9).sum()), 'best share', s[i], 'quantiles', np.quantile(s, [.1, .5]).round(5))
    E, C, pi, T1, T2 = build(x[i:i+1], n); _, r, o = score(x[i:i+1], n); print('E', E[0].round(4).tolist(), 'T', T1[0].round(4), T2[0].round(4), 'order margin', o[0]); print('conductances', C[0][np.triu_indices(n, 1)].tolist())
    Q = C[0] / pi[0][:, None]; Q -= np.diag(Q.sum(1)); w = np.sort(np.linalg.eigvals(Q).real)[::-1]; Q /= -w[1]; print('rates', (w / w[1]).round(4))
    for t in np.r_[0, np.geomspace(.001, 10, 14)]: K = expm(Q * t); g = [abs(np.exp(-E[0]/T) / np.exp(-E[0]/T).sum() @ K - pi[0]).sum() / 2 for T in (T1[0], T2[0])]; print('t %.4f cold %.6f hot %.6f %s' % (t, *g, 'HOT NEARER' if g[1] < g[0] else ''))
