"""Worst switching between A = [[a, c], [0, a]] and B = [[b, 0], [c, b]] when the decay rates a > b differ.
Scaled by a: beta = b/a, g = c/a (for unequal strengths g = sqrt(c1 c2)/a).  CC0. NumPy and SciPy; writes no files.
"""
import numpy as np
from scipy.optimize import brentq, minimize_scalar


def lam(p, beta, g):
    """Largest eigenvalue of A^p B, scaled: trace 2 beta + p g^2, determinant beta^2."""
    t = 2*beta + p*g*g; return (t + np.sqrt(t*t - 4*beta*beta)) / 2


rate = lambda p, beta, g: lam(p, beta, g) ** (1 / (p + 1))


def words(n):
    """Primitive binary words up to rotation (Lyndon words), 0 = A, 1 = B."""
    w = [-1]
    while w:
        w[-1] += 1; yield tuple(w); m = len(w)
        while len(w) < n: w.append(w[-m])
        while w and w[-1] == 1: w.pop()


LY = [w for w in words(14)]


def best_word(beta, g):
    M = [np.array([[1, g], [0, 1.]]), np.array([[beta, 0], [g, beta]])]; top = (0, None)
    for w in LY:
        P = np.eye(2)
        for k in w: P = M[k] @ P
        t = P[0, 0] + P[1, 1]; d = beta ** (2 * sum(w)); r = ((t + np.sqrt(max(t*t - 4*d, 0))) / 2) ** (1 / len(w))
        if r > top[0] * (1 + 1e-12): top = (r, w)
    return top


def certify(beta, g, r, w, limit=400):
    """Grow the set of points reachable from the word's eigenvector under A/r, B/r; if it closes, no word beats r."""
    M = [np.array([[1, g], [0, 1.]]) / r, np.array([[beta, 0], [g, beta]]) / r]; P = np.eye(2)
    for k in w: P = M[k] @ P
    e, V = np.linalg.eig(P); v = abs(V[:, np.argmax(e.real)].real); S = [v]; todo = [v]

    def inside(p):
        Q = np.array(S)
        if (Q >= p - 1e-10).all(1).any(): return True
        for s in Q[Q[:, 0] >= p[0]]:
            for t in Q[Q[:, 1] >= p[1]]:
                if s[0] > t[0]:
                    x = (p[0] - t[0]) / (s[0] - t[0])
                    if x <= 1 and max(x, 0) * s[1] + (1 - max(x, 0)) * t[1] >= p[1] - 1e-10: return True
        return False
    while todo and len(S) < limit:
        q = todo.pop(0)
        for m in M:
            p = m @ q
            if not inside(p): S.append(p); todo.append(p)
    return not todo, len(S)


if __name__ == '__main__':
    name = lambda w: ''.join('AB'[k] for k in w)
    print(len(LY), 'words up to length 14')
    for beta in (.9, .5, .1):
        for g in (.3, .5, .7, 1., 1.5, 2., 3.):
            r, w = best_word(beta, g); k = range(1, 400); p = max(k, key=lambda p: rate(p, beta, g)); ok = certify(beta, g, *((r, w) if r >= rate(p, beta, g) - 1e-13 else (rate(p, beta, g), (0,)*p + (1,))))
            print('beta', beta, 'g', g, 'best word', name(w), 'factor/a %.5f' % r, 'best A^pB p =', p, '%.5f' % rate(p, beta, g), 'alternating %.5f' % rate(1, beta, g), 'certified', ok, flush=True)
    print('g above which alternation beats AAB')
    for beta in (.99, .9, .7, .5, .3, .1, 0): print(beta, round(brentq(lambda g: np.log(rate(2, beta, g)) - np.log(rate(1, beta, g)), 1e-3 if beta < 1 else 1, 20), 4))
    print('small g: best p g^2 and (factor - 1)/g^2, against the limit')
    for beta in (0, .5, .9):
        L = lambda x: ((2*beta + x) + np.sqrt((2*beta + x)**2 - 4*beta**2)) / 2
        s = minimize_scalar(lambda x: -np.log(L(x)) / x, bounds=(1e-9, 20), method='bounded', options=dict(xatol=1e-12))
        for g in (.1, .01): p = max(range(1, int(10 / g**2)), key=lambda p: rate(p, beta, g)); print(beta, g, p, round(p*g*g, 4), round((rate(p, beta, g) - 1) / g**2, 4), 'limit', round(s.x, 4), round(-s.fun, 4))
    print('words in order as g falls through the AB / AAB boundary')
    for beta, gs in ((.9, np.arange(.64, .25, -.01)), (.5, np.arange(1.5, 1.25, -.005))):
        last = None
        for g in gs:
            r, w = best_word(beta, g)
            if w != last: print(beta, 'from g = %.4f' % g, name(w), '%.5f' % r, 'certified', certify(beta, g, r, w)); last = w
