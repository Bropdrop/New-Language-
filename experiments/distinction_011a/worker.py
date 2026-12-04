"""A trusted observation-only worker staged with the public candidate library."""
from collections import Counter
from pathlib import Path
import json
from portfolio import ORDER, WIDTH, PARAM_BITS


def exclusion(tables,rows,work):
    live=list(tables)
    certificate=[]
    while live:
        def score(pair):
            x,y=pair
            work["exclusion_tests"]+=len(live)
            return sum((t>>x)&1==y for t in live),x
        x,y=min(rows,key=score)
        remaining=[t for t in live if (t>>x)&1==y]
        work["exclusion_tests"]+=len(live)
        if len(remaining)==len(live):
            raise ValueError("invalid exclusion request")
        live=remaining
        certificate.append(x)
    return certificate


def sufficient(values,rows,work):
    seen={}
    for x,y in rows:
        key=(x.bit_count(),values[x])
        work["fibre_tests"]+=1
        if key in seen and seen[key]!=y:
            return False
        seen[key]=y
    return True


def fit(library,rows):
    work=Counter()
    mask=sum(1<<x for x,_ in rows)
    truth=sum(y<<x for x,y in rows)
    pair=None
    seen={}
    for x,y in rows:
        work["old_fibre_tests"]+=1
        k=x.bit_count()
        if (k,1-y) in seen:
            pair=[seen[k,1-y],x]
            break
        seen.setdefault((k,y),x)
    chosen=None
    summaries=[]
    survivors=set()
    for f,entries in enumerate(library):
        count=0
        all_tables=set()
        for m,(_,signatures) in enumerate(entries):
            for r,t in enumerate(signatures):
                work["candidate_tests"]+=1
                all_tables.add(t)
                if (t^truth)&mask:
                    continue
                count+=1
                survivors.add(t)
                key=(WIDTH[f],f,m,r)
                if chosen is None or key<chosen:
                    chosen=key
        summaries.append(dict(fits=count,exclusion=None if count else exclusion(all_tables,rows,work)))
    measurement=None
    if pair is not None:
        if chosen is not None:
            measurement=list(chosen[1:3])
        else:
            for f in sorted(range(1,4),key=lambda i:(PARAM_BITS[i],i)):
                for m,(vals,_) in enumerate(library[f]):
                    if sufficient(vals,rows,work):
                        measurement=[f,m]
                        break
                if measurement:
                    break
    forecast=None
    program=None
    if chosen is not None:
        _,f,m,r=chosen
        program=[f,m,r]
        forecast=library[f][m][1][r]
    ambiguity=None
    if len(rows)<64:
        missing=next(x for x in range(64) if not mask>>x&1)
        ambiguity=[truth,truth^(1<<missing),missing]
    return dict(program=program,forecast=forecast,old_collision=pair,measurement=measurement,
                families=summaries,distinct_fits=len(survivors),ambiguity=ambiguity,
                disposition=("insufficient observations" if ambiguity else
                             "portfolio excluded" if program is None else "proposed"),
                work=dict(work))


if __name__=="__main__":
    library=json.loads(Path("public.json").read_bytes())
    cap=json.loads(input())
    if type(cap)!=int or cap not in (32,64):
        raise ValueError("unsupported cap")
    rows=[]
    for x in ORDER[:cap]:
        print(json.dumps({"ask":x}),flush=True)
        y=json.loads(input())
        if type(y)!=int or y not in (0,1):
            raise ValueError("invalid response")
        rows.append((x,y))
    print(json.dumps({"submission":fit(library,rows)}),flush=True)
