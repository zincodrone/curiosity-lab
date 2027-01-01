"""(1) Decay at the exact onset of the ring. (2) What a CHSH test of a dephased pair costs.
CC0. NumPy and SciPy; fixed seed; writes no files.
State: ZZ correlation 1, XX correlation c, YY correlation -c (ideal measurements).
Settings: Alice Z, X; Bob at angles +b, -b from Z in the Z-X plane.
"""
from itertools import product
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import brentq, minimize_scalar


def critical(gamma, gyro):
    """w'' + (gamma + i gyro) w' + |w|^2 w = 0, the case of zero effective stiffness."""
    f = lambda t, y: [y[2], y[3], -(y[0]**2 + y[1]**2) * y[0] - gamma * y[2] + gyro * y[3],
                      -(y[0]**2 + y[1]**2) * y[1] - gamma * y[3] - gyro * y[2],
                      (y[0] * y[3] - y[1] * y[2]) / (y[0]**2 + y[1]**2)]
    t = np.array([0, 1e3, 1e4, 1e5]); s = solve_ivp(f, (0, 1e5), [1, 0, 0, 0, 0], t_eval=t, method='LSODA', rtol=1e-10, atol=1e-13)
    r2 = s.y[0]**2 + s.y[1]**2; D = gamma**2 + gyro**2
    print('critical: r^2 t', (r2 * t)[1:].round(4), 'predicted', round(D / (2 * gamma), 4),
          '| angle per factor 10', np.diff(s.y[4][1:]).round(3), 'predicted', round(gyro / (2 * gamma) * np.log(10), 3))


def chsh(c, a0, a1, b0, b1):
    e = lambda a, b: np.cos(a) * np.cos(b) + c * np.sin(a) * np.sin(b)
    return e(a0, b0) + e(a0, b1) + e(a1, b0) - e(a1, b1)


def cost(c, b, split):
    """Total pairs times (S - 2)^2 / z^2, divided out: pairs needed per z^2."""
    m = 2 * (np.cos(b) + c * np.sin(b)) - 2
    if m <= 0: return np.inf
    sd = np.array([abs(np.sin(b))] * 2 + [np.sqrt(1 - (c * np.sin(b))**2)] * 2)
    return (sd.sum()**2 if split else 4 * (sd**2).sum()) / m**2


def tolerance(c):
    """Largest error that may hit all four angles in any direction (grid of signs and halves)."""
    b = np.arctan(c); g = np.array(list(product((-1, -.5, 0, .5, 1), repeat=4)))
    worst = lambda d: min(chsh(c, d * x[0], np.pi / 2 + d * x[1], b + d * x[2], -b + d * x[3]) for x in g) - 2
    return brentq(worst, 1e-9, 1.5 * b)


if __name__ == '__main__':
    for gamma in (.2, .05): critical(gamma, 5**.5)
    print('   c  angle(opt)  45deg,equal  tuned,equal  tuned,split  witness  c^4*split  common err  any err')
    for c in (1, .5, .4, .25, .1, .03):
        best = {s: minimize_scalar(lambda b: cost(c, b, s), bounds=(1e-6, 2 * np.arctan(c) - 1e-6), method='bounded', options=dict(xatol=1e-10)) for s in (0, 1)}
        # Entanglement witness XX - YY + ZZ > 1 with the split matched to the spreads (ZZ has none).
        w = (2 * np.sqrt(1 - c * c))**2 / (2 * c)**2
        print(f'{c:5} {np.degrees(best[1].x):8.2f} {cost(c, np.pi/4, 0):12.4g} {best[0].fun:12.4g} {best[1].fun:12.4g} {w:9.4g} {c**4*best[1].fun:8.3f}'
              f' {np.degrees(np.arctan(c)):10.3f} {np.degrees(tolerance(c)):9.3f}')
    c, rng = .25, np.random.default_rng(3); z = 3.0
    r = minimize_scalar(lambda b: cost(c, b, 1), bounds=(1e-6, 2 * np.arctan(c) - 1e-6), method='bounded'); b = r.x; N = z * z * r.fun
    sd = np.array([np.sin(b)] * 2 + [np.sqrt(1 - (c * np.sin(b))**2)] * 2); n = np.ceil(N * sd / sd.sum()).astype(int)
    e = np.array([np.cos(b)] * 2 + [c * np.sin(b)] * 2)
    s = (2 * rng.binomial(n, (1 + e) / 2, (200000, 4)) / n - 1).sum(1)
    print('simulated c=.25, pairs', n.tolist(), 'mean/sd of S-2:', round((s.mean() - 2) / s.std(), 4), 'planned', z)
