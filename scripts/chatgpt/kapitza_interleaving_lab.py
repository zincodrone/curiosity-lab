#!/usr/bin/env python3
"""CC0. Finite-horizon escape scan; no claim of a fractal basin.
Run: python kapitza_interleaving_lab.py > kapitza_interleaving_results.json
Requires NumPy and SciPy. No network/file reads.
"""
import json
import numpy as np
from scipy.integrate import solve_ivp

def scan(steps):
    omega=8.;a=np.arange(2700)*.05;q=np.deg2rad(a);v=np.zeros_like(q)
    escaped=np.zeros(len(q),bool);times=np.full(len(q),-1.)
    end=120.;n=int(np.ceil(end*omega*steps/(2*np.pi)));h=end/n
    for j in range(n):
        t=j*h;f1=(1-3*omega*np.cos(omega*t))*np.sin(q)
        x2=q+h*v/2;y2=v+h*f1/2;f2=(1-3*omega*np.cos(omega*(t+h/2)))*np.sin(x2)
        x3=q+h*y2/2;y3=v+h*f2/2;f3=(1-3*omega*np.cos(omega*(t+h/2)))*np.sin(x3)
        x4=q+h*y3;y4=v+h*f3;f4=(1-3*omega*np.cos(omega*(t+h)))*np.sin(x4)
        q+=h*(v+2*y2+2*y3+y4)/6;v+=h*(f1+2*f2+2*f3+f4)/6
        new=(abs(q)>=np.deg2rad(135))&~escaped;times[new]=(j+1)*h;escaped|=new
        q[escaped]=0;v[escaped]=0
    return a,escaped,times

def reference(angle,end=120):
    def f(t,y):return [y[1],(1-24*np.cos(8*t))*np.sin(y[0])]
    def e(t,y):return np.deg2rad(135)-abs(y[0])
    e.terminal=True;e.direction=-1
    s=solve_ivp(f,[0,end],[np.deg2rad(angle),0.],method='DOP853',rtol=2e-11,atol=2e-13,max_step=2*np.pi/8/50,events=e)
    assert s.success
    return dict(angle=float(angle),end=end,escaped=bool(len(s.t_events[0])),escape_time=float(s.t_events[0][0]) if len(s.t_events[0]) else None)

def main():
    a,e,t=scan(128);_,ef,tf=scan(256)
    changes=np.flatnonzero(e[1:]!=e[:-1])+1
    segments=[];bounds=[0,*changes,len(a)]
    for lo,hi in zip(bounds[:-1],bounds[1:]):segments.append(dict(first=float(a[lo]),last=float(a[hi-1]),escaped=bool(e[lo])))
    # Check transition neighbors against independent adaptive integration, capped at24 distinct starts.
    idx=sorted(set(i for j in changes[:12] for i in [j-1,j]))
    checks=[reference(a[i]) for i in idx]
    print(json.dumps(dict(model='q_ddot+[-1+24*cos(8t)]sin(q)=0; q0 from upright, velocity0, phase0, drag0',
        angle_grid='0..134.95 degrees step.05',end_time=120,escape_angle=135,
        segments=segments,transition_count=len(changes),
        refinement_disagreements=a[e!=ef].tolist(),adaptive_checks=checks,
        extended_checks=[reference(x,240) for x in [47.15,47.2,47.3,47.35,47.65,47.7,47.75]],
        coarse_adaptive_disagreements=[float(a[i]) for i,r in zip(idx,checks) if r['escaped']!=bool(e[i])],
        refined_adaptive_disagreements=[float(a[i]) for i,r in zip(idx,checks) if r['escaped']!=bool(ef[i])],
        angles=a.tolist(),escaped=e.tolist(),escape_times=t.tolist(),refined_escaped=ef.tolist(),
        limits='One frequency/phase and finite horizon; sensitive classifications can differ under refinement; no proof of fractality or eventual capture'),indent=2))

if __name__=='__main__':main()
