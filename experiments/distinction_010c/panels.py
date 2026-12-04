"""Public development bridges from local predicates to constraint and network questions."""
from collections import Counter
from hashlib import sha256

KINDS = ("constraints", "dynamics")


def panels():
    result = {}
    for kind in KINDS:
        nodes = 6 if kind == "constraints" else 5
        instances = []
        for i in range(6):
            edges = []
            for j in range(4 if nodes == 6 else 5):
                prefix = f"010C/{kind}/{i}/{j}/"
                order = sorted(range(nodes), key=lambda v:sha256((prefix+str(v)).encode()).digest())[:4]
                signs = sha256((prefix+"signs").encode()).digest()[0]
                edges.append([order,signs & 15,(signs >> 4) & 1])
            instances.append(edges)
        result[kind] = instances
    return result


def addresses(spec):
    compiled = {}
    work = Counter()
    for kind, boards in spec.items():
        n = 6 if kind == "constraints" else 5
        rows = []
        for board in boards:
            states = []
            for state in range(1 << n):
                entries = []
                for pins, signs, negate in board:
                    x = sum(((state >> v) & 1) << k for k,v in enumerate(pins)) ^ signs
                    entries.append((x,negate))
                    work["routing_and_signs"] += 5
                    work["installed_address_bits"] += 5
                states.append(entries)
            rows.append(states)
        compiled[kind] = rows
    return compiled,dict(work)


def profile(table, kind, boards, work):
    result = []
    for states in boards[kind]:
        def apply(edges):
            values = [((table >> x) & 1) ^ neg for x,neg in edges]
            work["predicate_and_sign"] += 2 * len(edges)
            if kind == "constraints":
                work["constraint_tests"] += len(edges)
                return int(all(values))
            work["state_packing"] += len(edges)
            return sum(y << j for j,y in enumerate(values))
        if kind == "constraints":
            result.append(sum(apply(edges) for edges in states))
        else:
            transitions = [apply(edges) for edges in states]
            result.append(sum(transitions[transitions[transitions[x]]] == x for x in range(32)))
            work["transition_and_equality"] += 32*4
    return result


def mode(mass, boards):
    answers, work = {}, Counter()
    for kind in KINDS:
        hist = Counter()
        for t,weight in mass.items():
            hist[tuple(profile(t,kind,boards,work))] += weight
            work["prior_mass_additions"] += 1
        answers[kind] = list(min(hist,key=lambda v:(-hist[v],v)))
    return answers,dict(work)
