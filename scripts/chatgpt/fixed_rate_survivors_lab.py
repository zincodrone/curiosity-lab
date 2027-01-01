#!/usr/bin/env python3
"""CC0. Selection makes constant-rate components look more reliable with age.
Run: python3 fixed_rate_survivors_lab.py > fixed_rate_survivors_results.json
No file or network access. Requires NumPy and SymPy.
"""
import json
import numpy as np
import sympy as s


def probability_check(count,n,p):
    assert abs(count/n-p)<6*np.sqrt(p*(1-p)/n)


def main():
    lam=s.symbols('lambda',positive=True);t=s.symbols('t',nonnegative=True);a=s.symbols('a',nonnegative=True)
    survival=s.integrate(lam*s.exp(-(1+t)*lam),(lam,0,s.oo))
    assert s.simplify(survival-1/(1+t)**2)==0
    hazard=s.simplify(-s.diff(survival,t)/survival);assert hazard==2/(1+t)
    postmean=s.simplify(s.integrate(lam**2*s.exp(-(1+a)*lam),(lam,0,s.oo))*(1+a)**2)
    postsecond=s.simplify(s.integrate(lam**3*s.exp(-(1+a)*lam),(lam,0,s.oo))*(1+a)**2)
    postvar=s.simplify(postsecond-postmean**2)
    assert s.simplify(postmean-2/(1+a))==0 and s.simplify(postvar-2/(1+a)**2)==0
    assert s.simplify(s.diff(hazard,t)+2/(1+t)**2)==0

    rng=np.random.default_rng(1270105);n=262144
    rates=rng.gamma(shape=2.,scale=1.,size=n);draw=-np.log(rng.random(n))
    lifetime=draw/rates;control=draw/2
    survival_rows=[]
    for age in [.25,.5,1.,2.,3.,7.,15.]:
        p=1/(1+age)**2;count=int(np.sum(lifetime>age));probability_check(count,n,p)
        survival_rows.append(dict(age=age,expected_survival=p,measured_survival=count/n,survivors=count))
    cohorts=[]
    for age in [0.,1.,3.,7.,15.]:
        selected=lifetime>age;ns=int(selected.sum());r=rates[selected]
        mean=2/(1+age);var=2/(1+age)**2
        assert abs(r.mean()-mean)<6*np.sqrt(var/ns)
        empirical_var=r.var(ddof=1);centered=r-r.mean()
        var_se=np.sqrt((np.mean(centered**4)-empirical_var**2)/ns)
        assert abs(empirical_var-var)<6*var_se
        future_count=int(np.sum(lifetime>age+1));p=((1+age)/(2+age))**2
        probability_check(future_count,ns,p)
        cohorts.append(dict(age=age,survivors=ns,mean_fixed_rate=float(r.mean()),predicted_rate=mean,
                            rate_variance=float(empirical_var),predicted_rate_variance=var,
                            next_unit_survival=future_count/ns,predicted_next_unit_survival=p))
    controls=[]
    for age in [0.,.5,1.,2.]:
        ns=int(np.sum(control>age));future=int(np.sum(control>age+1));p=np.exp(-2.)
        probability_check(future,ns,p)
        controls.append(dict(age=age,survivors=ns,next_unit_survival=future/ns,predicted_next_unit_survival=float(p)))
    print(json.dumps(dict(model='Each component has one fixed lambda~Gamma(shape=2,rate=1); T|lambda~Exponential(lambda)',
                         symbolic=dict(survival=str(survival),hazard=str(hazard),survivor_mean_rate=str(postmean),
                                       survivor_rate_variance=str(postvar)),
                         settings=dict(components=n,reproducibility_seed=1270105,control_rate=2.,same_uniform_draws=True),
                         survival_checks=survival_rows,survivor_cohorts=cohorts,homogeneous_control=controls,
                         numpy_version=np.__version__,
                         validation='Exact Laplace/posterior/hazard identities; seven survival checks, five cohort rate mean/variance/future-survival checks and four homogeneous memoryless controls passed',
                         limits='Synthetic constant-rate nonrepairable components, no wear or repair; age-dependent population behavior is selection, not improvement of individuals'),indent=2))


if __name__=='__main__':main()
