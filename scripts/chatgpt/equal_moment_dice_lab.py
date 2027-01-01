"""Curiosity Lab: cyclic dice with equal first and second moments. CC0.
Python standard library only. Exact enumeration; prints JSON, no file IO.
Nonstandard labels on six equally likely faces. No wagering is involved.
"""
from collections import defaultdict
from itertools import combinations_with_replacement
from fractions import Fraction as F
import json


def outcomes(a,b):
    wins=sum(x>y for x in a for y in b)
    ties=sum(x==y for x in a for y in b)
    losses=sum(x<y for x in a for y in b)
    assert wins+ties+losses==36
    positive_margin=sum(max(x-y,0) for x in a for y in b)
    negative_margin=sum(max(y-x,0) for x in a for y in b)
    assert positive_margin==negative_margin
    return dict(wins=wins,ties=ties,losses=losses,win_probability=str(F(wins,36)),
                expected_win_minus_loss=str(F(wins-losses,36)),
                average_winning_margin=str(F(positive_margin,wins)),
                average_losing_margin=str(F(negative_margin,losses)),
                expected_numeric_difference=str(sum(F(x-y,36) for x in a for y in b)))


def main():
    groups=defaultdict(list)
    for die in combinations_with_replacement(range(16),6):
        if sum(die)==45:groups[sum(v*v for v in die)].append(die)
    pair_checks=0;groups_checked=0;found=None
    for second,dice in sorted(groups.items()):
        groups_checked+=1;adj={}
        for a in dice:
            adj[a]=[]
            for b in dice:
                pair_checks+=1
                if sum(x>y for x in a for y in b)>18:adj[a].append(b)
        for a in dice:
            for b in adj[a]:
                for c in adj[b]:
                    if a in adj[c]:found=[a,b,c];break
                if found:break
            if found:break
        if found:break
    assert found is not None
    shift=min(v for die in found for v in die)
    normalized=[[v-shift for v in die] for die in found]
    means=[sum(map(F,die))/6 for die in normalized]
    variances=[sum((F(v)-mean)**2 for v in die)/6 for die,mean in zip(normalized,means)]
    assert means==[F(7,2)]*3 and variances==[F(13,4)]*3
    table=[[outcomes(a,b) for b in normalized] for a in normalized]
    for i,j in [(0,1),(1,2),(2,0)]:assert table[i][j]['wins']>18
    payoff=[[F(row['expected_win_minus_loss']) for row in line] for line in table]
    mix=[F(2,7),F(5,14),F(5,14)]
    assert sum(mix)==1
    assert all(sum(mix[i]*payoff[i][j] for i in range(3))==0 for j in range(3))
    assert all(sum(payoff[i][j]*mix[j] for j in range(3))==0 for i in range(3))
    # Check every pair again via a histogram count, separately from outcome enumeration.
    for i,a in enumerate(normalized):
        for j,b in enumerate(normalized):
            wins=sum(a.count(v)*sum(w<v for w in b) for v in set(a))
            assert wins==table[i][j]['wins']
            assert F(table[i][j]['expected_numeric_difference'])==0
    return dict(experiment='equal_moment_nontransitive_dice',dice=normalized,
        exact_mean=str(means[0]),exact_population_variance=str(variances[0]),
        pairwise_outcomes=table,exact_neutral_mixture=[str(v) for v in mix],
        search=dict(label_range=[0,15],faces=6,fixed_sum=45,
            enumerated_dice=sum(map(len,groups.values())),moment_groups=len(groups),
            groups_checked_before_stop=groups_checked,ordered_pair_checks=pair_checks,
            original_cycle=found,common_translation_subtracted=shift,
            stopped_at_first_cycle=True),
        validation=dict(exact_ordered_outcome_checks=9,exact_histogram_crosschecks=9,
            exact_moment_checks=6,mixture_indifference_checks=6,all_assertions_passed=True))


if __name__=='__main__':print(json.dumps(main(),indent=2))
