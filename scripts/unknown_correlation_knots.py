"""Choosing knot spacing when neighbouring noise is correlated and the correlation is NOT known.  One record, n = 129.
CC0. NumPy and SciPy; writes no files.  Noise covariance sigma^2 rho^|i-j|.  Rules compared on the same records:
 plain leave-one-out; the covariance correction 2 trace(B Sigma) / n with the true covariance, and with one estimated from the
 record (spacing by BIC, then likelihood, or likelihood adjusted for the fitted curve);
 leave-one-out with h neighbours each side also removed; likelihood of curve and correlation together (AICc, BIC).
"""
import numpy as np
from scipy.interpolate import BSpline

N = 129; SIG = .03; REPS = 1500; MS = [2, 4, 8, 16, 32]; GRID = np.r_[np.arange(0, .9, .05), .9, .925, .95, .965, .98, .99]
X = np.linspace(-1, 1, N); T = np.linspace(-1, 1, 1001); LAG = abs(np.subtract.outer(np.arange(N), np.arange(N)))


def basis(m, x):
    return BSpline.design_matrix(x, np.r_[[X[0]] * 4, X[m:-1:m], [X[-1]] * 4], 3).toarray()


def held_out(V, h):
    """Rows predict each point without it and its h neighbours each side; None if some curve piece loses all its data."""
    B = np.zeros((N, N))
    for i in range(N):
        keep = LAG[i] > h; A = V[keep]
        if np.linalg.matrix_rank(A) < V.shape[1]: return None
        B[i, keep] = V[i] @ np.linalg.pinv(A)
    return B


def whiten(Y, r):
    W = np.array(Y, float); W[1:] = (Y[1:] - r * Y[:-1]) / np.sqrt(1 - r * r); return W


def fit_ml(Y, V, reml=False):
    """-2 log likelihood (constant dropped), best rho, best variance, for each record; reml allows for the fitted curve."""
    K = V.shape[1] if reml else 0
    best = np.full(Y.shape[1], np.inf); rho = np.zeros(Y.shape[1]); var = np.zeros(Y.shape[1])
    for r in GRID:
        Q, R = np.linalg.qr(whiten(V, r)); W = whiten(Y, r); s = ((W ** 2).sum(0) - ((Q.T @ W) ** 2).sum(0)) / (N - K); d = (N - K) * np.log(s) + (N - 1) * np.log(1 - r * r) + (2 * np.log(abs(np.diag(R))).sum() if reml else 0); b = d < best; best[b] = d[b]; rho[b] = r; var[b] = s[b]
    return best, rho, var


if __name__ == '__main__':
    rng = np.random.default_rng(31337); Vs = [basis(m, X) for m in MS]; Ts = [basis(m, T) for m in MS]; fits = [t @ np.linalg.pinv(v) for t, v in zip(Ts, Vs)]; held = {h: [held_out(v, h) for v in Vs] for h in (0, 3, 8)}; par = np.array([v.shape[1] for v in Vs])
    print('parameters', par.tolist(), ' spacings usable with h neighbours removed:', {h: [m for m, b in zip(MS, B) if b is not None] for h, B in held.items()})
    tr = np.array([[np.trace(B @ (r ** LAG)) for r in GRID] for B in held[0]])
    for rho in (0., .5, .9, .97):
        L = np.linalg.cholesky(rho ** LAG + 1e-14 * np.eye(N)); E = SIG * L @ rng.normal(size=(N, REPS))
        for name, f in (('exp', np.exp), ('peak', lambda z: 1 / (1 + 25 * z * z))):
            Y = f(X)[:, None] + E; loss = np.array([((A @ Y - f(T)[:, None]) ** 2).mean(0) for A in fits]); cv = lambda Bs: np.array([((Y - B @ Y) ** 2).mean(0) if B is not None else np.full(REPS, np.inf) for B in Bs])
            base = cv(held[0]); ml = [fit_ml(Y, v) for v in Vs]; dev, rh, va = [np.array([q[k] for q in ml]) for k in range(3)]; k = (par + 2)[:, None]; aicc = dev + 2 * k * N / (N - k - 1); bic = dev + k * np.log(N); j = np.arange(REPS)
            pick = bic.argmin(0); rhat = rh[pick, j]; vhat = va[pick, j] * (N / (N - par[pick])); gi = np.searchsorted(GRID, rhat - 1e-9)
            re = [fit_ml(Y, v, True) for v in Vs]; rr = np.array([q[1] for q in re])[pick, j]; rv = np.array([q[2] for q in re])[pick, j]; gr = np.searchsorted(GRID, rr - 1e-9)
            rules = {'plain': base, 'true correction': base + 2 * SIG ** 2 * np.array([np.trace(B @ (rho ** LAG)) for B in held[0]])[:, None] / N, 'estimated correction': base + 2 * vhat * tr[:, gi] / N, 'adjusted estimate': base + 2 * rv * tr[:, gr] / N, 'remove 3': cv(held[3]), 'remove 8': cv(held[8]), 'likelihood AICc': aicc, 'likelihood BIC': bic}
            print('rho', rho, name, ' best fixed m', MS[loss.mean(1).argmin()], 'error %.5f' % np.sqrt(loss.mean(1).min()), ' rho estimate quartiles', np.quantile(rhat, [.25, .5, .75]), 'adjusted', np.quantile(rr, [.25, .5, .75]))
            for q, s in rules.items(): c = s.argmin(0); print('   %-21s error %.5f  picks' % (q, np.sqrt(loss[c, j].mean())), np.bincount(c, minlength=5).tolist())
