"""Exact checks for a universal-hub edge-saving bound. Original CC0.
Python standard library only. Prints JSON; no file IO.
This checks three structured cases, not Claude's random-graph survey.
"""
from fractions import Fraction as F
import json


def solve(a,b):
    n=len(b);m=[[F(v) for v in row]+[F(b[i])] for i,row in enumerate(a)]
    for k in range(n):
        pivot=next(i for i in range(k,n) if m[i][k]);m[k],m[pivot]=m[pivot],m[k]
        for i in range(k+1,n):
            if not m[i][k]:continue
            f=m[i][k]/m[k][k]
            for j in range(k,n+1):m[i][j]-=f*m[k][j]
    x=[F(0)]*n
    for i in range(n-1,-1,-1):x[i]=(m[i][-1]-sum(m[i][j]*x[j] for j in range(i+1,n)))/m[i][i]
    assert all(sum(F(v)*w for v,w in zip(row,x))==v0 for row,v0 in zip(a,b))
    return x


def check(size):
    n=size+2;u=size;v=size+1;adj=[set() for _ in range(n)]
    def edge(i,j):adj[i].add(j);adj[j].add(i)
    for i in range(size):
        for j in range(i+1,size):edge(i,j)
    edge(u,0)
    degrees=[1+len(row) for row in adj]
    a=[[degrees[i]*int(i==j)-int(j in adj[i]) for j in range(n)] for i in range(n)]
    h=solve(a,degrees)
    gu=solve(a,[int(i==u) for i in range(n)])
    gv=solve(a,[int(i==v) for i in range(n)])
    assert sum(gu)==1 and sum(gv)==1
    c=1/gu[u]-1;dmax=max(degrees);k=degrees[u]-1
    assert c>=F(k,2)
    bound_h=F(1+2*c+c*dmax,1+c)
    assert h[u]<=(degrees[u]+c*dmax)/(1+c)<=bound_h
    edge(u,v);degrees_new=[1+len(row) for row in adj]
    anew=[[degrees_new[i]*int(i==j)-int(j in adj[i]) for j in range(n)] for i in range(n)]
    hnew=solve(anew,degrees_new)
    gnew=solve(anew,[int(i==u) for i in range(n)])
    q=gu[u]-gu[v];r=gv[v]-gv[u];t=q/(1+q+r)
    assert q>=0 and r>=0 and q<=gu[u]
    assert gnew[u]-gnew[v]==t<=1/(2+c)
    saving=h[u]-hnew[u]
    assert saving==(h[u]-h[v]-1)*t-2*gnew[v]
    assert saving<= (h[u]-2)/(2+c)<= (c*dmax-1)/((1+c)*(2+c))
    if saving>0:assert max(h[i]-hnew[i] for i in range(n))==saving
    else:assert max(h[i]-hnew[i] for i in range(n))<=0
    return dict(clique_size=size,degree_bound=dmax,conductance_C=str(c),
        old_start_mean=str(h[u]),old_mean_bound=str(bound_h),saving=str(saving),
        transfer_current=str(t),scalar_saving_bound=str((c*dmax-1)/((1+c)*(2+c))))


if __name__=='__main__':
    print(json.dumps(dict(cases=[check(n) for n in [4,16,32]],exact_solves=15,
        all_assertions_passed=True,sharp_constant_not_resolved=True),indent=2))
