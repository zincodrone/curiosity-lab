"""Curiosity Lab: equal state histograms, unequal time-reversal probabilities.

Original work under CC0. Requires NumPy. Prints JSON; writes no files.
Synthetic discrete Markov chains; information in nats, not physical entropy.
"""
from fractions import Fraction as F
from itertools import product
import json
import math
import numpy as np


def transition(p,q):
    return [[p if (j-i)%3==1 else q if (j-i)%3==2 else 1-p-q
             for j in range(3)] for i in range(3)]


def enumerate_paths(a,steps):
    normalization=F(0)
    contributions=[]
    for path in product(range(3),repeat=steps+1):
        forward=F(1,3)
        reverse=F(1,3)
        for i,j in zip(path,path[1:]):
            forward*=a[i][j]
            reverse*=a[j][i]
        normalization+=forward
        contributions.append(float(forward)*math.log(float(forward/reverse)))
    assert normalization==1
    return math.fsum(contributions)


def run(p,q,child):
    a=transition(p,q)
    pi=[F(1,3)]*3
    for i in range(3):
        assert sum(a[i])==1
        assert sum(pi[j]*a[j][i] for j in range(3))==pi[i]
    detailed_balance=all(pi[i]*a[i][j]==pi[j]*a[j][i] for i in range(3) for j in range(3))
    logratio=math.log(float(p/q))
    rate=float(p-q)*logratio
    path_kl=enumerate_paths(a,8)
    assert abs(path_kl-8*rate)<1e-12
    rng=np.random.default_rng(child)
    reps,steps=20,100000
    fractions=[]
    total_counts=np.zeros((3,3),dtype=np.int64)
    increment_sums=[]
    max_identity_error=0.0
    for _ in range(reps):
        uniforms=rng.random(steps)
        moves=np.where(uniforms<float(p),1,np.where(uniforms<float(p+q),-1,0))
        initial=int(rng.integers(3))
        states=np.concatenate(([initial],(initial+np.cumsum(moves))%3))
        counts=np.bincount(3*states[:-1]+states[1:],minlength=9).reshape(3,3)
        total_counts+=counts
        fractions.append(np.bincount(states[:-1],minlength=3)/steps)
        from_counts=sum(int(counts[i,j])*math.log(float(a[i][j]/a[j][i]))
                        for i in range(3) for j in range(3))
        from_moves=float(np.sum(moves))*logratio
        max_identity_error=max(max_identity_error,abs(from_counts-from_moves))
        assert abs(from_counts-from_moves)<1e-9
        increment_sums.append(from_moves)
    fractions=np.asarray(fractions)
    mean_fractions=np.mean(fractions,axis=0)
    replicate_se=np.std(fractions,axis=0,ddof=1)/math.sqrt(reps)
    assert np.all(np.abs(mean_fractions-1/3)<5*replicate_se)
    empirical_rate=sum(increment_sums)/(reps*steps)
    variance=(float(p+q)-float(p-q)**2)*logratio**2
    rate_se=math.sqrt(variance/(reps*steps))
    assert abs(empirical_rate-rate)<5*rate_se if rate_se else empirical_rate==rate==0
    return dict(clockwise_probability=str(p),counterclockwise_probability=str(q),
                stay_probability=str(1-p-q),transition_matrix=[[float(v) for v in row] for row in a],
                detailed_balance=detailed_balance,stationary_distribution=[1/3]*3,
                exact_current_per_clockwise_edge=str((p-q)/3),
                exact_time_reversal_KL_rate=rate,enumerated_eight_step_path_KL=path_kl,
                paths_enumerated=3**9,replicates=reps,steps_per_replicate=steps,
                empirical_state_fractions=mean_fractions.tolist(),state_fraction_replicate_SE=replicate_se.tolist(),
                empirical_transition_frequencies=(total_counts/(reps*steps)).tolist(),
                empirical_time_reversal_KL_rate=empirical_rate,rate_standard_error=rate_se,
                max_path_logratio_identity_abs_error=max_identity_error)


if __name__=='__main__':
    children=np.random.SeedSequence(20261231).spawn(2)
    rows=[run(F(7,20),F(7,20),children[0]),run(F(3,5),F(1,10),children[1])]
    print(json.dumps(dict(experiment='stationary_histogram_vs_time_reversal',numpy=np.__version__,
                          simulation_seed=20261231,rows=rows,all_assertions_passed=True),indent=2))

