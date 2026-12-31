"""Curiosity Lab exchange check: nearest quadratic-feedback basin boundary.

Original work: CC0. Requires NumPy and SciPy. Prints JSON; writes no files.
"""
import json
import math
import numpy as np
from scipy.integrate import solve_ivp


def forward(t,z):
    u,v=z
    return [-u+v,-2*v+u*u]


def energy(z):
    u,v=z
    return .5*(v-u)**2+u*u-u**3/3


def trace(k, delta):
    # Initial known boundary-axis radius bounds the ball needing a search.
    r0=6.576122/k**2
    umax,vmax=k*r0,k*k*r0
    upper=.5*(vmax+umax)**2+umax**2+umax**3/3
    lam=(-3-math.sqrt(17))/2
    candidates=[dict(u=2.,v=2.,branch='saddle',radius=math.hypot(2/k,2/k**2))]
    branch_rows=[]
    for sign in [-1,1]:
        initial=[2+sign*delta,2+sign*(1+lam)*delta]
        def reverse(t,z):return -np.asarray(forward(t,z))
        def limit(t,z):return energy(z)-upper
        limit.terminal=True;limit.direction=1
        def stationary(t,z):
            u,v=z
            return k*k*u*(u-v)+v*(2*v-u*u)
        stationary.terminal=False;stationary.direction=0
        sol=solve_ivp(reverse,[0,30],initial,events=[limit,stationary],
                      method='DOP853',rtol=1e-12,atol=1e-14,max_step=.025,dense_output=True)
        assert sol.success and len(sol.t_events[0])==1
        for u,v in [initial,*sol.y_events[1],sol.y[:,-1]]:
            candidates.append(dict(u=float(u),v=float(v),branch=sign,radius=math.hypot(u/k,v/k**2)))
        sample=sol.sol(np.linspace(0,sol.t[-1],10001))
        grid_min=float(np.min(np.hypot(sample[0]/k,sample[1]/k**2)))
        branch_rows.append(dict(branch=sign,stationary_points=len(sol.t_events[1]),
                                stop_energy=energy(sol.y[:,-1]),energy_upper_bound_in_search_ball=upper,
                                dense_grid_min_radius=grid_min))
    best=min(candidates,key=lambda r:r['radius'])
    best['original_x']=[best['u']/k,best['v']/k**2]
    best['unit_direction']=[x/best['radius'] for x in best['original_x']]
    assert best['radius'] <= min(b['dense_grid_min_radius'] for b in branch_rows)+1e-8
    return dict(coupling=k,displacement=delta,boundary_minimum=best,branches=branch_rows)


def outcome(z):
    def box(t,z):return max(z)-1
    box.terminal=True;box.direction=-1
    def escaping(t,z):return min(z[0]-2,z[1]-z[0])
    escaping.terminal=True;escaping.direction=1
    if 0<=min(z) and max(z)<=1:return 'return'
    if z[0]>=2 and z[1]>z[0]:return 'escape'
    sol=solve_ivp(forward,[0,100],z,events=[box,escaping],method='DOP853',rtol=1e-11,atol=1e-13)
    assert sol.success
    if len(sol.t_events[0]):return 'return'
    if len(sol.t_events[1]):
        u,v=sol.y_events[1][0]
        assert u>=2-1e-8 and v>=u-1e-8
        return 'escape'
    raise RuntimeError('No classification event')


if __name__=='__main__':
    rows=[]
    for k in [1,3,10,100]:
        main=trace(k,1e-6)
        check=trace(k,1e-4)
        error=abs(main['boundary_minimum']['radius']-check['boundary_minimum']['radius'])
        assert error<1e-8
        z=np.array([main['boundary_minimum']['u'],main['boundary_minimum']['v']])
        labels=[outcome(.99*z),outcome(1.01*z)]
        assert labels==['return','escape']
        main['displacement_crosscheck_abs_difference']=error
        main['radial_perturbation_outcomes']=labels
        rows.append(main)
    print(json.dumps(dict(experiment='nearest_quadratic_feedback_basin_boundary',rows=rows,
                          all_assertions_passed=True),indent=2))
