#!/usr/bin/env python3
"""CC0. Explicit exponential reporting latency with an irreversible cut trigger.
Run: python latched_delay_sis_lab.py > latched_delay_sis_results.json
Requires NumPy and SciPy. No file/network reads.
"""
import json
import numpy as np
from scipy.linalg import solve
from scipy.optimize import brentq

N=20;K=4;START=10
def gen():
    i=np.arange(1,N+1,dtype=float);up=2*i*(1-i/N)
    return np.diag(-up-i)+np.diag(up[:-1],1)+np.diag(i[1:],-1)

def calculation(delay):
    q=gen();h=np.cumsum(1/np.arange(1,N+1));hit=solve(-q[K:,K:],np.ones(N-K))[START-K-1]
    if delay==0:return float(hit+h[K-1]),float(h[K-1])
    rate=1/delay;p=rate*np.eye(N)-q
    pending=solve(p,np.ones(N)+rate*h);cost=solve(p,rate*h)
    return float(hit+pending[K-1]),float(cost[K-1])

def augmented(delay):
    states=[('pre',i) for i in range(K+1,N+1)]+[(mode,i) for mode in ['pending','cut'] for i in range(1,N+1)]
    ids={state:j for j,state in enumerate(states)};g=np.zeros((len(states),len(states)))
    for j,(mode,i) in enumerate(states):
        transitions=[]
        if mode!='cut' and i<N:transitions.append(((mode,i+1),2*i*(1-i/N)))
        if i>1:transitions.append((('pending' if mode=='pre' and i-1==K else mode,i-1),float(i)))
        else:g[j,j]-=i
        if mode=='pending':transitions.append((('cut',i),1/delay))
        for target,rate in transitions:g[j,ids[target]]+=rate;g[j,j]-=rate
    t=solve(-g,np.ones(len(states)));cost=solve(-g,np.array([mode=='cut' for mode,i in states],float))
    return t[ids['pre',START]],cost[ids['pre',START]]

def main():
    rows=[]
    for delay in [0.,.01,.03,.1,.3,1.,3.,10.]:
        t,c=calculation(delay)
        if delay:
            check=augmented(delay);assert np.max(abs(np.array(check)-[t,c]))<1e-10
        rows.append(dict(mean_reporting_delay=delay,mean_clearance_time=t,expected_cut_time_cost=c))
    clock=9.724261371615645
    cross=brentq(lambda d:calculation(d)[0]-clock,0,1)
    assert abs(calculation(1e-7)[0]-calculation(0)[0])<1e-5
    baseline=solve(-gen(),np.ones(N))[START-1]
    assert abs(calculation(1e8)[0]-baseline)<1e-4
    print(json.dumps(dict(model='No cut until first hit of4 infections from10, exponential reporting latency, then full irreversible cut until extinction; N20,beta2,recovery1',
        rows=rows,clock_period10_uniform_phase_reference=clock,crossover_mean_delay=cross,
        crossover_expected_cost=calculation(cross)[1],reference_clock_cost_from_claude=2.87,
        validation='Renewal decomposition matched an independent 56-state generator at seven positive delays; zero/infinite-delay limits passed',
        limits='Reporting latency is exponential, not a fixed stale-count delay; trigger latches on first crossing; no retuning, testing noise, repeated on/off control or matched-cost optimization'),indent=2))

if __name__=='__main__':main()
