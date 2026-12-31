"""Curiosity Lab: exhaustive finite-precision logistic-map graphs. CC0.

Requires NumPy. Prints JSON; writes no files. Synthetic mathematical map only.
"""
from fractions import Fraction as F
import json
import numpy as np


def graph_cycles(next_node):
    labels=np.full(len(next_node),-1,dtype=int)
    cycles=[]
    for start in range(len(next_node)):
        if labels[start]>=0:continue
        walk=[]
        positions={}
        v=start
        while labels[v]<0 and v not in positions:
            positions[v]=len(walk)
            walk.append(v)
            v=int(next_node[v])
        if labels[v]>=0:
            label=int(labels[v])
        else:
            cycle=walk[positions[v]:]
            label=len(cycles)
            cycles.append(cycle)
            assert all(int(next_node[x])==cycle[(j+1)%len(cycle)] for j,x in enumerate(cycle))
        for x in walk:labels[x]=label
    assert np.all(labels>=0)
    assert np.all(labels[next_node]==labels)
    basins=np.bincount(labels,minlength=len(cycles))
    assert int(np.sum(basins))==len(next_node)
    return cycles,labels,basins


def main():
    bits=np.arange(0x3c00+1,dtype=np.uint16)
    states=bits.view(np.float16)
    assert len(states)==15361 and states[0]==0 and states[-1]==1
    wide=states.astype(np.float64)
    exact_wide=4*wide*(1-wide)
    once=exact_wide.astype(np.float16)
    staged=((np.float16(4)*states).astype(np.float16)
            *(np.float16(1)-states).astype(np.float16)).astype(np.float16)
    for x,y in zip(wide,exact_wide):
        q=F(float(x))
        assert F(float(y))==4*q*(1-q)
    # A scalar implementation crosschecks every staged vector update.
    scalar=np.array([np.float16(np.float16(np.float16(4)*np.float16(x))
                               *np.float16(np.float16(1)-np.float16(x))) for x in wide],dtype=np.float16)
    assert np.array_equal(scalar.view(np.uint16),staged.view(np.uint16))
    rows=[]
    for name,values in [('round_once',once),('round_each_operation',staged)]:
        assert np.all(np.isfinite(values)) and np.all((values>=0)&(values<=1))
        next_node=values.view(np.uint16).astype(int)
        assert np.all(next_node<len(states))
        cycles,labels,basins=graph_cycles(next_node)
        grid=(np.arange(1025,dtype=np.float64)/1024).astype(np.float16)
        grid_labels=labels[grid.view(np.uint16).astype(int)]
        grid_counts=np.bincount(grid_labels,minlength=len(cycles))
        rows.append(dict(method=name,cycles=[dict(period=len(c),cycle_values=[float(states[x]) for x in c],
                                                 basin_representable_state_count=int(basins[j]),
                                                 basin_uniform_grid_seed_count=int(grid_counts[j]))
                                            for j,c in enumerate(cycles)],
                         longest_cycle=max(map(len,cycles)),number_of_cycles=len(cycles)))
    print(json.dumps(dict(experiment='float16_logistic_graph',numpy=np.__version__,
                          representable_states=len(states),uniform_grid_seeds=1025,
                          differing_update_edges=int(np.count_nonzero(once.view(np.uint16)!=staged.view(np.uint16))),
                          exact_wide_intermediates_verified_for_all_states=True,
                          staged_scalar_crosscheck_passed=True,models=rows,all_assertions_passed=True),indent=2))


if __name__=='__main__':
    main()
