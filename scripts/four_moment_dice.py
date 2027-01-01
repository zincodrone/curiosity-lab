"""Fewest faces for three cyclic dice sharing their first few moments.
CC0. NumPy and standard library; integer arithmetic; writes no files.
For each face count, every multiset of labels 0..top is listed and grouped by
its first m power sums, and every group is searched completely.
"""
from itertools import chain, combinations_with_replacement
from math import comb
import sys
import numpy as np


def all_dice(faces, top):
    n = comb(top + faces, faces)
    it = chain.from_iterable(combinations_with_replacement(range(top + 1), faces))
    return np.fromiter(it, np.uint8, n * faces).reshape(n, faces)


def groups(dice, top, powers):
    n = len(dice); key = np.zeros(n, np.uint64); mult = np.uint64(0x9E3779B97F4A7C15)
    for p in range(1, powers + 1):
        t = np.arange(top + 1, dtype=np.uint64)**np.uint64(p); s = np.zeros(n, np.uint64)
        for f in range(dice.shape[1]): s += t[dice[:, f]]
        key = (key ^ s) * mult; key ^= key >> np.uint64(29)     # hash; verified at the end
    o = np.argsort(key, kind='stable'); k = key[o]
    cut = np.r_[0, np.flatnonzero(k[1:] != k[:-1]) + 1, n]; size = np.diff(cut)
    return [o[cut[i]:cut[i+1]] for i in np.flatnonzero(size >= 3)]


def cycle(d, top, need):
    hist = np.stack([(d == v).sum(1) for v in range(top + 1)], 1).astype(np.float32)
    wins = hist @ (np.cumsum(hist, 1) - hist).T
    best = None
    while True:
        m = (wins >= need).astype(np.float32); live = np.flatnonzero((m.sum(0) > 0) & (m.sum(1) > 0))
        if len(live) < 3: return best
        s = m[np.ix_(live, live)]; hit = np.argwhere(((s @ s) > 0) & (s.T > 0))
        if not len(hit): return best
        a, c = hit[0]; b = np.flatnonzero((s[a] > 0) & (s[:, c] > 0))[0]
        t = live[[a, b, c]]; best = int(min(wins[t[0], t[1]], wins[t[1], t[2]], wins[t[2], t[0]])), d[t]
        need = best[0] + 1


def verify(t, m):
    t = [[int(v) for v in d] for d in t]
    sums = [[sum(v**p for v in d) for p in range(1, 6)] for d in t]
    assert sums[0][:m] == sums[1][:m] == sums[2][:m]
    w = [[sum(x > y for x in t[i] for y in t[(i+1) % 3]), sum(x == y for x in t[i] for y in t[(i+1) % 3])] for i in range(3)]
    assert all(2 * a > len(t[0])**2 for a, _ in w)
    return 'wins,ties', w, 'of', len(t[0])**2, 'power sums', sums


if __name__ == '__main__':
    # moments:faces:top label
    for job in sys.argv[1:] or ['2:4:30', '3:5:40', '4:6:46', '4:7:22', '4:7:23', '4:8:11', '4:8:12']:
        m, faces, top = map(int, job.split(':'))
        dice = all_dice(faces, top); best = None; gs = groups(dice, top, m)
        for g in gs:
            r = cycle(dice[g], top, faces * faces // 2 + 1 if best is None else best[0] + 1)
            if r: best = r
        print('moments', m, 'faces', faces, 'top', top, 'dice', len(dice), 'groups', len(gs), 'largest', max(map(len, gs), default=0),
              'none' if best is None else (best[1].tolist(), verify(best[1], m))); sys.stdout.flush()
