"""Replay query choices using string matching, normalized rational bases and integer fit elimination."""
from collections import defaultdict
from fractions import Fraction
from hashlib import sha256
from itertools import combinations

from experiments.distinction_003a.audit_search import elimination
from experiments.distinction_003a.independent import count, inputs, match, signature, targets
from .contract import Invalid, digest, pack, validate_proposal
from .settings import LIMITS


def patterns(width):
    return [s.replace("0", "?") for i in range(1 << width)
            if (s := format(i, f"0{width}b")[::-1])[0] == s[-1] == "1" and s.count("1") >= 3]


def replay(row, world):
    _, n, seed, arm = row["condition"]
    order = sorted((format(i, f"0{n}b") for i in range(1 << n)),
                   key=lambda x: (sha256(b"003B/"+seed.encode()+b"/"+x.encode()).digest(), x))
    index = {s: i for i, s in enumerate(order)}
    work = dict.fromkeys(LIMITS, 0)
    work["priority_hashes"] = len(order)
    orbits, keys = {}, {}

    def orbit(s):
        if s not in orbits:
            work["orbit_rotations"] += n
            orbits[s] = min((s+s)[j:j+n] for j in range(n))
        return orbits[s]

    def r2(s):
        o = orbit(s)
        if o not in keys:
            keys[o] = signature(o)
            work["signature_states"] += 1
        return keys[o]

    classes = defaultdict(list)
    heads = {}
    if arm != "random":
        for s in order:
            heads.setdefault(orbit(s), s)
            classes[r2(s)].append(s)

    edges = []
    values = {}
    bases = {4: {}, 5: {}}
    tried = set()
    if arm == "contrast":
        # Combinations of representatives in each class; restore specified ordering.
        for group in classes.values():
            representatives = [x for x in group if heads[orbit(x)] == x]
            for pair in combinations(representatives, 2):
                a,b = sorted(pair)
                contrasts = {}
                for k in bases:
                    ps = patterns(k)
                    for s in pair:
                        if (s,k) not in values:
                            work["profile_literal_visits"] += n*sum(p.count("1") for p in ps)
                            values[s,k] = [count(p,s) for p in ps]
                    work["contrast_coordinates"] += len(ps)
                    contrasts[k] = [x-y for x,y in zip(values[a,k], values[b,k])]
                edges.append((a,b,contrasts))
        edges.sort(key=lambda e: (index[e[0]], index[e[1]]))
        work["edge_tests"] += len(edges)

    seen, occupied = {}, set()
    diagnostic = None
    trace = []

    def allowed(s):
        return orbit(s) not in occupied if arm in ("global","contrast") else s not in seen

    def has_partner(s):
        for candidate in classes[r2(s)]:
            work["partner_tests"] += 1
            if allowed(candidate) and orbit(candidate) != orbit(s):
                return candidate

    def reduce_row(v, k):
        res = list(map(Fraction, v))
        work["rank_cells"] += len(res)
        for col, base in sorted(bases[k].items()):
            if res[col]:
                work["rank_cells"] += len(res)
                scale = res[col]
                res = [a-scale*b for a,b in zip(res,base)]
        return res

    def plan():
        if len(seen) < 16:
            return [next(x for x in order if orbit(x) not in occupied)]
        if diagnostic is None and arm == "contrast":
            for width in (4,5):
                work["edge_tests"] += 2*len(edges)
                for a,b,vs in edges:
                    v = vs[width]
                    if a in seen and b in seen and any(v) and (width,a,b) not in tried:
                        tried.add((width,a,b))
                        reduced = reduce_row(v,width)
                        if any(reduced):
                            col = next(i for i,t in enumerate(reduced) if t)
                            bases[width][col] = [t/reduced[col] for t in reduced]
                best = None
                for a,b,vs in edges:
                    v = vs[width]
                    missing = sorted((s for s in (a,b) if s not in seen), key=index.get)
                    if not any(v) or not missing or len(missing)+len(seen)>32:
                        continue
                    novel = any(reduce_row(v,width))
                    anchors = [i for i,s in enumerate(seen) if s in (a,b)]
                    rank = (not novel,len(missing),min(anchors,default=32),tuple(index[s] for s in missing))
                    if best is None or rank < best[0]:
                        best = (rank,missing,[a,b],v,novel)
                if best:
                    _,batch,pair,v,novel = best
                    trace.append(dict(after=len(seen), span=width, pair=pair, contrast=v,
                                      rank_before=len(bases[width]), independent=novel, request=batch))
                    return batch
        if diagnostic is None and arm != "random":
            for s in seen:
                t = has_partner(s)
                if t:
                    return [t]
            for s in order:
                if allowed(s) and has_partner(s):
                    return [s]
        return [next(x for x in order if allowed(x))]

    events = row["events"]
    if len(events) != 33:
        raise Invalid("incomplete trial or resource stop requires separate audit")
    while len(seen)<32:
        for choice in plan():
            y = targets(choice, {"w":world})["w"]
            match(events[len(seen)], {"request":{"observe":choice},"response":{"population":y}},
                  "independent selection and actual population")
            if diagnostic is None:
                key = r2(choice)
                for s,old in seen.items():
                    work["witness_tests"] += 1
                    if r2(s)==key and y!=old:
                        diagnostic = [[s,old],[choice,y]]
                        break
            occupied.add(orbit(choice))
            seen[choice] = y
            if diagnostic:
                break

    attempts = []
    msg = {"stop":"no_fit"}
    old = ["n","W",*[f"C{i}" for i in range(1,7)],"T111","f2"]
    extra = []
    for k in (0,4,5):
        added = patterns(k) if k else []
        extra.extend(added)
        work["candidate_literal_visits"] += n*len(seen)*sum(t.count("1") for t in added)
        design = []
        for s in seen:
            src = inputs(r2(s), n)
            design.append([src[t] for t in old] + [count(t,s) for t in extra])
        status, weights, cells = elimination(design,list(seen.values()))
        work["matrix_updates"] += cells
        attempts.append(dict(span=k,columns=len(design[0]),status=status))
        if weights is not None:
            f = [[v,t] for v,t in zip(weights[len(old):],extra) if v]
            pred = [[v,t] for v,t in zip(weights,old) if v]
            msg = {"submit":dict(feature=f,prediction=pred+([[1,"g"]] if f else []),witness=diagnostic)}
            validate_proposal(msg["submit"], n)
            break
    match(row["attempts"],attempts,"all fit attempts")
    match(row["work"],work,"planning and synthesis charges")
    match(row["contrasts"],trace,"contrast decisions")
    match(events[-1],{"request":msg,"response":{"frozen_sha256":digest(pack(msg))}},"terminal")
    match(row["exhausted"],None,"completed investigator")
    if any(work[key]>cap for key,cap in LIMITS.items()):
        raise Invalid("over budget")
    return len(occupied)
