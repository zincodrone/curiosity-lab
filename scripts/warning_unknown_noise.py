"""A residual warning for a roughness-penalised fit that needs no knowledge of the noise level.
CC0. Writes no files.  65 equal readings, degree 32, guarded GCV as in peak_near_edge.py.
P projects readings on degree-32 polynomials and R_l = I - H_l.  As H_l = P H_l P, P R_l y = R_l P f + R_l P e and |R_l P e| <= |P e|, for every penalty l at once.
|P e|^2 and |(I-P)y|^2 are independent, so |P e| <= |(I-P)y| sqrt(33/32 F95) with probability >= 95% whatever the noise level, and for any curve f.
"""
import numpy as np
from scipy.linalg import eigh
from scipy.stats import chi2, f as fdist
from peak_near_edge import D, Fit, LAM, N, W, Z, design, legvander

REPS = 2000; s = Fit(design()); X = legvander(s.x, D); Q = np.linalg.qr(X)[0]; P = Q @ Q.T; p = D + 1; I = np.eye(N)
print('checks: H = PHP to', max(abs(h - P @ h @ P).max() for h in s.H), ' largest norm of I-H', max(np.linalg.norm(I - h, 2) for h in s.H))
q = np.sqrt(p / (N - p) * fdist.ppf(.95, p, N - p)); ev = eigh(X.T @ X / N, np.diag(1 / (2 * np.arange(p) + 1)), eigvals_only=True); amp = np.sqrt(ev[-1])
print('ratio bound q %.4f; reading RMS of a degree-32 polynomial is at most %.4f and at least %.5f times its whole-interval RMS' % (q, amp, np.sqrt(ev[0])))


def trial(f, sig, rng):
    fx = f(s.x); Y = fx[:, None] + sig * rng.normal(size=(N, REPS)); g = np.array([((Y - h @ Y) ** 2).mean(0) / (1 - d / N) ** 2 for h, d in zip(s.H, s.df)]); g[~s.ok] = np.inf; c = g.argmin(0); R = I - s.H[c]
    r = np.einsum('rij,jr->ri', R, Y); full = np.linalg.norm(r, axis=1); part = np.linalg.norm(r @ P, axis=1); rest = np.linalg.norm(Y - P @ Y, axis=0); true = np.linalg.norm(R @ fx, axis=1)
    lows = (full - sig * np.sqrt(chi2.ppf(.95, N)), part - sig * np.sqrt(chi2.ppf(.95, p)), part - q * rest)
    bias = np.sqrt(((np.einsum('rzj,j->rz', s.P[c], fx) - f(Z)) ** 2) @ W)
    return [((l > 0).mean() * 100, np.median(np.maximum(l, 0)) / np.sqrt(N), (np.maximum(l, 0) > true + 1e-10).mean() * 100) for l in lows], np.median(true) / np.sqrt(N), np.median(bias)


if __name__ == '__main__':
    print('each: % warned, median lower bound on reading RMS, % bound wrong.  A: whole residual, noise known.  B: polynomial part, noise known.  C: polynomial part, noise unknown')
    T = lambda m, a=1: lambda t: a * np.cos(m * np.arccos(np.clip(t, -1, 1)))
    cases = [('straight line', lambda t: 1 + 2 * t, .03), ('straight line', lambda t: 1 + 2 * t, .3), ('Runge', lambda t: 1 / (1 + 25 * t * t), .03), ('|t| (outside class)', abs, .03), ('wave just outside: cos(40 t)', lambda t: np.cos(40 * t), .03)]
    cases += [('T%d x %.2f' % (m, a), T(m, a), .03) for m, a in ((12, 1), (16, 1), (16, .75), (16, .5), (16, .35), (16, .25), (20, 1), (20, .5), (32, 1), (32, .25))]
    for i, (n, f, sg) in enumerate(cases):
        o, t, b = trial(f, sg, np.random.default_rng(500 + i)); print('%-28s noise %.2f ' % (n, sg), ' | '.join('%5.1f %.4f %.2f' % k for k in o), ' true at readings %.4f, whole interval %.4f' % (t, b))
