#!/usr/bin/env python3
"""CC0. Parallel transport on a unit sphere: exact and numerical checks.
Run: python3 sphere_transport_lab.py > sphere_transport_results.json
No file or network access. Requires NumPy and SciPy.
"""
import json
from fractions import Fraction as F
import numpy as np
from scipy.integrate import solve_ivp


def wrapped(x):
    return float(np.arctan2(np.sin(x),np.cos(x)))


def carry(a,b,v):
    k=np.cross(a,b)
    return v+np.cross(k,v)+np.cross(k,np.cross(k,v))/(1+np.dot(a,b))


def angle(p,a,b):
    return float(np.arctan2(np.dot(p,np.cross(a,b)),np.dot(a,b)))


def exact_triangle():
    cross=lambda a,b:[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]]
    dot=lambda a,b:sum(x*y for x,y in zip(a,b))
    path=[[F(0),F(0),F(1)],[F(1),F(0),F(0)],[F(0),F(1),F(0)],[F(0),F(0),F(1)]]
    v=[F(1),F(0),F(0)]
    for a,b in zip(path,path[1:]):
        k=cross(a,b);kv=cross(k,v);kkv=cross(k,kv)
        v=[v[i]+kv[i]+kkv[i]/(1+dot(a,b)) for i in range(3)]
        assert dot(v,b)==0 and dot(v,v)==1
    assert v==[0,1,0]
    return [str(x) for x in v]


def main():
    triangle=exact_triangle()
    ns=[8,16,32,64,128,256,512,1024]
    results=[];odes=[]
    for degrees in [15,30,45,60,75]:
        th=np.deg2rad(degrees);s,c=np.sin(th),np.cos(th)
        p0=np.array([s,0,c]);v0=np.array([c,0,-s])
        area=2*np.pi*(1-c)
        errors=[]
        for n in ns:
            phis=np.arange(n+1)*2*np.pi/n
            points=np.column_stack((s*np.cos(phis),s*np.sin(phis),np.full(n+1,c)))
            points[-1]=points[0]
            v=v0.copy();solid=0.;norm_error=tangent_error=0.
            pole=np.array([0.,0.,1.])
            for a,b in zip(points,points[1:]):
                v=carry(a,b,v)
                norm_error=max(norm_error,abs(np.linalg.norm(v)-1))
                tangent_error=max(tangent_error,abs(v@b))
                solid+=2*np.arctan2(np.dot(pole,np.cross(a,b)),1+pole@a+a@b+b@pole)
            phase=angle(p0,v0,v)
            assert abs(wrapped(phase-solid))<2e-11
            assert norm_error<2e-11 and tangent_error<2e-11
            error=abs(wrapped(phase-area));errors.append(error)
            back=v.copy()
            for a,b in zip(points[::-1],points[-2::-1]):back=carry(a,b,back)
            assert np.linalg.norm(back-v0)<3e-11
            results.append(dict(colatitude_degrees=degrees,edges=n,
                                polygon_holonomy_radians=phase,
                                polygon_solid_angle=solid,latitude_solid_angle=area,
                                latitude_error=error,norm_error=norm_error,tangent_error=tangent_error))
        assert 3.99<errors[-2]/errors[-1]<4.01
        def rhs(phi,v):
            p=np.array([s*np.cos(phi),s*np.sin(phi),c])
            dp=np.array([-s*np.sin(phi),s*np.cos(phi),0.])
            return -np.dot(v,dp)*p
        sol=solve_ivp(rhs,[0,2*np.pi],v0,method='DOP853',rtol=2e-12,atol=2e-14,dense_output=True)
        assert sol.success
        grid=np.linspace(0,2*np.pi,501);vs=sol.sol(grid).T
        ps=np.column_stack((s*np.cos(grid),s*np.sin(grid),np.full(len(grid),c)))
        norm_error=float(np.max(abs(np.linalg.norm(vs,axis=1)-1)))
        tangent_error=float(np.max(abs(np.sum(vs*ps,axis=1))))
        phase=angle(p0,v0,vs[-1]);err=abs(wrapped(phase-area))
        assert err<2e-10 and norm_error<2e-10 and tangent_error<2e-10
        odes.append(dict(colatitude_degrees=degrees,solid_angle_degrees=float(np.rad2deg(area)),
                         signed_holonomy_degrees=float(np.rad2deg(phase)),
                         analytic_angle_error=err,norm_error=norm_error,tangent_error=tangent_error,
                         function_evaluations=sol.nfev,refinement_ratio=errors[-2]/errors[-1]))
    # Reversal and repetition on the three orthogonal geodesic arcs.
    triangle_path=[np.array(x,dtype=float) for x in [[0,0,1],[1,0,0],[0,1,0],[0,0,1]]]
    v=np.array([1.,0.,0.]);v0=v.copy()
    for a,b in zip(triangle_path[::-1],triangle_path[-2::-1]):v=carry(a,b,v)
    assert abs(angle(triangle_path[0],v0,v)+np.pi/2)<1e-14
    v=v0.copy()
    for _ in range(2):
        for a,b in zip(triangle_path,triangle_path[1:]):v=carry(a,b,v)
    assert abs(abs(angle(triangle_path[0],v0,v))-np.pi)<1e-14
    print(json.dumps(dict(triangle=dict(initial_vector=['1','0','0'],final_vector=triangle,
                                        holonomy_degrees=90,solid_angle='pi/2'),
                         polygon_cases=results,latitude_ode_checks=odes,numpy_version=np.__version__,
                         validation='Exact triangle, forty polygon/area/retrace checks, five independent smooth-loop ODE comparisons, and triangle reversal/repetition passed',
                         limits='Unit sphere, tangent vectors and prescribed loops; angles compared modulo 2*pi'),indent=2))


if __name__=='__main__':main()
