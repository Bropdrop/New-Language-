"""All-length checks on submitted programs. Does not import learner or task service."""
from collections import deque
from itertools import product

ALPHABET="01234"


def read(readout,s):
    return int(readout==1 or (readout==2 and not s) or (readout>=3 and s==str(readout-3)))


def normalize(s,rules):
    while True:
        for i in range(len(s)):
            for n in (1,2):
                if i+n<=len(s) and s[i:i+n] in rules:
                    s=s[:i]+rules[s[i:i+n]]+s[i+n:]
                    break
            else:
                continue
            break
        else:
            return s


def machine(kind,p):
    """Complete DFAs. For packets 0 is initial, 1 expects b, 2 accepts, 3 is a sink."""
    a,b=p[:2]
    if kind=="packet":
        return [[(1 if x==a else 3) if q in (0,2) else
                 (2 if q==1 and x==b else 3) for x in "0123"] for q in range(4)],{2}
    if kind=="constant":
        return [[0]*4],{0}
    if kind=="empty":
        return [[1]*4,[1]*4],{0}
    if kind=="literal":
        return [[1,2,2,2],[2]*4,[2]*4],{1}
    if kind=="parity":
        return [[1]*4,[0]*4],{0}
    raise ValueError("no regular reference")


def advance(table,q,s):
    for x in s:
        q=table[q][int(x)]
    return q


def irreducibles(table,accept,prog):
    # Finite product tracks DFA state, last cell and a capped length for the readout.
    rules=dict(prog["rules"])
    pending=deque([(0,"","")])
    visited=set()
    counter=[None,None]  # false positive, false negative
    while pending:
        q,last,s=pending.popleft()
        key=q,last,min(len(s),2)
        if key in visited:
            continue
        visited.add(key)
        y=q in accept
        if y!=read(prog["read"],s) and counter[int(y)] is None:
            counter[int(y)]=s
        for x in ALPHABET:
            if x not in rules and last+x not in rules:
                pending.append((table[q][int(x)],x,s+x))
    return counter,len(visited)


def live_prefix(table,accept,prog):
    # Supplemental: finite closure on prefixes that can still reach acceptance.
    live=set(accept)
    while True:
        more={q for q,row in enumerate(table) if any(v in live for v in row[:4])}
        if more<=live:
            break
        live|=more
    todo=[(0,"")]
    seen=set()
    while todo:
        q,s=todo.pop()
        if (q,s) in seen:
            continue
        if len(seen)>=256 or len(s)>8 or read(prog["read"],s)!=(q in accept):
            return None
        seen.add((q,s))
        for x in "0123":
            nq=table[q][int(x)]
            if nq in live:
                todo.append((nq,normalize(s+x,dict(prog["rules"]))))
    return sorted([q,s] for q,s in seen)


def certify(kind,p,prog):
    if prog is None:
        return dict(primary="no submission",all_lengths=False)
    rules=dict(prog["rules"])
    a,b,c,d=p
    if kind in ("nest","balance"):
        partner=c+d if kind=="nest" else b+a
        good=rules=={a+b:"",partner:""} and prog["read"]==2
        return dict(primary=("cancellation identity" if good else "unresolved"),
                    all_lengths=good,pairs=[a+b,partner],prefix_lower_bound=(64 if good and kind=="nest" else None))
    raw,accept=machine(kind,p)
    record=dict(primary="unresolved",all_lengths=False)
    for aux in product(range(len(raw)),repeat=len(raw)):
        table=[row+[extra] for row,extra in zip(raw,aux)]
        if any(advance(table,q,left)!=advance(table,q,right)
               for q in range(len(raw)) for left,right in rules.items()):
            continue
        bad,count=irreducibles(table,accept,prog)
        proof=dict(aux=list(aux),irreducible_product_states=count,irreducible_counterexamples=bad)
        if bad==[None,None]:
            return dict(primary="all irreducibles",all_lengths=True,**proof)
        if bad[0] is None:
            closure=live_prefix(table,accept,prog)
            if closure is not None:
                record=dict(primary="irreducible overapproximation failed",all_lengths=True,
                            supplement="live-prefix closure",closure=closure,**proof)
    return record


def dfa_certificate(kind,p,pg):
    if pg is None:
        return {"status":"no submission"}
    raw,accept=machine(kind,p)
    t,m=pg
    pending=deque([(0,0,"")])
    seen=set()
    while pending:
        q,r,s=pending.popleft()
        if (q,r) in seen:
            continue
        seen.add((q,r))
        if bool((m>>r)&1)!=(q in accept):
            return dict(status="refuted",word=s)
        for x in range(4):
            pending.append((raw[q][x],(t>>(4*r+x))&1,s+str(x)))
    return dict(status="all lengths",reachable_product_states=len(seen))
