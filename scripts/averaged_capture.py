"""Does the averaged damped pendulum already contain the second capture interval?
CC0. NumPy and SciPy; writes no files.
Full: q'' + c q' = (1 - k W cos(W t + p)) sin q.  Averaged: Q'' + c Q' = sin Q - (k^2/4) sin 2Q,
with start Q = a - (k/W) cos p sin a, Q' = k sin p sin a (release at rest at angle a).
"""
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq

K = 3.; SADDLE = np.arccos(2 / K**2)


def full(a, p, c, W, end=120):
    hit = lambda t, y: abs(y[0]) - np.radians(135); hit.terminal = True
    f = lambda t, y: [y[1], (1 - K * W * np.cos(W * t + p)) * np.sin(y[0]) - c * y[1]]
    return solve_ivp(f, (0, end), [a, 0], events=hit, method='DOP853', rtol=1e-10, atol=1e-12, max_step=.25 / W * 6).status == 0


def averaged(a, p, c, W=np.inf, end=50):
    """Vectorised RK4; True where |Q| never passes 135 degrees."""
    q = a - K / W * np.cos(p) * np.sin(a); v = K * np.sin(p) * np.sin(a); f = lambda q, v: np.sin(q) - K * K / 4 * np.sin(2 * q) - c * v
    h = .02; out = np.zeros(np.shape(a), bool)
    for _ in range(int(end / h)):
        a1 = f(q, v); a2 = f(q + h*v/2, v + h*a1/2); a3 = f(q + h*(v/2 + h*a1/4), v + h*a2/2); a4 = f(q + h*(v + h*a2/2), v + h*a3)
        q, v = q + h*v + h*h*(a1 + a2 + a3)/6, v + h*(a1 + 2*a2 + 2*a3 + a4)/6
        out |= abs(q) > np.radians(135); q = np.where(out, np.pi, q); v = np.where(out, 0, v)
    return ~out


def intervals(p, c, W=np.inf):
    a = np.radians(np.arange(.1, 179.95, .1)); s = averaged(a, p, c, W); e = np.flatnonzero(np.diff(s.astype(int)))
    b = [0.] + [round(float(np.degrees(a[i]) + .05), 2) for i in e] + [180.]; keep = s[np.r_[0, e + 1]]
    return [(b[i], b[i+1]) for i in range(len(keep)) if keep[i]]


if __name__ == '__main__':
    print('saddle', np.degrees(SADDLE))
    print('averaged, W infinite; then with the W = 80 shift of the start')
    for c in (0, .1, .2, .4):
        for p in (0, 45, 90, 225, 270, 315): print(c, p, intervals(np.radians(p), c) if c else '', intervals(np.radians(p), c, 80) if c else '', flush=True) if c or p == 0 else None
    for a in (59, 60, 95, 96): print('full W=80 c=.4 phase 225 start', a, 'captured', full(np.radians(a), np.radians(225), .4, 80))
    for W in (80, 320):
        for lo, hi, side in ((58, 66, 1), (88, 99, -1)):
            for _ in range(7): m = (lo + hi) / 2; ok = full(np.radians(m), np.radians(225), .4, W, 30); lo, hi = (m, hi) if ok == (side > 0) else (lo, m)
            print('full W', W, 'boundary near', round((lo + hi) / 2, 2), flush=True)
    for p in (225, 270):
        lo, hi = .3, 1.5
        for _ in range(9): m = (lo + hi) / 2; lo, hi = (m, hi) if len(intervals(np.radians(p), m)) > 1 else (lo, m)
        print('phase', p, 'the gap closes at c =', round((lo + hi) / 2, 3), 'interval then', intervals(np.radians(p), hi))
