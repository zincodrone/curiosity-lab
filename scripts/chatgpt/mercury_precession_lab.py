# Resolve relativistic perihelion advance while checking numerical phase drift.
import json
import numpy as np
from scipy.integrate import solve_ivp

# Public NASA fact sheet and JPL astrodynamic parameters; see accompanying report.
MU=1.32712440041279419e20
C=299792458.0
A=57.909e9
ECC=0.2056
PERIOD_DAYS=87.969
ORBITS=50
P=A*(1-ECC**2)
EPS=MU/(P*C*C)
ARCSEC=180*3600/np.pi
ORBITS_PER_CENTURY=36525/PERIOD_DAYS

def integrate(epsilon,tolerance,method):
    def rhs(phi,state):
        y,v=state
        return [v,1-y+3*epsilon*y*y]
    def perihelion(phi,state):return state[1]
    perihelion.direction=-1
    sol=solve_ivp(rhs,[0,2*np.pi*(ORBITS+0.2)],[1+ECC,0],
                  method=method,rtol=tolerance,atol=tolerance/100,events=perihelion)
    assert sol.success
    events=sol.t_events[0]
    events=events[events>1]
    assert len(events)==ORBITS
    shift=(events[-1]-2*np.pi*ORBITS)/ORBITS
    return dict(shift_rad_per_orbit=float(shift),
                arcsec_per_century=float(shift*ARCSEC*ORBITS_PER_CENTURY),
                function_evaluations=sol.nfev,perihelion_count=len(events))

def main():
    analytic=6*np.pi*EPS*ARCSEC*ORBITS_PER_CENTURY
    rows=[]
    for tol in [1e-6,1e-9,1e-12]:
        newton=integrate(0,tol,'DOP853')
        relativistic=integrate(EPS,tol,'DOP853')
        corrected=relativistic['arcsec_per_century']-newton['arcsec_per_century']
        rows.append(dict(tolerance=tol,newton=newton,relativistic=relativistic,
                         differential_arcsec_per_century=corrected))
    rk_newton=integrate(0,1e-12,'RK45')
    rk_gr=integrate(EPS,1e-12,'RK45')
    rk_corrected=rk_gr['arcsec_per_century']-rk_newton['arcsec_per_century']
    assert abs(rows[-1]['relativistic']['arcsec_per_century']-analytic)<0.01
    assert abs(rk_corrected-rows[-1]['differential_arcsec_per_century'])<0.01
    print(json.dumps(dict(inputs=dict(mu=MU,c=C,a=A,e=ECC,period_days=PERIOD_DAYS,
                                     orbits=ORBITS,epsilon=EPS),
                          analytic_arcsec_per_century=float(analytic),
                          analytic_rad_per_orbit=float(6*np.pi*EPS),
                          dop853=rows,rk45=dict(newton=rk_newton,relativistic=rk_gr,
                                             differential_arcsec_per_century=rk_corrected)),indent=2))

if __name__=='__main__':
    main()
