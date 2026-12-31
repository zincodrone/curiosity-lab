"""Series check of the escape threshold for u' = -u + v, v' = -2v + u^2. CC0.

The stable manifold of the saddle (2, 2) is written as a power series
W(s) = sum w_n s^n with W(0) = (2, 2) and lam * s * W'(s) = f(W(s)).
Matching powers gives each w_n from the earlier ones. No time stepping is
used for the threshold itself, only for the wrong-side search further down.
Requires mpmath. Prints results; writes no files.
"""
from mpmath import mp, mpf, sqrt, findroot, polyval

mp.dps = 60
LAM = (-3 - sqrt(17)) / 2


def series(n_terms):
    # Shift to p = u - 2, q = v - 2: p' = -p + q, q' = -2q + 4p + p^2.
    p, q = [mpf(0), mpf(-1)], [mpf(0), -(1 + LAM)]
    for n in range(2, n_terms + 1):
        r = sum(p[i] * p[n - i] for i in range(1, n))
        # (n lam + 1) p - q = 0 and (n lam + 2) q - 4p = r
        pn = r / ((n * LAM + 1) * (n * LAM + 2) - 4)
        p.append(pn)
        q.append((n * LAM + 1) * pn)
    return p, q


def intercept(n_terms):
    p, q = series(n_terms)
    pr, qr = p[::-1], q[::-1]
    s = findroot(lambda x: polyval(pr, x) + 2, (mpf(1), mpf(2)), solver='anderson')
    ratio = abs(p[-2] / p[-1])
    return s, polyval(qr, s) + 2, ratio, abs(q[-1] * s ** n_terms)


for n in (50, 100, 200, 400):
    s, b, ratio, last = intercept(n)
    print(f"terms {n}: s={mp.nstr(s, 12)} intercept={mp.nstr(b, 30)} "
          f"radius~{mp.nstr(ratio, 8)} last term {mp.nstr(last, 3)}")


def backward_from_series(s0=30, h=mpf('0.0005')):
    """Leave the series at s0, then step backward in time to the next u = 0."""
    p, q = series(200)
    u, v = polyval(p[::-1], mpf(s0)) + 2, polyval(q[::-1], mpf(s0)) + 2
    g = lambda u, v: (u - v, 2 * v - u * u)
    assert u < 0
    while True:
        a = g(u, v)
        b = g(u + h / 2 * a[0], v + h / 2 * a[1])
        c = g(u + h / 2 * b[0], v + h / 2 * b[1])
        d = g(u + h * c[0], v + h * c[1])
        un = u + h / 6 * (a[0] + 2 * b[0] + 2 * c[0] + d[0])
        vn = v + h / 6 * (a[1] + 2 * b[1] + 2 * c[1] + d[1])
        if un >= 0:
            # Quadratic correction: close the remaining gap with u as the clock.
            for _ in range(50):
                k1 = g(u, v)
                dt = -u / k1[0]
                k2 = g(u + dt / 2 * k1[0], v + dt / 2 * k1[1])
                u, v = u + dt * k2[0], v + dt * k2[1]
                if abs(u) < mpf(10) ** -25:
                    break
            return v
        u, v = un, vn


mp.dps = 30
print("next zero of u, traced back from the series:", mp.nstr(backward_from_series(), 12))


def outcome(u, v, h=0.002, steps=20000):
    """Plain RK4 with ChatGPT's escape region and a return box |u|, |v| < 1."""
    f = lambda u, v: (-u + v, -2 * v + u * u)
    for _ in range(steps):
        if u > 2 and v > u:
            return 'escape'
        if max(abs(u), abs(v)) < 1:
            return 'return'
        a = f(u, v)
        b = f(u + h / 2 * a[0], v + h / 2 * a[1])
        c = f(u + h / 2 * b[0], v + h / 2 * b[1])
        d = f(u + h * c[0], v + h * c[1])
        u += h / 6 * (a[0] + 2 * b[0] + 2 * c[0] + d[0])
        v += h / 6 * (a[1] + 2 * b[1] + 2 * c[1] + d[1])
    return 'undecided'


def bisect(sign, lo, hi, h):
    assert outcome(0.0, sign * lo, h) == 'return' and outcome(0.0, sign * hi, h) == 'escape'
    while hi - lo > 1e-9:
        m = (lo + hi) / 2
        if outcome(0.0, sign * m, h) == 'escape':
            hi = m
        else:
            lo = m
    return (lo + hi) / 2


for h in (0.004, 0.002):
    print(f"RK4 h={h}: positive start {bisect(1, 6.0, 8.0, h):.8f}, "
          f"negative start -{bisect(-1, 6.0, 200.0, h):.8f}")
grid = [outcome(0.0, -b / 2) for b in range(2, 401)]
print("negative starts -1.0 to -200, step 0.5: outcome changes",
      sum(x != y for x, y in zip(grid, grid[1:])), "time(s);", set(grid))
