#!/usr/bin/env python3
"""CC0. Ordinary hot-start overtake without a slow-mode-cancelling temperature.
Run: python no_special_thermal_lab.py > no_special_thermal_results.json
Requires NumPy and SciPy. No network/file reads.
"""
import json
import numpy as np
from scipy.linalg import expm
from scipy.optimize import brentq
from scipy.integrate import solve_ivp

def main():
    e=np.array([0.,1.,10.]);pi=np.exp(-e);pi/=pi.sum()
    f=np.array([np.exp(-1)+.001*np.exp(-10),-1.,-.001]);x=.001
    c02=x*pi[0]*f[0]/(f[0]-f[2]);c01=(pi[0]*f[0]-c02*(f[0]-f[2]))/(f[0]-f[1])
    c12=(pi[1]-c01*(f[0]-f[1]))/(f[2]-f[1])
    c=np.array([[0.,c01,c02],[c01,0.,c12],[c02,c12,0.]])
    assert np.min(c+np.eye(3))>0
    q=c/pi[:,None];q-=np.diag(q.sum(axis=1))
    assert np.max(abs(pi[:,None]*q-(pi[:,None]*q).T))<1e-14
    assert abs(pi@f)<1e-14 and np.max(abs(q@f+f))<2e-12
    eigen=np.sort(np.linalg.eigvals(q).real)[::-1];assert abs(eigen[1]+1)<1e-12 and eigen[2]<-2
    rows=[];times=np.linspace(0,10,401)
    for temp in [10.,100.]:
        p0=np.exp(-e/temp);p0/=p0.sum()
        def tv(t):return float(np.sum(abs(p0@expm(q*t)-pi))/2)
        trace=[dict(time=float(t),tv=tv(t)) for t in times]
        assert np.max(np.diff([r['tv'] for r in trace]))<1e-13
        arrival=brentq(lambda t:tv(t)-.001,0,20)
        ode=solve_ivp(lambda t,p:q.T@p,[0,6],p0,method='BDF',jac=q.T,rtol=2e-11,atol=2e-13,t_eval=[1.,3.,6.])
        assert ode.success and max(np.max(abs(ode.y[:,j]-p0@expm(q*t))) for j,t in enumerate(ode.t))<1e-10
        rows.append(dict(preparation_temperature=temp,initial_tv=tv(0),slow_projection=float(p0@f),
                         tv_001_time=float(arrival),history=trace))
    assert rows[1]['initial_tv']>rows[0]['initial_tv'] and rows[1]['tv_001_time']<rows[0]['tv_001_time']
    assert abs(rows[1]['slow_projection'])<abs(rows[0]['slow_projection'])
    print(json.dumps(dict(energies=e.tolist(),bath_temperature=1.,row_generator=q.tolist(),bath_probabilities=pi.tolist(),
        slow_right_eigenfunction=f.tolist(),eigenvalues=eigen.tolist(),cases=rows,
        no_special_temperature_proof='F(b)=f0-exp(-b)-.001exp(-10b) has strictly positive derivative exp(-b)+.01exp(-10b); F(1)=0, so bath is its only real zero',
        validation='Positive reversible rates, slow-eigenvector identity, spectral ordering, monotone sampled TV and independent BDF/expm agreement passed',
        limits='Designed finite-state reversible generator; two hot preparations and one TV target; no realistic material model or random-network frequency claim'),indent=2))

if __name__=='__main__':main()
