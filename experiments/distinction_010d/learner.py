"""Observation-only investigator; no task generator, private tables or evaluator imports."""
from collections import Counter
from itertools import combinations
import json


def parity(x):
    return x.bit_count() & 1


def coord(x, sensors):
    return (x & 3) + sum(parity((x >> 2) & s) << (2+i) for i,s in enumerate(sensors))


def faces(k):
    for directions in combinations(range(4),k):
        mask=sum(1<<j for j in directions)
        for origin in range(16):
            if not origin & mask:
                yield [origin | sub for sub in range(16) if sub & mask == sub]


def witness_face(labels,k,work):
    for rows in faces(k):
        work["face_row_slots"]+=len(rows)
        if all(x in labels for x in rows) and sum(labels[x] for x in rows)%2:
            return rows
    return None


def translations(labels,work):
    result=[]
    for move in (4,8,12):
        pair=None
        for x,y in labels.items():
            work["difference_tests"]+=1
            z=x^move
            if z in labels and labels[z]!=y:
                pair=[x,z]
                break
        result.append(pair)
    return result


def provisional(labels,work):
    rejected=[]
    for s in (1,2,3):
        basis={}
        for x,y in labels.items():
            pos=coord(x,[s])
            row=sum(int(pos&m==m)<<i for i,m in enumerate(range(7)))
            work["lifted_features"]+=7
            rhs,owners=y,1<<x
            while row:
                j=row.bit_length()-1
                work["row_operations"]+=1
                if j not in basis:
                    basis[j]=(row,rhs,owners)
                    break
                v,b,old=basis[j]
                row,rhs,owners=row^v,rhs^b,owners^old
            if row==0 and rhs:
                rejected.append([x for x in range(16) if owners>>x & 1])
                break
        else:
            sol=0
            for j,(v,b,_) in sorted(basis.items()):
                sol|=(b^parity(v & sol))<<j
                work["back_substitutions"]+=1
            def eval_row(x):
                pos=coord(x,[s])
                return sum(bool(sol&(1<<m)) and (pos&m)==m for m in range(7))%2
            table=sum(eval_row(x)<<x for x in range(16))
            work["completion_terms"]+=16*7
            return dict(mask=s,coefficients=sol,table=table)
    return dict(exclusions=rejected)


def build(labels,diffs,cube,work):
    if sum(labels.values())%2:
        return dict(status="beyond repair language",quartic=list(range(16)))
    if not any(diffs):
        sensors=[]
    elif all(diffs):
        sensors=[1,2]
    else:
        kernel=diffs.index(None)+1
        sensors=[next(s for s in (1,2,3) if parity(s&kernel)==0)]
    n=2+len(sensors)
    vals=[0]*(1<<n)
    for x,y in labels.items():
        vals[coord(x,sensors)]=y
        work["projection_cells"]+=1
    for i in range(n):
        for m in range(1<<n):
            if m>>i&1:
                vals[m]^=vals[m^(1<<i)]
                work["mobius_xors"]+=1
    terms=[m for m,b in enumerate(vals) if b]
    linear=vals[0]+sum(vals[1<<i]<<(i+1) for i in range(n))
    pairs=[(i,j) for i,j in combinations(range(n),2) if vals[(1<<i)|(1<<j)]]
    obstruction=None
    if any(m.bit_count()>=3 for m in terms):
        program=dict(sensors=sensors,mode="poly",terms=terms)
        obstruction=dict(cube=cube)
    elif not pairs:
        program=dict(sensors=sensors,mode="affine",residual=linear)
    else:
        a,b=pairs[0]
        def polar(i,j):
            return int(i!=j and vals[(1<<i)|(1<<j)])
        u=sum(polar(a,i)<<i for i in range(n))
        v=sum(polar(b,i)<<i for i in range(n))
        work["polar_cells"]+=2*n+n*(n-1)//2
        splits=all(polar(i,j)==(((u>>i & v>>j)^(u>>j & v>>i))&1) for i,j in combinations(range(n),2))
        if splits:
            program=dict(sensors=sensors,mode="product",args=[u,v],residual=linear^((u&v)<<1))
            obstruction=dict(square=witness_face(labels,2,work))
        else:
            program=dict(sensors=sensors,mode="poly",terms=terms)
            obstruction=dict(polar=[0,1,2,4,8,3,5,9,6,10,12])
    hidden=([p for p in diffs if p] if len(sensors)==2 else
            [next(p for p in diffs if p)] if sensors else [])
    return dict(status="proposed",program=program,hidden=hidden,nonlinearity=obstruction)


def investigate(cap,ask):
    if cap not in (9,15,16):
        raise ValueError("unsupported cap")
    log={}
    trace=[]
    work=Counter()
    first_refutation=None
    for x in range(cap):
        y=ask(x)
        if type(y) is not int or y not in (0,1):
            raise ValueError("nonbinary reply")
        log[x]=y
        diffs=translations(log,work)
        cube=witness_face(log,3,work)
        trace.append(dict(hidden=diffs,cube=cube))
        if x==8:
            nine=provisional(log,work)
        if x>8 and "table" in nine and first_refutation is None:
            work["completion_challenges"]+=1
            if (nine["table"]>>x & 1)!=y:
                first_refutation=x
    if cap<16:
        t=sum(y<<x for x,y in log.items())
        decision=dict(status="insufficient observations",twins=[t,t^(1<<cap)],row=cap)
    else:
        decision=build(log,diffs,cube,work)
    return dict(trace=trace,nine=nine,first_refutation=first_refutation,decision=decision,work=dict(work))


if __name__=="__main__":
    def query(x):
        print(json.dumps({"ask":x}),flush=True)
        return json.loads(input())
    print(json.dumps({"submission":investigate(json.loads(input()),query)}),flush=True)
