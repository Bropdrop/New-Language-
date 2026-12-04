"""Independently enumerate the complete layout language with one bit per instruction set."""
from collections import deque
from functools import lru_cache
from itertools import combinations, product
from ..check_source import MATCH, WORDS, require, truth


@lru_cache(None)
def space(k):
    moves=list(product(range(9),repeat=k))[1:]
    sets=[s for n in range(3) for s in combinations(range(len(moves)),n)]
    enable=[0]*len(moves)
    for p,ids in enumerate(sets):
        for i in ids:
            enable[i]|=1<<p
    starts=list(product(range(2),repeat=k))
    goals=[False,True,*combinations(range(k+2),2)]
    return moves,sets,enable,starts,goals


@lru_cache(None)
def profiles(k,word):
    """Simultaneous relational reachability for every possible move set on this word."""
    moves,sets,enable,starts,goals=space(k)
    all_mask=(1<<len(sets))-1
    n=len(word)
    edges=[{} for _ in range(n+1)]
    for p in range(n+1):
        edges[p][0]=p
    for p,c in enumerate(word):
        edges[p][1+int(c)]=p+1
        edges[p+1][5+int(c)]=p
    graph={}
    for config in product(range(n+1),repeat=k):
        neighbors={}
        for picked in product(*(edges[v].items() for v in config)):
            digits=tuple(d for d,_ in picked)
            if not any(digits):
                continue
            addr=0
            for digit in digits:
                addr=addr*9+digit
            dest=tuple(v for _,v in picked)
            neighbors[dest]=neighbors.get(dest,0)|enable[addr-1]
        graph[config]=neighbors
    result=[]
    for init in starts:
        start=tuple(n*i for i in init)
        seen={start:all_mask}
        todo=deque([start])
        while todo:
            q=todo.popleft()
            for v,allowed in graph[q].items():
                new=seen[q]&allowed&~seen.get(v,0)
                if new:
                    seen[v]=seen.get(v,0)|new
                    todo.append(v)
        answers=[0,all_mask]+[0]*(len(goals)-2)
        for conf,active in seen.items():
            named=(0,n,*conf)
            for g,(i,j) in enumerate(goals[2:],start=2):
                if named[i]==named[j]:
                    answers[g]|=active
        result.extend(answers)
    return result


def census(labels):
    prefix=0
    winners=[]
    by_arity=[]
    for k in range(3):
        moves,sets,_,starts,goals=space(k)
        all_mask=(1<<len(sets))-1
        active=[all_mask]*(len(starts)*len(goals))
        for word,y in labels:
            profile=profiles(k,word)
            active=[a & (ok if y else ~ok) for a,ok in zip(active,profile)]
            if not any(active):
                break
        by_arity.append(sum(a.bit_count() for a in active))
        offset=0
        for count in range(3):
            size=sum(len(ids)==count for ids in sets)
            bits=(1<<size)-1
            for layout,allowed in enumerate(active):
                subset=(allowed>>offset)&bits
                if subset:
                    first=(subset&-subset).bit_length()-1
                    a,g=divmod(layout,len(goals))
                    goal=goals[g]
                    program=dict(arity=k,starts=list(starts[a]),moves=[list(moves[j]) for j in sets[offset+first]],
                                 goal=["false","true"][g] if g<2 else list(goal))
                    winners.append((prefix+first+1,program))
                prefix+=size
            offset+=size
    return min(winners,key=lambda item:item[0]) if winners else (prefix,None),by_arity,prefix


def check_layouts(entries):
    require(len(entries)==15,"incomplete layout cohort")
    result=[]
    for i,row in enumerate(entries):
        task=MATCH[i] if i<12 else ("true","zeros","nested")[i-12]
        labels=[[w,int(True if task=="true" else not set(w)-{"0"} if task=="zeros" else truth(task,w))] for w in WORDS]
        require(row["observations"]==labels,"false layout source transcript")
        (rank,body),counts,total=census(labels)
        sub=row["submission"]
        require(rank==sub["work"]["systems"] and sum(v for k,v in sub["work"].items() if k.startswith("arity_"))==rank,
                "incorrect checked system count")
        require(sub.get("program")==body,"incorrect layout fit or tie")
        if body is None:
            require(sub["status"]=="excluded" and i==14 and not any(counts) and total==rank,"false layout exclusion")
        else:
            k=body["arity"]
            require(sub["status"]=="fitted" and sub["bits"]==7+k+len(body["moves"])*4*k,"layout price")
            if i<12:
                require(body==dict(arity=2,starts=[0,1],goal=[2,3],moves=[[a+1,b+5] for a,b in task]),
                        "all-graph induction preconditions")
            elif i==12:
                require(k==0 and body["goal"]=="true","zero-coordinate control")
            else:
                require(body==dict(arity=1,starts=[0],goal=[1,2],moves=[[1]]),"one-coordinate control")
        result.append(dict(consistent_by_arity=counts,total_universe=total,first_fit_rank=rank if body else None,
                           program=body,status=sub["status"]))
    return result

