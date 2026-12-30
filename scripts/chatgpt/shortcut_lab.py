# Test a directed congestion-network shortcut using exact rational arithmetic.
import json
from fractions import Fraction as F

def costs(x,y,z):
    # Routes: S-A-D, S-B-D, S-A-B-D. Edge A-B costs zero.
    a,b=(x+z)/100,(y+z)/100
    return [a+45,45+b,a+b]

def equilibrium(n):
    if n<=4500:
        return [F(0),F(0),F(n)]
    if n<9000:
        return [F(n-4500),F(n-4500),F(9000-n)]
    return [F(n,2),F(n,2),F(0)]

def main():
    rows=[]
    for n in range(100,12001,100):
        flows=equilibrium(n)
        c=costs(*flows)
        low=min(c)
        assert sum(flows)==n and all(x>=0 for x in flows)
        assert all(flow==0 or cost==low for flow,cost in zip(flows,c))
        old=F(45)+F(n,200)
        assert (low>old)==(3000<n<9000)
        if n in [1000,3000,4000,4500,6000,9000,12000]:
            rows.append(dict(demand=n,without_shortcut=float(old),
                             with_shortcut=float(low),route_flows=[float(x) for x in flows]))
    n=4000
    totals=[]
    for z in range(n+1):
        # For fixed z, convexity minimizes load imbalance at x=y.
        x=y=F(n-z,2)
        total=sum(flow*cost for flow,cost in zip([x,y,F(z)],costs(x,y,F(z))))
        totals.append(total)
    best=min(totals)
    opt_z=totals.index(best)
    assert opt_z==500 and best/F(n)==F(1035,16)
    # Separate finite-driver unilateral-deviation checks at demand 4,000.
    assert F(2001,100)+45>65
    assert F(4000,100)+45>80
    print(json.dumps(dict(rows=rows,demands_checked=120,
                          social_optimum_4000=dict(shortcut_flow=opt_z,
                          direct_flows=[1750,1750],mean_cost=float(best/n)),
                          arithmetic='exact fractions'),indent=2))

if __name__=='__main__':
    main()
