"""Independent census and numerical verifier. No imports from the broker, learner or worlds."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from itertools import combinations,permutations,product
import json
from pathlib import Path

from . import proof

HERE=Path(__file__).resolve().parent
ARMS=("rewrite","permuted","dfa","raw","source_free","catalogue_fit")
NAMES=["".join(p) for p in permutations("0123")]
GENERATORS=("nest","balance","packet")
CONTROLS=("constant","empty","literal","parity")


def equal(a,b,what):
    if a!=b:
        raise ValueError(what)


def readfile(folder,name):
    return json.loads((folder/name).read_bytes())


def inventory(folder,name):
    for line in name.read_text().splitlines():
        h,path=line.split("  ",1)
        equal(sha256((folder/path).read_bytes()).hexdigest(),h,"hash "+path)


def allocation(seed):
    def number(tag):
        return int(sha256(bytes.fromhex(seed)+tag.encode()).hexdigest(),16)
    ids=sorted(range(12),key=lambda i:number("order/"+str(i)))
    out=[]
    for i in ids:
        j=0
        while True:
            v=number(f"perm/{i}/{j}")
            if v//24 < (1<<256)//24:
                out.append((GENERATORS[i//4],NAMES[v%24]))
                break
            j+=1
    return out+[(k,"0123") for k in CONTROLS]


def words(lo,hi):
    layer=[""]
    out=[]
    for i in range(hi+1):
        if i>=lo:
            out+=layer
        layer=[s+x for s in layer for x in "0123"] if i<hi else []
    return out


def truth(k,p,s):
    a,b,c,d=p
    if k=="nest":
        # Innermost-pair deletion; no pushdown stack or runner code.
        while s:
            shorter=s.replace(a+b,"").replace(c+d,"")
            if shorter==s:
                return 0
            s=shorter
        return 1
    if k=="balance":
        counts=Counter(s)
        return int(set(counts)<={a,b} and counts[a]==counts[b])
    table,accept=proof.machine(k,p)
    return int(proof.advance(table,0,s) in accept)


def legal(prog):
    if not isinstance(prog,dict) or set(prog)!={"rules","bits","read"} or type(prog["read"])!=int or not 0<=prog["read"]<8:
        raise ValueError("readout grammar")
    rules=prog["rules"]
    if type(rules)!=list or len(rules)>2:
        raise ValueError("rule budget")
    seen=set()
    for item in rules:
        if type(item)!=list or len(item)!=2:
            raise ValueError("malformed production")
        l,r=item
        if not all(type(x)==str for x in (l,r)) or set(l+r)-set("01234") or not 0<=len(r)<len(l)<=2 or l in seen:
            raise ValueError("illegal or nonterminating production")
        seen.add(l)
    equal(prog["bits"],5+sum((4 if len(l)==1 else 8+3*len(r)) for l,r in rules),"wire size")


@lru_cache(None)
def census():
    # Compute a complete 341-bit truth signature for every legal program. A single
    # independent enumeration serves all worlds; source acquisition and fitting remain separate.
    xs=words(0,4)
    book=[(l,r) for l in [*"01234",*["".join(p) for p in product("01234",repeat=2)]]
          for r in ([""] if len(l)==1 else ["",*"01234"])]
    counts=Counter()
    winners={}
    public_only=Counter()
    all_sets=0
    full=(1<<len(xs))-1
    for n in (0,1,2):
        for ids in combinations(range(len(book)),n):
            rules={book[i][0]:book[i][1] for i in ids}
            if len(rules)!=n:
                continue
            all_sets+=1
            sig=[0,full,0,0,0,0,0,0]
            for j,x in enumerate(xs):
                rest=proof.normalize(x,rules)
                if len(rest)<=1:
                    sig[2 if not rest else 3+int(rest)]|=1<<j
            bits=5+sum(4 if len(l)==1 else 8+3*len(r) for l,r in rules.items())
            plain=all("4" not in l+r for l,r in rules.items())
            for read,h in enumerate(sig):
                key=bits,ids,read
                counts[h]+=1
                if plain and read!=7:
                    public_only[h]+=1
                if h not in winners or key<winners[h][0]:
                    winners[h]=(key,dict(rules=[list(book[i]) for i in ids],bits=bits,read=read))
    dcount=Counter()
    dbest={}
    for table in range(256):
        rows=[[int(bool(table&(1<<(q*4+x)))) for x in range(4)] for q in (0,1)]
        one=sum(proof.advance(rows,0,x)<<j for j,x in enumerate(xs))
        for accept,h in enumerate((0,full^one,one,full)):
            dcount[h]+=1
            dbest.setdefault(h,[table,accept])
    return counts,winners,8*all_sets,dcount,dbest,public_only


def source_check(sub,xs,ys,counts):
    equal(sub["labels"],ys,"source labels")
    fit=sub["fit"]
    witness=None
    for j,s in enumerate(xs):
        other=next((i for i in range(j) if ys[i]!=ys[j] and sorted(xs[i])==sorted(s)),None)
        if other is not None:
            witness=[other,j]
            break
    equal((fit["witness"],fit["diagnostic_keys"]),(witness,len(xs) if witness is None else witness[1]+1),"observed collision")
    h=sum(y<<i for i,y in enumerate(ys))
    rs,win,scope,ds,dwin,_=counts
    for arm,num,pg,total in (("rewrite",rs[h],win.get(h,(None,None))[1],scope),("dfa",ds[h],dwin.get(h),1024)):
        desc=fit[arm]
        equal((desc["admissible"],desc["compatible"],desc["program"]),(total,num,pg),"complete census "+arm)
    if fit["rewrite"]["program"] is not None:
        legal(fit["rewrite"]["program"])


def runprog(arm,pg,s,work):
    if arm=="dfa":
        t,m=pg
        pos=0
        for x in s:
            pos=int(bool(t&(1<<(4*pos+int(x)))))
        work["cell_visits"]+=len(s)+1
        return int(bool(m&(1<<pos)))
    rules=dict(pg["rules"])
    while True:
        if rules:
            work["substring_calls"]+=len(rules)
        for i in range(len(s)):
            left=next((u for u in (s[i],s[i:i+2]) if u in rules),None)
            if left:
                s=s[:i]+rules[left]+s[i+len(left):]
                work["rewrites"]+=1
                break
        else:
            work["readouts"]+=1
            return proof.read(pg["read"],s)


def finite_check(arm,pg,k,p,domain,target):
    if pg is None:
        return None
    miss=[0,0]
    first=None
    work=Counter()
    for x,y in zip(domain,target,strict=True):
        out=runprog(arm,pg,x,work)
        if out!=y:
            miss[y]+=1
            if first is None:
                first=[x,out,y]
    return dict(cases=len(domain),false_positive=miss[0],false_negative=miss[1],first=first,work=dict(work))


def structure():
    return [s for a,b,c,d in NAMES for s in ((a+b)*8,a*8+b*8,(a+c)*4+(d+b)*4,a*4+c*4+d*4+b*4)]


def audit(folder):
    inventory(folder,folder/"freeze.sha256")
    seed=(folder/"seed.txt").read_text().strip()
    equal(sha256(bytes.fromhex(seed)).hexdigest(),(folder/"commitment.txt").read_text().strip(),"seed")
    xs=words(0,4)
    reserved=words(5,7)
    boards=structure()
    cat=[([truth(k,p,s) for s in xs],tuple(truth(k,p,s) for s in boards)) for k in GENERATORS for p in NAMES]
    cnt=census()
    judges=Counter()
    tasks=[]
    code=["experiment.py","worlds.py","verify.py","proof.py","controls.py","replay.py"]
    sizes={n:(HERE/n).stat().st_size for n in code+["learner.py"]}
    bills={a:Counter(code_bytes=sum(sizes[n] for n in code)+(sizes["learner.py"] if a in ("rewrite","permuted","dfa") else 0))
           for a in ARMS}
    for index,((k,p),sub,op) in enumerate(zip(allocation(seed),readfile(folder,"submissions.json"),readfile(folder,"opening.json"),strict=True)):
        ys=[truth(k,p,x) for x in xs]
        source_check(sub,xs,ys,cnt)
        target=[truth(k,p,x) for x in reserved]
        profile=[truth(k,p,x) for x in boards]
        equal((op["kind"],op["perm"],op["truth"]),(k,p,profile),"allocation or circuit truth")
        fit=sub["fit"]
        for arm in ("rewrite","dfa"):
            checked=finite_check(arm,fit[arm]["program"],k,p,reserved,target)
            equal(op[arm],checked,"reserved coverage and outcomes")
            if checked:
                judges[arm+"_reserved_predictions"]+=checked["cases"]
        cert=proof.certify(k,p,fit["rewrite"]["program"])
        res={}
        for arm in ARMS:
            recipe=sub["profiles"][arm]
            work=Counter(circuit_expansion=24*(8+11+11+15+4*16))
            # Per circuit: four terminals plus 4, 7, 7 and 11 concatenation nodes.
            if arm in ("rewrite","dfa","permuted"):
                desc=fit["dfa" if arm=="dfa" else "rewrite"]
                work["construction"]=sum(desc["work"].values())+fit["diagnostic_keys"]
                pg=desc["program"]
                install=0
                pred=None
                if pg is not None:
                    install=10 if arm=="dfa" else pg["bits"]+8*int(arm=="permuted")
                    pred=[]
                    for x in boards:
                        if arm=="permuted":
                            x="".join(str((int(j)+1)%4) for j in x)
                            work["remap"]+=len(x)
                        pred.append(runprog(arm,pg,x,work))
            elif arm=="raw":
                pred=[0]*96
                install=len(xs)
                work.update(construction=len(xs),cache_accesses=96)
            else:
                h=Counter()
                for labels,vector in cat:
                    if arm=="catalogue_fit":
                        end=next((i for i,z in enumerate(zip(labels,ys)) if z[0]!=z[1]),len(xs)-1)
                        work["catalogue_filter"]+=sum(len(x)+1 for x in xs[:end+1])
                        if labels!=ys:
                            continue
                    work["catalogue_profile"]+=96*17
                    h[vector]+=1
                pred=list(min(h,key=lambda v:(-h[v],v))) if h else None
                install=96 if h else 0
            equal(recipe,dict(prediction=pred,installed_bits=install,work=dict(work)),"frozen profile or metering "+arm)
            exact=pred==profile
            res[arm]=dict(exact=exact,abstain=pred is None,
                errors=None if pred is None else sum(x!=y for x,y in zip(pred,profile,strict=True)))
            if index<12:
                bills[arm].update(source_queries=0 if arm=="source_free" else 341*41,
                    install_bits=install,construction_execution=sum(work.values()),profile_certification=96*17,
                    release_bits=96,correction=256*int(not exact))
        tasks.append(dict(kind=k,perm=p,witness=fit["witness"],program=fit["rewrite"]["program"],
                          all_length_certificate=cert,dfa_certificate=proof.dfa_certificate(k,p,fit["dfa"]["program"]),compatible_without_spare=cnt[5][sum(y<<i for i,y in enumerate(ys))],reuse=res))
    return dict(tasks=tasks,tariff={a:dict(total=sum(v.values()),items=dict(v)) for a,v in bills.items()},
                fresh_exact={a:sum(t["reuse"][a]["exact"] for t in tasks[:12]) for a in ARMS},
                research_audit=dict(rewrite_descriptions=cnt[2],without_spare_descriptions=sum(cnt[5].values()),dfa_descriptions=1024,source_cases=16*341,
                reserve_domain=16*len(reserved),certification_work=dict(judges),profile_bits=16*96,
                distinct_fresh_languages=len({tuple(truth(k,p,x) for x in xs) for k,p in allocation(seed)[:12]})),
                bytes=sizes,independent_families=0,experimental_model_calls=0,paid_inference_calls=0)
