"""Joint likelihood fit of diffusion D and position noise, all frames kept.
CC0. NumPy and SciPy; prints results; writes no files.
Increments have a tridiagonal covariance that a sine transform diagonalises:
  variance_j = 2 D dt + 2 s2 (1 - cos(pi j / (n + 1))),  s2 = noise variance.
"""
import math
import numpy as np
from scipy.fft import dst

D, S2, T = .2, .0025, 10
FLOOR = 1e-9


def design(n, dt):
    c = 1 - np.cos(np.pi * np.arange(1, n + 1) / (n + 1))
    return np.stack([np.full(n, 2 * dt), 2 * c])            # d variance / d (D, s2)


def bound(n, dt):
    """Smallest SD an unbiased estimate can have, with the noise level unknown / known."""
    g = design(n, dt); v = D * g[0] + S2 * g[1]
    info = (g / v) @ (g / v).T / 2
    return math.sqrt(np.linalg.inv(info)[0, 0]), 1 / math.sqrt(info[0, 0])


def fit(power, dt):
    """Fisher scoring on each row of squared sine coefficients."""
    n = power.shape[1]; g = design(n, dt)
    m = np.stack([power.mean(1), (power * g[1]).mean(1)])   # moment start
    a = np.array([[2*dt, g[1].mean()], [2*dt*g[1].mean(), (g[1]**2).mean()]])
    th = np.linalg.solve(a, m).T
    th = np.maximum(th, [1e-3, 1e-5]); last = None
    for _ in range(100):
        v = th @ g
        w = 1 / v**2
        info = np.einsum('an,tn,bn->tab', g, w, g)
        rhs = np.einsum('an,tn->ta', g, w * power)
        new = np.linalg.solve(info, rhs[..., None])[..., 0]
        low = new[:, 1] < FLOOR                            # noise cannot be negative
        new[low, 1] = FLOOR
        new[low, 0] = ((rhs[:, 0] - info[:, 0, 1] * FLOOR) / info[:, 0, 0])[low]
        new = np.clip(new, th / [4, 1e9], th * 4)
        new[:, 1] = np.maximum(new[:, 1], FLOOR)
        last = np.abs(new / th - 1).max(); th = new
        if last < 1e-10: break
    return th, last


def moment(x, dt):
    return ((x**2).mean(1) + 2 * (x[:, 1:] * x[:, :-1]).mean(1)) / (2 * dt)


if __name__ == '__main__':
    n, dt, trials = 10000, .001, 4096; rng = np.random.default_rng(1001)
    got = {k: [] for k in ('moment 1', 'moment 10', 'fit 1', 'fit 10', 'fit 100', 'noise 1')}
    worst = {1: 0, 10: 0, 100: 0}; edge = {1: 0, 10: 0, 100: 0}
    for _ in range(trials // 128):
        path = np.cumsum(rng.normal(0, math.sqrt(2*D*dt), (128, n + 1)), 1)
        obs = path + rng.normal(0, math.sqrt(S2), path.shape)
        for s in (1, 10, 100):
            x = np.diff(obs[:, ::s], axis=1)
            th, err = fit(dst(x, type=1, norm='ortho')**2, dt * s); worst[s] = max(worst[s], err); edge[s] += int((th[:, 1] < 1e-8).sum())
            got[f'fit {s}'] += list(th[:, 0])
            if s == 1: got['noise 1'] += list(np.sqrt(th[:, 1]))
            if s < 100: got[f'moment {s}'] += list(moment(x, dt * s))
    print('largest last relative step', worst, 'fits with noise at zero', edge)
    for k, v in got.items():
        v = np.array(v)
        print(f'{k:10s} mean {v.mean():.5f} +/- {v.std()/64:.5f}  SD {v.std(ddof=1):.5f}', 'min', v.min())
    a, b = np.array(got['fit 1']), np.array(got['moment 10'])
    print('fit closer than stride-10 moment:', np.mean(abs(a - D) < abs(b - D)))
    print('dt, best possible SD unknown noise, known noise, small-dt formula, corrected moment SD')
    for dt in (1, .1, .01, .001, .0001, .00001):
        n = round(T / dt)
        f = math.sqrt(2 * (2*D)**1.5 * math.sqrt(S2 * dt) / T)
        mo = math.sqrt((6*D*D*dt + 4*D*S2 + 2*S2*S2/dt) / T)
        print(dt, *(round(q, 5) for q in (*bound(n, dt), f, mo)))
    print('best any spacing can do for the moment estimate:', math.sqrt(D*S2*(4 + 4*math.sqrt(3))/T), 'at', S2/(math.sqrt(3)*D))
