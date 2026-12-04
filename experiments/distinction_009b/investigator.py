"""Standalone investigator. Run with 'source' or 'graph', using JSON lines on stdin/stdout."""
from collections import Counter
from itertools import combinations, product
import json
import sys

LETTERS = "0123"
BASE = ("false", "true", "empty", "even")
READOUTS = ("direct", "transpose", "twice", "common_end", "common_start")


def words(alphabet, depth):
    return ["".join(p) for n in range(depth + 1) for p in product(alphabet, repeat=n)]


def price(clauses):
    return 2 + sum(2 + 3 * len(c) for c in clauses)


def language(clauses, depth, work):
    """Interpret the unrestricted clause positions, bounded by word length."""
    result = set()
    while True:
        expanded = set(result)
        for clause in clauses:
            current = {""}
            for token in clause:
                choices = result if token == "R" else (token,)
                work["word_concatenations"] += len(current) * len(choices)
                current = {p + q for p in current for q in choices if len(p) + len(q) <= depth}
            expanded.update(current)
        if result == expanded:
            return result
        result = expanded


def fit(labels, work, cap):
    syntax = words(LETTERS + "R", 3)
    nullable = labels[""] == 1
    usable = []
    for i, body in enumerate(syntax):
        projection = body.replace("R", "")
        # If R is nullable, the projection must be accepted. Literal-only bodies always derive themselves.
        if (nullable or "R" not in body) and labels.get(projection) == 0:
            continue
        usable.append(i)
    work["syntax_bodies"] = len(syntax)
    work["usable_bodies"] = len(usable)
    wanted = {w for w, y in labels.items() if y}
    # Generating in bit-cost and index order avoids storing the full program space.
    for cost in range(2, 36):
        for size in range(4):
            if not 2 + 2*size <= cost <= 2 + 11*size:
                continue
            # Costs of programs with different sizes <=3 never coincide (2 modulo 3 per clause),
            # except sizes 0 and 3; the empty program costs only 2 bits.
            for ix in combinations(usable, size):
                work["index_subsets_inspected"] += 1
                if nullable and (not ix or ix[0] != 0):
                    continue
                rules = [syntax[i] for i in ix]
                if price(rules) != cost:
                    continue
                if work["systems"] >= cap:
                    raise OverflowError("system budget")
                work["systems"] += 1
                if language(rules, 4, work) == wanted:
                    return rules
    return None


def counts(word):
    return tuple(word.count(c) for c in LETTERS)


def rectangle(rules, ask, work):
    accepted = language(rules, 8, work)
    groups = {}
    suffixes = words(LETTERS, 4)[-256:]
    for p in suffixes:
        group = groups.setdefault(counts(p), {})
        row = tuple(p+s in accepted for s in suffixes)
        work["predicted_rectangle_cells"] += len(row)
        if row in group:
            continue
        group[row] = p
        if len(group) != 4:
            continue
        rows = list(group)
        columns = []
        parts = 1
        for j in range(len(suffixes)):
            trial = columns + [j]
            new = len({tuple(r[k] for k in trial) for r in rows})
            if new > parts:
                columns, parts = trial, new
            if parts == 4:
                break
        prefixes = list(group.values())
        tails = [suffixes[j] for j in columns]
        values = [[ask(p+s) for s in tails] for p in prefixes]
        return dict(prefixes=prefixes, suffixes=tails, rows=values)
    return None


def source(ask, cap=700000):
    labels = {w: ask(w) for w in words(LETTERS, 4)}
    groups, witness = {}, None
    for w, y in labels.items():
        old, previous = groups.setdefault(counts(w), (w,y))
        if y != previous:
            witness = [old,w]
            break
    work = Counter()
    for name, predicate in zip(BASE, (lambda w: 0, lambda w: 1, lambda w: w=="", lambda w: len(w)%2==0)):
        if all(y == predicate(w) for w,y in labels.items()):
            return dict(status="base", base=name, witness=witness, work=dict(work))
    try:
        rules = fit(labels, work, cap)
    except OverflowError:
        return dict(status="exhausted", witness=witness, work=dict(work))
    if rules is None:
        return dict(status="excluded", witness=witness, work=dict(work))
    rect = rectangle(rules, ask, work) if witness else None
    return dict(status="submitted", clauses=rules, bits=price(rules), witness=witness,
                rectangle=rect, work=dict(work))


def compose(left, right, work):
    out = []
    for row in left:
        combined = 0
        while row:
            b = row & -row
            row ^= b
            combined |= right[b.bit_length()-1]
            work["row_unions"] += 1
        out.append(combined)
    return tuple(out)


def transpose(matrix):
    return tuple(sum(((r >> j) & 1) << i for i,r in enumerate(matrix)) for j in range(len(matrix)))


def relation(graph, rules, work):
    n = graph["n"]
    identity = tuple(1 << i for i in range(n))
    atoms = [[0]*n for _ in LETTERS]
    for a,i,j in graph["edges"]:
        atoms[a][i] |= 1 << j
    result = (0,)*n
    while True:
        work["fixed_point_rounds"] += 1
        new = list(result)
        for clause in rules:
            term = identity
            for c in clause:
                term = compose(term, result if c=="R" else atoms[int(c)], work)
            new = [x | y for x,y in zip(new,term)]
        if tuple(new) == result:
            return result
        result = tuple(new)


def graph_fit(graph, observations, memory):
    n = graph["n"]
    work = Counter()
    def fits(matrix):
        work["matrix_candidates"] += 1
        return all((matrix[i] >> j) & 1 == y for i,j,y in observations)
    for name, matrix in (("zero",(0,)*n), ("identity",tuple(1<<i for i in range(n))), ("full",((1<<n)-1,)*n)):
        if fits(matrix):
            return dict(readout=name, work=dict(work))
    if memory is not None:
        r = relation(graph, memory, work)
        t = transpose(r)
        for name in READOUTS:
            if name == "direct":
                out = r
            elif name == "transpose":
                out = t
            else:
                left,right = {"twice":(r,r), "common_end":(r,t), "common_start":(t,r)}[name]
                out = compose(left,right,work)
            if fits(out):
                return dict(readout=name, work=dict(work))
    return dict(readout=None, work=dict(work))


def emit(obj):
    print(json.dumps(obj,separators=(",",":")), flush=True)


if __name__ == "__main__":
    if sys.argv[1:] == ["source"]:
        def query(word):
            emit({"observe":word})
            return json.loads(input())
        emit({"submission":source(query)})
    elif sys.argv[1:] == ["graph"]:
        for line in sys.stdin:
            packet = json.loads(line)
            emit(graph_fit(**packet))
    else:
        raise SystemExit("choose source or graph")

