# Test bounded monotone interpolation against cubic-spline overshoot.
import json
import numpy as np
import scipy
from scipy.interpolate import CubicSpline, PchipInterpolator

X=np.arange(5,dtype=float)

def coefficient_extrema(pp):
    values=[]
    derivatives=[]
    for i in range(len(pp.x)-1):
        a,b,c,d=pp.c[:,i]
        h=pp.x[i+1]-pp.x[i]
        locations=[0.0,h]
        for root in np.roots([3*a,2*b,c]):
            if abs(root.imag)<1e-12 and 0<root.real<h:locations.append(float(root.real))
        values.extend(float(np.polyval([a,b,c,d],z)) for z in locations)
        derivative_locations=[0.0,h]
        if a!=0:
            turn=-b/(3*a)
            if 0<turn<h:derivative_locations.append(float(turn))
        derivatives.extend(float(3*a*z*z+2*b*z+c) for z in derivative_locations)
    return dict(minimum=min(values),maximum=max(values),minimum_derivative=min(derivatives))

def crosscheck(pp,stats):
    roots=pp.derivative().roots(extrapolate=False)
    roots=roots[np.isfinite(roots)&(roots>=X[0])&(roots<=X[-1])]
    values=pp(np.r_[X,roots])
    assert abs(float(values.min())-stats['minimum'])<1e-12
    assert abs(float(values.max())-stats['maximum'])<1e-12
    grid=np.linspace(0,4,20001)
    assert abs(float(pp(grid).min())-stats['minimum'])<1e-6
    assert abs(float(pp(grid).max())-stats['maximum'])<1e-6

def main():
    rows=[]
    profiles={}
    for eta in [0,0.001,0.01,0.05,0.1,0.2]:
        y=np.array([0,eta,2*eta,1-eta,1])
        assert np.all(np.diff(y)>=0)
        methods={'natural_cubic':CubicSpline(X,y,bc_type='natural',extrapolate=False),
                 'pchip':PchipInterpolator(X,y,extrapolate=False)}
        stats={}
        for name,pp in methods.items():
            assert np.max(np.abs(pp(X)-y))<1e-12
            stats[name]=coefficient_extrema(pp)
            crosscheck(pp,stats[name])
        assert stats['pchip']['minimum']>=-1e-12
        assert stats['pchip']['maximum']<=1+1e-12
        assert stats['pchip']['minimum_derivative']>=-1e-12
        rows.append(dict(eta=eta,y=y.tolist(),methods=stats))
        if eta==0.01:
            assert stats['natural_cubic']['minimum']<0
            assert stats['natural_cubic']['maximum']>1
            grid=np.linspace(0,4,1001)
            profiles=dict(x=grid.tolist(),y=y.tolist(),
                          natural_cubic=methods['natural_cubic'](grid).tolist(),
                          pchip=methods['pchip'](grid).tolist(),
                          linear=np.interp(grid,X,y).tolist())
    print(json.dumps(dict(scipy_version=scipy.__version__,knots=X.tolist(),
                          sweep=rows,main_profile=profiles),indent=2))

if __name__=='__main__':
    main()
