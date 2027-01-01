#!/usr/bin/env python3
"""CC0. Executed finite-horizon phase/angle scan, not a basin theorem.
Run: python damped_kapitza_phase_lab.py > damped_kapitza_phase_results.json
Requires NumPy and SciPy. No network or file reads.
"""
import json
import numpy as np
from scipy.integrate import solve_ivp

K=3.; LIMIT=np.deg2rad(135); END=60.

def scan(omega,steps,angles=np.arange(101.),phases=np.arange(0,360,45.),damping=np.array([0.,.1,.4])):
    c,p,a=np.meshgrid(damping,np.deg2rad(phases),np.deg2rad(angles),indexing='ij')
    q=a.ravel().copy();v=np.zeros_like(q);c=c.ravel();p=p.ravel();escaped=np.zeros(q.size,bool)
    escape_time=np.full(q.size,-1.);tail=np.zeros(q.size)
    n=int(np.ceil(END*omega*steps/(2*np.pi)));h=END/n
    def acc(t,x,y):return (1-K*omega*np.cos(omega*t+p))*np.sin(x)-c*y
    for i in range(n):
        t=i*h
        k1=acc(t,q,v);x2=q+h*v/2;y2=v+h*k1/2
        k2=acc(t+h/2,x2,y2);x3=q+h*y2/2;y3=v+h*k2/2
        k3=acc(t+h/2,x3,y3);x4=q+h*y3;y4=v+h*k3
        k4=acc(t+h,x4,y4)
        q+=h*(v+2*y2+2*y3+y4)/6;v+=h*(k1+2*k2+2*k3+k4)/6
        new=(abs(q)>=LIMIT)&~escaped;escape_time[new]=(i+1)*h;escaped|=new
        q[escaped]=0.;v[escaped]=0.
        if t>=END-5:tail=np.maximum(tail,abs(q))
    shape=(len(damping),len(phases),len(angles));safe=(~escaped).reshape(shape);tail=tail.reshape(shape)
    rows=[]
    for j,cc in enumerate(damping):
        for k,phi in enumerate(phases):
            s=safe[j,k];bad=np.flatnonzero(~s)
            first=int(bad[0]) if len(bad) else len(angles)
            rows.append(dict(damping=float(cc),phase_degrees=float(phi),
                contiguous_safe_through_degrees=float(angles[first-1]) if first else None,
                first_escape_degrees=float(angles[first]) if first<len(angles) else None,
                reentrant_safe_angles=angles[first:][s[first:]].tolist(),
                safe_angles_degrees=angles[s].tolist(),
                settled_safe_count=int(np.sum(s&(tail[j,k]<np.deg2rad(1)))),safe_count=int(s.sum())))
    assert np.all(safe[:,:,0])
    return dict(omega=omega,steps_per_cycle=steps,actual_dt=h,rows=rows),safe

def reference(om,c,phi,angle,end=END):
    def fun(t,y):return [y[1],(1-K*om*np.cos(om*t+phi))*np.sin(y[0])-c*y[1]]
    def event(t,y):return LIMIT-abs(y[0])
    event.terminal=True;event.direction=-1
    sol=solve_ivp(fun,[0,end],[angle,0.],method='DOP853',rtol=2e-10,atol=2e-12,max_step=2*np.pi/om/25,events=event)
    assert sol.success
    return bool(len(sol.t_events[0])==0)

def island_checks():
    rows=[]
    for phase,angles in [(225.,[59.,60.,95.,96.]),(315.,[59.,60.,97.,98.])]:
        for angle in angles:
            safe=reference(80.,.4,np.deg2rad(phase),np.deg2rad(angle),120.)
            expected=angle in [59.,96.,98.]
            assert safe==expected
            rows.append(dict(phase=phase,angle=angle,safe_at_120=safe))
    return rows

def main():
    runs=[]
    for om in [40.,80.]:
        result,safe=scan(om,64);runs.append(result)
    fine,fs=scan(80.,128)
    coarse=safe
    differing=np.argwhere(fs!=coarse)
    assert len(differing)<=4
    checks=[]
    for row in fine['rows']:
        if row['phase_degrees'] not in [0.,90.,270.]:continue
        for angle in [row['contiguous_safe_through_degrees'],row['first_escape_degrees']]:
            if angle is None:continue
            expected=angle in row['safe_angles_degrees']
            observed=reference(80.,row['damping'],np.deg2rad(row['phase_degrees']),np.deg2rad(angle))
            assert expected==observed
            checks.append(dict(damping=row['damping'],phase=row['phase_degrees'],angle=angle,safe=observed))
    # Analytic unforced damped mechanical-energy monotonicity, and exact upright fixed point.
    for c in [0.,.1,.4]:
        sol=solve_ivp(lambda t,y:[y[1],np.sin(y[0])-c*y[1]],[0,4],[.3,0],rtol=1e-10,atol=1e-12,t_eval=np.linspace(0,4,401))
        energy=.5*sol.y[1]**2+np.cos(sol.y[0]);assert np.max(np.diff(energy))<2e-8
        if c==0:assert np.ptp(energy)<2e-8
    print(json.dumps(dict(model='q_ddot+c*q_dot+[-1+3*Omega*cos(Omega*t+phi)]*sin(q)=0; q from upright',
        end_time=END,escape_angle_degrees=135,angle_grid_degrees='0..100 step1',phase_grid_degrees='0..315 step45',
        scans=runs,refined_scan=fine,refinement_classification_differences=differing.tolist(),
        independent_solver_checks=checks,extended_horizon_island_checks=island_checks(),
        validation='Upright controls, unforced energy controls, step refinement, 18 near-boundary DOP853 checks and eight extended-horizon island checks passed',
        limitations='Finite horizon and 1 degree grid; no proof of capture or global monotonic basin; damping is linear angular drag; one kappa value'),indent=2))

if __name__=='__main__':main()
