"""Independent finite-family checker using order ideals and filters, not rule-ID version sets."""
import hashlib
import itertools
from collections import Counter
from fractions import Fraction
from functools import cache
from math import lcm


class Invalid(ValueError):
    pass


def check(ok, reason):
    if not ok:
        raise Invalid(reason)


FULL = (1 << 16) - 1
UP = tuple(sum(1 << j for j in range(16) if i | j == j) for i in range(16))
DOWN = tuple(sum(1 << j for j in range(16) if i | j == i) for i in range(16))


def monotone(t):
    return all(not (t >> i & 1) or UP[i] & t == UP[i] for i in range(16))


def hull(log):
    positive = negative = seen = 0
    for item in log:
        check(type(item) is int and 0 <= item < 32, "wire observation")
        q, y = divmod(item, 2)
        check(not (seen >> q & 1), "repeated input")
        seen |= 1 << q
        if y:
            positive |= UP[q]
        else:
            negative |= DOWN[q]
    check(not positive & negative, "inconsistent monotone transcript")
    return positive, FULL ^ negative


def boundary(t):
    return [i for i in range(16) if (DOWN[i] & t == 1 << i if t >> i & 1
                                      else UP[i] & (FULL ^ t) == 1 << i)]


def independent_public():
    tables = [a for a in range(FULL+1) if monotone(a)]
    unseen = set(tables)
    groups = []
    while unseen:
        t = min(unseen)
        members = set()
        for perm in itertools.permutations((1, 2, 4, 8)):
            u = 0
            for i in range(16):
                x = sum(v for j, v in enumerate(perm) if i & (1 << j))
                u |= ((t >> i) & 1) << x
            dual = FULL ^ int(f"{u:016b}"[::-1], 2)
            members.update((u, dual))
        check(members <= unseen, "overlapping orbits")
        unseen -= members
        groups.append((hashlib.sha256(str(t).encode()).hexdigest(), t, members))
    groups.sort()
    source = sorted(set.union(*(g[2] for g in groups[::2])))
    target = sorted(set(tables) - set(source))
    weights = []
    for mask in (1, 2, 4, 8, 14, 13, 11, 7):
        def weight(t):
            matches = sum((t >> q & 1) == int(q | mask == q) for q in range(16))
            return 2**matches
        weights.append({t: weight(t) for t in tables})
    return tables, source, target, weights, len(groups)


def audit_tree(policy, weights, minimax):
    """Solve independently in closure coordinates and materialize the chosen tree."""
    state_count = candidate_count = splits = 0
    moves = {}

    @cache
    def optimum(lo, hi):
        nonlocal state_count, candidate_count, splits
        state_count += 1
        if lo == hi:
            return weights[lo], 0, 0
        candidate_count += 16
        free = hi ^ lo
        alternatives = []
        while free:
            bit = free & -free
            free -= bit
            q = bit.bit_length() - 1
            w0, c0, d0 = optimum(lo, hi & ~DOWN[q])
            w1, c1, d1 = optimum(lo | UP[q], hi)
            splits += 1
            w = w0 + w1
            c, d = w + c0 + c1, 1 + max(d0, d1)
            alternatives.append(((d, c, q) if minimax else (c, d, q), w, c, d))
        key, mass, total, depth = min(alternatives)
        moves[lo, hi] = key[-1]
        return mass, total, depth

    mass, cost, depth = optimum(0, FULL)
    check((mass, cost, depth) == tuple(policy[k] for k in ("mass", "weighted_path", "depth")),
          "policy optimum")
    check(policy["work"] == {"states": state_count, "candidate_inputs": candidate_count,
                              "informative_splits": splits}, "planning work")
    stack = [(0, FULL, ())]
    logs = {}
    encoded = []
    while stack:
        lo, hi, path = stack.pop()
        if lo == hi:
            encoded.append(".")
            check(hull(path) == (lo, lo), "incomplete leaf")
            logs[lo] = list(path)
            continue
        q = moves[lo, hi]
        encoded.append(format(q, "x"))
        stack.append((lo | UP[q], hi, path + (2*q+1,)))
        stack.append((lo, hi & ~DOWN[q], path + (2*q,)))
    check(set(logs) == set(weights), "census undercoverage")
    check("".join(encoded) == policy["tree"], "frozen query policy")
    optimum.cache_clear()
    return logs


def census(design):
    tables, source, target, rows, groups = independent_public()
    check((source, target) == (design["source"], design["target"]), "disjoint allocation")
    costs = [{t: w[t] if t in target else 0 for t in tables} for w in rows]
    totals = [sum(w.values()) for w in costs]
    common = lcm(*totals)
    plans = {str(i): w for i, w in enumerate(costs)}
    plans["mixture"] = {t: sum(w[t] * (common // s) for w,s in zip(costs,totals))
                        for t in tables}
    plans["uniform"] = {t: int(t in target) for t in tables}
    plans["minimax"] = dict.fromkeys(tables, 1)
    check(set(design["policies"]) == set(plans), "policy coverage")
    paths = {}
    census_report = {}
    for name, prior in plans.items():
        logs = audit_tree(design["policies"][name], prior, name == "minimax")
        paths[name] = logs
        for t, path in logs.items():
            check(all((t >> (v//2) & 1) == v % 2 for v in path), "false census observation")
            check(set(boundary(t)) <= {v//2 for v in path}, "missing boundary input")
            a,b = hull(path[:8])
            check((a == b) == (len(path) <= 8) and monotone(a) and monotone(b),
                  "eight-input uncertainty")
        census_report[name] = {"depth_histogram": dict(sorted(Counter(map(len, logs.values())).items())),
                               "certified_by_eight": sum(len(p) <= 8 for p in logs.values()),
                               "ambiguous_at_eight": sum(len(p) > 8 for p in logs.values())}
    summary = {"tables": len(tables), "source": len(source), "target": len(target), "orbits": groups,
               "policy_census": census_report, "checked_leaves": sum(map(len, paths.values())),
               "distinct_trees": len({p["tree"] for p in design["policies"].values()}),
               "boundary_minimum_histogram": dict(sorted(Counter(len(boundary(t)) for t in tables).items()))}
    return (source, target, rows, paths), summary


def integers(seed, name, n):
    check(len(seed) == 64 and len(bytes.fromhex(seed)) == 32, "seed format")
    for i in itertools.count():
        digest = hashlib.sha256(f"{seed}/{name}/{i}".encode()).hexdigest()
        value = int(digest, 16)
        if value // n < (1 << 256) // n:
            yield value % n


def regimes(seed):
    z = list(range(8))
    counter = 0
    for size in range(8, 1, -1):
        while True:
            value = int(hashlib.sha256(f"{seed}/order/{counter}".encode()).hexdigest(), 16)
            counter += 1
            if value < ((1 << 256) // size) * size:
                break
        j = value % size
        z[size-1], z[j] = z[j], z[size-1]
    return z


def sample(pool, w, seed, stream, size):
    mass = sum(w[t] for t in pool)
    result = []
    for index in itertools.islice(integers(seed, stream, mass), size):
        for t in pool:
            if index < w[t]:
                result.append(t)
                break
            index -= w[t]
    return result


def inspect_session(s, t, log):
    check(s["observed"] == log, "false label or query schedule")
    check(all((t >> (v//2) & 1) == v%2 for v in s["observed"]), "wrong world")
    lo, hi = hull(s["observed"])
    check(lo == hi == t == s["release"], "uncertified release")
    return len(log)


def inspect_training(setup, selection):
    source, _, rows, paths = setup
    seed = selection["source_seed"]
    contexts = regimes(seed)
    memories, counts = [], []
    check(len(selection["episodes"]) == 8, "incomplete source episodes")
    for i, e in enumerate(selection["episodes"]):
        rules = sample(source, rows[contexts[i]], seed, f"source/{i}", 16)
        check(len(e["sessions"]) == 16, "source workload coverage")
        counts.append(sum(inspect_session(s,t,paths["minimax"][t]) for s,t in zip(e["sessions"],rules)))
        likelihoods = []
        for weights in rows:
            prob = Fraction(1)
            for s in e["sessions"]:
                prob *= Fraction(weights[s["release"]], sum(weights[t] for t in source))
            likelihoods.append(prob)
        choice = likelihoods.index(max(likelihoods))
        check(e["memory"] == choice, "unearned memory")
        memories.append(choice)
    return contexts, memories, counts


def paired(setup, selection, target_data):
    _, target, rows, paths = setup
    contexts, memories, acquisition = inspect_training(setup, selection)
    names = ("learned", "matched", "mixture", "uniform", "minimax", "oracle")
    episode_rows = []
    expected_sum = dict.fromkeys(names, Fraction(0))
    total = Counter()
    paired_counts = {a: Counter() for a in ("matched","mixture")}
    check(len(target_data["episodes"]) == 8, "missing target episode")
    for i, e in enumerate(target_data["episodes"]):
        z = contexts[i]
        check(e["regime"] == z and set(e["arms"]) == set(names), "wrong assignment")
        targets = sample(target, rows[z], target_data["target_seed"], f"target/{i}", 64)
        check(targets == e["targets"], "target allocation")
        choices = (str(memories[i]), str(memories[(i+1)%8]), "mixture","uniform","minimax",str(z))
        expected, costs, lengths = {}, {}, {}
        for arm, key in zip(names, choices):
            logs = paths[key]
            check(len(e["arms"][arm]) == len(targets), "target session coverage")
            lengths[arm] = [inspect_session(s,t,logs[t]) for s,t in zip(e["arms"][arm],targets)]
            costs[arm] = sum(lengths[arm])
            total[arm] += costs[arm]
            mean = Fraction(sum(rows[z][t]*len(logs[t]) for t in target),sum(rows[z][t] for t in target))
            expected_sum[arm] += mean
            expected[arm] = str(mean)
        for arm in paired_counts:
            for a,b in zip(lengths["learned"], lengths[arm]):
                paired_counts[arm]["fewer" if a<b else "more" if a>b else "equal"] += 1
        episode_rows.append({"episode": i, "regime": z, "memory": memories[i],
                             "matched_memory": memories[(i+1)%8], "source_queries": acquisition[i],
                             "distinct_draws": len(set(targets)), "target_queries": costs,
                             "expected_per_task": expected})
    mean = {a: v/8 for a,v in expected_sum.items()}
    delta = mean["mixture"] - mean["learned"]
    slope = delta * 8
    break_even = None if slope <= 0 else -(-sum(acquisition) // slope)
    return {"episodes": episode_rows, "sampled_tasks": 512, "occurrences_per_arm": 512,
            "distinct_sampled_targets": len({t for e in target_data["episodes"] for t in e["targets"]}),
            "source_queries": sum(acquisition), "target_queries": dict(total),
            "end_to_end_queries": {a:n+(sum(acquisition) if a in ("learned","matched") else 0)
                                  for a,n in total.items()},
            "expected_per_task": {a:str(v) for a,v in mean.items()},
            "paired_vs_learned": paired_counts, "query_break_even_targets_per_episode": break_even,
            "correct_contexts": sum(a==b for a,b in zip(contexts,memories))}
