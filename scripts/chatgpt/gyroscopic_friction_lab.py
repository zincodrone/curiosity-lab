#!/usr/bin/env python3
"""CC0. Friction-induced instability in a gyroscopically stabilized outward oscillator.
Run: python3 gyroscopic_friction_lab.py > gyroscopic_friction_results.json
No file or network access. Requires NumPy and SciPy.
"""
import json
from fractions import Fraction as F
import numpy as np
from scipy.integrate import solve_ivp
from scipy.optimize import linear_sum_assignment


def matrix(k,b,g):
    return np.array([[0,0,1,0],[0,0,0,1],[k,0,-g,b],[0,k,-b,-g]],dtype=float)


def roots(k,b,g):
    disc=np.sqrt(complex(g*g-b*b+4*k,2*g*b))
    return (-(g+1j*b)+disc)/2, (-(g+1j*b)-disc)/2


def exact_state(ts,k,b,g,z0,v0):
    a,c=roots(k,b,g)
    ca=(v0-c*z0)/(a-c);cc=(a*z0-v0)/(a-c)
    ea=np.exp(a*ts);ec=np.exp(c*ts)
    z=ca*ea+cc*ec;v=ca*a*ea+cc*c*ec
    return np.column_stack((z.real,z.imag,v.real,v.imag))


def main():
    b=3.;k=1.;omega=(3-np.sqrt(5))/2
    g_fraction=F(1,20)
    coeff=[F(1),2*g_fraction,g_fraction**2+9-2,-2*g_fraction,F(1)]
    assert coeff[3]<0
    sweep=[]
    for g in [0.,*np.logspace(-5,2,49)]:
        a,c=roots(k,b,g);analytic=np.array([a,c,a.conjugate(),c.conjugate()])
        numerical=np.linalg.eigvals(matrix(k,b,g))
        distance=abs(analytic[:,None]-numerical[None,:]);ii,jj=linear_sum_assignment(distance)
        err=float(distance[ii,jj].max());assert err<2e-10
        if g>0:
            assert a.real>0 and c.real<0
            assert abs(a.real*(abs(a)**2-k)+g*abs(a)**2)<1e-11
        else:assert max(abs(analytic.real))<1e-14
        sweep.append(dict(friction=float(g),growth_rate=float(max(analytic.real)),
                          eigenvalue_error=err))
    time=np.linspace(0,200,2001);cases=[]
    for name,k,g in [('outward_no_friction',1.,0.),('outward_weak_friction',1.,.05),
                     ('outward_more_friction',1.,.2),('positive_potential_control',-1.,.05)]:
        initial=np.array([1.,0.,0.,-omega,0.])
        a=matrix(k,b,g)
        def rhs(t,y):return np.r_[a@y[:4],g*np.dot(y[2:4],y[2:4])]
        sol=solve_ivp(rhs,[0,time[-1]],initial,t_eval=time,method='DOP853',
                      rtol=2e-11,atol=2e-13,max_step=.25)
        assert sol.success
        y=sol.y[:4].T;work=sol.y[4]
        reference=exact_state(time,k,b,g,1.,-1j*omega)
        relative=np.linalg.norm(y-reference,axis=1)/(1+np.linalg.norm(reference,axis=1))
        trajectory_error=float(relative.max());assert trajectory_error<2e-9
        radius=np.linalg.norm(y[:,:2],axis=1)
        energy=.5*(np.sum(y[:,2:]**2,axis=1)-k*radius**2)
        residual=abs(energy+work-energy[0])/(1+abs(energy)+work)
        balance_error=float(residual.max());assert balance_error<2e-9
        assert np.all(np.diff(work)>=-1e-12)
        if g==0:assert np.max(abs(radius-1))<2e-9
        if k<0:assert max(np.linalg.eigvals(a).real)<0
        cases.append(dict(name=name,k=k,friction=g,initial_radius=1.,final_radius=float(radius[-1]),
                          initial_energy=float(energy[0]),final_energy=float(energy[-1]),
                          dissipated_work=float(work[-1]),trajectory_error=trajectory_error,
                          energy_balance_error=balance_error,
                          spectral_growth_rate=float(max(np.linalg.eigvals(a).real)),
                          function_evaluations=sol.nfev,
                          trajectory=dict(time=time[::10].tolist(),radius=radius[::10].tolist(),
                                          energy=energy[::10].tolist(),work=work[::10].tolist())))
    print(json.dumps(dict(model='x_ddot=k*x+B*y_dot-gamma*x_dot; y_ddot=k*y-B*x_dot-gamma*y_dot',
                         gyroscopic_strength=b,undamped_slow_frequency=float(omega),
                         undamped_fast_frequency=float((3+np.sqrt(5))/2),
                         weak_friction_growth_slope=float(omega/np.sqrt(5)),
                         exact_characteristic_coefficients_at_gamma_1_over_20=[str(v) for v in coeff],
                         spectrum_sweep=sweep,cases=cases,numpy_version=np.__version__,
                         validation='Fifty analytic/matrix spectrum comparisons, four independent ODE/analytic trajectories and energy-work balances passed',
                         limits='Linear dimensionless model; unbounded outward quadratic potential; no nonlinear confinement'),indent=2))


if __name__=='__main__':main()
