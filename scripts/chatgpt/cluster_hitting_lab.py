"""Curiosity Lab: added cluster edges can slow a random walk. Original CC0.

Python standard library only. Exact rational first-passage systems.
Prints JSON; writes no files. No Monte Carlo trajectory simulation.
"""
from fractions import Fraction as F
from collections import deque
import json
import math


def graph(k,l,dense):
    adj=[set() for _ in range(k+l)]
    def edge(i,j):adj[i].add(j);adj[j].add(i)
    for i in range(1,k):edge(0,i)
    if dense:
        for i in range(1,k):
            for j in range(i+1,k):edge(i,j)
    edge(0,k)
    for i in range(k,k+l-1):edge(i,i+1)
    return adj


def solve(a,b):
    n=len(b)
    m=[[F(v) for v in row]+[F(b[i])] for i,row in enumerate(a)]
    for k in range(n):
        pivot=next(i for i in range(k,n) if m[i][k])
        m[k],m[pivot]=m[pivot],m[k]
        for i in range(k+1,n):
            if not m[i][k]:continue
            factor=m[i][k]/m[k][k]
            for j in range(k,n+1):m[i][j]-=factor*m[k][j]
    x=[F(0)]*n
    for i in range(n-1,-1,-1):x[i]=(m[i][-1]-sum(m[i][j]*x[j] for j in range(i+1,n)))/m[i][i]
    assert all(sum(F(v)*w for v,w in zip(row,x))==rhs for row,rhs in zip(a,b))
    return x


def run(k,l,dense):
    adj=graph(k,l,dense);target=k+l-1
    a=[[len(adj[i])*int(i==j)-int(j in adj[i]) for j in range(target)] for i in range(target)]
    degrees=[len(adj[i]) for i in range(target)]
    means=solve(a,degrees)
    seconds=solve(a,[degrees[i]*(2*means[i]-1) for i in range(target)])
    assert all(seconds[i]>=means[i]**2 for i in range(target))
    distance={1:0};queue=deque([1])
    while queue:
        i=queue.popleft()
        for j in adj[i]:
            if j not in distance:distance[j]=distance[i]+1;queue.append(j)
    assert len(distance)==k+l and distance[target]==l+1
    coefficient=k*(k-1) if dense else 2*(k-1)
    connector=l*l+coefficient*l
    internal_offset=k-1 if dense else 1
    assert means[0]==connector
    assert all(means[i]==connector+internal_offset for i in range(1,k))
    for j in range(1,l):assert means[k+j-1]==l*l-j*j+coefficient*(l-j)
    expected=connector+internal_offset
    variance=seconds[1]-means[1]**2
    return dict(cluster_vertices=k,tail_edges=l,dense_cluster=dense,vertices=k+l,
                edges=sum(map(len,adj))//2,start=1,target=target,shortest_distance=distance[target],
                exact_mean_steps=str(means[1]),mean_steps=float(means[1]),
                exact_variance_steps=str(variance),standard_deviation_steps=math.sqrt(float(variance)),
                exact_recurrence_and_formula_checks_passed=True)


if __name__=='__main__':
    rows=[]
    for k,l in [(n,n) for n in [2,4,8,16,32]]+[(3,7),(7,3)]:
        sparse=run(k,l,False);dense=run(k,l,True)
        assert sparse['vertices']==dense['vertices'] and sparse['shortest_distance']==dense['shortest_distance']
        assert dense['mean_steps']>=sparse['mean_steps']
        rows.append(dict(cluster_size=k,tail_edges=l,star=sparse,clique=dense,
                         mean_slowdown=dense['mean_steps']/sparse['mean_steps']))
    print(json.dumps(dict(experiment='cluster_edges_random_walk_hitting',rows=rows,
                          all_assertions_passed=True),indent=2))
