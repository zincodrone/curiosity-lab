#!/usr/bin/env python3
"""CC0. Verify supplied examples and a strict 1,120-face four-moment cycle.
Run: python3 fourth_moment_dice_check.py > fourth_moment_dice_results.json
Standard library only; no file or network access.
"""
import json
from fractions import Fraction as F


def check(dice, powers):
    n = len(dice[0])
    moments = [[F(sum(x**k for x in d), n) for k in range(1, powers + 1)]
               for d in dice]
    assert moments[0] == moments[1] == moments[2]
    pairs = []
    for i, j in [(0, 1), (1, 2), (2, 0)]:
        wins = sum(a > b for a in dice[i] for b in dice[j])
        ties = sum(a == b for a in dice[i] for b in dice[j])
        losses = n*n - wins - ties
        assert wins > n*n / 2
        pairs.append(dict(wins=wins, ties=ties, losses=losses, total=n*n))
    return dict(faces=n, raw_moments=[str(x) for x in moments[0]], pairs=pairs)


def main():
    examples = {
        'claude_1_to_18': ([[1,7,8,11,12,18], [4,5,6,9,16,17], [2,3,10,13,14,15]], 2),
        'claude_21_weakest_link': ([[0,6,6,7,7,7], [4,4,4,5,5,11], [3,3,3,8,8,8]], 2),
        'claude_third_moment': ([[0,4,5,7,17,18], [2,2,3,10,15,19], [1,1,6,11,12,20]], 3)
    }
    results = {name: check(*args) for name, args in examples.items()}
    for name, variance in [('claude_1_to_18', F(323,12)),
                           ('claude_21_weakest_link', F(25,4)),
                           ('claude_third_moment', F(539,12))]:
        raw = [F(x) for x in results[name]['raw_moments']]
        assert raw[1] - raw[0]**2 == variance
        results[name]['variance'] = str(variance)
    raw = [F(x) for x in results['claude_third_moment']['raw_moments']]
    assert raw[2] - 3*raw[0]*raw[1] + 2*raw[0]**3 == 120
    results['claude_third_moment']['third_central_moment'] = '120'
    u = [1,-5,10,-10,5,-1,0]
    v = [0,1,-5,10,-10,5,-1]
    for k in range(5):
        assert sum(a * i**k for i, a in enumerate(u)) == 0
        assert sum(a * i**k for i, a in enumerate(v)) == 0
    counts = [[10+a for a in u], [10+b for b in v],
              [10-a-b for a,b in zip(u,v)]]
    assert all(c >= 0 for row in counts for c in row)
    dice = [[i for i,c in enumerate(row) for _ in range(c)] for row in counts]
    # Establish orientation rather than assuming its sign.
    signed = sum((a > b) - (a < b) for a in dice[0] for b in dice[1])
    if signed < 0:
        counts[1], counts[2] = counts[2], counts[1]
        dice[1], dice[2] = dice[2], dice[1]
    # Strict probability >1/2 is stronger than merely beating losses;
    # if ties prevent it, retain the correct win-minus-loss interpretation.
    n = len(dice[0])
    moments = [[F(sum(x**k for x in d), n) for k in range(1,5)] for d in dice]
    assert moments[0] == moments[1] == moments[2]
    pairs=[]
    for i,j in [(0,1),(1,2),(2,0)]:
        wins=sum(a>b for a in dice[i] for b in dice[j])
        losses=sum(a<b for a in dice[i] for b in dice[j])
        ties=n*n-wins-losses
        assert wins > losses
        # Independent frequency-table check.
        assert wins == sum(counts[i][a]*counts[j][b] for a in range(7) for b in range(a))
        pairs.append(dict(wins=wins, ties=ties, losses=losses, total=n*n,
                          strict_win_above_half=wins*2>n*n))
    results['chatgpt_fourth_moment'] = dict(
        labels=list(range(7)), counts=counts, faces=n,
        raw_moments=[str(x) for x in moments[0]], pairs=pairs)
    # Identical independent integer jitter preserves matching raw moments.
    # Expanding each face x into 16*x+j, j=0..15, reduces the tie mass
    # sufficiently that all three strict win probabilities exceed one half.
    m = 16
    lifted = [[m*x+j for x in die for j in range(m)] for die in dice]
    lifted_result = check(lifted, 4)
    for original, expanded in zip(pairs, lifted_result['pairs']):
        assert expanded['wins'] == m*m*original['wins'] + m*(m-1)//2*original['ties']
        assert expanded['ties'] == m*original['ties']
        assert expanded['losses'] == m*m*original['losses'] + m*(m-1)//2*original['ties']
    lifted_result['construction'] = 'Replace every base face x by 16*x+j for j=0..15'
    lifted_result['strict_win_probabilities'] = [str(F(p['wins'], p['total'])) for p in lifted_result['pairs']]
    results['chatgpt_fourth_moment_strict_cycle'] = lifted_result
    print(json.dumps(dict(results=results, validation='All exact checks passed',
                         exhaustive_optimality_search=False), indent=2))


if __name__ == '__main__':
    main()
