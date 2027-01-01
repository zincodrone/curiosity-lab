"""1) Checks each step of a proof that three states with an ordered slow mode never show overtaking.
2) Four states: how large can the smallest step of the slow mode be while a hotter start is still nearer for a while?
CC0. NumPy and SciPy; writes no files.  Detailed balance, bath temperature 1, slow mode scaled to run over a range of 1.
"""
import sys
import numpy as np
from scipy.linalg import expm


def modes(E, R):
    """E (k, n) ascending; R (k, pairs) downhill rates j -> i for i < j in triu order."""
    k, n = E.shape; i, j = np.triu_indices(n, 1); pi = np.exp(-E); pi /= pi.sum(1, keepdims=True); sp = np.sqrt(pi)
    Q = np.zeros((k, n, n)); Q[:, j, i] = R; Q[:, i, j] = R * pi[:, j] / pi[:, i]; Q[:, range(n), range(n)] = -Q.sum(2)
    H = sp[:, :, None] * Q / sp[:, None, :]; w, V = np.linalg.eigh((H + H.transpose(0, 2, 1)) / 2); f = V[:, :, -2] / sp; sg = np.sign(f[:, -1] - f[:, 0])
    V[:, :, -2] *= sg[:, None]; f = f * sg[:, None]; return Q, pi, sp, w, V, np.diff(f, axis=1).min(1) / np.ptp(f, axis=1)


def gibbs(E, T):
    p = np.exp(-E / T[:, None]); return p / p.sum(1, keepdims=True)


def three(rng, k=200000):
    E = np.c_[np.zeros(k), np.sort(rng.uniform(0, 12, (k, 2)), 1)]; Q, pi, sp, w, V, m = modes(E, np.exp(rng.uniform(-12, 5, (k, 3))))
    T1 = 1 + np.exp(rng.uniform(-3, 5, k)); T2 = T1 * (1 + np.exp(rng.uniform(-3, 5, k))); ok = m > 1e-6; bad = {}
    D = []
    for T in (T1, T2):
        a = np.einsum('ki,kij->kj', gibbs(E, T) / sp, V); D.append([a[:, c, None] * V[:, :, c] * sp for c in (-2, -3)])  # slow part, fast part
    z = np.linspace(0, 1, 41); c, h = [s[:, None] + z[None, :, None] * f[:, None] for s, f in D]; t = 1e-10
    low = (c / pi[:, None])[ok]; hi = (h / pi[:, None])[ok]; tv = lambda d: abs(d).sum(2) / 2
    bad['relative excess not rising with energy'] = int(((np.diff(low, axis=2) < -1e-7 * abs(low).max(2, keepdims=True)) | (np.diff(hi, axis=2) < -1e-7 * abs(hi).max(2, keepdims=True))).any((1, 2)).sum())
    bad['bottom deficit not larger when hotter'] = int((c[..., 0] < h[..., 0] - t)[ok].any(1).sum()); bad['top excess not larger when hotter'] = int((h[..., 2] < c[..., 2] - t)[ok].any(1).sum())
    bad['overtaking'] = int((tv(h) < tv(c) - t)[ok].any(1).sum()); print('3 states: ordered cases', int(ok.sum()), 'of', k, 'violations', bad); print('  without the order: overtaking in', int((tv(h) < tv(c) - 1e-9)[~ok].any(1).sum()), 'of', int((~ok).sum()))


S = np.r_[0, np.geomspace(1e-5, 30, 130)]


def four(x):
    """x: log gaps (3), log rates (6), log(T1-1), log(T2/T1-1).  Returns smallest step and deepest dip (hot minus cold distance, slow decay divided out)."""
    E = np.c_[np.zeros(len(x)), np.cumsum(np.exp(x[:, :3]), 1)]; Q, pi, sp, w, V, m = modes(E, np.exp(x[:, 3:9])); T1 = 1 + np.exp(x[:, 9]); T2 = T1 * (1 + np.exp(x[:, 10])); tv = []
    D = np.exp(np.minimum((w / -w[:, -2:-1] + 1)[:, None] * S[None, :, None], 0)); D[:, :, -1] = 0
    for T in (T1, T2): a = np.einsum('ki,kij->kj', gibbs(E, T) / sp, V); tv.append(abs(np.einsum('kj,ksj,kij->ksi', a, D, V) * sp[:, None]).sum(2) / 2)
    return m, (tv[1] - tv[0]).min(1)


if __name__ == '__main__':
    rng = np.random.default_rng(5); three(rng, 20000); dip = -float(sys.argv[2]) if len(sys.argv) > 2 else -.005; K = 400
    x0 = np.r_[np.log([.01, 4, 20]), np.log([.01, .009995, 1e-4, 1, 1000, 1e-4]), np.log([14, 60])]; x = np.repeat(x0[None], K, 0); lo = np.r_[np.full(3, -6.), np.full(6, -14.), -4, -4]; hi = np.r_[np.full(3, 3.2), np.full(6, 9.), 7, 7]
    m, g = four(x); print('start: smallest step', m[0], 'dip', g[0]); obj = lambda m, g: np.where(g < dip, m, -10 - g)
    s = obj(m, g); steps = int(sys.argv[1]) if len(sys.argv) > 1 else 3000
    for t in range(steps):
        y = np.clip(x + rng.normal(size=x.shape) * (rng.random(x.shape) < .4) * rng.choice([.5, .1, .02, .004, .0005], (K, 1)), lo, hi); q = obj(*four(y)); b = q > s; x[b] = y[b]; s[b] = q[b]
        if t % 300 == 299: o = s.argsort(); x[o[:K//4]] = x[o[-K//4:]]; s[o[:K//4]] = s[o[-K//4:]]
    i = s.argmax(); y = x[i:i+1]; print('4 states: largest smallest step with a dip of %g: %.5f' % (-dip, s[i]), 'quantiles', np.quantile(s, [.1, .5, .9]).round(5))
    E = np.r_[0, np.cumsum(np.exp(y[0, :3]))]; T = [1 + np.exp(y[0, 9])]; T.append(T[0] * (1 + np.exp(y[0, 10]))); print('E', E.round(4), 'T', np.round(T, 3), 'downhill rates 21 31 41 32 42 43', np.exp(y[0, 3:9]))
    Q, pi, sp, w, V, _ = modes(E[None], np.exp(y[:, 3:9])); f = V[0, :, -2] / sp[0]; print('slow mode, range 1', ((f - f[0]) / (f[-1] - f[0])).round(4), 'rates', w[0]); r = four(y); u = -w[0, -2]
    ts = np.geomspace(1e-4, 10, 400); tv = lambda q, t: abs(gibbs(E[None], np.array([q]))[0] @ expm(Q[0] * t / u) - pi[0]).sum() / 2; gap = np.array([tv(T[1], t) - tv(T[0], t) for t in ts]); near = ts[gap < 0]
    print('matrix exponential, dense times: deepest dip', gap.min(), 'at', ts[gap.argmin()], 'hot nearer from', near.min() if len(near) else None, 'to', near.max() if len(near) else None)
    for t in np.r_[0, ts[gap.argmin()], 10 ** np.arange(-3, 1.1, .5)]: P = expm(Q[0] * t / u); d = [abs(gibbs(E[None], np.array([q]))[0] @ P - pi[0]).sum() / 2 for q in T]; print('  t %.5f cold %.5f hot %.5f %s' % (t, *d, 'HOT NEARER' if d[1] < d[0] else ''))
