"""Series check of the nearest escape boundary for u' = -u + v, v' = -2v + u^2. CC0.

Lengths are in original units: r^2 = u^2/K^2 + v^2/K^4. The boundary is the
stable manifold of (2, 2), written as a power series in s (s > 0 has u < 2).
Requires mpmath. Prints results; writes no files.
"""
from mpmath import mp, mpf, sqrt, findroot, polyval

mp.dps = 50
LAM = (-3 - sqrt(17)) / 2


def series(n_terms):
    p, q = [mpf(0), mpf(-1)], [mpf(0), -(1 + LAM)]
    for n in range(2, n_terms + 1):
        r = sum(p[i] * p[n - i] for i in range(1, n))
        pn = r / ((n * LAM + 1) * (n * LAM + 2) - 4)
        p.append(pn)
        q.append((n * LAM + 1) * pn)
    return p[::-1], q[::-1]


def nearest(k, n_terms, step=mpf(1) / 20, span=30):
    """Scan s in [-span, span], then solve d(r^2)/ds = 0 near the best point."""
    pr, qr = series(n_terms)
    k = mpf(k)
    uv = lambda s: (polyval(pr, s) + 2, polyval(qr, s) + 2)
    r2 = lambda s: (lambda u, v: u * u / k**2 + v * v / k**4)(*uv(s))

    def slope(s):
        # Along the curve, lam * s * d/ds equals the flow, so avoid s = 0 by
        # differentiating the polynomials directly.
        u, du = polyval(pr, s, derivative=True)
        v, dv = polyval(qr, s, derivative=True)
        return (u + 2) * du / k**2 + (v + 2) * dv / k**4

    grid = [i * step for i in range(int(-span / step), int(span / step) + 1)]
    best = min(grid, key=r2)
    s = findroot(slope, (best - step, best + step), solver='anderson')
    u, v = uv(s)
    r = sqrt(r2(s))
    return s, u, v, r, (u / k / r, v / k**2 / r)


for k in (1, 3, 10, 100):
    coarse, fine = nearest(k, 120), nearest(k, 240)
    assert abs(coarse[3] - fine[3]) < mpf(10) ** -25
    s, u, v, r, d = fine
    print(f"K={k}: s={mp.nstr(s, 8)} u={mp.nstr(u, 15)} v={mp.nstr(v, 15)} "
          f"radius={mp.nstr(r, 20)} direction=({mp.nstr(d[0], 7)}, {mp.nstr(d[1], 7)})")

# The saddle itself is stationary when (2, 2) is orthogonal to the stable
# eigenvector (1, 1 + lam) in original units: K^2 = -(1 + lam) = (1 + sqrt 17)/2.
kc = sqrt((1 + sqrt(17)) / 2)
s, u, v, r, d = nearest(kc, 240)
print(f"K*={mp.nstr(kc, 15)}: s={mp.nstr(s, 3)} u={mp.nstr(u, 12)} v={mp.nstr(v, 12)} "
      f"radius={mp.nstr(r, 12)}, saddle radius {mp.nstr(2 * sqrt(1 / kc**2 + 1 / kc**4), 12)}")
for k in (kc - mpf('0.01'), kc + mpf('0.01')):
    print(f"K={mp.nstr(k, 7)}: nearest u={mp.nstr(nearest(k, 240)[1], 9)}")
