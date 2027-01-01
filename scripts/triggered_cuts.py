"""Which infection counts should trigger a contact cut?  SIS, R = 2 uncut, recovery rate 1, start at N/2.
CC0. NumPy and SciPy; writes no files.  Cost = expected time spent in a full cut until clearance
(a partial cut u costs u per unit of time).  The clearance time is linear in u state by state, so the
best trade-off for any price on cutting uses only full cuts and no cuts; policy iteration finds it.
"""
import numpy as np
from scipy.linalg import expm, solve


def gen(n, u):
    i = np.arange(1, n + 1.); up = 2 * (1 - u) * i * (1 - i / n)
    return np.diag(-up - i) + np.diag(up[:-1], 1) + np.diag(i[1:], -1)


def value(n, u):
    """Mean clearance time and mean cost from every state, for a cut u[i] used in state i."""
    u = np.broadcast_to(np.asarray(u, float), (n,)); A = -gen(n, u); return solve(A, np.ones(n)), solve(A, u)


def best(n, price):
    i = np.arange(1, n + 1.); u = np.zeros(n)
    for _ in range(200):
        t, c = value(n, u); v = t + price * c; rise = np.r_[v[1:] - v[:-1], 0]
        new = (2 * i * (1 - i/n) * rise > price + 1e-12).astype(float)     # gain from cutting beats its price
        if (new == u).all(): return u
        u = new
    raise RuntimeError


def periodic(n, period, duty=.25, nodes=40):
    """Start phase uniform: mean clearance time and mean cost of the clock-driven full cuts."""
    low, high = duty * period, (1 - duty) * period; I = np.eye(n); one = np.ones(n); A, B = gen(n, 1.), gen(n, 0.)
    L, H = expm(A*low), expm(B*high); rl, rh = solve(-A, (I-L) @ one), solve(-B, (I-H) @ one)
    tl, cl = solve(I - L@H, rl + L@rh), solve(I - L@H, rl); th, ch = rh + H@tl, H@cl
    x, w = np.polynomial.legendre.leggauss(nodes); T = C = 0
    for z, k in zip((x+1)/2, w/2):
        P = expm(A*low*z); r = solve(-A, (I-P) @ one); T = T + duty*k*(r + P@th); C = C + duty*k*(r + P@ch)
        P = expm(B*high*z); r = solve(-B, (I-P) @ one); T = T + (1-duty)*k*(r + P@tl); C = C + (1-duty)*k*(P@cl)
    return T, C


def sim(n, u, rng, reps=20000):
    i = np.full(reps, n // 2); t = np.zeros(reps); c = np.zeros(reps); u = np.r_[0, u]
    while (i > 0).any():
        a = np.flatnonzero(i); z = i[a]; up = 2*(1-u[z])*z*(1-z/n); d = rng.exponential(1/(up+z)); t[a] += d; c[a] += d*u[z]
        i[a] += np.where(rng.random(len(a)) < up/(up+z), 1, -1)
    return t.mean(), t.std()/reps**.5, c.mean(), c.std()/reps**.5


if __name__ == '__main__':
    n = 20; s = n//2 - 1; f = lambda x: (round(float(x[0][s]), 3), round(float(x[1][s]), 3))
    print('no cut', f(value(n, 0)), 'constant quarter cut', f(value(n, .25)), 'full', f(value(n, 1)))
    for p in (1, 5, 10, 20, 40, 80): print('clock, period', p, f(periodic(n, p)))
    i = np.arange(1, n + 1)
    print('constant cut u:', [(u, *f(value(n, u))) for u in (.1, .25, .4, .5, .75)])
    for name, g in (('cut when i <= k', lambda k: i <= k), ('cut when i >= k', lambda k: i >= k)):
        print(name, [(k, *f(value(n, g(k)))) for k in (1, 2, 3, 4, 5, 6, 8, 10, 12, 14)])
    for n in (20, 40, 60):
        i = np.arange(1, n + 1); s = n//2 - 1; seen = None; print('optimal sets, N =', n)
        for price in np.geomspace(1e6, 1e-3, 400):
            u = best(n, price); k = tuple(i[u > 0].tolist())
            if k != seen: seen = k; t, c = value(n, u); print('  price %.3g' % price, 'cut in', (k[0], k[-1], len(k)) if k else None, 'time', round(float(t[s]), 3), 'cost', round(float(c[s]), 3))
    rng = np.random.default_rng(5); print('simulation, cut when i <= 3', [round(float(x), 3) for x in sim(20, (np.arange(1, 21) <= 3)*1., rng)])
