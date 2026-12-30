# Check a synthetic instant-runoff monotonicity counterexample with exact tallies.
import json
from collections import Counter

RANKINGS=[('A','B','C'),('B','C','A'),('C','A','B')]

def tally(profile):
    active={'A','B','C'}
    total=sum(weight for _,weight in profile)
    rounds=[]
    while active:
        counts={name:0 for name in sorted(active)}
        for ranking,weight in profile:
            first=next(name for name in ranking if name in active)
            counts[first]+=weight
        assert sum(counts.values())==total
        row={'counts':counts}
        rounds.append(row)
        for name,count in counts.items():
            if 2*count>total:
                row['winner']=name
                return dict(winner=name,rounds=rounds)
        minimum=min(counts.values())
        last=[name for name,count in counts.items() if count==minimum]
        if len(last)!=1:
            row['unresolved_tie']=last
            return dict(winner=None,rounds=rounds)
        row['eliminated']=last[0]
        active.remove(last[0])
    raise AssertionError('No outcome')

def profile(a,b,c):
    return list(zip(RANKINGS,[a,b,c]))

def expanded_check(weighted):
    ballots=[list(ranking) for ranking,count in weighted for _ in range(count)]
    history=[]
    while True:
        counts=Counter(ballot[0] for ballot in ballots)
        history.append(dict(sorted(counts.items())))
        winner,count=counts.most_common(1)[0]
        if count*2>len(ballots):return winner,history
        minimum=min(counts.values())
        losers=[name for name,count in counts.items() if count==minimum]
        assert len(losers)==1
        eliminated=losers[0]
        ballots=[[name for name in ballot if name!=eliminated] for ballot in ballots]

def search():
    checked=0
    for n in range(3,101):
        for a in range(1,n-1):
            for b in range(1,n-a):
                c=n-a-b
                original=tally(profile(a,b,c))
                if original['winner']!='A':continue
                for moved in range(1,b+1):
                    checked+=1
                    promoted=tally(profile(a+moved,b-moved,c))
                    if promoted['winner'] is not None and promoted['winner']!='A':
                        return dict(voters=n,base_counts=[a,b,c],moved=moved,
                                    before=original,after=promoted,promotions_checked=checked)
    raise AssertionError('No counterexample within bound')

def main():
    before=tally(profile(35,33,32))
    after=tally(profile(37,31,32))
    assert before['winner']=='A' and after['winner']=='C'
    for p,result in [(profile(35,33,32),before),(profile(37,31,32),after)]:
        winner,history=expanded_check(p)
        assert winner==result['winner']
        assert history==[row['counts'] for row in result['rounds']]
    smallest=search()
    assert smallest['voters']==17
    print(json.dumps(dict(rankings=[list(r) for r in RANKINGS],
                          example=dict(base_counts=[35,33,32],promoted_counts=[37,31,32],
                                       moved_ballots=2,before=before,after=after),
                          smallest_in_restricted_family=smallest),indent=2))

if __name__=='__main__':
    main()
