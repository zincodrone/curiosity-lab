#!/usr/bin/env python3
"""CC0. Exact long-time third cumulant and closed Fourier moment checks.
Run: python3 localized_shear_skewness_lab.py > localized_shear_skewness_results.json
No file or network access. Requires NumPy, SciPy and SymPy.
"""
import json
import numpy as np
from scipy.linalg import expm
import sympy as s


def hierarchy(d,time,y0=None,u=1.):
    pairs=[(n,k) for n in range(4) for k in range(-(3-n),4-n)]
    index={p:i for i,p in enumerate(pairs)};a=np.zeros((len(pairs),len(pairs)),dtype=complex)
    initial=np.zeros(len(pairs),dtype=complex)
    for i,(n,k) in enumerate(pairs):
        a[i,i]=-d*k*k
        if n:
            a[i,index[n-1,k+1]]+=n*u/(2j)
            a[i,index[n-1,k-1]]-=n*u/(2j)
        if n>=2:a[i,index[n-2,k]]+=d*n*(n-1)
        if n==0:initial[i]=(1. if k==0 else 0.) if y0 is None else np.exp(1j*k*y0)
    evolved=expm(a*time)@initial
    raw=[float(evolved[index[n,0]].real) for n in [1,2,3]]
    mu,m2,m3=raw;var=m2-mu*mu;k3=m3-3*mu*m2+2*mu**3
    return dict(mean=mu,variance=var,third_cumulant=k3,skewness=k3/var**1.5)


def main():
    yy=s.symbols('y',real=True);d=s.symbols('D',positive=True)
    f1=s.sin(yy)/d;f2=-s.cos(2*yy)/(8*d*d)
    f3=-7*s.sin(yy)/(16*d**3)-s.sin(3*yy)/(144*d**3);lam2=1/(2*d)
    assert s.simplify(d*s.diff(f1,yy,2)+s.sin(yy))==0
    assert s.trigsimp(d*s.diff(f2,yy,2)+s.sin(yy)*f1-lam2)==0
    assert s.trigsimp(d*s.diff(f3,yy,2)+s.sin(yy)*f2-lam2*f1)==0
    assert s.integrate(s.sin(yy)*f2,(yy,0,2*s.pi))==0
    assert s.integrate(f3+f1*f2,(yy,0,2*s.pi))==0
    assert s.simplify(s.integrate(f1*f1,(yy,0,2*s.pi))/(2*s.pi)-1/(2*d*d))==0
    k3=s.trigsimp(6*(f3-f1*f2+f1**3/3))
    expected=-2*s.sin(yy)*(3-s.sin(yy)**2)/(3*d**3)
    assert s.trigsimp(k3-expected)==0
    variance_offset=s.trigsimp(2*(f2-f1*f1/2-1/(2*d*d)))
    assert s.trigsimp(variance_offset+(s.Rational(5,4)+s.sin(yy)**2/2)/d**2)==0
    times=[2,10,40,100,200,1000,4000];results=[]
    for diffusivity in [.05,.5]:
        for y0 in [0.,np.pi/4,np.pi/2]:
            target=-2*np.sin(y0)*(3-np.sin(y0)**2)/(3*diffusivity**3)
            rate=2*diffusivity+1/diffusivity
            for time in times:
                r=hierarchy(diffusivity,time,y0)
                if y0==0:assert abs(r['third_cumulant'])<1e-6
                if time==4000:
                    assert abs(r['third_cumulant']-target)<1e-5*(1+abs(target))
                results.append(dict(D=diffusivity,start_angle=y0,time=time,**r,
                                    limiting_third_cumulant=float(target),
                                    leading_skewness_coefficient=float(target/rate**1.5)))
        for time in [2,10,40,200]:
            r=hierarchy(diffusivity,time)
            expected_var=2*diffusivity*time+time/diffusivity+np.expm1(-diffusivity*time)/diffusivity**2
            assert abs(r['mean'])<1e-10 and abs(r['third_cumulant'])<1e-7
            assert abs(r['variance']-expected_var)<1e-9*(1+expected_var)
            free=hierarchy(diffusivity,time,np.pi/2,u=0.)
            assert abs(free['variance']-2*diffusivity*time)<1e-10*(1+time)
            assert abs(free['third_cumulant'])<1e-10
    print(json.dumps(dict(symbolic=dict(first_corrector=str(f1),second_corrector=str(f2),third_corrector=str(f3),
                                       limiting_third_cumulant=str(expected),variance_offset=str(variance_offset)),
                         fixed_start_moments=results,
                         validation='Three exact corrector equations, exact third-cumulant/variance-offset identities, finite closed Fourier moments, stationary symmetry and zero-flow controls passed',
                         conclusion='Generic fixed-start skewness decays as t^(-3/2), not t^(-1/2); the bulk third cumulant rate vanishes by reflection symmetry',
                         limits='Unit sinusoidal shear, periodic transverse Brownian motion, fixed initial height; no new particle Monte Carlo simulation'),indent=2))


if __name__=='__main__':main()
