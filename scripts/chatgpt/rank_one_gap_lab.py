#!/usr/bin/env python3
"""CC0. Exact evenly-spaced gaps for the beta=0 rank-one switching limit.
Run: python rank_one_gap_lab.py > rank_one_gap_results.json
Requires NumPy; no file/network reads.
"""
import json,itertools,math
import numpy as np

def main():
    a=np.array([[1,1],[0,1]],dtype=object);b=np.array([[0,0],[1,0]],dtype=object);rows=[]
    for na,nb in [(6,3),(7,3),(8,3),(7,4),(6,4)]:
        n=na+nb;q,r=divmod(na,nb);bound=q**(nb-r)*(q+1)**r;maximum=0;winners=0;total=0
        for positions in itertools.combinations(range(n),nb):
            p=np.eye(2,dtype=object);ids=set(positions)
            for j in range(n):p=(b if j in ids else a)@p
            trace=int(np.trace(p));assert trace<=bound
            gaps=[(positions[(j+1)%nb]-positions[j]-1)%n for j in range(nb)]
            assert trace==math.prod(gaps)
            if trace>maximum:maximum=trace;winners=1
            elif trace==maximum:winners+=1
            total+=1
        assert maximum==bound
        rows.append(dict(A_count=na,B_count=nb,words=total,maximum_trace=maximum,
                         balanced_gap_trace=bound,maximizing_words=winners))
    print(json.dumps(dict(model='Normalized A=[[1,g],[0,1]], B=[[0,0],[g,0]], g=1 checked exactly',
        identity='For m copies of B separated cyclically by A gaps p_j, spectral radius=g^(2m)*product(p_j)',
        rows=rows,validation='All fixed-count words checked with integer matrix products and exact cyclic-gap identities',
        limits='Beta=0 rank-one boundary only; fixed A/B counts; no positive-beta balancing theorem or uneven-word search'),indent=2))

if __name__=='__main__':main()
