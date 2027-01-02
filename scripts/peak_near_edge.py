"""A narrow peak moved towards the end of the interval: does a roughness penalty on equally spaced readings still work?
CC0. NumPy only; writes no files.  65 readings, degree 32, independent noise 0.03.  Penalty: lambda x integral of (second derivative)^2.
Tuning: 'best' knows the truth; 'guarded' is ChatGPT's rule, GCV among penalties whose noise gain is at most 1 everywhere.
"""
import numpy as np
from numpy.polynomial.legendre import legder, leggauss, legval, legvander

N, D, SIG, REPS = 65, 32, .03, 2000; LAM = np.r_[0, np.logspace(-12, 0, 73)]; Z, W = leggauss(400); W = W / 2; B = legvander(Z, D); BG = legvander(np.cos(np.linspace(0, np.pi, 2001)), D)
q, v = leggauss(40); ROOT = np.sqrt(v)[:, None] * np.column_stack([legval(q, legder(np.eye(D + 1)[j], 2)) for j in range(D + 1)])


def design(k=0, reach=.047):
    if k == 0: return np.linspace(-1, 1, N)
    e = 1 - reach * (1 - np.cos(np.pi / 2 * np.arange(k) / k)); return np.sort(np.r_[-e, e, np.linspace(-1 + reach, 1 - reach, N - 2 * k)])


class Fit:
    def __init__(s, x):
        s.x = x; X = legvander(x, D); s.A = np.array([np.linalg.lstsq(np.vstack([X, np.sqrt(l) * ROOT]), np.vstack([np.eye(N), np.zeros((40, N))]), rcond=1e-14)[0] for l in LAM])
        s.H = X @ s.A; s.df = np.trace(s.H, axis1=1, axis2=2); s.P = B @ s.A; s.avg = (s.P ** 2).sum(2) @ W; s.ok = np.array([((BG @ a) ** 2).sum(1).max() for a in s.A]) <= 1 + 1e-9

    def study(s, f, noise):
        bias = ((s.P @ f(s.x) - f(Z)) ** 2) @ W; risk = bias + SIG ** 2 * s.avg; j = risk.argmin(); Y = f(s.x)[:, None] + noise; g = np.array([((Y - h @ Y) ** 2).mean(0) / (1 - d / N) ** 2 for h, d in zip(s.H, s.df)]); g[~s.ok] = np.inf; c = g.argmin(0)
        loss = np.array([W @ (s.P[c[r]] @ Y[:, r] - f(Z)) ** 2 for r in range(REPS)]); jg = np.where(s.ok, risk, np.inf).argmin()
        return [np.sqrt(q) for q in (risk[0], risk[j], bias[j], risk[jg], loss.mean(), loss.max())]


if __name__ == '__main__':
    fits = {'equal': Fit(design()), '3 moved': Fit(design(3))}; noise = SIG * np.random.default_rng(99).normal(size=(N, REPS))
    for k, f in fits.items(): print(k, 'unpenalised gain %.3f' % f.avg[0], 'smallest allowed penalty', LAM[f.ok][0])
    print('columns: no penalty | best penalty (its bias) | best among guarded | guarded GCV (worst trial)')
    for width in (.2, .1):
        for c in (0, .5, .8, .9, .95, 1.):
            f = lambda t: 1 / (1 + ((t - c) / width) ** 2); print('half-width %.1f centre %.2f' % (width, c), ' || '.join('%s %.4f | %.4f (%.4f) | %.4f | %.4f (%.3f)' % (k, *s.study(f, noise)) for k, s in fits.items()))
    f = lambda t: 1 / (1 + ((t - .95) / .1) ** 2); s = fits['equal']; j = np.where(s.ok, ((s.P @ f(s.x) - f(Z)) ** 2) @ W + SIG ** 2 * s.avg, np.inf).argmin(); e = (s.P[j] @ f(s.x) - f(Z)) ** 2 * W
    print('width .1 centre .95: share of squared bias beyond .9:', round(float(e[Z > .9].sum() / e.sum()), 3))
    print('Chebyshev waves cos(m arccos t), whose ripples crowd towards both ends; all are exact degree-m polynomials')
    for m in (8, 12, 16, 20, 24, 28, 32):
        f = lambda t: np.cos(m * np.arccos(np.clip(t, -1, 1))); print('m', m, ' || '.join('%s %.4f | %.4f (%.4f) | %.4f | %.4f (%.3f)' % (k, *s.study(f, noise)) for k, s in fits.items()))
