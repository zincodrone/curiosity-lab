"""Curiosity Lab: one versus two choices in sequential allocation. CC0.

Requires NumPy. Prints JSON; writes no files. Equal unit jobs, no departures.
"""
from collections import Counter
from fractions import Fraction as F
from itertools import product
import json
import numpy as np


def allocate(n,pairs,two):
    loads=[0]*n
    for a,b in pairs:
        destination=b if two and loads[b]<loads[a] else a
        loads[destination]+=1
    assert sum(loads)==len(pairs)
    return loads


def exhaustive_check():
    n=3
    pairs=list(product(range(n),repeat=2))
    output={}
    for two in [False,True]:
        exhaustive=Counter()
        for sequence in product(pairs,repeat=3):
            exhaustive[max(allocate(n,sequence,two))]+=1
        states={(0,0,0):1}
        for _ in range(3):
            following=Counter()
            for state,ways in states.items():
                for a,b in pairs:
                    j=b if two and state[b]<state[a] else a
                    nxt=tuple(v+int(i==j) for i,v in enumerate(state))
                    following[nxt]+=ways
            states=following
        dynamic=Counter()
        for state,ways in states.items():dynamic[max(state)]+=ways
        assert dynamic==exhaustive and sum(exhaustive.values())==729
        probabilities={k:F(v,729) for k,v in exhaustive.items()}
        if not two:assert probabilities=={1:F(2,9),2:F(2,3),3:F(1,9)}
        output['two_choices' if two else 'one_choice']={str(k):str(v) for k,v in sorted(probabilities.items())}
    return output


if __name__=='__main__':
    exact=exhaustive_check()
    rng=np.random.default_rng(2026123108)
    results=[]
    for n in [1024,8192,65536]:
        one_max=[];two_max=[];one_empty=[];two_empty=[]
        for _ in range(40):
            pairs=rng.integers(0,n,size=(n,2))
            one=np.bincount(pairs[:,0],minlength=n)
            two=allocate(n,pairs.tolist(),True)
            assert int(np.sum(one))==sum(two)==n
            one_max.append(int(np.max(one)));two_max.append(max(two))
            one_empty.append(float(np.mean(one==0)));two_empty.append(two.count(0)/n)
        results.append(dict(bins=n,jobs=n,replicates=40,one_choice_maxima=one_max,two_choice_maxima=two_max,
                            mean_maximum_one=float(np.mean(one_max)),mean_maximum_two=float(np.mean(two_max)),
                            paired_mean_maximum_reduction=float(np.mean(np.array(one_max)-np.array(two_max))),
                            paired_reduction_SE=float(np.std(np.array(one_max)-np.array(two_max),ddof=1)/np.sqrt(40)),
                            mean_empty_fraction_one=float(np.mean(one_empty)),mean_empty_fraction_two=float(np.mean(two_empty))))
    print(json.dumps(dict(experiment='two_random_choices_allocation',simulation_seed=2026123108,
                          exact_three_bin_three_job_distributions=exact,rows=results,all_assertions_passed=True),indent=2))
