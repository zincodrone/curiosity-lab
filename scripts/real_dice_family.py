"""Do cyclic n-sided dice sharing n-2 moments exist for real labels?
CC0. NumPy only; fixed seeds; writes no files.
Dice sharing n-2 power sums have monic root polynomials differing by a linear
function. Sample a die, then lines that keep all n roots real, and test triples.
A float screen: a hit is a lead and a miss is not a proof.
"""
import sys
import numpy as np


def family(r, rng, lines, grid):
    n = len(r); p = np.poly(r); crit = np.sort(np.roots(np.polyder(p)).real)
    gaps = np.abs(np.polyval(p, crit)); h = gaps.max()
    a = rng.normal(size=lines) * h * rng.choice([.03, .1, .3, 1, 3], lines); out = [r]
    for s in a:
        q = p.copy(); q[-2] += s
        c = np.roots(np.polyder(q))
        if np.abs(c.imag).max() > 1e-9: continue
        c = np.sort(c.real); v = np.polyval(q, c); up = v[::-1][1::2]; low = v[::-1][::2]   # maxima, minima
        lo, hi = -up.min() if len(up) else -np.inf, -low.max()
        if not lo < hi: continue
        for b in lo + (hi - lo) * np.r_[1e-4, rng.random(grid), 1 - 1e-4]:
            z = q.copy(); z[-1] += b; z = np.roots(z)
            if np.abs(z.imag).max() < 1e-7: out.append(np.sort(z.real))
    return np.array(out)


def main(n, bases, lines=14, grid=4):
    rng = np.random.default_rng(1000 + n); triples = cycles = 0; shown = None; top = 0
    for _ in range(bases):
        r = np.sort(rng.normal(size=n)) if rng.random() < .5 else np.sort(rng.random(n))
        if np.diff(r).min() < .01: continue
        d = family(r - r.mean(), rng, lines, grid); k = len(d)
        w = (d[:, None, :, None] > d[None, :, None, :] + 1e-7).sum((2, 3)); m = (2 * w > n * n).astype(int)
        cycles += np.trace(m @ m @ m) // 3; triples += k * (k-1) * (k-2) // 6
        for i, j in np.argwhere(m):
            for l in np.flatnonzero(m[j] & m[:, i]):
                s = min(w[i, j], w[j, l], w[l, i])
                if s > top: top = s; shown = d[[i, j, l]].round(5).tolist(), [int(w[i, j]), int(w[j, l]), int(w[l, i])]
    print('faces', n, 'moments', n - 2, 'triples', triples, 'cyclic', int(cycles), 'example', shown, flush=True)


if __name__ == '__main__':
    for n in (4, 5, 6, 7): main(n, int(sys.argv[1]) if len(sys.argv) > 1 else 1500)
