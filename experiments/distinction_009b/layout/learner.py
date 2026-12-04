"""Standalone layout search. The process input is the ordered list of observed word/answer pairs."""
from collections import Counter
from functools import lru_cache
from itertools import combinations, product, zip_longest
import json
import sys


def goals(k):
    return ("false","true",*combinations(range(k+2),2))


@lru_cache(None)
def instructions(k):
    return tuple(product(range(9),repeat=k))[1:]


def satisfied(goal, refs):
    if isinstance(goal,str):
        return goal=="true"
    a,b=goal
    return refs[a]==refs[b]


def next_position(word,p,d):
    if d==0:
        return p
    if d<=4:
        return p+1 if p<len(word) and int(word[p])==d-1 else -1
    return p-1 if p and int(word[p-1])==d-5 else -1


@lru_cache(maxsize=1024)
def word_machine(word,k):
    n=len(word)
    states=list(product(range(n+1), repeat=k))
    ids={q:i for i,q in enumerate(states)}
    updates=[]
    for ins in instructions(k):
        updates.append(tuple(ids.get(tuple(next_position(word,p,d) for p,d in zip(q,ins)),-1) for q in states))
    finals=tuple(tuple(satisfied(g,(0,n,*q)) for q in states) for g in goals(k))
    starts={init:ids[tuple(n*b for b in init)] for init in product(range(2),repeat=k)}
    return starts,finals,updates


def run(word,k,init,g,codes,work):
    starts,finals,updates=word_machine(word,k)
    start=starts[init]
    goal=finals[g]
    if goal[start]:
        return True
    if not any(goal):
        return False
    seen={start}
    queue=[start]
    for p in queue:
        for i in codes:
            work["instruction_tests"]+=1
            q=updates[i][p]
            if q>=0 and q not in seen:
                if goal[q]:
                    return True
                queue.append(q)
                seen.add(q)
    return False


def search(labels,limit=120000):
    yes=[(w,1) for w,y in labels if y]
    no=[(w,0) for w,y in labels if not y]
    samples=[s for pair in zip_longest(yes,no) for s in pair if s is not None]
    work=Counter()
    for k in range(3):
        ops=instructions(k)
        for size in range(3):
            for init in product(range(2),repeat=k):
                for g,goal in enumerate(goals(k)):
                    for codes in combinations(range(len(ops)),size):
                        if work["systems"]>=limit:
                            return dict(status="exhausted",work=dict(work))
                        work["systems"]+=1
                        work[f"arity_{k}"]+=1
                        for w,y in samples:
                            work["membership_tests"]+=1
                            if run(w,k,init,g,codes,work)!=y:
                                break
                        else:
                            program=dict(arity=k,starts=init,goal=goal,moves=[ops[i] for i in codes])
                            return dict(status="fitted",program=program,bits=7+k+4*k*size,work=dict(work))
    return dict(status="excluded",work=dict(work))


if __name__=="__main__":
    print(json.dumps(search(json.load(sys.stdin)),sort_keys=True,separators=(",",":")))

