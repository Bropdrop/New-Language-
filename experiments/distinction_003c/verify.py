"""Independent checker. Only stdlib: cyclic strings, integer minors, direct local tables."""
import argparse
from collections import Counter, defaultdict
from functools import lru_cache
from hashlib import sha256
from itertools import combinations
import json
from pathlib import Path
import re

HERE = Path(__file__).resolve().parent


def equal(actual, expected, claim):
    if json.dumps(actual, sort_keys=True) != json.dumps(expected, sort_keys=True):
        raise ValueError(claim)


@lru_cache(maxsize=64)
def pattern(p):
    return re.compile("(?=" + p.replace("?", "[01]") + ")")


def count(s,p):
    return sum(1 for _ in pattern(p).finditer((s*len(p))[:len(s)+len(p)-1]))


def measurements(s):
    n = len(s)
    d = [sum(a!=b for a,b in zip(s,s[j:]+s[:j])) for j in range(1,n//2+1)]
    f2 = 2*count(s,"1000")-4*count(s,"11000")+2*count(s,"11?00")-count(s,"1?00")+2*count(s,"1?000")
    return (s.count("1"),*d,count(s,"111"),f2), tuple(count(s,p) for p in ("11?1","1?11","1111"))


def histogram(s):
    cyclic = (s*4)[:len(s)+3]
    words = Counter(int(cyclic[i:i+4][::-1],2) for i in range(len(s)))
    return tuple(words[w] for w in range(16))


def diff(a,b):
    return tuple(x-y for x,y in zip(a,b,strict=True))


def determinant(rows, cols):
    if not rows:
        return 1
    if len(rows)==1:
        return rows[0][cols[0]]
    if len(rows)==2:
        a,b = rows
        i,j = cols
        return a[i]*b[j]-a[j]*b[i]
    a,b,c = rows
    i,j,k = cols
    return a[i]*(b[j]*c[k]-b[k]*c[j])-a[j]*(b[i]*c[k]-b[k]*c[i])+a[k]*(b[i]*c[j]-b[j]*c[i])


def rank(vectors):
    basis = []
    for v in vectors:
        rows = basis+[v]
        if any(determinant(rows,cols) for cols in combinations(range(3),len(rows))):
            basis.append(v)
            if len(basis)==3:
                break
    return len(basis)


def check_basis(cert, actual_contrasts):
    n = cert["n"]
    rows, endpoints = [], set()
    for pair in cert["basis"]:
        features, keys = [], []
        for side in ("a","b"):
            point = pair[side]
            s = point["state"]
            if not isinstance(s,str) or len(s)!=n or set(s)-set("01"):
                raise ValueError("invalid domain endpoint")
            key,f = measurements(s)
            equal(point,dict(state=s,R2=key,F=f),"false endpoint measurements")
            features.append(f)
            keys.append((n,key))
            endpoints.add(s)
        equal(keys[0],keys[1],"unequal full representation")
        v = diff(*features)
        equal(pair["delta"],v,"altered contrast")
        rows.append(v)
    equal(rank(rows),len(rows),"dependent basis")
    equal(rank([*rows,*actual_contrasts]),len(rows),"basis does not span domain")
    equal(cert["rank"],len(rows),"rank certificate")
    equal(cert["endpoints"],len(endpoints),"endpoint count")
    cols = cert["minor_columns"]
    if len(cols)!=len(rows) or sorted(set(cols))!=cols or any(c not in (0,1,2) for c in cols):
        raise ValueError("minor columns")
    minor = determinant(rows,cols)
    if minor==0:
        raise ValueError("singular minor")
    equal(cert["signed_minor"],minor,"altered rank minor")


def census(cert):
    n = cert["n"]
    groups = defaultdict(list)
    for i in range(1<<n):
        s = format(i,f"0{n}b")
        r2,f = measurements(s)
        groups[(n,r2)].append((s,f,histogram(s)))
    reference = Counter()
    all_deltas, hist_deltas = set(), set()
    candidates = []
    for group in groups.values():
        ref = group[0][1]
        for state,f,_ in group[1:]:
            delta = diff(f,ref)
            reference[delta] += 1
            if any(delta):
                candidates.append((state,group[0][0],delta))
        # All pairs of distinct profiles suffice; duplicates contribute zero.
        for column,deltas in ((1,all_deltas),(2,hist_deltas)):
            profiles = sorted({row[column] for row in group})
            deltas.update(diff(a,b) for a,b in combinations(profiles,2))
    check_basis(cert,all_deltas)
    expected_pairs, rows = [], []
    for a,b,v in sorted(candidates):
        if rank(rows+[v])>len(rows):
            rows.append(v)
            expected_pairs.append((a,b))
    equal([(p["a"]["state"],p["b"]["state"]) for p in cert["basis"]],expected_pairs,
          "first independent public reference pairs")
    equal(cert["reference_contrasts"],sorted(reference.items()),"reference difference multiplicities")
    states = 1<<n
    equal(cert["work"],dict(states=states,fibres=len(groups),target_queries=0,
                            reference_differences=states-len(groups),
                            distinct_nonzero_rank_tests=sum(any(v) for v in reference),
                            bit_rotations=states*max(4,n//2),mismatch_popcounts=states*(n//2),
                            motif_popcounts=states*9),"planning accounting")
    return groups, hist_deltas


def direct_values(s):
    cells = list(map(int,s))
    n = len(s)
    pairs = [sum(c*cells[(i+d)%n] for i,c in enumerate(cells)) for d in (1,2,3)]
    return (n,sum(cells),*pairs,count(s,"111"),count(s,"11?1"),count(s,"1?11"),count(s,"1111"))


def direct_target(table,s):
    return sum(k*((table>>i)&1) for i,k in enumerate(histogram(s)))


def check_example(states, example):
    equal(example, dict(table=40960,populations=[direct_target(40960,s) for s in states]),
          "altered sample targets")


def check_family(certs, hist_deltas, report):
    states = sorted({p[t]["state"] for d in certs for p in d["basis"] for t in ("a","b")}
                    | {format(i,f"0{n}b") for n in (1,2,3) for i in range(2**n)})
    check_example(states, report["example"])
    # Aggregate direct window populations by simple addition over each table's set bits.
    hists = [histogram(s) for s in states]
    measurements_by_state = [direct_values(s) for s in states]
    pairs = [[(states.index(p["a"]["state"]),states.index(p["b"]["state"])) for p in d["basis"]]
             for d in certs]
    signed = [[(u,(-1)**(m.bit_count()-u.bit_count())) for u in range(16) if u&m==u]
              for m in range(16)]
    # Group supports geometrically, independent of the generator's mask lists.
    symbols = []
    for mask in range(16):
        support = [j for j in range(4) if mask & (1<<j)]
        if len(support)<2:
            col = len(support)
        elif len(support)==2:
            col = 1+support[-1]-support[0]
        elif len(support)==4:
            col = 8
        elif support[-1]-support[0]==2:
            col = 5
        else:
            col = 5+support[1]
        symbols.append(col)
    stream = sha256()
    maxima = [0]*9
    detected = Counter({str(d["n"]):0 for d in certs})
    zero = 0
    for table in range(1<<16):
        bits = [(table>>u)&1 for u in range(16)]
        on = [i for i,v in enumerate(bits) if v]
        c = [sum(bits[u]*sign for u,sign in terms) for terms in signed]
        if any(sum(c[u] for u,_ in terms)!=bits[word] for word,terms in enumerate(signed)):
            raise ValueError("local Boolean case")
        w = [0]*9
        for col,v in zip(symbols,c):
            w[col] += v
        maxima = [max(k,abs(x)) for k,x in zip(maxima,w)]
        zero += not any(w[6:])
        populations = [sum(h[u] for u in on) for h in hists]
        for y,values in zip(populations,measurements_by_state):
            if sum(a*b for a,b in zip(w,values))!=y:
                raise ValueError("cyclic grouped identity")
        for d,edges,contrasts in zip(certs,pairs,hist_deltas):
            found = any(populations[i]!=populations[j] for i,j in edges)
            # Population difference from raw four-word histograms, independent of theta.
            exists = any(sum(h[u] for u in on) for h in contrasts)
            if found!=exists or (d["rank"]==3 and found!=any(w[6:])):
                raise ValueError("family witness implication")
            detected[str(d["n"])] += found
        stream.update(bytes(a%256 for a in w)+bytes(populations))
    expected = dict(example=report["example"],tables=65536,local_cases=1048576,global_states_per_table=states,
                    direct_populations=len(states)*65536,max_abs_grouped_coefficients=maxima,
                    zero_theta_tables=zero,tables_detected_by_length=dict(detected),
                    weights_and_populations_sha256=stream.hexdigest())
    equal(report,expected,"family counts, target populations or coefficient digest")


def public_edges(groups,seed):
    edges = []
    n = next(iter(groups))[0]
    priority = {}
    for (length,key),group in groups.items():
        orbits = defaultdict(list)
        for s,f,_ in group:
            orbit = min((s+s)[i:i+n] for i in range(n))
            orbits[orbit].append(s)
        def order(s):
            return sha256(f"003B/{seed}/{s}".encode()).digest(),s
        reps = sorted(min(strings,key=order) for strings in orbits.values())
        for s in reps:
            priority[s] = order(s)
        products5 = ("11??1","1?1?1","111?1","1??11","11?11","1?111","11111")
        profiles = {s:(measurements(s)[1],tuple(count(s,p) for p in products5)) for s in reps}
        for a,b in combinations(reps,2):
            f,g = profiles[a],profiles[b]
            edges.append((a,b,diff(f[0],g[0]),diff(f[1],g[1])))
    return sorted(edges),priority


def observed_span(queries):
    buckets = defaultdict(list)
    for s in queries:
        r,f = measurements(s)
        buckets[(len(s),r)].append(f)
    return rank(diff(a,b) for group in buckets.values() for a,b in combinations(group,2))


def check_policy(groups_by_size,certs,report):
    frozen = HERE.parent/"distinction_003b"/"evidence"/"frozen.jsonl"
    archived = {}
    for line in frozen.read_text().splitlines():
        r = json.loads(line)
        world,n,seed,arm = r["condition"]
        if world=="control-identity" and arm=="contrast":
            archived[n,seed] = r
    equal([(p["n"],p["seed"]) for p in report["archived_paths"]],
          [(n,s) for n in (12,13) for s in ("cedar","quartz")],"archived conditions")
    results = []
    for p in report["archived_paths"]:
        n,seed = p["n"],p["seed"]
        row = archived[n,seed]
        qs = p["queries"]
        equal(qs,[e["request"]["observe"] for e in row["events"][:-1]],"archived query path")
        equal(p["work"],row["work"],"archived charges")
        edges,priority = public_edges(groups_by_size[n],seed)
        equal(qs[:16],sorted(priority,key=priority.get)[:16],"orbit-unique prefix")
        stream = sha256()
        for e in edges:
            stream.update(json.dumps(e,separators=(",",":")).encode()+b"\n")
        equal(p["edges_sha256"],stream.hexdigest(),"independent edge set and contrasts")
        equal(p["edges"],len(edges),"edge count")
        visited = {s for e in edges for s in e[:2]}
        initial = dict.fromkeys(report["original_limits"],0)
        initial.update(priority_hashes=1<<n,orbit_rotations=n*(1<<n),signature_states=len(priority),
                       edge_tests=len(edges),contrast_coordinates=10*len(edges),
                       profile_literal_visits=len(visited)*n*36)
        equal(p["init_work"],initial,"construction costs")
        r = next(c["rank"] for c in certs if c["n"]==n)
        r0 = observed_span(qs[:16])
        first = next(i for i in range(16,33) if observed_span(qs[:i])==r)
        if first>16+2*(r-r0):
            raise ValueError("prefix coverage bound")
        results.append(dict(n=n,seed=seed,prefix_rank=r0,full_span_by_query=first))
    groups = groups_by_size[14]
    edges,reps = public_edges(groups,"cedar")
    informative = {measurements(a)[0] for a,b,v,u in edges if any(v) or any(u)}
    geom = dict(orbits=len(reps),edges=len(edges),incident_reps=len({s for e in edges for s in e[:2]}),
                nonzero4=sum(any(e[2]) for e in edges),nonzero5=sum(any(e[3]) for e in edges),
                informative_fibres=len(informative),max_raw_class=max(map(len,groups.values())),
                sum_squared_raw_classes=sum(len(g)**2 for g in groups.values()))
    equal(report["static_geometry_14"],geom,"length-14 planning geometry")
    caps = dict(priority_hashes=8192,orbit_rotations=110000,signature_states=8192,partner_tests=2000000,
                edge_tests=200000,profile_literal_visits=1000000,contrast_coordinates=1000000,
                rank_cells=3000000,candidate_literal_visits=120000,matrix_updates=200000,witness_tests=496)
    equal(report["original_limits"],caps,"003B limits")
    stopped = dict.fromkeys(caps,0)
    stopped["priority_hashes"] = 8192
    equal(report["original_14_constructor"],dict(exhausted="priority_hashes",spent=stopped,observations=0),
          "unchanged constructor at length 14")
    return results


def verify(directory):
    def load(name):
        return json.loads((directory/name).read_text())
    bases = load("bases.json")
    equal(bases["definitions"],dict(fibre_key=["n","W","D1..Dfloor(n/2)","M(111)","f2"],
          D="cyclic mismatch count",f2=[[2,"1000"],[-4,"11000"],[2,"11?00"],[-1,"1?00"],[2,"1?000"]],
          F=["11?1","1?11","1111"],orientation="position zero left; forward cyclic offsets; overlapping matches",
          domain="all binary strings at the stated length, lexicographic order",
          contrast="F(current) minus F(first state in fibre)"),"domain and feature definitions")
    certs = bases["domains"]
    equal([d["n"] for d in certs],[12,13,14],"domain lengths")
    groups,contrasts = {},[]
    for d in certs:
        g,h = census(d)
        groups[d["n"]] = g
        contrasts.append(h)
    check_family(certs,contrasts,load("family.json"))
    paths = check_policy(groups,certs,load("policy.json"))
    return dict(verified_lengths=[12,13,14],full_states=28672,policy_coverage=paths,
                distinct_nonidentical_histogram_differences=[len(h) for h in contrasts],
                experimental_model_calls=0,paid_inference_calls=0)


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("evidence",type=Path)
    print(json.dumps(verify(p.parse_args().evidence),indent=2))
