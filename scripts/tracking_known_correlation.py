"""Diffusion fits that allow for correlated position errors. CC0.
NumPy and SciPy; prints results; writes no files.
Position error is AR(1): e_t = rho e_(t-1) + innovation of variance q.

Known rho: z_t = step_t - rho step_(t-1) has an exactly tridiagonal covariance,
so a sine transform gives independent terms with variances
  2 D dt (1 + rho^2 - 2 rho c) + 2 q (1 - c),   c = cos(pi j / (n + 1)).
Unknown rho: spectral (Whittle) likelihood of the raw steps, with variances
  2 D dt + 2 q (1 - c) / (1 + rho^2 - 2 rho c).
"""
import math
import numpy as np
from scipy.fft import dst
from scipy.signal import lfilter

D, SIG, T, DT = .2, .05, 10, .001


def cosines(n): return np.cos(np.pi * np.arange(1, n + 1) / (n + 1))


def known(x, dt, rho):
    """Exact likelihood of z; Fisher scoring in (D, q)."""
    z = x[:, 1:] - rho * x[:, :-1]; p = dst(z, type=1, norm='ortho')**2
    c = cosines(z.shape[1]); g = np.stack([2*dt*(1 + rho*rho - 2*rho*c), 2*(1 - c)])
    th = np.tile([.3, SIG**2], (len(x), 1)).astype(float)
    for _ in range(200):
        w = 1 / (th @ g)**2
        new = np.linalg.solve(np.einsum('an,tn,bn->tab', g, w, g),
                              np.einsum('an,tn->ta', g, w * p)[..., None])[..., 0]
        new = np.clip(new, th / 4, th * 4); e = abs(new / th - 1).max(); th = new
        if e < 1e-10: return th[:, 0]
    raise RuntimeError('no convergence')


def spectrum(th, c, dt):
    d, q, r = (th[:, i:i+1] for i in range(3)); b = 1 + r*r - 2*r*c; a = 2*(1 - c)
    v = 2*dt*d + q*a/b
    return v, np.stack([np.full_like(v, 2*dt), a/b, -q*a*(2*r - 2*c)/b**2])


def whittle(x, dt, rho=None):
    """Fits (D, q) at fixed rho, or (D, q, rho) when rho is None."""
    n = x.shape[1]; p = dst(x, type=1, norm='ortho')**2; c = cosines(n)
    k = 3 if rho is None else 2; r0 = .1 if rho is None else rho
    th = np.tile([.3, SIG**2, r0], (len(x), 1)).astype(float)
    val = lambda t: np.sum(np.log(v := spectrum(t, c, dt)[0]) + p / v, 1) / 2
    old = val(th)
    for _ in range(300):
        v, g = spectrum(th, c, dt); g = g[:k]
        step = np.linalg.solve(np.einsum('atn,tn,btn->tab', g, 1/v**2, g),
                               np.einsum('atn,tn->ta', g, (p - v)/v**2)[..., None])[..., 0]
        size = np.ones(len(x))
        for _ in range(40):
            new = th.copy(); new[:, :k] += size[:, None] * step
            ok = (new[:, 0] > 0) & (new[:, 1] > 0) & (abs(new[:, 2]) < .999)
            f = np.where(ok, val(np.where(ok[:, None], new, th)), np.inf)
            bad = f > old + 1e-9
            if not bad.any(): break
            size[bad] /= 2
        new[bad] = th[bad]; old = np.minimum(old, f)
        e = abs(new - th).max(0) / [D, SIG**2, 1]; th = new
        if e.max() < 1e-7: return th, old
    raise RuntimeError('no convergence')


def bounds(rho, dt):
    """Best SD of D with (D, q, rho) unknown, and with rho known."""
    n = round(T / dt); th = np.array([[D, SIG**2*(1 - rho*rho), rho]])
    v, g = spectrum(th, cosines(n), dt); h = (g / v)[:, 0]; info = h @ h.T / 2
    return [math.sqrt(np.linalg.inv(info[:k, :k])[0, 0]) for k in (3, 2)]


def steps(rho, size, rng):
    n = round(T / DT)
    path = np.cumsum(rng.normal(0, math.sqrt(2*D*DT), (size, n + 1)), 1)
    w = rng.normal(size=(size, n + 1)) * SIG
    w[:, 1:] *= math.sqrt(1 - rho*rho)
    return path + lfilter([1], [1, -rho], w, axis=1)


if __name__ == '__main__':
    rng = np.random.default_rng(303); N = 1024
    for rho in (0, .3, .8):
        got = {}
        for _ in range(N // 128):
            y = steps(rho, 128, rng); x = np.diff(y); x10 = np.diff(y[:, ::10])
            full, f3 = whittle(x, DT); iid, f2 = whittle(x, DT, 0.)
            for k, v in {'rho known, exact': known(x, DT, rho), 'rho known, spectral': whittle(x, DT, rho)[0][:, 0],
                         'rho fitted': full[:, 0], 'fitted rho itself': full[:, 2], 'IID fit': iid[:, 0],
                         'IID fit, every 10th': whittle(x10, 10*DT, 0.)[0][:, 0],
                         'log-likelihood gain from rho': f2 - f3}.items():
                got.setdefault(k, []).extend(v)
        print('rho', rho, ' best SD rho unknown/known', *(round(b, 5) for b in bounds(rho, DT)))
        for k, v in got.items():
            v = np.array(v); print(f'   {k:28s} mean {v.mean():9.5f} SD {v.std(ddof=1):.5f} RMSE {np.sqrt(np.mean((v-D)**2)):.5f} min {v.min():.4f}')
    print('best SD with rho unknown / known:')
    for dt in (.01, .001, .0001):
        print('  dt', dt, {r: [round(b, 4) for b in bounds(r, dt)] for r in (0, .3, .8, .95, .99)})
