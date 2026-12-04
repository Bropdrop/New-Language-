"""Independent finite exclusion by Horn entailment on substrings. No investigator imports."""
from collections import Counter
from functools import lru_cache
from itertools import combinations, combinations_with_replacement, permutations, product
from math import comb


def require(test, reason):
    if not test:
        raise ValueError(reason)


def vocabulary(alphabet, limit):
    return tuple("".join(p) for n in range(limit+1) for p in product(alphabet, repeat=n))


WORDS = vocabulary("0123",4)
SYNTAX = vocabulary("0123R",3)
INDEX = {w:i for i,w in enumerate(WORDS)}
MATCH = tuple(tuple(zip(p,q)) for p in combinations(range(4),2)
              for q in permutations(sorted(set(range(4))-set(p))))


def truth(task,word):
    if task == "empty":
        return int(not word)
    if task == "even":
        return int(not (len(word) % 2))
    if task == "nested":
        prev = None
        while word != prev:
            prev,word = word,word.replace("02","").replace("13","")
        return int(not word)
    allowed = {(str(a),str(b)) for a,b in task}
    while len(word)>=2 and (word[0],word[-1]) in allowed:
        word=word[1:-1]
    return int(word=="")


@lru_cache(None)
def clauses_for(body):
    """A clause derives w when each span assigned to an R token already belongs to R."""
    edges=[]
    for i,w in enumerate(WORDS):
        if not body:
            if not w:
                edges.append((1,0))
            continue
        for cuts in combinations_with_replacement(range(len(w)+1),len(body)-1):
            bounds=(0,*cuts,len(w))
            needs=0
            for j,t in enumerate(body):
                piece=w[bounds[j]:bounds[j+1]]
                if t=="R":
                    needs |= 1<<INDEX[piece]
                elif t != piece:
                    break
            else:
                edges.append((1<<i,needs))
    return tuple(edges)


def entailed(bodies):
    implications = [edge for c in bodies for edge in clauses_for(c)]
    state=0
    while True:
        old=state
        for conclusion,premises in implications:
            if old & premises == premises:
                state |= conclusion
        if state==old:
            return state


def wire_cost(bodies):
    return 2+2*len(bodies)+3*sum(map(len,bodies))


def census(labels):
    require(labels[""]==1,"nullable pruning requires the observed empty word")
    need=sum(y<<INDEX[w] for w,y in labels.items())
    legal=[c for c in SYNTAX if labels[c.replace("R","")]]
    possible=[]
    for companions in range(3):
        for extra in combinations(legal[1:],companions):
            bodies=("",*extra)
            possible.append(bodies)
    possible.sort(key=lambda b:(wire_cost(b),tuple(SYNTAX.index(c) for c in b)))
    universe=sum(comb(len(SYNTAX),n) for n in range(4))
    good=[b for b in possible if entailed(b)==need]
    best=good[0] if good else None
    return best,dict(all_systems=universe,excluded_by_nullable_projection=universe-len(possible),
                     tested=len(possible),consistent=len(good),fitted_rank=possible.index(best)+1 if best else None)


def digest_counts(w):
    return tuple(w.count(c) for c in "0123")


def first_collision(labels):
    first={}
    for w,y in labels.items():
        a,z=first.setdefault(digest_counts(w),(w,y))
        if z!=y:
            return [a,w]
    return None


def expected_rectangle(task):
    tails=WORDS[-256:]
    groups={}
    for index,p in enumerate(tails):
        group=groups.setdefault(digest_counts(p),{})
        # Only exact nested positives proceed to this check. Reversing the prefix gives its unique accepting tail.
        m=dict(task)
        target="".join(str(m[int(c)]) for c in reversed(p)) if all(int(c) in m for c in p) else None
        group.setdefault(target,p)
        if len(group)<4:
            continue
        chosen=[]
        columns=[]
        for s in tails:
            column=tuple(int(k==s) for k in group)
            old=len(set(zip(*columns))) if columns else 1
            if len(set(zip(*columns,column)))>old:
                chosen.append(s)
                columns.append(column)
            if len(set(zip(*columns)))==4:
                break
        return dict(prefixes=list(group.values()),suffixes=chosen,rows=[list(r) for r in zip(*columns)]),256*(index+1)
    raise ValueError("no four-row rectangle")


def check_one(task,record):
    require(set(record)=={"observed","submission"},"record fields")
    entries=record["observed"]
    expected={w:truth(task,w) for w in WORDS}
    sub=record["submission"]
    for w,y in entries:
        require(type(y) is int and y==truth(task,w),"false membership response")
    require(entries[:341]==[[w,y] for w,y in expected.items()],"base observation order")
    witness=first_collision(expected)
    require(witness==sub["witness"],"incorrect observed witness")
    detail=dict(status=sub["status"],observations=len(entries),symbols=sum(len(w) for w,_ in entries),witness=witness)
    if task in ("even","empty"):
        require(sub==dict(status="base",base=task,witness=None,work={}) and len(entries)==341,"wrong base")
        return detail
    best,audit=census(expected)
    detail["bounded_exclusion"]=audit
    work=sub["work"]
    require(work["systems"]==(audit["fitted_rank"] or audit["tested"]),"incorrect number of fitted systems")
    if best is None:
        require(task=="nested" and set(sub)=={"status","work","witness"} and sub["status"]=="excluded" and len(entries)==341,
                "uncertified exclusion")
        return detail
    expected_clauses=("",*(f"{a}R{b}" for a,b in task))
    require(set(sub)=={"status","work","witness","bits","clauses","rectangle"} and sub["status"]=="submitted","wrong status")
    require(tuple(sub["clauses"])==best==expected_clauses,"wrong definition or noncanonical fit")
    require(sub["bits"]==wire_cost(best),"wire price")
    rect,steps=expected_rectangle(task)
    require(rect==sub["rectangle"] and work["predicted_rectangle_cells"]==steps,"incorrect lower-bound rectangle")
    extra=[[p+s,truth(task,p+s)] for p in rect["prefixes"] for s in rect["suffixes"]]
    require(entries[341:]==extra and len(set(map(tuple,rect["rows"])))==4,"unobserved or repeated distinction")
    require(len(set(map(digest_counts,rect["prefixes"])))==1,"unequal prefix counts")
    detail.update(bits=wire_cost(best),all_word_equations=list(best),rectangle=rect,
                  lower_bound_on_observed_tracker_states=4,unbounded_tracker_exclusion=True)
    return detail


def sources(folder, read):
    archive=read(folder,"sources.json")
    scored=[check_one(t,record) for t,record in zip([*MATCH,"empty","even","nested"],archive,strict=True)]
    memory=read(folder,"memory.json")
    require(memory==[r.get("all_word_equations") for r in scored[:12]],"unfrozen memory")
    return scored,memory

