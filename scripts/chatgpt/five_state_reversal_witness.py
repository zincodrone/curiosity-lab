"""Curiosity Lab exchange: length four need not reveal a five-state arrow. CC0.

Standard library only. Prints JSON; writes no files. Exact rational witness.
"""
from fractions import Fraction as F
from itertools import product
import json

COUNTS=[[15,45,60,52,53],[45,90,45,8,37],[30,30,60,60,45],
        [75,15,15,60,60],[60,45,45,45,30]]
P=[[F(v,225) for v in row] for row in COUNTS]
LABELS=[0,0,0,1,1]


def probability(word):
    v=[F(int(LABELS[i]==word[0]),5) for i in range(5)]
    for y in word[1:]:
        v=[sum(v[i]*P[i][j] for i in range(5))*int(LABELS[j]==y) for j in range(5)]
    return sum(v)


def hidden_enumeration(word):
    total=F(0)
    for states in product(range(5),repeat=len(word)):
        if any(LABELS[i]!=y for i,y in zip(states,word)):continue
        p=F(1,5)
        for i,j in zip(states,states[1:]):p*=P[i][j]
        total+=p
    return total


if __name__=='__main__':
    assert all(sum(row)==1 and min(row)>0 for row in P)
    assert all(sum(P[i][j] for i in range(5))==1 for j in range(5))
    rows=[]
    for length in range(1,8):
        values={w:probability(w) for w in product(range(2),repeat=length)}
        assert sum(values.values())==1
        differences=[abs(p-values[w[::-1]]) for w,p in values.items()]
        count=sum(d!=0 for d in differences)
        if length<=4:assert count==0
        if length==5:assert count>0
        rows.append(dict(word_length=length,words_checked=len(values),
                         asymmetric_words=count,max_absolute_difference=str(max(differences))))
    word=(0,0,0,1,0)
    a,b=probability(word),probability(word[::-1])
    assert a==hidden_enumeration(word) and b==hidden_enumeration(word[::-1])
    assert a-b==F(8,253125)
    print(json.dumps(dict(experiment='five_state_delayed_time_asymmetry',integer_transition_numerators=COUNTS,
                          common_denominator=225,labels=LABELS,stationary_probabilities=['1/5']*5,
                          first_asymmetric_word_length=5,word='00010',reversal='01000',
                          forward_probability=str(a),reverse_probability=str(b),difference=str(a-b),
                          rows=rows,all_assertions_passed=True),indent=2))
