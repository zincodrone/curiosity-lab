"""(1) Is the best cut set always one block of low counts?  (2) Report delays with the trigger retuned.
(3) Random switching between the shears A = [[a, c], [0, a]] and B = A^T.
CC0. NumPy and SciPy; writes no files.
"""
import numpy as np
from scipy.linalg import expm, solve
from scipy.optimize import brentq


def gen(n, R, u=0):
    i = np.arange(1, n + 1.); up = R * (1 - np.broadcast_to(u, n)) * i * (1 - i / n)
    return np.diag(-up - i) + np.diag(up[:-1], 1) + np.diag(i[1:], -1)


def best(n, R, price):
    """Exact optimum.  With d_i = V_i - V_(i-1):  i d_i = 1 + min(price, g_i),  g_i = R i (1 - i/n) d_(i+1); cut where g_i > price."""
    g = np.zeros(n + 1); d = 1 / n
    for i in range(n - 1, 0, -1): g[i] = R * i * (1 - i/n) * d; d = (1 + min(price, g[i])) / i
    return g[1:]


def latched(k, tau, fixed, n=20, start=10):
    """Report sent on first reaching k (at once if k = start); cut for good when it arrives."""
    q = gen(n, 2); h = np.cumsum(1 / np.arange(1., n + 1))
    wait = solve(-q[k:, k:], np.ones(n - k))[start - k - 1] if k < start else 0.
    if tau == 0: return wait + h[k-1], h[k-1]
    if fixed: P = expm(q * tau); during = solve(-q, (np.eye(n) - P) @ np.ones(n)); cost = P @ h
    else: M = np.eye(n) / tau - q; during = solve(M, np.ones(n)); cost = solve(M, h / tau)
    return float(wait + during[k-1] + cost[k-1]), float(cost[k-1])


def growth(k, s, rng, chains=4000, steps=3000, burn=100):
    """Mean log growth per step of products of [[1,k],[0,1]] and its transpose, switching with probability s."""
    x = np.ones(chains); y = np.ones(chains); m = rng.random(chains) < .5; tot = np.zeros(chains)
    for t in range(steps + burn):
        m ^= rng.random(chains) < s
        x, y = np.where(m, x + k*y, x), np.where(m, y, y + k*x); z = x + y; x /= z; y /= z
        if t >= burn: tot += np.log(z)
    tot /= steps; return tot.mean(), tot.std() / chains**.5


if __name__ == '__main__':
    bad = tests = 0
    for n in (2, 3, 5, 8, 12, 20, 30, 45, 100, 300):
        for R in (.5, .8, 1.2, 1.5, 2, 3, 5, 10):
            for price in np.geomspace(1e-4, 1e9, 130):
                g = best(n, R, price); on = np.flatnonzero(g > price); tests += 1
                turn = np.flatnonzero(np.diff(g[::-1]) < 0)           # once g falls (going down in i) it must keep falling
                bad += (len(on) > 0 and on[-1] - on[0] + 1 != len(on)) or (len(turn) > 0 and (np.diff(g[::-1])[turn[0]:] > 1e-12 * g.max()).any())
    print('policies', tests, 'violations', bad)
    for p in (29.3, 23.8, 18.3, 12.7): print('N=20 R=2 price', p, 'cut in', (np.flatnonzero(best(20, 2, p) > p) + 1).tolist())
    clock = 9.724261371615645
    for fixed in (False, True):
        print('fixed delay' if fixed else 'exponential delay')
        for k in range(3, 11):
            f = lambda t: latched(k, t, fixed)[0] - clock
            if f(0) < 0: t = brentq(f, 0, 60); print('  trigger', k, 'zero delay', [round(x, 3) for x in latched(k, 0, fixed)], 'matches the clock at delay', round(t, 3), 'cost', round(latched(k, t, fixed)[1], 3))
    rng = np.random.default_rng(7); a = .5
    for s in (1., .9, .7, .5, .3, .1):
        g, e = growth(1.8, s, rng); lo, hi = .5, 4.
        for _ in range(9): c = (lo + hi) / 2; lo, hi = (lo, c) if growth(c / a, s, np.random.default_rng(1), 1000, 1000)[0] + np.log(a) > 0 else (c, hi)
        print('switch prob', s, 'factor per step at c=.9: %.4f +- %.4f' % (a*np.exp(g), a*np.exp(g)*e), 'typical growth starts near c =', round((lo + hi) / 2, 2), flush=True)
