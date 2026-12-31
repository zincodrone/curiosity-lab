"""Curiosity Lab: tolerance settling need not favor critical damping. CC0.
Requires NumPy and SciPy. Dimensionless unforced linear oscillator.
Prints JSON; writes no files. Settled means |x|<=epsilon forever after.
"""
import json
import math
import numpy as np
from scipy.optimize import brentq
from scipy.integrate import solve_ivp


def position(t,z):
    t=np.asarray(t)
    if z<1:
        w=math.sqrt(1-z*z)
        return np.exp(-z*t)*(np.cos(w*t)+z/w*np.sin(w*t))
    if z==1:return (1+t)*np.exp(-t)
    d=math.sqrt(z*z-1);slow=-1/(z+d);fast=-z-d
    return (-fast*np.exp(slow*t)+slow*np.exp(fast*t))/(slow-fast)


def settling(z,epsilon):
    if z<1:
        w=math.sqrt(1-z*z);limit=math.log(1/epsilon)*w/(math.pi*z)
        # Treat exact analytical tangent peaks as inside the closed band.
        last=max(n for n in range(int(limit)+2) if n<limit-2e-12)
        left=last*math.pi/w
        right=(last*math.pi+math.asin(z)+math.pi/2)/w
        result=brentq(lambda t:abs(float(position(t,z)))-epsilon,left,right,xtol=1e-13)
        assert math.exp(-z*(last+1)*math.pi/w)<=epsilon*(1+3e-12)
        return result,last
    right=2.0
    while float(position(right,z))>epsilon:right*=2
    return brentq(lambda t:float(position(t,z))-epsilon,0,right,xtol=1e-13),0


def main():
    rows=[]
    grid=np.linspace(.05,2,4001)
    for eps in [.01,.02,.05,.1]:
        log=math.log(1/eps)
        candidates=[(log/math.sqrt(log*log+(n*math.pi)**2),n) for n in range(1,41)]
        choices=[(settling(z,eps)[0],z,n) for z,n in candidates]
        best=min(choices)
        grid_values=[settling(float(z),eps)[0] for z in grid]
        assert best[0]<=min(grid_values)+1e-10
        z=best[1]
        rows.append(dict(epsilon=eps,best_tested_zeta=z,tangent_peak_number=best[2],
            best_tested_settling=best[0],critical_settling=settling(1,eps)[0],
            sampled_grid_min=min(grid_values),
            just_less_damping_settling=settling(z-1e-6,eps)[0],
            just_more_damping_settling=settling(z+1e-6,eps)[0]))
    z=rows[1]['best_tested_zeta'];comparisons=[];maxerr=0.0
    for damping in [.2,.5,z,.9,1,1.5]:
        t=np.linspace(0,25,2001)
        sol=solve_ivp(lambda t,y:[y[1],-2*damping*y[1]-y[0]],(0,25),[1,0],
                      t_eval=t,method='DOP853',rtol=1e-12,atol=1e-13)
        assert sol.success
        error=float(np.max(np.abs(sol.y[0]-position(t,damping))));maxerr=max(maxerr,error)
        assert error<2e-11
        ts,peak=settling(damping,.02)
        assert abs(abs(float(position(ts,damping)))-.02)<2e-13
        assert abs(float(position(ts-1e-6,damping)))>.02
        comparisons.append(dict(zeta=damping,settling=ts,last_outside_peak=peak))
    return dict(experiment='damping_tolerance_settling',rows=rows,comparisons=comparisons,
        validation=dict(grid_points_per_tolerance=len(grid),tangent_candidates_per_tolerance=40,
            ode_comparison_points=12006,max_ode_position_error=maxerr,all_assertions_passed=True),
        global_optimality_proof_not_claimed=True,
        chart=dict(zeta=grid.tolist(),settling=[settling(float(z),.02)[0] for z in grid]))


if __name__=='__main__':print(json.dumps(main(),indent=2))
