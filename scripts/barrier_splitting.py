"""Undamped Kapitza pendulum, k = 3: size of the barrier splitting and how long edge starts survive.
CC0. NumPy and SciPy; writes no files.  q'' = (1 - k W cos W t) sin q, release at rest at t = 0.
The splitting uses the symmetry (q, t) -> (-q, -t): at q = 0, t = 0 the curve leaving the left
barrier and the curve entering the right one meet with slopes s and -s, so s measures the splitting.
"""
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

K = 3.; LAM = np.sqrt(77 / 18)


def flow(y, W, periods):
    def f(t, z):
        g = 1 - K * W * np.cos(W * t); return [z[1], g*np.sin(z[0]), z[3], g*np.cos(z[0])*z[2], z[5], g*np.cos(z[0])*z[4]]
    return solve_ivp(f, (0, periods * 2 * np.pi / W), y, method='DOP853', rtol=1e-13, atol=1e-15).y[:, -1]


def splitting(W):
    # periodic orbit on the barrier; at t = 0 it has v = 0 by symmetry in time
    def r(q): return flow([q, 0, 1, 0, 0, 1], W, 1)[1]
    grid = np.linspace(.9, 2.6, 60); val = [r(g) for g in grid]; roots = [brentq(r, a, b, xtol=1e-15, rtol=1e-14) for a, b, x, y in zip(grid, grid[1:], val, val[1:]) if x * y < 0]
    tr = lambda g: (lambda z: z[2] + z[5])(flow([g, 0, 1, 0, 0, 1], W, 1))
    roots = [g for g in roots if tr(g) > 2 and abs(flow([g, 0, 1, 0, 0, 1], W, 1)[0] - g) < 1e-9]
    g = min(roots, key=lambda g: abs(g - np.arccos(2/9) - K / W * .975))
    z = flow([g, 0, 1, 0, 0, 1], W, 1); M = np.array([[z[2], z[4]], [z[3], z[5]]])
    assert abs(np.linalg.det(M) - 1) < 1e-8 and abs(z[0] - g) < 1e-9
    w, V = np.linalg.eig(M); w = w.real; V = V.real; i = np.argmax(abs(w)); mu = w[i]; e = V[:, i] * np.sign(V[0, i])
    n = int(np.ceil(np.log(1e5) / np.log(mu)))
    end = lambda d: flow([-g + d*e[0], d*e[1], e[0], e[1], 0, 0], W, n)
    ds = 1e-5 * mu ** np.linspace(0, 1.0, 12)
    for n in range(n, n + 4):
        q = [end(d)[0] for d in ds]
        for a, b, x, y in zip(ds, ds[1:], q, q[1:]):
            if x * y < 0 and abs(x) < 1.5 and abs(y) < 1.5:
                z = end(brentq(lambda d: end(d)[0], a, b, xtol=1e-19, rtol=1e-13)); return g, np.log(mu) * W / 2 / np.pi, z[1], z[3] / z[2]
    return g, np.log(mu) * W / 2 / np.pi, np.nan, np.nan


W1 = 1 / (2 - 2 ** (1/3)); C = [W1/2, (1 - W1)/2, (1 - W1)/2, W1/2]; D = [W1, 1 - 2*W1, W1]


def survive(a, W, periods, steps=64):
    """Symplectic fourth order; period number of first passing 135 degrees (0 if never)."""
    q = a.copy(); v = np.zeros_like(q); out = np.zeros(len(q), int); live = np.arange(len(q)); h = 2 * np.pi / W / steps
    G = [[h * D[j] * (1 - K * W * np.cos(W * h * (i + sum(C[:j+1])))) for j in range(3)] for i in range(steps)]
    for p in range(1, periods + 1):
        gone = np.zeros(len(q), bool)
        for g in G:
            for j in range(3): q += h * C[j] * v; v += g[j] * np.sin(q)
            q += h * C[3] * v; gone |= abs(q) > np.radians(135)
        if gone.any(): out[live[gone]] = p; k = ~gone; q = q[k]; v = v[k]; live = live[k]
        if not len(q): break
    return out


if __name__ == '__main__':
    print('W, barrier angle at t=0, growth rate, speed at top, slope, amplitude 2sv/W, amplitude / exp(-pi W/2 lam)')
    for W in (7, 8, 10, 12, 14, 16, 18, 20):
        g, l, v, s = splitting(W); A = abs(2*s*v/W); print(W, round(np.degrees(g), 2), round(l, 4), round(v, 4), '%.3e %.3e' % (s, A), round(A/np.exp(-np.pi*W/2/l), 2), flush=True)
    for W in (8, 10, 12, 16, 20):
        a = np.arange(.25, 120, .5); n = int(1000 * W / 2 / np.pi); o = survive(np.radians(a), W, n)
        core = a[np.flatnonzero(o)[0]]; last = a[np.flatnonzero(o == 0)[-1]]
        print('W', W, 'first escaping start', core, 'last surviving', last, 'escapees', [float(a[i]) for i in np.flatnonzero(o)][:6], flush=True)
    a = np.round(np.arange(46, 53, .02), 2); T = 2 * np.pi / 8; H = [60, 120, 240, 480, 960, 1920, 3840, 7680]
    for steps in (64, 96):
        o = survive(np.radians(a), 8, int(7680 / T), steps); t = np.where(o, o * T, np.inf)
        print('steps', steps, 'of', len(a), 'starts 46-53 deg, alive at', H, [int((t > h).sum()) for h in H], 'first escape', a[np.flatnonzero(o)[0]], 'whole-run survivors', [(float(x[0]), float(x[-1])) for x in np.split(a[o == 0], np.flatnonzero(np.diff(a[o == 0]) > .021) + 1)][:12], flush=True)
    for x in (47.15, 47.3, 47.65, 47.75): o = survive(np.radians(np.array([x])), 8, int(7680 / T), 96); print(x, 'escapes near', round(o[0] * T, 1))
