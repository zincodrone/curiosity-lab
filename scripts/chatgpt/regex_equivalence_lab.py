# Publication-compatible revision: direct re.fullmatch calls add dispatch overhead.
# These timings are a new run, not a replacement for the earlier compiled timings.
# Benchmark equivalent regex languages on bounded local near-miss strings.
import json
import math
import re
import sys
import statistics
from itertools import product
from time import perf_counter_ns

NESTED=r'(a+)+'
SIMPLE=r'a+'

def measure(pattern,text,batch,repeats=7):
    readings=[]
    for _ in range(repeats):
        start=perf_counter_ns()
        for _ in range(batch):
            assert re.fullmatch(pattern,text) is None
        readings.append((perf_counter_ns()-start)/batch)
    return dict(median_ns=statistics.median(readings),samples_ns=readings,batch=batch)

def main():
    checked=0
    for length in range(11):
        for letters in product('a!',repeat=length):
            text=''.join(letters)
            expected=bool(text) and all(c=='a' for c in text)
            assert bool(re.fullmatch(NESTED,text))==expected
            assert bool(re.fullmatch(SIMPLE,text))==expected
            checked+=1
    for length in [64,1024]:
        assert re.fullmatch(NESTED,'a'*length)
        assert re.fullmatch(SIMPLE,'a'*length)
    rows=[]
    # Hard cap: no benchmark string has more than22 a characters plus one suffix.
    for n in range(8,23,2):
        text='a'*n+'!'
        rows.append(dict(a_count=n,total_length=len(text),
                         nested=measure(NESTED,text,1),simple=measure(SIMPLE,text,5000)))
    ns=[r['a_count'] for r in rows if r['a_count']>=12]
    logs=[math.log2(r['nested']['median_ns']) for r in rows if r['a_count']>=12]
    nm,lm=statistics.mean(ns),statistics.mean(logs)
    slope=sum((n-nm)*(v-lm) for n,v in zip(ns,logs))/sum((n-nm)**2 for n in ns)
    print(json.dumps(dict(python=sys.version.split()[0],equivalence_strings_checked=checked,
                          nested_pattern=NESTED,simple_pattern=SIMPLE,
                          match_operation='fullmatch',benchmark=rows,
                          fitted_nested_log2_time_slope_per_character=slope),indent=2))

if __name__=='__main__':
    main()
