"""Curiosity Lab: one leaf edge can help despite a universal exit hub.

Original code CC0. Python standard library only. Prints JSON; no file IO.
Exact Fraction solves, independently reduced symmetry equations,
bridge decomposition and edge-perturbation identities.
"""
from fractions import Fraction as F
import json


def solve(a,b):
    n=len(b);rows=[[F(v) for v in row]+[F(b[i])] for i,row in enumerate(a)]
    for k in range(n):
        p=next(i for i in range(k,n) if rows[i][k])
        rows[k],rows[p]=rows[p],rows[k]
        for i in range(k+1,n):
            if not rows[i][k]:continue
            f=rows[i][k]/rows[k][k]
            for j in range(k,n+1):rows[i][j]-=f*rows[k][j]
    x=[F(0)]*n
    for i in range(n-1,-1,-1):
        x[i]=(rows[i][-1]-sum(rows[i][j]*x[j] for j in range(i+1,n)))/rows[i][i]
    assert all(sum(F(v)*w for v,w in zip(row,x))==rhs for row,rhs in zip(a,b))
    return x


def graph(m,added,tail):
    # hub 0; clique 1..m; start a=m+1; isolated-in-leaf-graph b=m+2.
    n=m+3+tail;adj=[set() for _ in range(n)]
    def edge(i,j):adj[i].add(j);adj[j].add(i)
    for i in range(1,m+3):edge(0,i)
    for i in range(1,m+1):
        for j in range(i+1,m+1):edge(i,j)
    edge(m+1,1)
    if added:edge(m+1,m+2)
    previous=0
    for i in range(m+3,n):edge(previous,i);previous=i
    return adj,previous


def hitting(adj,target):
    states=[i for i in range(len(adj)) if i!=target]
    a=[[len(adj[i])*int(i==j)-int(j in adj[i]) for j in states] for i in states]
    h=solve(a,[len(adj[i]) for i in states])
    return dict(zip(states,h))|{target:F(0)},states,a


def formulas(m):
    old=F(m*m+3*m+8,2*(m+2))
    new=F(2*m*m+10*m+28,5*m+11)
    return old,new


def main():
    rows=[];full_solves=0;criterion_checks=0
    for m in [4,8,16,24,25,26,27,32,64]:
        expected_old,expected_new=formulas(m);start=m+1;other=m+2
        record={'clique_size':m,'cluster_vertices':m+3,'old_to_hub':str(expected_old),
                'new_to_hub':str(expected_new),'hub_time_drop':str(expected_old-expected_new),
                'hub_time_drop_float':float(expected_old-expected_new),'tails':[]}
        for tail in [0,1,2]:
            old_adj,target=graph(m,False,tail);new_adj,_=graph(m,True,tail)
            old,states,_=hitting(old_adj,target);new,_,a=hitting(new_adj,target);full_solves+=2
            # Count only internal cluster edges, excluding the bridge to the tail.
            edges=m*(m-1)//2+(m+2)+1
            assert old[start]==expected_old+tail*tail+2*tail*edges
            assert new[start]==expected_new+tail*tail+2*tail*(edges+1)
            assert new[start]-old[start]==2*tail-(expected_old-expected_new)
            # A_new^{-1} gives visits divided by degree, since A is the killed Laplacian.
            if tail==1 and m==32:
                source=[int(i==start) for i in states]
                g=dict(zip(states,solve(a,source)));full_solves+=1
                gap=old[start]-old[other]
                criterion=g[start]+g[other]-(g[start]-g[other])*gap
                assert criterion==new[start]-old[start];criterion_checks+=1
            record['tails'].append(dict(tail_edges=tail,total_vertices=len(old_adj),
                old_mean=str(old[start]),new_mean=str(new[start]),
                old_mean_float=float(old[start]),new_mean_float=float(new[start]),
                change=str(new[start]-old[start]),change_float=float(new[start]-old[start]),
                added_edge=[start,other],start=start,target=target))
        rows.append(record)
    # Algebraic difference of the two independently reduced means.
    for m in range(2,301):
        old,new=formulas(m)
        drop=F(m*m*m-2*m*m-23*m-24,2*(m+2)*(5*m+11))
        assert old-new==drop
        old_c=F(m*m+m+4,m+2);new_c=F(5*m*m+5*m+26,5*m+11)
        for h_a,h_c,h_b,added in [(old,old_c,F(1),False),(new,new_c,1+new/2,True)]:
            h_other=(m+h_c)/2
            assert m*h_other==m+h_c+(m-2)*h_other
            assert (m+1)*h_c==m+1+(m-1)*h_other+h_a
            assert (3 if added else 2)*h_a==(3+h_c+h_b if added else 2+h_c)
    first_help=next(m for m in range(2,301) if formulas(m)[0]-formulas(m)[1]>2)
    return dict(experiment='universal_hub_leaf_edge',rows=rows,
        first_clique_size_helping_tail_one_in_this_family=first_help,
        asymptotic_hub_drop_over_m='1/10',
        validation=dict(exact_full_solves=full_solves,perturbation_identity_checks=criterion_checks,
            rational_formula_and_reduced_recurrence_checks=299,
            all_exact_residuals_zero=True,all_assertions_passed=True))


if __name__=='__main__':print(json.dumps(main(),indent=2))
