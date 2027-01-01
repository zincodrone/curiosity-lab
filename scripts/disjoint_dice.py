"""Equal-moment dice that beat each other in a circle with no shared labels.
CC0. NumPy and standard library; exact integer checks; writes no files.
Every multiset of six labels from 0..top is enumerated, grouped by its sums of
powers, and every group is searched completely for three-dice cycles.
"""
from collections import defaultdict
from itertools import combinations_with_replacement
from fractions import Fraction as F
import sys
import numpy as np


def groups(top, powers, distinct=False):
    dice = np.array(list(combinations_with_replacement(range(top + 1), 6)), np.int64)
    if distinct: dice = dice[(np.diff(dice) > 0).all(1)]
    key = np.stack([(dice**p).sum(1) for p in range(1, powers + 1)], 1)
    _, inv = np.unique(key, axis=0, return_inverse=True); inv = inv.ravel()
    order = np.argsort(inv, kind='stable'); cut = np.flatnonzero(np.diff(inv[order])) + 1
    return len(dice), [dice[i] for i in np.split(order, cut) if len(i) >= 3]


def best_cycle(dice, top, need, share=False):
    """Cycle a>b>c>a with the largest smallest win count, at least `need`."""
    hist = np.zeros((len(dice), top + 1), np.int32)
    for f in range(6): hist[np.arange(len(dice)), dice[:, f]] += 1
    below = np.cumsum(hist, 1) - hist
    wins = hist @ below.T
    free = (hist > 0).astype(np.int32); free = free @ free.T == 0
    if share: free[:] = True
    best = None
    while True:
        m = ((wins >= need) & free).astype(np.float32)
        live = (m.sum(0) > 0) & (m.sum(1) > 0)
        if live.sum() < 3: return best
        i = np.flatnonzero(live); s = m[np.ix_(i, i)]
        hit = np.argwhere(((s @ s) > 0) & (s.T > 0))
        if not len(hit): return best
        a, c = hit[0]; b = np.flatnonzero((s[a] > 0) & (s[:, c] > 0))[0]
        t = i[[a, b, c]]; best = (min(wins[t[0], t[1]], wins[t[1], t[2]], wins[t[2], t[0]]), dice[t])
        need = best[0] + 1


def search(top, powers, distinct=False, share=False):
    count, gs = groups(top, powers, distinct); best = None; n = 0
    for g in gs:
        r = best_cycle(g, top, 19 if best is None else best[0] + 1, share)
        if r: best = r; n += 1
    return count, len(gs), best


def verify(t):
    w = [sum(int(x) > int(y) for x in t[i] for y in t[(i+1) % 3]) for i in range(3)]
    ties = sum(int(x) == int(y) for i in range(3) for x in t[i] for y in t[(i+1) % 3])
    mean = [F(int(d.sum()), 6) for d in t]
    mom = [[sum((int(v) - m)**p for v in d) / 6 for p in (2, 3)] for d, m in zip(t, mean)]
    return w, 'ties', ties, 'mean', str(mean[0]), len(set(mean)) == 1, '2nd,3rd central', [[str(q) for q in m] for m in mom]


def limit():
    """Largest smallest win count over every order of 6+6+6 labels. Breaking a
    tie never removes a strict win, so this also covers dice with ties."""
    layer = {(0, 0, 0): {(0, 0, 0)}}
    for _ in range(18):
        new = defaultdict(set)
        for (a, b, c), ws in layer.items():
            for x, y, z in ws:
                if a < 6: new[a+1, b, c].add((x + b, y, z))
                if b < 6: new[a, b+1, c].add((x, y + c, z))
                if c < 6: new[a, b, c+1].add((x, y, z + a))
        layer = new
    return max(min(w) for w in layer[6, 6, 6])


if __name__ == '__main__':
    print('largest possible smallest win count, any labels:', limit())
    for name, kw, tops in [('shared labels allowed', dict(powers=2, share=True), range(3, 10)),
                           ('no shared labels', dict(powers=2), range(4, 17)),
                           ('equal third moment, shared labels allowed', dict(powers=3, share=True), (17, 18, 19, 20, 24)),
                           ('equal third moment, no shared labels', dict(powers=3), (17, 18, 19, 20, 24, 26)),
                           ('all 18 labels different', dict(powers=2, distinct=True), range(17, 23))]:
        print(name); last = 0
        for top in tops:
            c, g, b = search(top, **kw)
            if b is None: print('  top', top, 'dice', c, 'groups', g, 'none')
            elif b[0] > last:
                last = b[0]; print('  top', top, 'dice', c, 'groups', g, b[1].tolist(), verify(b[1]))
            else: print('  top', top, 'no improvement')
            sys.stdout.flush()
