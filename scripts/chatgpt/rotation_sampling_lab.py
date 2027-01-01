"""Curiosity Lab: uniform angles need not mean uniform orientations. CC0.
Requires NumPy/SciPy. Four samplers, analytic moment/CDF checks.
Prints JSON; writes no files. No physical rotation device is used.
"""
import json
import math
import numpy as np
from scipy.spatial.transform import Rotation


def main():
    n=200000;rng=np.random.default_rng(2026123119);rows=[];charts={};maxorth=0.0;maxdet=0.0
    for method in ['uniform_euler_angles','uniform_cosine_euler','uniform_axis_angle','normal_quaternion']:
        if method in ['uniform_euler_angles','uniform_cosine_euler']:
            alpha=rng.uniform(0,2*np.pi,n);gamma=rng.uniform(0,2*np.pi,n)
            beta=rng.uniform(0,np.pi,n) if method=='uniform_euler_angles' else np.arccos(rng.uniform(-1,1,n))
            z=np.cos(beta);xx=np.cos(alpha)*np.sin(beta)
            trace=z+(1+z)*np.cos(alpha+gamma)
            angle=np.arccos(np.clip((trace-1)/2,-1,1))
            matrix=Rotation.from_euler('ZYZ',np.column_stack((alpha[:1000],beta[:1000],gamma[:1000]))).as_matrix()
            m1=0;m2=.5 if method=='uniform_euler_angles' else 1/3
            m4=3/8 if method=='uniform_euler_angles' else 1/5
            rotated_m2=.25 if method=='uniform_euler_angles' else 1/3
            rotated_m4=9/64 if method=='uniform_euler_angles' else 1/5
            cap=1/3 if method=='uniform_euler_angles' else 1-math.cos(math.pi/6)
        elif method=='uniform_axis_angle':
            axis=rng.normal(size=(n,3));axis/=np.linalg.norm(axis,axis=1)[:,None]
            angle=rng.uniform(0,np.pi,n);co=np.cos(angle);si=np.sin(angle)
            z=co+(1-co)*axis[:,2]**2
            xx=(1-co)*axis[:,0]*axis[:,2]+si*axis[:,1]
            matrix=Rotation.from_rotvec(axis[:1000]*angle[:1000,None]).as_matrix()
            m1=1/3;m2=7/15;m4=107/315;rotated_m2=4/15;rotated_m4=16/105;cap=None
        else:
            q=rng.normal(size=(n,4));q/=np.linalg.norm(q,axis=1)[:,None]
            w,qx,qy,qz=q.T
            z=1-2*(qx*qx+qy*qy);xx=2*(qx*qz+w*qy)
            angle=2*np.arccos(np.clip(np.abs(w),0,1))
            reordered=q[:1000][:,[1,2,3,0]]
            matrix=Rotation.from_quat(reordered).as_matrix()
            assert np.max(np.abs(matrix-Rotation.from_quat(-reordered).as_matrix()))==0
            m1=0;m2=1/3;m4=1/5;rotated_m2=1/3;rotated_m4=1/5;cap=1-math.cos(math.pi/6)
        ortho=float(np.max(np.abs(matrix.transpose(0,2,1)@matrix-np.eye(3))))
        det=float(np.max(np.abs(np.linalg.det(matrix)-1)));maxorth=max(maxorth,ortho);maxdet=max(maxdet,det)
        assert ortho<3e-15 and det<3e-15
        assert np.max(np.abs(matrix[:,2,2]-z[:1000]))<3e-15
        assert np.max(np.abs(matrix[:,0,2]-xx[:1000]))<3e-15
        assert np.max(np.abs(np.arccos(np.clip((np.trace(matrix,axis1=1,axis2=2)-1)/2,-1,1))-angle[:1000]))<2e-11
        mean=float(np.mean(z));second=float(np.mean(z*z));rotated=float(np.mean(xx*xx))
        assert abs(mean-m1)<6*math.sqrt((m2-m1*m1)/n)
        assert abs(second-m2)<6*math.sqrt((m4-m2*m2)/n)
        assert abs(rotated-rotated_m2)<6*math.sqrt((rotated_m4-rotated_m2**2)/n)
        cap_emp=float(np.mean(np.abs(z)>=math.cos(math.pi/6)))
        if cap is not None:assert abs(cap_emp-cap)<6*math.sqrt(cap*(1-cap)/n)
        cuts=np.linspace(0,np.pi,101);cdf=np.array([np.mean(angle<=v) for v in cuts])
        if method!='uniform_euler_angles':
            theoretical=cuts/np.pi if method=='uniform_axis_angle' else (cuts-np.sin(cuts))/np.pi
            assert np.max(np.abs(cdf-theoretical))<.006
        small=float(np.mean(angle<np.pi/6))
        expected_small=1/6 if method=='uniform_axis_angle' else ((np.pi/6-.5)/np.pi if method!='uniform_euler_angles' else None)
        if expected_small is not None:assert abs(small-expected_small)<6*math.sqrt(expected_small*(1-expected_small)/n)
        rows.append(dict(method=method,samples=n,mean_rotated_z=mean,expected_mean_rotated_z=m1,
            rotated_z_second_moment=second,expected_second_moment=m2,
            after_fixed_y_quarter_turn_second_moment=rotated,expected_after_turn_second_moment=rotated_m2,
            polar_cap_fraction=cap_emp,expected_polar_cap_fraction=cap,
            angle_below_30_degrees_fraction=small,expected_small_angle_fraction=expected_small,
            mean_rotation_angle_degrees=float(np.mean(angle)*180/np.pi)))
        hist,edges=np.histogram(z,bins=np.linspace(-1,1,41),density=True)
        charts[method]=dict(z_histogram=hist.tolist(),z_edges=edges.tolist(),angle_cdf=cdf.tolist())
    return dict(experiment='random_rotation_protocols',rows=rows,
        validation=dict(total_draws=4*n,matrix_checks=4000,max_orthogonality_error=maxorth,
            max_determinant_error=maxdet,analytic_moment_and_cdf_checks=True,all_assertions_passed=True),
        chart=dict(angle_cuts=np.linspace(0,np.pi,101).tolist(),samplers=charts))


if __name__=='__main__':print(json.dumps(main(),indent=2))
