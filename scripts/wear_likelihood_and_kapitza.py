"""(1) How much better than Kendall's tau can pair data do? (2) Limits of upright Kapitza stability.
CC0. NumPy and SciPy; fixed seeds; writes no files.
"""
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq, minimize
from scipy.special import mathieu_a, mathieu_b
from scipy.stats import kendalltau


def loglik(b, r, t, u):
    """Pair density for population rate r and wear b (shape r / b); b = 0 is independence."""
    if b < 1e-7: return np.sum(2 * np.log(r) - r * (t + u))
    return np.sum(np.log(r * (r + b)) + b * (t + u) - (r / b + 2) * np.log(np.exp(b * t) + np.exp(b * u) - 1))


def fit(t, u):
    r0 = 1 / np.mean(np.r_[t, u])
    s = minimize(lambda p: -loglik(abs(p[0]), np.exp(p[1]), t, u) / len(t), (.4, np.log(r0)), method='Nelder-Mead', options=dict(xatol=1e-4, fatol=1e-9))
    b, r = abs(s.x[0]), np.exp(s.x[1]); return b, r, 2 * (loglik(b, r, t, u) - loglik(0, r0, t, u))


def wear():
    rng = np.random.default_rng(5); a, b = 2., .5
    def pairs(n, linked): 
        if not linked: return rng.exponential(size=(2, n))
        return np.log1p(rng.exponential(size=(2, n)) / rng.gamma(a, size=n)) / b
    for n, reps in ((50, 1000), (100, 1000), (1000, 300)):
        rows = []
        for linked in (False, True):
            v = []
            for _ in range(reps):
                t, u = pairs(n, linked); f = fit(t, u); tau = kendalltau(t, u).statistic; rho = 2 / (t.mean() + u.mean())
                v.append((tau, np.corrcoef(t, u)[0, 1], f[2] if f[0] > 1e-4 else 0, max(0, 2 * rho * tau / (1 - tau)), f[0]))
            rows.append(np.array(v))
        cut = np.quantile(rows[0][:, :3], .95, axis=0); q = np.quantile(rows[1][:, 3:], [.05, .5, .95], axis=0).round(3)
        print('pairs', n, 'power at 5%: tau, Pearson, likelihood', (rows[1][:, :3] > cut).mean(0).round(3), '| b from tau 5/50/95%', q[:, 0], 'from likelihood', q[:, 1], flush=True)


def edges(W):
    low = brentq(lambda k: mathieu_a(0, 2 * k / W) + 4 / W**2, 1e-6, 5 * W + 5); high = brentq(lambda k: mathieu_b(1, 2 * k / W) + 4 / W**2, 1e-6, 5 * W + 5)
    return low, high


def escape(W, k, phase, th0, slow_time=60):
    f = lambda t, y: [y[1], (1 - k * W * np.cos(W * t + phase)) * np.sin(y[0])]
    hit = lambda t, y: abs(y[0]) - np.pi * .75
    hit.terminal = True
    return solve_ivp(f, (0, slow_time), [th0, 0], events=hit, method='DOP853', rtol=1e-8, atol=1e-10).status == 1


def kapitza():
    print('Omega  lower edge (exact, sqrt(2+7/(4W^2)))  upper edge (exact, upper/W, .454W+1.67/W)')
    for W in (1, 2, 3, 5, 10, 40):
        lo, hi = edges(W); print(f'{W:4} {lo:9.5f} {np.sqrt(2 + 1.75/W**2):9.5f} {hi:10.5f} {hi/W:8.5f} {.454*W + 1.67/W:9.5f}')
    grid = [(W, k) for W in np.linspace(1, 12, 45) for k in np.linspace(0, 4, 41)]; wrong = simple = below = above = 0
    for W, k in grid:
        q, a = 2 * k / W, -4 / W**2; n = 0; st = False
        for m in range(8):
            if k and mathieu_a(m, q) < a < mathieu_b(m + 1, q): st = True
        avg = k > 2**.5; wrong += st != avg; above += (st != avg) and k > edges(W)[1] ; simple += st != (2 + 1.75 / W**2 < k * k and k < .454 * W + 1.67 / W)
    print('grid points', len(grid), 'averaging wrong', wrong, 'of these past the upper edge', above, '| two-edge rule wrong', simple)
    k = 3.; top = k * k / 4 + 1 / k**2
    for ph in (0, np.pi / 4, np.pi / 2):
        g = lambda th: np.cos(th) + k * k / 4 * np.sin(th)**2 * (1 + 2 * np.sin(ph)**2) - top
        peak = np.arccos(2 / k**2); pred = peak if ph == 0 else brentq(g, 1e-3, np.arccos(min(1, 2 / (k**2 * (1 + 2 * np.sin(ph)**2)))) )
        out = []
        for W in (20, 80):
            lo, hi = .05, 1.5
            for _ in range(9): mid = (lo + hi) / 2; lo, hi = (lo, mid) if escape(W, k, ph, mid) else (mid, hi)
            out.append(round(np.degrees((lo + hi) / 2), 1))
        print(f'release at rest, drive phase {np.degrees(ph):.0f} deg: largest safe angle predicted {np.degrees(pred):.1f}, measured at Omega 20, 80: {out}', flush=True)


if __name__ == '__main__': wear(); kapitza()
