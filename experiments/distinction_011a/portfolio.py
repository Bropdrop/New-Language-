"""Four public, bounded executable resources. No task-generation code."""
from collections import Counter
from itertools import combinations, permutations
from hashlib import sha256

EDGES=tuple(combinations(range(4),2))
WIRINGS=tuple(permutations(range(6)))
WIDTH=(9,17,13,17)
PARAM_BITS=(2,14,12,12)
MECHANISMS=(1,729,720,729)
READOUTS=(128,8,2,20)
ORDER=tuple(sorted(range(64),key=lambda x:sha256(f"011A/row/{x}".encode()).digest()))


def measure(f,m,x,work):
    if f==0:
        work["count_inputs"]+=6
        return x.bit_count()
    if f==1:
        state=0
        for k in range(6):
            state=(m//3**(2*state+((x>>k)&1)))%3
        work["transitions"]+=6
        return state
    if f==2:
        active=[EDGES[edge] for k,edge in enumerate(WIRINGS[m]) if x>>k&1]
        reached=1
        for _ in range(3):
            for a,b in active:
                mask=(1<<a)|(1<<b)
                if reached&mask:
                    reached|=mask
        work["edge_decodes"]+=6
        work["edge_tests"]+=3*len(active)
        return reached
    loads=1
    total=0
    for k in range(6):
        if (x>>k)&1:
            weight=1+(m//3**k)%3
            total+=weight
            loads|=loads<<weight
            work["subset_updates"]+=1
    half=total//2
    best=(loads&((1<<(half+1))-1)).bit_length()-1
    work["job_tests"]+=6
    work["load_extractions"]+=1
    return total-best


def readout(f,r,v):
    if f<2:
        return (r>>v)&1
    if f==2:
        return ((v>>3)&1)^r
    return int(v<=r//2)^(r%2)


def compile_library():
    work=Counter()
    catalog=[]
    for f in range(4):
        entries=[]
        for m in range(MECHANISMS[f]):
            values=[measure(f,m,x,work) for x in range(64)]
            # Cache the input mask of each attainable measurement.
            cells={}
            for x,v in enumerate(values):
                cells[v]=cells.get(v,0)|(1<<x)
            work["profile_cells"]+=64
            signatures=[]
            for r in range(READOUTS[f]):
                signatures.append(sum(bits for v,bits in cells.items() if readout(f,r,v)))
                work["readout_class_tests"]+=len(cells)
            entries.append([values,signatures])
        catalog.append(entries)
    return catalog,dict(work)


def valid(p):
    if type(p)!=list or len(p)!=3 or any(type(v)!=int for v in p):
        raise ValueError("invalid program fields")
    f,m,r=p
    if not (0<=f<4 and 0<=m<MECHANISMS[f] and 0<=r<READOUTS[f]):
        raise ValueError("program outside portfolio")
    return p
