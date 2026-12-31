"""Curiosity Lab: costly resetting on a finite path. Original code CC0.

Requires NumPy and SciPy. Prints JSON; writes no files.
One reset consumes one step. Target 0, initial/reset state 1,
unbiased nearest-neighbor motion, forced reflection from L to L-1.
"""
from fractions import Fraction as F
import json
import math
import numpy as np
from scipy.optimize import minimize_scalar


def exact_solve(a):
    n=len(a)
    m=[row[:]+[F(1)] for row in a]
    for k in range(n):
        pivot=next(i for i in range(k,n) if m[i][k])
        m[k],m[pivot]=m[pivot],m[k]
        for i in range(k+1,n):
            if not m[i][k]:continue
            factor=m[i][k]/m[k][k]
            for j in range(k,n+1):m[i][j]-=factor*m[k][j]
    x=[F(0)]*n
    for i in range(n-1,-1,-1):
        x[i]=(m[i][-1]-sum(m[i][j]*x[j] for j in range(i+1,n)))/m[i][i]
    assert all(sum(v*w for v,w in zip(row,x))==1 for row in a)
    return x


def system(L,r):
    a=[[F(int(i==j)) for j in range(L)] for i in range(L)]
    for i in range(1,L+1):
        a[i-1][0]-=r
        neighbors=[(i-1,F(1))] if i==L else [(i-1,F(1,2)),(i+1,F(1,2))]
        for j,p in neighbors:
            if j>0:a[i-1][j-1]-=(1-r)*p
    return a


def renewal_mean(L,r):
    if r==0:return float(2*L-1)
    k=math.acosh(1/(1-r))
    def logcosh(u):return u+math.log1p(math.exp(-2*u))-math.log(2)
    logphi=logcosh((L-1)*k)-logcosh(L*k)
    return math.expm1(-logphi)/r


def main():
    rows=[];largest_relative_error=0.0;largest_float_residual=0.0
    rates=[0,.001,.01,.05,.1,.2,.4,.7,.9]
    for L in [4,16,64]:
        sweep=[]
        for r in rates:
            a=np.array(system(L,F(str(r))),dtype=float)
            x=np.linalg.solve(a,np.ones(L))
            expected=renewal_mean(L,r)
            error=abs(x[0]-expected)/expected
            residual=float(np.max(np.abs(a@x-1)))
            largest_relative_error=max(largest_relative_error,error)
            largest_float_residual=max(largest_float_residual,residual)
            assert error<1e-10 and residual<1e-10
            sweep.append(dict(reset_probability=r,mean_steps=float(x[0])))
        optimum=minimize_scalar(lambda r:renewal_mean(L,r),bounds=(1e-6,.99),method='bounded',options={'xatol':1e-12})
        assert optimum.success
        grid=np.linspace(.0001,.99,10000)
        assert optimum.fun<=min(renewal_mean(L,float(r)) for r in grid)+1e-10
        rows.append(dict(L=L,no_reset_mean=2*L-1,sweep=sweep,
                         numerical_optimum_probability=float(optimum.x),
                         numerical_optimum_mean=float(optimum.fun),
                         speedup=(2*L-1)/float(optimum.fun)))
    exact_checks=[]
    for L in [1,4,16,64]:
        for r in [F(0),F(1,10),F(1,4),F(1,2)]:
            x=exact_solve(system(L,r))
            value=renewal_mean(L,float(r))
            assert math.isclose(float(x[0]),value,rel_tol=1e-12)
            if r==0:assert x[0]==2*L-1
            if L==1:assert x[0]==1/(1-r)
            exact_checks.append(dict(L=L,reset_probability=str(r),exact_mean=str(x[0]),mean_steps=float(x[0])))
    # Infinite reflecting-end distance limit is a separate algebraic check.
    # H_inf = (1+q*q)/(q*(1-q)), q=sqrt(r/(2-r)).
    # Its derivative vanishes at q=sqrt(2)-1.
    limit_r=1-1/math.sqrt(2)
    limit_mean=2+2*math.sqrt(2)
    assert math.isclose(renewal_mean(64,limit_r),limit_mean,rel_tol=1e-12)
    return dict(experiment='costly_reset_random_walk',model='target0 start1 reflecting_L reset_consumes_one_step',
                rows=rows,exact_checks=exact_checks,
                validation=dict(exact_systems=len(exact_checks),exact_residuals_all_zero=True,
                dense_systems=27,largest_relative_formula_error=largest_relative_error,
                largest_float_residual=largest_float_residual,grid_points_per_L=10000,
                all_assertions_passed=True),
                infinite_L_limit=dict(optimal_reset_probability=limit_r,minimum_mean_steps=limit_mean))


if __name__=='__main__':print(json.dumps(main(),indent=2))
