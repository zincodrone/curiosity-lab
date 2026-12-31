"""Best nominal damping when the true value is off by up to a fraction r.
CC0. NumPy and standard library; writes no files.
Compares a formula-based answer with a direct search.
"""
import math
import numpy as np


def x(t, z):
    if abs(z - 1) < 1e-12: return (1 + t) * math.exp(-t)
    if z < 1:
        w = math.sqrt(1 - z * z)
        return math.exp(-z * t) * (math.cos(w * t) + z / w * math.sin(w * t))
    s = z + math.sqrt(z * z - 1)
    return (s * math.exp(-t / s) - math.exp(-s * t) / s) / (s - 1 / s)


def root(f, a, b):
    up = f(a) > 0
    for _ in range(100):
        m = (a + b) / 2
        if (f(m) > 0) == up: a = m
        else: b = m
    return (a + b) / 2


def settle(z, L):
    n = 0; w = 0
    if z < 1:
        w = math.sqrt(1 - z * z)
        n = max(0, math.ceil(L * w / (math.pi * z) - 1e-11) - 1)
    level = math.exp(-(L - (n * math.pi * z / w if n else 0)))
    hi = 1.0
    if z < 1: hi = (math.asin(z) + math.pi / 2) / w
    else:
        while x(hi, z) > level: hi *= 2
    return (n * math.pi / w if n else 0) + root(lambda t: x(t, z) - level, 0, hi)


def tangent(L, n): return L / math.hypot(L, n * math.pi)


S1 = root(lambda s: math.sin(s) - s * math.cos(s), math.pi + .5, 1.5 * math.pi)


def slowest(L):
    """Peak of the first branch below z1: phase S1, tan S1 = S1."""
    g = lambda u: math.log1p(u) - u + L - .5 * math.log1p(S1 * S1)
    u = root(g, 0, 10 + 2 * L); b = u / S1
    return b / math.hypot(1, b), S1 * math.hypot(1, b)


def plan(L):
    z1, z2 = tangent(L, 1), tangent(L, 2); P = math.hypot(L, math.pi)
    zm, M = slowest(L)
    above = lambda T: root(lambda z: T - settle(z, L), z1, 50)
    frac = lambda a, b: (b - a) / (b + a)
    bP, bM = above(P), above(M)
    return dict(z1=z1, z2=z2, P=P, zm=zm, M=M, bP=bP, bM=bM,
                r1=frac(z1, bP), r2=frac(zm, bM), r3=frac(z2, bM))


def answer(r, L, p):
    k = (1 + r) / (1 - r)
    if r <= p['r1']: return p['z1'] / (1 - r), settle(p['z1'] * k, L)
    if r <= p['r2']:
        a = root(lambda a: settle(a, L) - settle(a * k, L), p['zm'], p['z1'] - 1e-12)
        return a / (1 - r), settle(a * k, L)
    if r <= p['r3']: return None, p['M']
    return None, None


def search(r, L):
    best = (9e9, 0)
    zs = np.linspace(.2, 3, 5601); Ts = np.array([settle(float(z), L) for z in zs])
    tang = [(tangent(L, n), math.hypot(L, n * math.pi)) for n in range(1, 30)]
    for c in np.linspace(.35, 1.6, 2501):
        a, b = c * (1 - r), c * (1 + r)
        w = max([Ts[(zs >= a) & (zs <= b)].max(initial=0), settle(a, L), settle(b, L)]
                + [P for z, P in tang if a < z - 1e-12 and z <= b])
        best = min(best, (w, c))
    return best


if __name__ == '__main__':
    print('S1', S1)
    for eps in (.1, .05, .02, .01, .001, 1e-6):
        L = -math.log(eps); p = plan(L)
        print(eps, {k: round(float(v), 4) for k, v in p.items()})
    L = -math.log(.02); p = plan(L)
    for r in (.03, .05, .08, .1, .12, .15, .2, .25, .3):
        c, T = answer(r, L, p); T2, c2 = search(r, L)
        print('r', r, 'formula', c and round(c, 4), T and round(T, 4), ' search', round(c2, 4), round(T2, 4))
    print('aiming at z1 itself is optimal for r from', p['r2'], 'to',
          min(p['bM'] / p['z1'] - 1, 1 - p['z2'] / p['z1']))
