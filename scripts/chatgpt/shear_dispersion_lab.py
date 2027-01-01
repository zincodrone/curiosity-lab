#!/usr/bin/env python3
"""CC0. Slower transverse diffusion can increase long-time shear dispersion.
Run: python3 shear_dispersion_lab.py > shear_dispersion_results.json
No file or network access. Requires NumPy and SciPy.
"""
import json
import numpy as np
from scipy.integrate import solve_ivp


def continuous_variance(d,t,u=1.):
    return 2*d*t+u*u*(t/d+np.expm1(-d*t)/(d*d))


def discrete_variance(d,dt,n,u=1.):
    h=np.arange(1,n)
    return 2*d*n*dt+u*u*dt*dt/2*(n+2*np.sum((n-h)*np.exp(-d*dt*h)))


def validate(samples,expected_var):
    var=float(samples.var(ddof=1));se_mean=np.sqrt(expected_var/len(samples))
    assert abs(samples.mean())<6*se_mean
    centered=samples-samples.mean()
    se_var=np.sqrt(max(0.,np.mean(centered**4)-var*var)/len(samples))
    assert abs(var-expected_var)<6*se_var
    return dict(mean=float(samples.mean()),variance=var,variance_se=float(se_var),
                predicted_variance=float(expected_var))


def main():
    ds=np.array([.05,.5]);dt=.02;times=[.1,1.,5.,20.,50.,100.,200.]
    steps={int(round(t/dt)):t for t in times};trials=8192;rng=np.random.default_rng(1270103)
    y=np.tile(rng.uniform(0,2*np.pi,trials),(2,1));x=np.zeros_like(y);free=np.zeros_like(y)
    result=[]
    for n in range(1,max(steps)+1):
        dx=rng.normal(size=trials);dy=rng.normal(size=trials)
        increments=np.sqrt(2*ds[:,None]*dt)*dx
        x+=dt*np.sin(y)+increments;free+=increments
        y=(y+np.sqrt(2*ds[:,None]*dt)*dy)%(2*np.pi)
        if n in steps:
            for j,d in enumerate(ds):
                expected=discrete_variance(d,dt,n)
                row=validate(x[j],expected);control=validate(free[j],2*d*n*dt)
                result.append(dict(diffusivity=float(d),time=steps[n],shear=row,no_flow=control,
                                   exact_continuous_variance=float(continuous_variance(d,n*dt))))
    ode=[];refinement=[]
    for d in ds:
        # C(t)=Cov(u(Y_t),u(Y_0)); J(t)=integral C; V'=2D+2J.
        def rhs(t,y):return [-d*y[0],y[0],2*d+2*y[1]]
        sol=solve_ivp(rhs,[0,max(times)],[.5,0,0],t_eval=times,method='DOP853',rtol=2e-12,atol=2e-13)
        assert sol.success
        target=np.array([continuous_variance(d,t) for t in times])
        err=float(np.max(abs(sol.y[2]-target)/(1+target)));assert err<1e-10
        ode.append(dict(diffusivity=float(d),normalized_variance_error=err))
        errors=[]
        for h in [.2,.1,.05,.025]:
            val=discrete_variance(d,h,int(round(200/h)))
            errors.append(float(val-continuous_variance(d,200)))
        ratios=[errors[i]/errors[i+1] for i in range(3)]
        assert all(3.99<v<4.01 for v in ratios)
        refinement.append(dict(diffusivity=float(d),step_sizes=[.2,.1,.05,.025],variance_bias=errors,ratios=ratios))
    print(json.dumps(dict(model='dX=sin(Y)dt+sqrt(2D)dW_x; dY=sqrt(2D)dW_y on periodic 0..2pi',
                         settings=dict(diffusivities=ds.tolist(),dt=dt,trials=trials,reproducibility_seed=1270103,
                                       initial_transverse_distribution='Uniform stationary',common_random_numbers=True),
                         long_time_effective_diffusivity=[dict(D=float(d),D_effective=float(d+1/(2*d))) for d in ds],
                         results=result,moment_ode_checks=ode,time_step_refinement=refinement,numpy_version=np.__version__,
                         validation='Twenty-eight simulation mean/variance controls, two independent moment ODE comparisons and two second-order time-step bias checks passed',
                         limits='Prescribed sinusoidal shear, stationary initial transverse positions, periodic cross-section and dilute independent tracers'),indent=2))


if __name__=='__main__':main()
