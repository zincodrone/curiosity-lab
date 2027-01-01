"""Curiosity Lab: the same ellipse can give different flux averages. CC0.
Requires NumPy/SciPy. Ideal two-body orbit, a=GM=1, flux=1/r^2.
Prints JSON; no file IO. Mean anomaly is the equal-time parameter.
"""
import json
import math
import numpy as np
from scipy.integrate import solve_ivp


def kepler(mean,e):
    low=np.zeros_like(mean);high=np.full_like(mean,2*np.pi)
    for _ in range(60):
        midpoint=(low+high)/2;right=midpoint-e*np.sin(midpoint)<mean
        low=np.where(right,midpoint,low);high=np.where(right,high,midpoint)
    result=(low+high)/2
    assert np.max(np.abs(result-e*np.sin(result)-mean))<3e-15
    return result


def main():
    count=16384;parameter=2*np.pi*(np.arange(count)+.5)/count
    rows=[];odechecks=[];maxgeometry=0.0;maxresidual=0.0;chart={}
    for e in [0,.5,.8,.9]:
        p=1-e*e;Etime=kepler(parameter,e)
        radii={'equal_time':1-e*np.cos(Etime),'uniform_eccentric_angle':1-e*np.cos(parameter),
               'uniform_true_angle':p/(1+e*np.cos(parameter))}
        expected_flux={'equal_time':1/math.sqrt(p),'uniform_eccentric_angle':p**-1.5,
                       'uniform_true_angle':(1+e*e/2)/(p*p)}
        expected_radius={'equal_time':1+e*e/2,'uniform_eccentric_angle':1,
                         'uniform_true_angle':math.sqrt(p)}
        expected_inner={'equal_time':.5-e/math.pi,'uniform_eccentric_angle':.5,
                        'uniform_true_angle':math.acos(-e)/math.pi} if e else {k:0 for k in radii}
        for method,r in radii.items():
            flux=float(np.mean(1/(r*r)));radius=float(np.mean(r));inner=float(np.mean(r<1))
            weights=np.ones_like(r) if method=='equal_time' else (r if method=='uniform_eccentric_angle' else r*r)
            weighted_flux=float(np.sum(weights/(r*r))/np.sum(weights))
            assert math.isclose(weighted_flux,expected_flux['equal_time'],rel_tol=3e-12)
            assert math.isclose(flux,expected_flux[method],rel_tol=3e-12)
            assert math.isclose(radius,expected_radius[method],rel_tol=3e-13)
            assert abs(inner-expected_inner[method])<2/count
            if method=='uniform_true_angle':xx=r*np.cos(parameter);yy=r*np.sin(parameter)
            else:
                angle=Etime if method=='equal_time' else parameter
                xx=np.cos(angle)-e;yy=math.sqrt(p)*np.sin(angle)
            geometry=float(np.max(np.abs((xx+e)**2+yy*yy/p-1)));maxgeometry=max(maxgeometry,geometry)
            assert geometry<3e-14
            rows.append(dict(eccentricity=e,sampling=method,samples=count,mean_flux=flux,
                analytic_mean_flux=expected_flux[method],mean_radius=radius,analytic_mean_radius=expected_radius[method],
                fraction_inside_semimajor_radius=inner,analytic_fraction_inside=expected_inner[method],
                time_weighted_mean_flux=weighted_flux,
                flux_bias_factor=flux/expected_flux['equal_time']))
            if e==.8:
                sel=np.arange(0,count,128);chart[method]=dict(x=xx[sel].tolist(),y=yy[sel].tolist())
        def rhs(t,y):
            rr=math.hypot(y[0],y[1]);return [y[2],y[3],-y[0]/rr**3,-y[1]/rr**3,1/rr**2,rr]
        initial=[1-e,0,0,math.sqrt((1+e)/(1-e)),0,0]
        times=np.linspace(0,2*np.pi,2001)
        sol=solve_ivp(rhs,(0,2*np.pi),initial,t_eval=times,method='DOP853',rtol=2e-13,atol=2e-14)
        assert sol.success
        radius=np.sqrt(sol.y[0]**2+sol.y[1]**2)
        energy=(sol.y[2]**2+sol.y[3]**2)/2-1/radius
        momentum=sol.y[0]*sol.y[3]-sol.y[1]*sol.y[2]
        avgflux=float(sol.y[4,-1]/(2*np.pi));avgr=float(sol.y[5,-1]/(2*np.pi))
        fluxerr=abs(avgflux-expected_flux['equal_time']);radiuserr=abs(avgr-expected_radius['equal_time'])
        assert fluxerr<2e-10 and radiuserr<2e-10
        assert np.max(np.abs(energy+.5))<2e-10
        assert np.max(np.abs(momentum-math.sqrt(p)))<2e-11
        maxresidual=max(maxresidual,fluxerr,radiuserr)
        odechecks.append(dict(eccentricity=e,mean_flux=avgflux,mean_radius=avgr,
            flux_absolute_error=fluxerr,radius_absolute_error=radiuserr,
            max_energy_error=float(np.max(np.abs(energy+.5))),
            max_angular_momentum_error=float(np.max(np.abs(momentum-math.sqrt(p))))))
    return dict(experiment='elliptic_orbit_sampling_weights',rows=rows,ode_checks=odechecks,
        validation=dict(sampled_positions=12*count,analytic_moment_checks=24,
            occupancy_checks=12,time_weighted_flux_checks=12,independent_ode_runs=4,max_ellipse_residual=maxgeometry,
            max_ode_average_error=maxresidual,all_assertions_passed=True),chart=chart)


if __name__=='__main__':print(json.dumps(main(),indent=2))
