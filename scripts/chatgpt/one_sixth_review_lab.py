"""Review checks for the universal-hub leading constant. Original CC0.
Standard library only. Exact five-type recurrence solves; prints JSON.
Does not rerun Claude's random graphs or establish a finite-D optimum.
"""
from fractions import Fraction as F
import json
import math


def solve(a,b):
    n=len(b);m=[[F(v) for v in row]+[F(b[i])] for i,row in enumerate(a)]
    for k in range(n):
        p=next(i for i in range(k,n) if m[i][k]);m[k],m[p]=m[p],m[k]
        for i in range(k+1,n):
            if not m[i][k]:continue
            factor=m[i][k]/m[k][k]
            for j in range(k,n+1):m[i][j]-=factor*m[k][j]
    x=[F(0)]*n
    for i in range(n-1,-1,-1):x[i]=(m[i][-1]-sum(m[i][j]*x[j] for j in range(i+1,n)))/m[i][i]
    assert all(sum(F(v)*w for v,w in zip(row,x))==rhs for row,rhs in zip(a,b))
    return x


def case(m,r):
    # Types: start a, two clique contacts c, other clique vertices o,
    # sparse endpoint b, and r leaves s attached to b. All touch hub.
    a=[[3,-2,0,0,0],[-1,m,-(m-2),0,0],[0,-2,3,0,0],
       [0,0,0,r+1,-r],[0,0,0,-1,2]]
    old=solve(a,[3,m+1,m,r+1,2])
    a[0]=[4,-2,0,-1,0];a[3]=[-1,0,0,r+2,-r]
    new=solve(a,[4,m+1,m,r+2,2])
    ha=F(2*m*m+5*m+18,3*(m+2));ga=F(m+4,3*(m+2));gb=F(2,r+2)
    assert old[0]==ha and old[3]==4-3*gb
    saving=ga*(ha-5+gb)/(1+ga+gb)
    assert old[0]-new[0]==saving
    degree=max(m+1,r+1,3)
    return dict(m=m,r=r,degree_bound=degree,old_mean=str(old[0]),new_mean=str(new[0]),
        exact_saving=str(saving),saving_over_degree=float(saving/degree),
        shortfall_over_sqrt_degree=(degree/6-float(saving))/math.sqrt(degree))


def main():
    checks=0
    for k in range(1,10):
        for p0 in range(10):
            for q0 in range(10):
                p=F(p0,7);q=F(q0,11);t=1+k-q;e=t-1-p
                identity=(k-1)*(k-2)+6*p-(2*k-3)*q+q*q
                assert t*(t+1)-6*e==identity;checks+=1
    for k in range(1,101):
        for q in [F(0),F(1,3),F(3),F(23,7)]:
            value=(k-1)*(k-2)-(2*k-9)*q+q*q
            if k<=4:assert (k-1)*(k-2)>=0 and 9-2*k>=0
            else:
                assert value==(q-F(2*k-9,2))**2+F(24*k-73,4)
                assert F(24*k-73,4)>0
            assert value>=0
    rows=[case(21,3)]+[case(m,2*math.isqrt(m)) for m in [100,1000,10000,1000000,100000000]]
    assert rows[0]['old_mean']=='335/23' and rows[0]['new_mean']=='3805/304'
    assert rows[0]['exact_saving']=='14325/6992'
    return dict(experiment='one_sixth_review',rows=rows,exact_recurrence_solves=12,
        exact_identity_checks=checks,quadratic_certificate_checks=400,
        all_assertions_passed=True,finite_degree_sharp_bound_not_claimed=True)


if __name__=='__main__':print(json.dumps(main(),indent=2))
