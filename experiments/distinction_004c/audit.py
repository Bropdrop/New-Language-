"""Independent design, polynomial and alternative-query checks. No learner or planner imports."""
from collections import Counter
from fractions import Fraction
from pathlib import Path

from experiments.distinction_004a.audit import NEW, OLD, direct, windows
from experiments.distinction_004b.verify import (NORMAL, OLD_SUPPORTS, SUPPORTS, RationalSpan,
    check_complete_pairs, f2_certificate, grouped, read, require, table_value)

HERE = Path(__file__).resolve().parent
MASKS = OLD_SUPPORTS+SUPPORTS


def coefficients(table):
    expanded = grouped([table>>j&1 for j in range(32)])
    return [expanded[m] for m in MASKS]


def dot(a,b):
    return sum(x*y for x,y in zip(a,b,strict=True))


def square_det(rows):
    a = [list(map(Fraction,row)) for row in rows]
    det = 1
    for j in range(len(a)):
        k = next((i for i in range(j,len(a)) if a[i][j]),None)
        if k is None:
            return 0
        if j!=k:
            a[j],a[k] = a[k],a[j]
            det = -det
        det *= a[j][j]
        for i in range(j+1,len(a)):
            q = a[i][j]/a[j][j]
            a[i] = [x-q*y for x,y in zip(a[i],a[j])]
    return det


def audit_plan(p):
    old = read(HERE.parent/"distinction_004b/evidence/basis.json")
    check_complete_pairs(old["pairs"])
    states = old["endpoints"].copy()
    require(p["states"][:12]==states,"004B endpoint order")
    require(p["columns"]==list(OLD[:-1]+NEW),"canonical columns")
    span = RationalSpan()
    rows,active,trials = [],[],[]
    def inspect(s):
        key,vals = direct(s)
        z = vals[:10]+vals[11:]
        return key,z,span.extend(z)
    for j,s in enumerate(states):
        key,z,ok = inspect(s)
        require(list(key)==old["pairs"][j//2]["key"],"full K")
        rows.append(list(z))
        if ok:
            active.append(j)
    require(p["prefix_rank"]==len(active),"false prefix rank")
    for n in (14,15,17,18):
        for i in range(1<<n):
            s = format(i,f"0{n}b")
            disp = "already observed"
            if s not in states:
                _,z,ok = inspect(s)
                disp = "dependent"
                if ok:
                    disp = "added"
                    active.append(len(states))
                    states.append(s)
                    rows.append(list(z))
            trials.append(dict(state=s,disposition=disp,rank=len(active)))
            if len(active)==17:
                break
        if len(active)==17:
            break
    require(p["states"]==states and p["rows"]==rows and p["active"]==active and p["candidates"]==trials,
            "incomplete schedule or false candidate record")
    require(p["work"]==dict(visited=len(trials)+12,rank_tests=12+sum(t["disposition"]!="already observed" for t in trials),
            rank_reduction_cells=span.work,population_queries=0),"planning work")
    square = [rows[i] for i in active]
    det = square_det(square)
    require(det and det==p["determinant"],"false rank minor")
    inv,d = p["inverse_numerator"],p["inverse_denominator"]
    require(type(d) is int and d>0 and len(inv)==17 and all(
        dot(row,col)==d*(i==j) for i,row in enumerate(inv) for j,col in enumerate(zip(*square))),"false inverse")
    span_fit = RationalSpan()
    for z in rows:
        span_fit.extend(z)
    return span_fit.work


def check_universal(p):
    units = []
    for i in range(32):
        c = coefficients(1<<i)
        labels = [table_value(1<<i,s) for s in p["states"]]
        require([dot(z,c) for z in p["rows"]]==labels,"indicator expansion on schedule")
        rhs = [labels[j] for j in p["active"]]
        require([dot(r,rhs) for r in p["inverse_numerator"]]==[p["inverse_denominator"]*v for v in c],
                "unit-column recovery identity")
        units.append(c)
    bounds = [max(sum(max(0,z) for z in col),-sum(min(0,z) for z in col)) for col in zip(*units)]
    dep = f2_certificate()
    old_bound = [2*b+bounds[10]*abs(h) for b,h in zip(bounds,dep["old_coefficients"])]
    require(max(bounds+old_bound)<=64,"family grammar bound")
    # Same pivot order as the specified scaled-inverse algorithm, counted on its
    # left block. Each row operation also updates the full right (identity) block.
    a = [list(map(Fraction,p["rows"][j])) for j in p["active"]]
    reductions = 0
    for j in range(17):
        pivot = next(i for i in range(j,17) if a[i][j])
        a[pivot],a[j] = a[j],a[pivot]
        a[j] = [x/a[j][j] for x in a[j]]
        for i in range(17):
            if i!=j and a[i][j]:
                scale = a[i][j]
                a[i] = [x-scale*y for x,y in zip(a[i],a[j])]
                reductions += 1
    return dict(inverse_factorization=dict(normalization_divisions=17*34, elimination_rows=reductions,
                elimination_products=reductions*34, elimination_subtractions=reductions*34),
                local_indicator_checks=1024,indicator_disclosures_recomputed=32*len(p["states"]),
                recovery_columns=32,canonical_abs_bounds=bounds,old_numerator_abs_bounds=old_bound,
                f2_polynomial=dep)


def check_alternatives(plan,record):
    states = plan["states"]
    pair = record["prefix"]
    c1,c2 = [coefficients(t) for t in pair["tables"]]
    require(pair["null_direction"]==[x-y for x,y in zip(c1,c2)],"false coefficient ambiguity")
    labels = [[table_value(t,s) for s in states] for t in pair["tables"]]
    require(labels==pair["observations"] and labels[0][:-1]==labels[1][:-1] and labels[0][-1]!=labels[1][-1],
            "false indistinguishable prefix")
    for i in range(32):
        t,u = pair["tables"]
        local = sum(w for m,w in zip(MASKS,pair["null_direction"]) if i&m==m)
        h = pair["vertex_potential"]
        require(((t>>i)&1)-((u>>i)&1)==local+h[i>>1]-h[i&15],"incorrect coboundary")
    hist = [Counter(windows(s)) for s in states]
    for name,words,base,offset in (("tail",hist[12:],15,0),("unrestricted",hist,33,1)):
        obj = record[name]
        edges = [offset+sum((base**(i+offset))*h[j] for i,h in enumerate(words)) for j in range(32)]
        require(obj["base"]==base and obj["edge_counts"]==edges and obj["length"]==sum(edges),"packed ring histogram")
        for v in range(16):
            require(sum(edges[i] for i in range(32) if i&15==v)==sum(edges[2*v:2*v+2]),"unbalanced ring")
        if name=="tail":
            s = "".join(word*(base**i) for i,word in enumerate(states[12:]))
            actual = Counter(windows(s))
            require(edges==[actual[j] for j in range(32)],"materialized tail histogram")
        else:
            require(min(edges)>=1 and obj["materialized"] is False,"Euler support")
        for t in pair["tables"]+[0,(1<<32)-1]:
            encoded = sum(z for j,z in enumerate(edges) if t>>j&1)
            if offset:
                encoded, remainder = divmod(encoded,base)
                require(remainder==t.bit_count(),"connector digit")
            for word in states[12:] if not offset else states:
                encoded, digit = divmod(encoded,base)
                require(digit==table_value(t,word),"population digit")
            require(encoded==0,"overflow")
    return dict(prefix_tables=pair["tables"],last_populations=[ys[-1] for ys in labels],
                explicit_tail_cells=record["tail"]["length"],symbolic_single_query_cells=record["unrestricted"]["length"])
