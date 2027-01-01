#!/usr/bin/env python3
"""CC0. Zoning alone can reverse correlation with equal-size contiguous regions.
Run: python3 zoning_correlation_lab.py > zoning_correlation_results.json
No file or network access. Requires NumPy; exact geometry uses fractions.
"""
import json
from fractions import Fraction as F
from itertools import product
import numpy as np


def moments(xs,ys):
    n=len(xs);mx=sum(xs)/n;my=sum(ys)/n
    return sum((a-mx)*(b-my) for a,b in zip(xs,ys))/n, sum((a-mx)**2 for a in xs)/n,sum((b-my)**2 for b in ys)/n


def partitions(rect,depth):
    r0,r1,c0,c1=rect
    if depth==0:return [(rect,)]
    all_parts=[]
    for axis in [0,1]:
        if axis==0:
            mid=(r0+r1)//2;halves=[(r0,mid,c0,c1),(mid,r1,c0,c1)]
        else:
            mid=(c0+c1)//2;halves=[(r0,r1,c0,mid),(r0,r1,mid,c1)]
        for a,b in product(partitions(halves[0],depth-1),partitions(halves[1],depth-1)):
            all_parts.append(tuple(sorted(a+b)))
    return all_parts


def corr(x,y,axis=-1):
    x=x-x.mean(axis=axis,keepdims=True);y=y-y.mean(axis=axis,keepdims=True)
    return np.sum(x*y,axis=axis)/np.sqrt(np.sum(x*x,axis=axis)*np.sum(y*y,axis=axis))


def main():
    rr,cc=np.indices((8,8));x=rr+cc-7;y=rr-cc
    raw=moments([F(int(v)) for v in x.ravel()],[F(int(v)) for v in y.ravel()])
    assert raw==(F(0),F(21,2),F(21,2))
    generated=partitions((0,8,0,8),3);assert len(generated)==128
    unique=sorted(set(generated));results=[]
    for part in unique:
        means_x=[];means_y=[];within=[];covered=set()
        for r0,r1,c0,c1 in part:
            cells={(r,c) for r in range(r0,r1) for c in range(c0,c1)}
            assert len(cells)==8 and not (cells&covered);covered |= cells
            xs=[F(int(x[r,c])) for r,c in cells];ys=[F(int(y[r,c])) for r,c in cells]
            means_x.append(sum(xs)/8);means_y.append(sum(ys)/8);within.append(moments(xs,ys)[0])
        assert len(covered)==64 and len(part)==8
        cov,vx,vy=moments(means_x,means_y)
        assert raw[0]==cov+sum(within)/8
        rho=float(cov)/np.sqrt(float(vx*vy))
        assert abs(rho)<=1+1e-12
        results.append(dict(rectangles=part,between_covariance=str(cov),mean_within_covariance=str(sum(within)/8),
                            aggregate_correlation=float(rho)))
    rowx=[F(2*r-7,2) for r in range(8)];rowy=rowx
    colx=[F(2*c-7,2) for c in range(8)];coly=[-z for z in colx]
    assert moments(rowx,rowy)==(F(21,4),F(21,4),F(21,4))
    assert moments(colx,coly)==(-F(21,4),F(21,4),F(21,4))
    rng=np.random.default_rng(1270104);noise=[];trials=8192
    for sigma in [.5,2.,5.]:
        xx=x+sigma*rng.normal(size=(trials,8,8));yy=y+sigma*rng.normal(size=(trials,8,8))
        rawcorr=corr(xx.reshape(trials,-1),yy.reshape(trials,-1))
        rows=corr(xx.mean(axis=2),yy.mean(axis=2));cols=corr(xx.mean(axis=1),yy.mean(axis=1))
        # Zero expected cell covariance; validate without assuming a ratio is unbiased.
        xc=xx.reshape(trials,-1);yc=yy.reshape(trials,-1)
        sample_cov=np.mean((xc-xc.mean(axis=1,keepdims=True))*(yc-yc.mean(axis=1,keepdims=True)),axis=1)
        assert abs(sample_cov.mean())<6*sample_cov.std(ddof=1)/np.sqrt(trials)
        for axis,target_covariance in [(2,5.25),(1,-5.25)]:
            zx=xx.mean(axis=axis);zy=yy.mean(axis=axis)
            covs=np.mean((zx-zx.mean(axis=1,keepdims=True))*(zy-zy.mean(axis=1,keepdims=True)),axis=1)
            assert abs(covs.mean()-target_covariance)<6*covs.std(ddof=1)/np.sqrt(trials)
        noise.append(dict(noise_sd=sigma,trials=trials,mean_cell_correlation=float(rawcorr.mean()),
                          mean_row_correlation=float(rows.mean()),mean_column_correlation=float(cols.mean()),
                          row_positive_column_negative_fraction=float(np.mean((rows>0)&(cols<0)))))
    positive=sum(F(z['between_covariance'])>0 for z in results)
    negative=sum(F(z['between_covariance'])<0 for z in results);zero=len(results)-positive-negative
    assert positive==negative
    print(json.dumps(dict(grid=dict(rows=8,columns=8,X='row+column-7',Y='row-column',cell_weights='Equal'),
                         exact=dict(cell_covariance='0',cell_correlation=0,row_correlation=1,column_correlation=-1,
                                    row_between_covariance='21/4',row_within_covariance='-21/4',
                                    column_between_covariance='-21/4',column_within_covariance='21/4'),
                         search=dict(binary_split_descriptions=len(generated),distinct_partitions=len(unique),
                                     positive_correlations=positive,negative_correlations=negative,zero_correlations=zero),
                         partitions=results,noise_experiments=noise,reproducibility_seed=1270104,
                         validation='All exact equal-area/disjoint-cover/covariance-decomposition checks and noise covariance controls passed',
                         limits='Synthetic linear spatial fields and depth-three recursive rectangular bisections; no causal or real-population inference'),indent=2))


if __name__=='__main__':main()
