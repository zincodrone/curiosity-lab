# Test nearest-neighbor rankings in angular coordinates versus a spherical metric.
import json
import numpy as np

RADIUS=6371.0  # Stipulated spherical model, in km; not an ellipsoidal Earth model.

def haversine(lat0,lon0,lat,lon):
    a,b,c,d=np.deg2rad(lat0),np.deg2rad(lon0),np.deg2rad(lat),np.deg2rad(lon)
    dl=(d-b+np.pi)%(2*np.pi)-np.pi
    h=np.sin((c-a)/2)**2+np.cos(a)*np.cos(c)*np.sin(dl/2)**2
    return 2*RADIUS*np.arcsin(np.sqrt(np.clip(h,0,1)))

def main():
    rng=np.random.default_rng(291248)
    rows=[]
    for latitude in [0,30,60,80]:
        count,candidates=50000,10
        delta=rng.uniform(-1,1,size=(count,candidates,2))
        lat=latitude+delta[:,:,0]
        lon=delta[:,:,1]
        exact=haversine(latitude,0,lat,lon)
        target=exact.argmin(axis=1)
        raw=(delta*delta).sum(axis=2).argmin(axis=1)
        local=(delta[:,:,0]**2+(np.cos(np.deg2rad(latitude))*delta[:,:,1])**2).argmin(axis=1)
        phi,lam=np.deg2rad(lat),np.deg2rad(lon)
        unit=np.stack([np.cos(phi)*np.cos(lam),np.cos(phi)*np.sin(lam),np.sin(phi)],axis=2)
        query=np.array([np.cos(np.deg2rad(latitude)),0,np.sin(np.deg2rad(latitude))])
        chord_sq=((unit-query)**2).sum(axis=2)
        chord=chord_sq.argmin(axis=1)
        angle=np.arctan2(np.linalg.norm(np.cross(query,unit),axis=2),(unit*query).sum(axis=2))
        discrepancy=float(np.max(np.abs(exact-RADIUS*angle)))
        assert discrepancy<1e-9
        assert np.array_equal(chord,target)
        best=exact[np.arange(count),target]
        methods={}
        for name,index in [('raw_degrees',raw),('cosine_scaled',local),('unit_sphere_chord',chord)]:
            selected=exact[np.arange(count),index]
            methods[name]=dict(match_rate=float((index==target).mean()),
                               mean_relative_excess=float(np.mean(selected/best-1)))
        rows.append(dict(latitude=latitude,queries=count,candidates=candidates,methods=methods,
                         max_haversine_vector_difference_km=discrepancy))
    case_dist=haversine(70,0,np.array([70,70.3]),np.array([0.5,0]))
    date_dist=haversine(0,179.9,np.array([0,0]),np.array([-179.9,179.5]))
    assert case_dist[0]<case_dist[1]
    assert date_dist[0]<date_dist[1]
    print(json.dumps(dict(radius_km=RADIUS,seed=291248,benchmark=rows,
                          high_latitude_case=dict(query=[70,0],candidates=[[70,0.5],[70.3,0]],
                                                 distances_km=case_dist.tolist()),
                          dateline_case=dict(query=[0,179.9],candidates=[[0,-179.9],[0,179.5]],
                                             distances_km=date_dist.tolist())),indent=2))

if __name__=='__main__':
    main()
