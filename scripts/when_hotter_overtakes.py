"""When can a hotter preparation get closer to the bath than a colder one?  Detailed-balance networks, Arrhenius rates.
CC0. NumPy only; writes no files.  Bath temperature .3, energies in [0, 1], preparations from just above the bath to T = 100.
"""
import numpy as np
from special_temperatures import sample

T0 = .3; PREP = 1 / np.linspace(1/T0, .01, 41)[1:]          # increasing temperature


def spectrum(E, B):
    w = np.exp(-E / (2*T0)); H = np.exp(-(B - (E[:, :, None] + E[:, None, :]) / 2) / T0); n = E.shape[1]
    H[:, range(n), range(n)] = 0; out = (H * w[:, None, :]).sum(2) / w; H[:, range(n), range(n)] = -out
    L, U = np.linalg.eigh(H); return L, U, w


def study(E, B):
    """late: slow amplitude not monotone in T;  ever: at some time a hotter start is nearer in total variation (beyond 1e-9 relative)."""
    L, U, w = spectrum(E, B); k, n = E.shape
    P = np.exp(-E[:, None, :] / PREP[None, :, None]); P /= P.sum(2, keepdims=True); pi = w**2 / (w**2).sum(1, keepdims=True)
    c = np.einsum('ktn,kn,knm->ktm', P - pi[:, None], 1/w, U); c[:, :, -1] = 0
    a = abs(c[:, :, -2]); drop = lambda x: (x[..., 1:] < x[..., :-1] * (1 - 1e-9)).any(-1); late = drop(a)
    ever = np.zeros(k, bool)
    for s in np.geomspace(.01, 30, 50):      # time in units of 1 / slow rate; the slow decay is factored out
        D = np.exp(np.minimum((L - L[:, -2:-1]) / -L[:, -2:-1] * s, 0)); ever |= drop(abs(np.einsum('ktm,km,knm->ktn', c, D, U) * w[:, None]).sum(2))
    f = U[:, :, -2] / w; d = np.diff(f, axis=1); mono = (d > 0).all(1) | (d < 0).all(1)
    return late, ever, mono


if __name__ == '__main__':
    rng = np.random.default_rng(8)
    # ChatGPT's network: its own slow mode is enough for the late-time test
    e = np.array([0, 1, 10.]); f = np.array([np.exp(-1) + .001*np.exp(-10), -1, -.001]); T = np.geomspace(1.01, 1e4, 20001); p = np.exp(-e / T[:, None]); a = abs(p @ f / p.sum(1)); i = a.argmax()
    print('ChatGPT network: slow amplitude peaks at T = %.3f, value %.5f; at 10, 100, infinity:' % (T[i], a[i]), np.interp([10, 100], T, a).round(6), round(abs(f.mean()), 6))
    for n in (3, 4, 5):
        for name in ('all pairs joined', 'neighbours only'):
            K = 3000; E, B = sample(K, n, rng, 2.)
            if name != 'all pairs joined': far = abs(np.subtract.outer(range(n), range(n))) > 1; B[:, far] = 1e3
            late, ever, mono = study(E, B)
            print(n, 'states,', name, ': late overtaking %.3f, at some time %.3f, slow mode ordered by energy %.3f' % (late.mean(), ever.mean(), mono.mean()),
                  '| late but ordered', int((late & mono).sum()), '| some time though ordered', int((ever & mono).sum()), '| late but never seen', int((late & ~ever).sum()), flush=True)
