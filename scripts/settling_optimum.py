"""Best damping for settling time: optimality, small-tolerance limit, and
uncertain damping. CC0. Standard library and NumPy; writes no files.
x'' + 2 z x' + x = 0, x(0) = 1, x'(0) = 0. Settled: |x| <= eps forever after.
"""
import math
import numpy as np


def x(t, z):
    if abs(z - 1) < 1e-13: return (1 + t) * math.exp(-t)
    if z < 1:
        w = math.sqrt(1 - z * z)
        return math.exp(-z * t) * (math.cos(w * t) + z / w * math.sin(w * t))
    d = math.sqrt(z * z - 1); s = z + d
    return (s * math.exp(-t / s) - math.exp(-s * t) / s) / (s - 1 / s)


def bisect(f, a, b):
    fa = f(a)
    for _ in range(200):
        m = (a + b) / 2
        if m in (a, b): break
        if (f(m) > 0) == (fa > 0): a = m
        else: b = m
    return (a + b) / 2


def settle(z, L):
    """Time, using logs: level is exp(-L). n = turning points still outside."""
    n = 0; w = 0
    if z < 1:
        w = math.sqrt(1 - z * z); q = L * w / (math.pi * z)
        n = max(0, math.ceil(q - 1e-11) - 1)
    # after turning point n the motion repeats, scaled by exp(-n pi z / w)
    left = L - (n * math.pi * z / w if n else 0)
    level = math.exp(-left)
    hi = 1.0
    if z < 1: hi = (math.asin(z) + math.pi / 2) / w
    else:
        while x(hi, z) > level: hi *= 2
    return (n * math.pi / w if n else 0) + bisect(lambda t: x(t, z) - level, 0, hi)


def tangent(L, n=1): return L / math.hypot(L, n * math.pi)


def worst(c, rel, L):
    lo, hi = c * (1 - rel), c * (1 + rel)
    pts = [lo, hi] + list(np.linspace(lo, hi, 60))
    for n in range(1, 30):                 # just below each jump
        z = tangent(L, n)
        if lo < z <= hi: pts += [z, z - 1e-9]
    return max(settle(float(p), L) for p in pts)


if __name__ == '__main__':
    print('eps  z1  T(z1)  proof bound  critical  saving  sqrt(L^2+pi^2)-T')
    for eps in (.5, .3, .2, .1, .05, .02, .01, 1e-3, 1e-6, 1e-12, 1e-100):
        L = -math.log(eps); z = tangent(L); T = settle(z, L); c = settle(1, L)
        print(eps, round(z, 6), round(T, 5), round(math.hypot(L, 2 * math.pi) / 2, 5),
              round(c, 5), round(c - T, 4), round(math.hypot(L, math.pi) - T, 5))
    ok = [L for L in np.arange(.05, 40, .01)
          if math.hypot(L, 2 * math.pi) / 2 > settle(tangent(L), L)]
    print('proof bound works for eps from', math.exp(-max(ok)), 'to', math.exp(-min(ok)),
          'without gaps', len(ok) == round((max(ok) - min(ok)) / .01) + 1)
    bad = 0; closest = 9
    for L in np.linspace(.05, 40, 200):
        T = settle(tangent(L), L); z1 = tangent(L)
        for z in np.linspace(.02, 2, 1500):
            if abs(z - z1) < 1e-9: continue
            d = settle(float(z), L) - T; bad += d < -1e-9
            if z < z1: closest = min(closest, d)
    print('300,000 grid points beating z1:', bad, ' closest approach from below z1', round(closest, 4))
    s = bisect(lambda s: math.exp(s) * (s - 1) - 1, 1, 2); print('limit constant', s)
    L = -math.log(.02)
    print('T just below z1', settle(tangent(L) - 1e-9, L))
    for rel in (0, .05, .1, .2, .3):
        cs = np.linspace(.4, 1.6, 2401)
        cand = list(cs) + [tangent(L) / (1 - rel)]
        best = min((worst(float(c), rel, L), float(c)) for c in cand) if rel else (settle(tangent(L), L), tangent(L))
        print('uncertainty', rel, 'best nominal', round(best[1], 4), 'z1/(1-rel)', round(tangent(L) / (1 - rel), 4),
              'worst time', round(best[0], 4), ' nominal z1 worst', round(worst(tangent(L), rel, L), 4) if rel else '',
              ' nominal 1 worst', round(worst(1.0, rel, L), 4))
