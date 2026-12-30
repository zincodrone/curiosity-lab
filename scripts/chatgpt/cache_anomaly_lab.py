# Search for a short FIFO cache anomaly and exhaustively check LRU inclusion.
import json
from collections import deque, Counter

PAGES=tuple(range(1,6))

def step(cache,page,capacity,policy):
    if page in cache:
        if policy=='LRU':
            return tuple(p for p in cache if p!=page)+(page,),0
        return cache,0
    return (cache+(page,))[-capacity:],1

def search_fifo(max_length=12):
    start=((),(),0)
    todo=deque([start])
    parents={start:None}
    depth={start:0}
    expanded=Counter()
    transitions=0
    while todo:
        state=todo.popleft()
        a,b,diff=state
        length=depth[state]
        if length>=max_length:continue
        expanded[length]+=1
        for page in PAGES:
            transitions+=1
            aa,ma=step(a,page,3,'FIFO')
            bb,mb=step(b,page,4,'FIFO')
            nxt=(aa,bb,diff+mb-ma)
            if nxt in parents:continue
            parents[nxt]=(state,page)
            depth[nxt]=length+1
            if nxt[2]>0:
                trace=[]
                end=nxt
                while parents[end] is not None:
                    end,page=parents[end]
                    trace.append(page)
                return list(reversed(trace)),dict(states_discovered=len(parents),
                                                  transitions=transitions,
                                                  expanded_by_depth=dict(expanded))
            todo.append(nxt)
    raise AssertionError('No anomaly found within bound')

def replay(trace,capacity,policy):
    # Independent mutable-deque simulation, separate from the search transition.
    cache=deque()
    misses=0
    rows=[]
    for page in trace:
        hit=page in cache
        if not hit:
            misses+=1
            if len(cache)==capacity:cache.popleft()
            cache.append(page)
        elif policy=='LRU':
            cache.remove(page)
            cache.append(page)
        rows.append(dict(page=page,hit=hit,cache=list(cache),cumulative_misses=misses))
    return dict(misses=misses,rows=rows)

def check_lru():
    start=((),())
    todo=deque([start])
    seen={start}
    transitions=0
    while todo:
        a,b=todo.popleft()
        assert set(a)<=set(b)
        for page in PAGES:
            aa,ma=step(a,page,3,'LRU')
            bb,mb=step(b,page,4,'LRU')
            assert set(aa)<=set(bb)
            assert mb<=ma
            transitions+=1
            nxt=(aa,bb)
            if nxt not in seen:
                seen.add(nxt)
                todo.append(nxt)
    return dict(reachable_states=len(seen),transitions=transitions)

def main():
    trace,search=search_fifo()
    assert len(trace)==12
    replays={policy+str(cap):replay(trace,cap,policy)
             for policy in ['FIFO','LRU'] for cap in [3,4]}
    assert replays['FIFO4']['misses']>replays['FIFO3']['misses']
    assert replays['LRU4']['misses']<=replays['LRU3']['misses']
    classic=[1,2,3,4,1,2,5,1,2,3,4,5]
    assert replay(classic,3,'FIFO')['misses']==9
    assert replay(classic,4,'FIFO')['misses']==10
    print(json.dumps(dict(alphabet=list(PAGES),empty_start=True,trace=trace,
                          fifo_search=search,replays=replays,lru_exhaustive=check_lru()),indent=2))

if __name__=='__main__':
    main()
