"""Independent finite source census. No worker, compiler or archived evaluator imports."""
from itertools import combinations, product
from .proof import transition


def need(ok,msg):
    if not ok:
        raise ValueError(msg)


def component(x):
    groups = [{i} for i in range(4)]
    for i,(a,b) in enumerate(combinations(range(4),2)):
        if (1<<i)&x:
            union = groups[a] | groups[b]
            for v in union:
                groups[v] = union
    return sum(2**i for i in groups[0])


def value(mem,n,x):
    mode,expr = mem
    bits = [(x>>j)&1 for j in range(n)]
    if mode=="macro":
        return [int(any(bits)),sum(bits)%2,sum(bits),n-sum(bits),(x>>3)&1][expr]
    if mode=="cache":
        return expr[(x%16)|1]
    if mode!="fold":
        raise ValueError("forbidden memory type")
    seed,op,a,b = expr
    need(seed in (0,1) and op in range(-1,5) and a in range(4) and b in range(4)
         and (op!=-1 or b==0),"forbidden bytecode")
    for bit in bits:
        seed = transition([op,a,b],seed,bit)
    return seed


def census(rows, mode):
    labels = {m:y for _,m,y in rows}
    masks = sorted(labels)
    want = tuple(labels[m] for m in masks)
    definitions = list(range(5))
    if mode=="fold":
        atoms = [(-1,i,0) for i in range(4)]
        nodes = list(product(range(5),range(4),range(4)))
        definitions = [[s,*e] for level in (atoms,nodes) for s in (0,1) for e in level]
    fits = []
    ops = 0
    for expr in definitions:
        values = tuple(value([mode,expr],4,m) for m in masks)
        ops += len(values)*(1 if mode=="macro" else 5 if expr[1]==-1 else 9)
        for head in product(range(3),range(8)):
            rel,k = head
            outputs = tuple((v==k if rel==0 else v!=k if rel==1 else v<=k) for v in values)
            if outputs==want:
                fits.append(({"definition":expr,"head":list(head)},values))
    a = fits[0] if fits else (None,None)
    alt = None
    if mode=="fold" and fits:
        alt = next((p for p,vs in fits if vs!=a[1] and (a[0]["definition"][1]<0)==(p["definition"][1]<0)),None)
    return a[0],alt,len(fits),ops,len(definitions)*24*len(masks)


def certify(submitted):
    rows = [[x,component(x),int(component(x).bit_count()==2)] for x in range(64)]
    need(submitted["observations"]==rows,"source observation")
    runs = submitted["runs"]
    for name,mode in (("learned","fold"),("catalogue","macro"),("matched_parity","fold")):
        data = rows if name!="matched_parity" else [[x,m,m.bit_count()&1] for x,m,_ in rows]
        fibres = {m:y for _,m,y in data}
        need(all(fibres[m]==y for x,m,y in data),"source fibre contradiction")
        pair_tests = 0
        for (i,m,a),(j,v,b) in combinations(data,2):
            pair_tests += 1
            if (i.bit_count(),m>>3)==(j.bit_count(),v>>3) and a!=b:
                witness = [i,j]
                break
        else:
            raise ValueError("missing old obstruction")
        program, alternate, fits, scalar, heads = census(data,mode)
        expected = dict(status="constructed" if program else "bounded exclusion",witness=witness,
                        fibres=sorted([m,y] for m,y in fibres.items()),program=program,alternate=alternate,
                        fitting_descriptions=fits,work=dict(coverage=64,pair_tests=pair_tests,
                                                           scalar_ops=scalar,head_tests=heads))
        need(runs[name]==expected,"source obstruction, executable or census")
    labels = {m:y for _,m,y in rows}
    need(runs["raw_source"]==dict(status="source cache",cache=[labels.get(i,0) for i in range(16)],
                                 work={"coverage":64}),"Boolean source cache")
    need(runs["prior"]==dict(status="source-free",macro=2,work={}),"source-free control")
    need(submitted["controls"]==dict(partial=dict(status="incomplete observations",work={"coverage":63}),
         mixed_fibre=dict(status="insufficient representation",work={"coverage":64}),
         already_sufficient=dict(status="inherited sufficient",polarity=0,work={"coverage":64})),
         "source refusals")
    return rows
