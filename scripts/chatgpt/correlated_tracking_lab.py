"""Tracking-likelihood misspecification control. Original CC0.
Requires NumPy/SciPy. IID-error fit applied to AR(1) position errors.
Prints JSON; no file IO. Fits D and sigma jointly; includes rho=0 control.
"""
import json
import math
import numpy as np
from scipy.fft import dst
from scipy.signal import lfilter
from scipy.optimize import minimize_scalar
from scipy.linalg import toeplitz


def profile_fit(power,dt):
    n=len(power);d=1-np.cos(np.pi*np.arange(1,n+1)/(n+1))
    def objective(logq):
        q=math.exp(logq);shape=1+q*d;scale=float(np.mean(power/shape))
        return n*math.log(scale)+float(np.sum(np.log(shape)))
    grid=np.linspace(-14,18,41);vals=[objective(v) for v in grid];i=int(np.argmin(vals))
    low=grid[max(0,i-1)];high=grid[min(len(grid)-1,i+1)]
    result=minimize_scalar(objective,bounds=(low,high),method='bounded',options={'xatol':2e-7})
    assert result.success
    q=math.exp(float(result.x));scale=float(np.mean(power/(1+q*d)))
    choices=[(float(result.fun),scale/(2*dt),math.sqrt(q*scale/2),'interior')]
    scale0=float(np.mean(power));choices.append((n*math.log(scale0),scale0/(2*dt),0,'zero_noise'))
    scale_noise=float(np.mean(power/d));choices.append((n*math.log(scale_noise)+float(np.sum(np.log(d))),0,math.sqrt(scale_noise/2),'zero_diffusion'))
    value,D,sigma,boundary=min(choices)
    assert value<=min(vals)+1e-7
    return D,sigma,boundary


def expected_sine_power(n,dt,rho):
    theta=np.pi*np.arange(1,n+1)/(n+1)
    result=np.full(n,.4*dt+.005*(1-rho))
    for lag in range(1,min(n,60)):
        coefficient=-.0025*(1-rho)**2*rho**(lag-1)
        overlap=((n-lag)*np.cos(lag*theta)+np.sin((lag+1)*theta)/np.sin(theta))/(n+1)
        result+=2*coefficient*overlap
    return result


def main():
    trials=512;n=10000;dt=.001;D=.2;sigma=.05
    rng=np.random.default_rng(2026123120);values={(rho,stride,method):[] for rho in [0,.3] for stride in [1,10] for method in ['moment','iid_likelihood']}
    fitted_noise={(rho,stride):[] for rho in [0,.3] for stride in [1,10]};boundaries=0
    for start in range(0,trials,16):
        size=min(16,trials-start)
        physical=np.column_stack((np.zeros(size),np.cumsum(rng.normal(0,math.sqrt(2*D*dt),size=(size,n)),axis=1)))
        white=rng.normal(size=(size,n+1))
        for rho in [0,.3]:
            if rho==0:noise=sigma*white
            else:
                rest,_=lfilter([sigma*math.sqrt(1-rho*rho)],[1,-rho],white[:,1:],axis=1,zi=(rho*sigma*white[:,0])[:,None])
                noise=np.column_stack((sigma*white[:,0],rest))
            observed=physical+noise
            for stride in [1,10]:
                step=dt*stride;inc=np.diff(observed[:,::stride],axis=1)
                moment=(np.mean(inc**2,axis=1)+2*np.mean(inc[:,1:]*inc[:,:-1],axis=1))/(2*step)
                values[rho,stride,'moment'].extend(moment.tolist())
                spectra=dst(inc,type=1,norm='ortho',axis=1)**2
                for power in spectra:
                    estimate,ns,boundary=profile_fit(power,step)
                    values[rho,stride,'iid_likelihood'].append(estimate);fitted_noise[rho,stride].append(ns)
                    boundaries+=int(boundary!='interior')
    rows=[]
    for (rho,stride,method),v in values.items():
        a=np.array(v);effective=rho**stride;expected=D+sigma*sigma*effective*(1-effective)/(dt*stride)
        if method=='moment':assert abs(float(np.mean(a))-expected)<6*float(np.std(a,ddof=1))/math.sqrt(trials)
        rows.append(dict(position_error_rho=rho,stride=stride,method=method,trials=trials,
            mean=float(np.mean(a)),standard_deviation=float(np.std(a,ddof=1)),
            mean_standard_error=float(np.std(a,ddof=1)/math.sqrt(trials)),
            bias=float(np.mean(a)-D),rmse=float(np.sqrt(np.mean((a-D)**2))),
            exact_moment_expectation=expected if method=='moment' else None,
            mean_fitted_noise_sd=float(np.mean(fitted_noise[rho,stride])) if method=='iid_likelihood' else None))
    targets=[]
    for rho in [0,.3]:
        covariance=toeplitz(np.r_[.4*dt+.005*(1-rho),[-.0025*(1-rho)**2*rho**(lag-1) for lag in range(1,20)]])
        transform=dst(np.eye(20),type=1,norm='ortho',axis=0)
        assert np.max(np.abs(np.diag(transform@covariance@transform.T)-expected_sine_power(20,dt,rho)))<1e-15
        for stride in [1,10]:
            targetD,targetsigma,_=profile_fit(expected_sine_power(n//stride,dt*stride,rho**stride),dt*stride)
            targets.append(dict(rho=rho,stride=stride,D=targetD,sigma=targetsigma))
    # With no localization noise, the profile boundary can be optimal; tested explicitly.
    testD,testsigma,_=profile_fit(np.ones(1000)*.004,.01)
    assert math.isclose(testD,.2,rel_tol=1e-6) and testsigma==0
    return dict(experiment='correlated_position_error_misspecification',true_diffusion=D,
        true_position_noise_sd=sigma,duration=10,rows=rows,expected_wrong_model_objective_targets=targets,
        validation=dict(moment_expectation_checks=4,profile_grid_and_boundary_checks=2048,
            zero_noise_boundary_control=True,stationary_ar1_initialization=True,
            expected_spectrum_dense_checks=2,expected_objective_fits=4,
            all_assertions_passed=True),fit_boundary_count=boundaries,
        correctly_specified_ar1_likelihood_not_fitted=True)


if __name__=='__main__':print(json.dumps(main(),indent=2))
