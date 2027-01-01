"""Exact covariance check for a known-AR(1) tracking filter. Original CC0.
Standard library only. Prints JSON; no file IO. No parameter fits performed.
"""
from fractions import Fraction as F
import json


def check(n,rho):
    D=F(1,5);dt=F(1,1000);s2=F(1,400)
    def cov(i,j):
        h=abs(i-j)
        return 2*D*dt+2*s2*(1-rho) if h==0 else -s2*(1-rho)**2*rho**(h-1)
    diagonal=2*D*dt*(1+rho*rho)+2*s2*(1-rho*rho)
    adjacent=-2*D*dt*rho-s2*(1-rho*rho)
    for i in range(n-1):
        for j in range(n-1):
            filtered=cov(i+1,j+1)-rho*cov(i,j+1)-rho*cov(i+1,j)+rho*rho*cov(i,j)
            expected=diagonal if i==j else adjacent if abs(i-j)==1 else F(0)
            assert filtered==expected
    return dict(original_increments=n,rho=str(rho),filtered_diagonal=str(diagonal),
        filtered_adjacent=str(adjacent),entries_verified=(n-1)**2)


if __name__=='__main__':
    rows=[check(n,rho) for n in [4,8,16] for rho in [F(0),F(3,10),F(4,5)]]
    print(json.dumps(dict(experiment='known_ar1_filter_covariance',rows=rows,
        total_exact_entries_verified=sum(r['entries_verified'] for r in rows),
        all_assertions_passed=True,likelihood_fits_not_run=True),indent=2))
