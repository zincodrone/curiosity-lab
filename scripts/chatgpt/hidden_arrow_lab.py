"""Curiosity Lab: a hidden-state observation can erase time asymmetry.

Original work: CC0. Python standard library only. Prints JSON; writes no files.
Synthetic stationary hidden Markov model; no physical entropy interpretation.
"""
from fractions import Fraction as F
from itertools import product
import json
import math

P=[[F(3,10) if i==j else F(3,5) if (j-i)%3==1 else F(1,10)
    for j in range(3)] for i in range(3)]


def emission(epsilon):
    # A identifies state0. B merges states1,2 unless state2 emits rare label C.
    return [[F(1),F(0),F(0)], [F(0),F(1),F(0)], [F(0),1-epsilon,epsilon]]


def brute_word_probability(word,e):
    total=F(0)
    for hidden in product(range(3),repeat=len(word)):
        p=F(1,3)
        for i,y in zip(hidden,word):p*=e[i][y]
        for i,j in zip(hidden,hidden[1:]):p*=P[i][j]
        total+=p
    return total


def run(epsilon):
    e=emission(epsilon)
    assert all(sum(row)==1 for row in e)
    alphabet=range(2 if epsilon==0 else 3)
    active={(y,):[F(1,3)*e[i][y] for i in range(3)] for y in alphabet}
    rows=[]
    for steps in range(1,7):
        following={}
        for word,vec in active.items():
            predicted=[sum(vec[i]*P[i][j] for i in range(3)) for j in range(3)]
            for y in alphabet:
                nxt=[predicted[j]*e[j][y] for j in range(3)]
                if sum(nxt):following[word+(y,)]=nxt
        active=following
        probabilities={w:sum(v) for w,v in active.items()}
        assert sum(probabilities.values())==1
        if epsilon==0:
            assert all(p==probabilities[w[::-1]] for w,p in probabilities.items())
            if steps==2:
                conditional_with_history=probabilities[(0,1,0)]/sum(p for w,p in probabilities.items() if w[:2]==(0,1))
                conditional_pair=sum(p for w,p in probabilities.items() if w[-2:]==(1,0))/sum(p for w,p in probabilities.items() if w[-2]==1)
                assert conditional_with_history==F(6,35) and conditional_pair==F(7,20)
        contributions=[float(p)*math.log(float(p/probabilities[w[::-1]]))
                       for w,p in probabilities.items()]
        divergence=math.fsum(contributions)
        full=steps*.5*math.log(6)
        assert -1e-12<=divergence<=full+1e-12
        if epsilon==1:assert abs(divergence-full)<1e-12
        if steps==3:
            for word in [(0,1,2,1),(1,1,1,1),(0,1,1,0)]:
                assert probabilities.get(word,F(0))==brute_word_probability(word,e)
        rows.append(dict(transitions=steps,observations=steps+1,
                         observation_words=len(probabilities),path_KL_nats=divergence,
                         path_KL_per_transition=divergence/steps,
                         fully_observed_path_KL_nats=full,
                         all_probabilities_sum_to_one_exactly=True))
    return dict(reveal_probability=str(epsilon),rows=rows)


if __name__=='__main__':
    reflection=[0,2,1]
    e0=emission(F(0))
    assert all(P[reflection[i]][reflection[j]]==P[j][i] for i in range(3) for j in range(3))
    assert all(e0[reflection[i]]==e0[i] for i in range(3))
    models=[run(e) for e in [F(0),F(1,10),F(1,2),F(1)]]
    for t in range(6):
        assert all(models[j]['rows'][t]['path_KL_nats']<=models[j+1]['rows'][t]['path_KL_nats']+1e-12
                   for j in range(3))
    print(json.dumps(dict(experiment='hidden_state_time_reversal',models=models,
                          exact_reflection_symmetry_verified=True,
                          binary_history_conditioned_return_probability='6/35',
                          binary_pair_conditioned_return_probability='7/20',
                          exact_forward_vs_hidden_enumeration_checks_passed=True,
                          all_assertions_passed=True),indent=2))

