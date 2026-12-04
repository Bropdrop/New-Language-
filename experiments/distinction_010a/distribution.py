"""Public development prior. Not loaded by the source worker."""
from itertools import permutations

TOTAL=2*4140*14
MATCHINGS=tuple(tuple(3*i+c for i,c in enumerate(p)) for p in permutations(range(3)))
LIMBS=(4154+63)//64


def canonical(values):
    ids={}
    return tuple(ids.setdefault(v,len(ids)) for v in values)


def partitions(prefix=(0,)):
    if len(prefix)==8:
        yield prefix
        return
    for i in range(max(prefix)+2):
        yield from partitions(prefix+(i,))


def structures():
    for mask in range(1,8):
        yield canonical((x&mask).bit_count()%2 for x in range(8))
        yield canonical(x&mask for x in range(8))


def catalogue():
    rows=[*partitions(),*structures()]
    columns=[]
    for j in range(8):
        for i in range(j):
            # Pack each complete vector of compatible hypotheses in a single Python integer.
            columns.append(sum((p[i]==p[j])<<n for n,p in enumerate(rows)))
    return columns,dict(catalogue_class_cells=len(rows)*8,catalogue_pair_tests=len(rows)*28,
                        catalogue_installed_bits=28*len(rows))


def combine(kind,edges):
    if kind=="route":
        a,b,c,d,e=edges
        return (a&b)|(c&d)|(a&e&d)
    if kind=="assignment":
        out=0
        for i,j,k in MATCHINGS:
            out|=edges[i]&edges[j]&edges[k]
        return out
    raise ValueError("unknown task structure")


def point(kind,boards,rel,work):
    out=0
    for i,board in enumerate(boards):
        edges=[((rel>>pair)&1)^negative for pair,negative in board]
        work["point_edge_tests"]+=len(edges)
        work["point_gate_ops"]+=6 if kind=="route" else 18
        out|=combine(kind,edges)<<i
    return out


def prior_histogram(kind,boards,columns,work):
    full=(1<<4154)-1
    generic=(1<<4140)-1
    cells={0:full}
    for i,board in enumerate(boards):
        edges=[columns[p] ^ (full if flip else 0) for p,flip in board]
        accepted=combine(kind,edges)
        work["hypothesis_word_ops"]+=LIMBS*(len(edges)+(6 if kind=="route" else 18)+1+2*len(cells))
        rejected=full^accepted
        new={}
        for vector,cell in cells.items():
            zero,one=cell&rejected,cell&accepted
            if zero:
                new[vector]=zero
            if one:
                new[vector+(1<<i)]=one
        cells=new
    work["mass_word_ops"]+=4*LIMBS*len(cells)
    return {v:14*(s&generic).bit_count()+4140*(s>>4140).bit_count() for v,s in cells.items()}
