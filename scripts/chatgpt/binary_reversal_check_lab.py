"""Curiosity Lab exchange check: exact four-state binary path reversibility.

Original work: CC0. Standard library only. Prints JSON; writes no files.
A restricted search is evidence, not a proof that length four always suffices.
"""
from fractions import Fraction as F
from itertools import permutations, product
from random import Random
import json


def word_probability(a,pi,w):
    v=[pi[i]*int(i//2==w[0]) for i in range(4)]
    for y in w[1:]:v=[sum(v[i]*a[i][j] for i in range(4))*int(j//2==y) for j in range(4)]
    return sum(v)


def difference(a,w):
    pi=[F(1,4)]*4
    return word_probability(a,pi,w)-word_probability(a,pi,w[::-1])


def certificate(a,pi):
    matrices=[]
    for y in [0,1]:
        m=[[a[i][j]*int(i//2==y) for j in range(4)] for i in range(4)]
        matrices.append([[m[i][j] if i<4 and j<4 else m[j-4][i-4] if i>=4 and j>=4 else F(0)
                          for j in range(8)] for i in range(8)])
    initial=list(pi)+[F(-1)]*4
    terminal=[F(1)]*4+list(pi)
    queue=[(initial,())]
    basis=[]
    witnesses=[]
    for row,word in queue:
        reduced=row[:]
        for pivot,vector in basis:
            factor=reduced[pivot]
            reduced=[x-factor*y for x,y in zip(reduced,vector)]
        nz=next((i for i,x in enumerate(reduced) if x),None)
        if nz is None:continue
        pivot_value=reduced[nz]
        reduced=[x/pivot_value for x in reduced]
        # Keep pivots sorted so future elimination is triangular.
        basis.append((nz,reduced));basis.sort(key=lambda pair:pair[0])
        value=sum(x*y for x,y in zip(row,terminal))
        if value:witnesses.append((word,value))
        for y,m in enumerate(matrices):
            following=[sum(row[i]*m[i][j] for i in range(8)) for j in range(8)]
            queue.append((following,word+(y,)))
    assert len(basis)<=8
    assert all(len(w)<=7 for w,_ in witnesses)
    return not witnesses,len(basis),witnesses


if __name__=='__main__':
    witness=[[F(0),F(1),F(0),F(0)], [F(0),F(0),F(1),F(0)],
             [F(1,2),F(0),F(0),F(1,2)], [F(0),F(1),F(0),F(0)]]
    pi=[F(1,6),F(1,3),F(1,3),F(1,6)]
    assert all(sum(pi[i]*witness[i][j] for i in range(4))==pi[j] for j in range(4))
    pair=[word_probability(witness,pi,w) for w in [(0,0,1,1),(1,1,0,0)]]
    assert pair==[F(1,12),F(0)]
    assert all(word_probability(witness,pi,w)==word_probability(witness,pi,w[::-1])
               for length in [1,2,3] for w in product(range(2),repeat=length))
    assert not certificate(witness,pi)[0]
    rng=Random(731)
    perms=list(permutations(range(4)))
    tuned=0
    max_rank=0
    for _ in range(1000):
        a=[[F(1) for j in range(4)] for i in range(4)]
        for _ in range(8):
            perm=rng.choice(perms)
            for i,j in enumerate(perm):a[i][j]+=1
        a=[[v/12 for v in row] for row in a]
        b=[row[:] for row in a]
        changes=[(0,2,1),(0,3,-1),(1,2,-1),(1,3,1)]
        for i,j,s in changes:b[i][j]+=s
        d=difference(a,(0,0,1,1))
        slope=difference(b,(0,0,1,1))-d
        if not slope:continue
        theta=-d/slope
        if not (-min(a[0][2],a[1][3])<theta<min(a[0][3],a[1][2])):continue
        for i,j,s in changes:a[i][j]+=s*theta
        assert all(sum(row)==1 for row in a)
        assert all(sum(a[i][j] for i in range(4))==1 for j in range(4))
        assert all(difference(a,w)==0 for w in product(range(2),repeat=4))
        reversible,rank,witnesses=certificate(a,[F(1,4)]*4)
        assert reversible, witnesses
        tuned+=1;max_rank=max(max_rank,rank)
    print(json.dumps(dict(experiment='restricted_four_state_reversal_search',random_seed=731,
                          attempted_matrices=1000,positive_tuned_matrices=tuned,
                          tuned_matrices_certified_reversible=tuned,max_difference_representation_rank=max_rank,
                          supplied_witness_0011_probability=str(pair[0]),supplied_witness_1100_probability=str(pair[1]),
                          general_four_state_sufficient_test_length=7,
                          length_four_sufficiency_proved=False,all_assertions_passed=True),indent=2))
