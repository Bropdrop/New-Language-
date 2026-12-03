"""Independent numerical semantics. Cyclic strings, local truth functions and integer polynomials."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
from math import gcd

from experiments.distinction_003c.verify import measurements

NAMES = ("n","W",*(f"C{d}" for d in range(1,8)),"T111","f2","M(11?1)","M(1?11)","M(1111)")
F2 = ((2,"1000"),(-4,"11000"),(2,"11?00"),(-1,"1?00"),(2,"1?000"))


def check(condition,reason):
    if not condition:
        raise ValueError(reason)


def full_key(s):
    k,f = measurements(s)
    return [len(s),*k,*f]


def audit_plan(p):
    groups = defaultdict(list)
    for i in range(1<<15):
        s = format(i,"015b")
        if all(s<=s[j:]+s[:j] for j in range(1,15)):
            groups[tuple(full_key(s))].append(s)
    ordered = sorted((v for v in groups.values() if len(v)>1),key=lambda v:v[0])
    diag = [[s,full_key(s)] for v in ordered for s in v]
    hashed = sorted((sha256(s.encode()).digest(),s) for i in range(1,4095) for s in [f"{i:012b}"])
    cal = [[s,full_key(s)] for s in ["0"*12,"1"*12,*[s for _,s in hashed[:96]]]]
    check(p==dict(batches=[diag,cal],geometry=dict(strings_considered=36864,
          rotation_representatives=sum(map(len,groups.values())),full_key_classes=len(groups),
          nontrivial_classes=len(ordered),diagnostic=len(diag),calibration=len(cal),planning_target_queries=0)),
          "public schedule mismatch")
    check(len(diag)+len(cal)<=900,"query budget")


def valid(p):
    if p=={"status":"search_exhausted"}:
        return
    check(set(p)=={"status","feature","inherited","operator_table","divisor"} and p["status"]=="submitted",
          "invalid submission schema")
    table = p["operator_table"]
    check(table is None or (type(table) is int and 0<=table<=15),"invalid binary operator")
    for k in ("feature","inherited"):
        terms = p[k]
        check(type(terms) is list and len(terms)<=64,"term limit")
        for term in terms:
            check(type(term) is list and len(term)==2,"term format")
            w,s = term
            check(type(w) is int and 0<abs(w)<=65536 and type(s) is str,"term type or coefficient")
            if k=="feature":
                check(len(s)<=10 and s.count("S")<=6 and set(s)<=set("SX" if table is None else "SA"),
                      "unsupported field expression")
            else:
                check(s in NAMES,"unsupported inherited column")
        check(len(set(s for _,s in terms))==len(terms),"duplicate term")
    check(type(p["divisor"]) is int and 1<=p["divisor"]<=4096 and
          gcd(p["divisor"],*(w for k in ("feature","inherited") for w,_ in p[k]))==1,"invalid rational form")
    check((table is not None)==any("A" in s for _,s in p["feature"]),"unused operator declaration")


def site(program,table,bits):
    # Evaluate the tree at a single origin. Walk from the outermost step to its operands.
    def recurse(k,pos):
        if not k:
            return bits[pos]
        if program[k-1]=="S":
            return recurse(k-1,pos+1)
        a = recurse(k-1,pos)
        b = bits[pos]
        return a^b if program[k-1]=="X" else (table>>(a+2*b))&1
    return recurse(len(program),0)


def bitrow(i,width):
    return [(i>>j)&1 for j in range(width)]


def homogeneous(values):
    return all(v==(sum(values[1<<j] for j in range(7) if i>>j&1)%2) for i,v in enumerate(values))


def provenance(p):
    valid(p)
    if not p["feature"]:
        return dict(category="inherited_only",new_field_operators=0,outside_base_programs=0)
    table = p["operator_table"]
    equivalent = {0,6,10,12}
    outside = sum(not homogeneous([site(s,table,bitrow(i,7)) for i in range(128)]) for _,s in p["feature"])
    category = ("base_composition" if table is None else
                "declared_base_equivalent" if table in equivalent else "added_local_operator")
    return dict(category=category,new_field_operators=int(category=="added_local_operator"),
                outside_base_programs=outside)


def matches(bits,pattern):
    return int(all(c=="?" or int(c)==v for v,c in zip(bits,pattern)))


def local_arrays(p):
    old,feature = [],[]
    for i in range(256):
        b = bitrow(i,8)
        raw = [1,b[0],*(b[0]*b[j] for j in range(1,8)),matches(b,"111"),
               sum(w*matches(b,s) for w,s in F2),*(matches(b,s) for s in ("11?1","1?11","1111"))]
        old.append(sum(w*raw[NAMES.index(s)] for w,s in p["inherited"]))
        feature.append(sum(w*site(s,p["operator_table"],b) for w,s in p["feature"]))
    return [a+b for a,b in zip(old,feature)],feature


def windows(s):
    wrapped = (s*8)[:len(s)+7]
    return [int(wrapped[i:i+8][::-1],2) for i in range(len(s))]


def grouped(values):
    c = list(values)
    for j in range(8):
        for i in range(256):
            if i&(1<<j):
                c[i] -= c[i^(1<<j)]
    result = Counter()
    for m,v in enumerate(c):
        result[m//(m&-m) if m else 0] += v
    return [[m,v] for m,v in sorted(result.items()) if v]


def same_key(a,b):
    check(full_key(a)==full_key(b),"false full-K collision")


def observations(t,batches,record):
    w = None
    for i,batch in enumerate(batches):
        states = [s for s,_ in batch]
        req = {"observe":states}
        if i:
            req["witness"] = w
        check(req==record[i]["request"],"observation order or witness provenance")
        ys = [sum(t>>(j&31)&1 for j in windows(s)) for s in states]
        labels = record[i]["labels"]
        check(all(type(y) is int for y in labels) and ys==labels,"false observation")
        if i==0:
            by_key = defaultdict(list)
            for (s,k),y in zip(batch,ys,strict=True):
                for a,z in by_key[tuple(k)]:
                    if z!=y:
                        same_key(a,s)
                        w = dict(states=[a,s],populations=[z,y],key=k)
                        break
                if w:
                    break
                by_key[tuple(k)].append((s,y))
    return w


def check_search(trace,p,w):
    """Validate the generated order, semantic deduplication and term provenance."""
    passes = trace["passes"]
    check(len(passes)<=17 and (not w or trace["inherited_fit"]=="inconsistent"),"K-only contradiction")
    counts = Counter()
    if not passes:
        check(p["status"]=="submitted" and not p["feature"] and trace["inherited_fit"]=="fit","inherited baseline")
    for num,run in enumerate(passes):
        table = run["table"]
        check(table==(None if num==0 else num-1),"operator search order")
        attempts = run["attempts"]
        op = "X" if table is None else "A"
        paths = ("".join(code) for size in range(11) for code in product(("S",op),repeat=size) if code.count("S")<=6)
        seen,available = set(),set()
        for log in attempts:
            s = next(paths)
            check(s==log[0],"candidate generation order")
            # Use a separate point evaluator; parity words admit an exact shortcut.
            if table is None:
                support = 1
                for c in s:
                    support = support<<1 if c=="S" else support^1
                signature = support
            else:
                signature = tuple(site(s,table,bitrow(i,7)) for i in range(128))
            check((signature in seen)==(log[1]=="same_local_function"),"semantic deduplication")
            if signature not in seen:
                counts["evaluated_programs"] += 1
                counts["evaluated_steps"] += len(s)
            seen.add(signature)
            if log[1]!="same_local_function":
                available.add(s)
            counts.update(log[1:])
        if num+1==len(passes) and p["status"]=="submitted":
            check(all(s in available for _,s in p["feature"]),"unsearched feature")
            check(any("single_fit" in log or "joint_fit" in log for log in attempts),"missing successful fit")
        else:
            check(next(paths,None) is None,"unreported search truncation")
    if passes:
        check(sum(len(run["attempts"]) for run in passes)==trace["work"]["generated"],"search accounting")
    return dict(counts)
