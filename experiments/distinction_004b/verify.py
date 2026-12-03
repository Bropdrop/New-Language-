"""Independent checker: direct cyclic strings, rational ranks, local interpolation and subset DP."""
from collections import Counter
from fractions import Fraction
from itertools import combinations, permutations
import json
from math import prod
from pathlib import Path
import sys

from experiments.distinction_004a.audit import direct

HERE = Path(__file__).resolve().parent
MOTIFS = ("11??1", "1?1?1", "111?1", "1??11", "11?11", "1?111", "11111")
SUPPORTS = (19,21,23,25,27,29,31)
OLD_SUPPORTS = (0,1,3,5,9,7,11,13,15,17)
NORMAL = (1,1,-2,1,-1,-1,2)


def require(condition, claim):
    if not condition:
        raise ValueError(claim)


def read(path):
    return json.loads(path.read_text())


class RationalSpan:
    def __init__(self):
        self.pivots = {}
        self.work = 0

    def extend(self, vector):
        rest = list(map(Fraction,vector))
        for i,base in sorted(self.pivots.items()):
            c = rest[i]
            if c:
                rest = [v-c*b for v,b in zip(rest,base,strict=True)]
                self.work += len(rest)
        for i,x in enumerate(rest):
            if x:
                self.pivots[i] = [v/x for v in rest]
                return True
        return False


def census(n, cumulative, selected):
    anchors, directions, candidates = {}, set(), []
    count_reps = 0
    local = RationalSpan()
    and_values = {}
    ambiguous = set()
    # Inspect every displayed string. A rotation encountered before its least representative
    # is impossible in this order. Its representative already contributed the same row.
    for index in range(1<<n):
        s = format(index,f"0{n}b")
        key,row = direct(s)
        f = row[-7:]
        if and_values.setdefault(key,f[-1])!=f[-1]:
            ambiguous.add(key)
        count_reps += s == min(s[i:]+s[:i] for i in range(n))
        if key not in anchors:
            anchors[key] = s,f
            continue
        anchor,origin = anchors[key]
        delta = tuple(v-b for v,b in zip(f,origin,strict=True))
        if any(delta) and delta not in directions:
            directions.add(delta)
            require(sum(x*y for x,y in zip(delta,NORMAL,strict=True))==0,"normal violated")
            if local.extend(delta):
                pair = dict(a=s,b=anchor,key=list(key),features_a=list(f),features_b=list(origin),
                            contrast=list(delta))
                candidates.append(pair)
                if cumulative.extend(delta):
                    selected.append(pair)
    report = dict(n=n,states=1<<n,rotation_classes=count_reps,fibres=len(anchors),
                  reference_differences=count_reps-len(anchors),nonzero_directions=len(directions),
                  local_rank=len(candidates),cumulative_rank=len(cumulative.pivots),
                  local_pairs=candidates,local_reduction_cells_proxy=local.work)
    return report,len(ambiguous)


def determinant(matrix):
    n = len(matrix)
    return sum((-1)**sum(i>j for pos,i in enumerate(p) for j in p[pos+1:]) *
               prod(row[i] for row,i in zip(matrix,p,strict=True))
               for p in permutations(range(n)))


def rank_certificate(pairs):
    rows = [p["contrast"] for p in pairs]
    for columns in combinations(range(7),len(rows)):
        value = determinant([[row[i] for i in columns] for row in rows])
        if value:
            return dict(zero_based_columns=columns,signed_minor=value)
    raise ValueError("dependent basis")


def check_complete_pairs(pairs):
    require(len(pairs)==6,"incomplete basis")
    for pair in pairs:
        a,b = pair["a"],pair["b"]
        require(a and b and not set(a+b)-set("01"),"invalid endpoint")
        ka,ra = direct(a)
        kb,rb = direct(b)
        require(ka==kb and list(ka)==pair["key"],"unequal or truncated full key")
        va,vb = ra[-7:],rb[-7:]
        require([list(va),list(vb)]==[pair["features_a"],pair["features_b"]],"incorrect endpoint features")
        require([x-y for x,y in zip(va,vb,strict=True)]==pair["contrast"],"incorrect contrast")
    return rank_certificate(pairs)


def audit_plan(plan):
    mixed_minor = check_complete_pairs(plan["pairs"])
    selected,domains,and_fibres = [],[],[]
    span = RationalSpan()
    for n in (14,15):
        domain,count = census(n,span,selected)
        domains.append(domain)
        and_fibres.append(count)
    states = list(dict.fromkeys(s for p in selected for s in (p["a"],p["b"])))
    require(plan==dict(motifs=list(MOTIFS),normal=list(NORMAL),domains=domains,pairs=selected,
                       endpoints=states,cumulative_reduction_cells_proxy=span.work,planning_queries=0),
            "incorrect equal-K span, endpoint or planning record")
    original = read(HERE.parent/"distinction_004a/evidence/plan.json")
    require(states[:6]==original["diagnostic"] and all(
        all(p[k]==v for k,v in old.items()) for p,old in zip(selected[:3],original["pairs"],strict=True)),
            "004A prefix changed")
    require(len(selected)==6 and len(states)==12 and [d["local_rank"] for d in domains]==[3,6],
            "scope of ranks or observations")
    require(and_fibres[0]==0 and and_fibres[1]>0,"AND domain boundary")
    return dict(mixed_minor=mixed_minor,
                local_minors=[rank_certificate(d["local_pairs"]) for d in domains],
                five_way_AND_ambiguous_fibres=and_fibres)


def subset_sign(small,large):
    if small & large != small:
        return 0
    return (-1)**(large.bit_count()-small.bit_count())


def grouped(values):
    # Direct inclusion-exclusion on the cube. Normalize a support by dropping its leading
    # unconstrained offsets to implement translation after cyclic summation.
    coeff = [sum(subset_sign(i,m)*v for i,v in enumerate(values)) for m in range(32)]
    for i in range(32):
        require(sum(c for m,c in enumerate(coeff) if m&i==m)==values[i],"local expansion")
    result = Counter()
    for m,c in enumerate(coeff):
        base = m//(m & -m) if m else 0
        result[base] += c
    return result


def f2_certificate():
    old = ((2,"1000"),(-4,"11000"),(2,"11?00"),(-1,"1?00"),(2,"1?000"))
    local = []
    for i in range(32):
        word = f"{i:05b}"[::-1]
        local.append(sum(weight for weight,p in old if all(c=="?" or c==b for c,b in zip(p,word))))
    g = grouped(local)
    require(set(g)==set(OLD_SUPPORTS+SUPPORTS),"complete normalized five-input supports")
    require(tuple(g[m] for m in SUPPORTS)==tuple(2*v for v in NORMAL),"upper-bound f2 normal")
    old_part = [g[m] for m in OLD_SUPPORTS]
    require(old_part==[0,3,-4,-3,-3,6,4,3,-6,-2],"inherited f2 coefficients")
    return dict(old_supports=OLD_SUPPORTS,old_coefficients=old_part,span_five_supports=SUPPORTS,
                span_five_coefficients=[g[m] for m in SUPPORTS])


def assignment_counts(columns):
    # Each column toggles one independent table bit. Multiplicities accumulate when
    # different partial assignments produce the same signature (including zero columns).
    counts = Counter({(0,)*len(columns[0]):1})
    for col in columns:
        nxt = counts.copy()
        for key,mass in counts.items():
            nxt[tuple(x+y for x,y in zip(key,col,strict=True))] += mass
        counts = nxt
    return counts


def zeros(columns):
    even,odd = assignment_counts(columns[::2]),assignment_counts(columns[1::2])
    require(sum(even.values())==sum(odd.values())==65536,"sixteen table bits per half")
    return sum(mass*odd[tuple(-v for v in key)] for key,mass in even.items())


def table_value(table,state):
    word = (state*5)[:len(state)+4]
    return sum((table>>int(word[i:i+5][::-1],2))&1 for i in range(len(state)))


def audit_tables(plan,report):
    differences = [p["contrast"] for p in plan["pairs"]]
    signatures, quotient = [],[]
    for i in range(32):
        unit_table = 1<<i
        g = grouped([int(i==j) for j in range(32)])
        theta = [g[m] for m in SUPPORTS]
        sig = tuple(sum(a*b for a,b in zip(theta,v,strict=True)) for v in differences)
        observations = tuple(table_value(unit_table,p["a"])-table_value(unit_table,p["b"]) for p in plan["pairs"])
        require(sig==observations,"local unit table contrast map")
        signatures.append(sig)
        quotient.append(tuple(theta[j]-theta[0]*NORMAL[j] for j in range(1,7)))
    prefix = [1<<32]+[zeros([s[:k] for s in signatures]) for k in range(1,7)]
    require(prefix[-1]==zeros(quotient),"all-length annihilator count")
    controls = []
    for name,t in (("zero",0),("five_way_AND",1<<31),("inherited_f2_fixture",1768516010)):
        ys = [table_value(t,s) for s in plan["endpoints"]]
        controls.append(dict(name=name,table=t,populations=ys))
        if name=="inherited_f2_fixture":
            expansion = grouped([(t>>j)&1 for j in range(32)])
            theta = [expansion[m] for m in SUPPORTS]
            require(theta==[2*v for v in NORMAL],"old-only table with nonzero theta")
    require(controls[0]["populations"]==[0]*12 and controls[1]["populations"]==[0]*10+[1,0],
            "indistinguishable prefix and later obstruction")
    require(report==dict(equal_after_pairs=prefix,tables=1<<32,failures_at_14=prefix[0]-prefix[3],
                         sufficient_at_14_but_fail_elsewhere=prefix[3]-prefix[-1],
                         sufficient_at_every_length=prefix[-1],some_failure=prefix[0]-prefix[-1],
                         examples=controls,half_assignments=2*(1<<16)), "incorrect table partition")
    return dict(unit_table_local_inputs=32*32, direct_unit_endpoint_populations=32*12,
                sufficient_from_coefficient_criterion=prefix[-1])


def verify(directory):
    plan,report = [read(directory/name) for name in ("basis.json","family.json")]
    return dict(geometry=audit_plan(plan),f2=f2_certificate(),classification=audit_tables(plan,report),
                verifier_states=49152, experimental_model_calls=0,paid_inference_calls=0)


if __name__ == "__main__":
    print(json.dumps(verify(Path(sys.argv[1])),indent=2))
