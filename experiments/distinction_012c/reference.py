"""Independent numerical semantics using raw syntax and level-by-level direct search."""
from itertools import product
from .wire import require


def words(n):
    for k in range(n+1):
        yield from ("".join(p) for p in product("0123",repeat=k))


def execute(rows,word):
    out=[]
    for state in range(6):
        for letter in word:
            state=rows[ord(letter)-48][state]
        out.append(state)
    return tuple(out)


def census(rows):
    least={}
    for w in words(6):
        least.setdefault(execute(rows,w),w)
    return least


def checked_filter(rows,pool,ids):
    require(ids==sorted(set(ids)) and len(ids)<=6 and all(type(i) is int and 0<=i<len(pool) for i in ids),
            "invalid certified policy")
    lhs=[]
    work=0
    for i in ids:
        x,y=pool[i]
        require(len(x)<=3 and (len(y),y)<(len(x),x) and execute(rows,x)==execute(rows,y),"false equation")
        work+=6*(len(x)+len(y)+1)
        lhs.append(x)
    if not lhs:
        return None,work
    choices={}
    for prefix in words(2):
        permitted=[]
        for letter in "0123":
            hits=[j for j,pattern in enumerate(lhs,1) if (prefix+letter).endswith(pattern)]
            work+=min(hits,default=len(lhs))
            if not hits:
                permitted.append(letter)
        choices[prefix]="".join(permitted)
    return choices,work


def cold(rows,goal,allowed):
    start=tuple(range(6))
    seen={start}
    frontier=[("",start)]
    spend=2
    if start==goal:
        return "",spend,1
    for _ in range(6):
        level=[]
        for w,vector in frontier:
            letters="0123" if allowed is None else allowed[w[-2:]]
            spend+=int(allowed is not None)
            for a in letters:
                image=tuple(rows[ord(a)-48][s] for s in vector)
                spend+=7
                if image in seen:
                    continue
                spend+=2
                seen.add(image)
                nxt=w+a
                if image==goal:
                    return nxt,spend,len(seen)
                level.append((nxt,image))
        frontier=level
    return None,spend,len(seen)


def certify(rows,pool,ids,goals,least):
    allowed,proof=checked_filter(rows,pool,ids)
    recorded=[]
    total=retained=0
    for g in goals:
        target=tuple(g)
        word,cost,count=cold(rows,target,allowed)
        require(word==least.get(target),"wrong least answer or exclusion")
        recorded.append(word)
        total+=cost
        retained+=count
    return dict(ids=ids,words=recorded,work=total,retained=retained,proof=proof)
