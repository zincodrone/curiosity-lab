"""Refreshing the randomness in coordinated rounding. CC0.

NumPy only. Prints results; writes no files. Values are integers over D = 20.
shared : one uniform offset for the whole sequence
blocks : new offset every L moves, each block rounded from its own zero
chain  : no stored offset. Keep only whether the running total is rounded
         down or up, and draw a fresh coin for each move:
           a = fraction of old total, r = fraction of the input
           a + r < D : up stays up;     down goes up with chance r/(D-a)
           a + r >= D: down stays down; up stays up with chance (a+r-D)/a
"""
from fractions import Fraction as F
from itertools import product
import numpy as np

D, N, L = 20, 10003, 97
SEQ = {'constant tenths': np.full(N, 2),
       'signed pattern': np.resize(np.array([3, -7, 13, 21, -23, 6, 17, -11, 8]), N)}


def block_variance(nums, length):
    """Exact terminal variance: each block adds f(1-f), f = fraction of its sum."""
    f = np.add.reduceat(nums, np.arange(0, len(nums), length)) % D
    return float(np.sum(f * (D - f))) / D**2


def shared(nums, u):
    return np.diff((np.cumsum(nums)[None] + u[:, None]) // D, axis=1, prepend=0)


def blocks(nums, rng, trials, length):
    out = [shared(nums[i:i + length], rng.integers(0, D, trials))
           for i in range(0, len(nums), length)]
    return np.concatenate(out, axis=1)


def chain(nums, rng, trials):
    up = np.zeros(trials, bool); a = 0
    out = np.empty((trials, len(nums)), np.int64)
    for i, x in enumerate(nums):
        fl, r = divmod(int(x), D); coin = rng.random(trials)
        if a + r < D:
            new = up | (coin * (D - a) < r)
            out[:, i] = fl + (new & ~up); a += r
        else:
            f = a + r - D
            new = up & (coin * a < f) if a else np.zeros(trials, bool)
            out[:, i] = fl + 1 - (up & ~new); a = f
        up = new
    return out


def chain_exact(nums):
    """Exact propagation of P(up): it must equal the fraction at every prefix,
    and each move must be unbiased. Returns product of memory factors too."""
    p = F(0); a = 0; bias = []
    for x in nums:
        fl, r = divmod(int(x), D)
        if a + r < D:
            q = F(r, D - a); up_moves = (1 - p) * q; new = p + up_moves; a += r
        else:
            f = a + r - D; s = F(f, a); up_moves = (1 - p) + p * s; new = p * s; a = f
        assert new == F(a, D) and fl + up_moves == F(int(x), D)
        p = new
    return True


def report(name, moves, nums):
    err = np.cumsum(D * moves - nums, axis=1) / D
    z = (moves - nums / D) @ np.exp(-2j * np.pi * .1 * np.arange(len(nums)))
    win = err[:, 1000:] - err[:, :-1000]
    ok = np.all((moves == nums // D) | (moves == -((-nums) // D)))
    print(f'  {name:9s} end SD {err[:, -1].std():8.4f}  average largest drift '
          f'{np.abs(err).max(1).mean():8.4f}  largest seen {np.abs(err).max():8.4f}  '
          f'1000-move window SD {win.std():7.4f}  strength at period 10 '
          f'{np.mean(np.abs(z)**2) / len(nums):9.4f}  floor/ceiling only {ok}')


if __name__ == '__main__':
    rng = np.random.default_rng(97)
    for name, nums in SEQ.items():
        print(name)
        v = {l: block_variance(nums, l) for l in range(1, 201)}
        print('  exact end SD: independent', round(v[1]**.5, 4), ' blocks of 97',
              round(v[97]**.5, 4), ' shared', round(block_variance(nums, N)**.5, 4))
        print('  other block lengths', {l: round(v[l]**.5, 4) for l in (90, 95, 96, 98, 99, 100, 180)})
        report('single', blocks(nums, rng, 2000, 1), nums)
        report('blocks97', blocks(nums, rng, 2000, L), nums)
        report('shared', shared(nums, np.arange(D)), nums)
        report('chain', chain(nums, rng, 2000), nums)
        print('  chain unbiased at every move and prefix (exact):', chain_exact(nums))
