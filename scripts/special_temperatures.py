"""How many preparation temperatures cancel the slowest relaxation mode?  Detailed-balance networks with Arrhenius rates.
Also: exact coefficient comparison for the even switching orders.  CC0. NumPy only; writes no files.
Slow mode f: Q f = lambda_2 f.  Prepared at inverse temperature b, its amplitude is proportional to
F(b) = sum_i f_i exp(-b E_i), which vanishes at the bath's own b.  A sum of exponentials has no more real zeros
than the sign changes of f read in order of energy.
"""
import numpy as np


def slow(E, B, T):
    """Batched: E (k, n), B (k, n, n) symmetric.  Returns f (k, n)."""
    n = E.shape[1]; w = np.exp(-(E - E.min(1, keepdims=True)) / (2*T)); H = np.exp(-(B - (E[:, :, None] + E[:, None, :]) / 2) / T)
    H[:, range(n), range(n)] = 0; out = (H * w[:, None, :]).sum(2) / w; H[:, range(n), range(n)] = -out
    L, U = np.linalg.eigh(H); return U[:, :, -2] / w, L


def zeros(E, f, T, lo=-60., hi=60.):
    """Zeros of F by sign changes on a fine grid in b, leaving out the bath's own; returns counts hot, cold, negative temperature."""
    b = np.r_[np.linspace(lo, hi, 1201)]; b = b[abs(b - 1/T) > 1e-9]
    hot = np.zeros(len(E), int); cold = hot.copy(); neg = hot.copy(); tot = hot.copy()
    X = -b[None, :, None] * E[:, None, :]; X -= X.max(2, keepdims=True); F = np.sign((np.exp(X) * f[:, None, :]).sum(2)); c = F[:, 1:] * F[:, :-1] < 0
    mid = (b[1:] + b[:-1]) / 2; gap = (b[:-1] < 1/T) & (b[1:] > 1/T); c2 = c & ~gap
    return (c2 & (mid > 0) & (mid < 1/T)).sum(1), (c2 & (mid > 1/T)).sum(1), (c2 & (mid < 0)).sum(1)


def sample(k, n, rng, spread):
    E = np.sort(rng.random((k, n)), 1); E[:, 0] = 0; E[:, -1] = 1
    B = np.maximum(E[:, :, None], E[:, None, :]) + spread * np.triu(rng.random((k, n, n)), 1) ; B = np.triu(B, 1); return E, B + B.transpose(0, 2, 1)


changes = lambda f: (np.sign(f[:, 1:]) != np.sign(f[:, :-1])).sum(1)


def coefficients(n):
    """Exact integer trace polynomials for all words of length n with a leading A; compares even with uneven at equal counts."""
    from even_order_search import lyndon, even
    groups = {}
    for w in lyndon(n):
        if len(w) != n: continue
        a, b, c, d = ([1] + [0]*n, [0]*(n+1), [0]*(n+1), [1] + [0]*n); add = lambda p, q: [x + y for x, y in zip(p, [0] + q[:-1])]
        for k in w: a, b, c, d = (a, b, add(c, a), add(d, b)) if k else (add(a, c), add(b, d), c, d)
        groups.setdefault(sum(w), ([], []))[0 if even(w) else 1].append([x + y for x, y in zip(a, d)])
    pairs = bad = 0
    for e, u in groups.values():
        for p in e:
            for q in u: pairs += 1; bad += any(x < y for x, y in zip(p, q))
    return pairs, bad


if __name__ == '__main__':
    E = np.array([[0, .1, .7]]); B = np.array([[[0, 1.5, .8], [1.5, 0, 1.2], [.8, 1.2, 0]]]); f, L = slow(E, B, .3)
    g = lambda b: float((f * np.exp(-b * E)).sum()); lo, hi = .1, 1.
    for _ in range(60): m = (lo + hi) / 2; lo, hi = (m, hi) if g(m) * g(lo) > 0 else (lo, m)
    print('three-state example: f', f[0].round(4), 'special temperature', 1 / lo, 'rates', L[0].round(5))
    rng = np.random.default_rng(4)
    for T in (.1, .3, 1.):
        for spread in (.5, 2.):
            E, B = sample(20000, 3, rng, spread); f, _ = slow(E, B, T); s = changes(f); h, c, neg = zeros(E, f, T)
            easy = B[:, 0, 2] < np.minimum(B[:, 0, 1], B[:, 1, 2])
            print('T', T, 'spread', spread, 'two sign changes %.3f' % (s == 2).mean(), 'hot %.3f cold %.3f negative %.3f' % (h.mean(), c.mean(), neg.mean()), 'max zeros', (h+c+neg).max(), 'any without two changes', int((h+c+neg)[s < 2].sum()), 'hot zero given lowest-highest barrier smallest %.3f, otherwise %.3f' % (h[easy].mean(), h[~easy].mean()), flush=True)
    for n in (4, 5, 6):
        tally = np.zeros(6, int); bad = 0; best = None
        for _ in range(20):
            E, B = sample(2000, n, rng, 3.); f, _ = slow(E, B, .3); s = changes(f); h, c, neg = zeros(E, f, .3, -20, 20)
            tally += np.bincount(h, minlength=6); bad += int((h + c + neg + 1 > s).sum()); i = h.argmax()
            if h[i] >= 2 and best is None: best = E[i].round(3).tolist(), B[i].round(3).tolist()
        print('n', n, 'of 40000, number of hot special temperatures', tally.tolist(), 'violations of the bound', bad, 'example', best, flush=True)
    for n in range(4, 14): print('length', n, 'even-uneven pairs, pairs with any smaller coefficient', coefficients(n), flush=True)
    # the four-state example with two special temperatures, and ChatGPT's three-state example prepared slightly off its special temperature
    E = np.array([[0, .075, .303, 1.]]); B = np.zeros((4, 4)); B[np.triu_indices(4, 1)] = [2.661, .908, 1.321, 1.887, 1.333, 2.347]; f, L = slow(E, (B + B.T)[None], .3)
    b = np.linspace(.001, 3.2, 200001); F = (f * np.exp(-b[:, None] * E)).sum(1); print('four states: f', f[0].round(3), 'special temperatures', (1 / b[:-1][F[1:]*F[:-1] < 0]).round(3), 'mode rates', L[0].round(4))
    E = np.array([0, .1, .7]); B = np.array([[0, 1.5, .8], [1.5, 0, 1.2], [.8, 1.2, 0]]); G = lambda T: np.exp(-E/T) / np.exp(-E/T).sum(); p = G(.3)
    Q = np.exp((E[:, None] - B) / .3); np.fill_diagonal(Q, 0); Q -= np.diag(Q.sum(1)); w, V = np.linalg.eig(Q.T); V = V.real; t = np.linspace(0, 80, 80001)
    for d in (-.5, -.2, -.1, -.05, -.01, 0, .01, .05, .1, .2, .5):
        c = np.linalg.solve(V, G(3.7415770753784 * (1 + d)) - p); c[np.argmax(w.real)] = 0
        tv = abs((c * np.exp(np.outer(t, w.real))) @ V.T).sum(1) / 2; print('preparation off by', d, 'time to distance .001 and .0001:', [round(float(t[np.argmax(tv <= e)]), 2) for e in (1e-3, 1e-4)])
