"""Release gate. Independent numerical implementations and bounded exclusion checks."""
from collections import Counter
from itertools import combinations, permutations

WIDTH = (9, 17, 13, 17)


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def independent_library():
    # Build every value from scratch; never consume the worker's serialized index.
    count = [i.bit_count() for i in range(64)]
    values = [[count], [], [], []]
    for index in range(729):
        digits = []
        number = index
        for _ in range(6):
            number, digit = divmod(number, 3)
            digits.append(digit)
        layer = [0]
        for _ in range(6):
            layer = [digits[2*s+b] for b in (0, 1) for s in layer]
        values[1].append(layer)
        weights = [v+1 for v in digits]
        sums = [sum(w for i,w in enumerate(weights) if x & (1 << i)) for x in range(64)]
        optimal = []
        for x, total in enumerate(sums):
            part = x
            best = total
            while part:
                best = min(best, max(sums[part], total-sums[part]))
                part = (part-1) & x
            optimal.append(best)
        values[3].append(optimal)
    edges = tuple(combinations(range(4), 2))
    reachable = []
    for x in range(64):
        groups = [{i} for i in range(4)]
        for j,(a,b) in enumerate(edges):
            if x & (1 << j):
                union = groups[a] | groups[b]
                for v in union:
                    groups[v] = union
        reachable.append(sum(1 << v for v in groups[0]))
    for wiring in permutations(range(6)):
        values[2].append([reachable[sum(1 << v for j,v in enumerate(wiring) if x & (1 << j))]
                          for x in range(64)])
    lib = []
    for f, family in enumerate(values):
        entries = []
        for vals in family:
            signatures = []
            for k in range((128, 8, 2, 20)[f]):
                if f <= 1:
                    bits = [bool((1 << v) & k) for v in vals]
                elif f == 2:
                    bits = [bool(v & 8) != bool(k) for v in vals]
                else:
                    bits = [(v <= k//2) != bool(k%2) for v in vals]
                signatures.append(sum(1 << i for i,b in enumerate(bits) if b))
            entries.append([vals,signatures])
        lib.append(entries)
    return lib


def consistent(values, rows, work):
    classes = {}
    for x,y in rows:
        work["representation_cells"] += 1
        key = (x.bit_count(), values[x])
        if classes.setdefault(key,y) != y:
            return False
    return True


def check(lib, rows, submission, cap, order):
    require(len(rows) == cap and [x for x,_ in rows] == list(order[:cap]), "coverage or order")
    require(all(type(x) is int and type(y) is int and y in (0,1) for x,y in rows), "row format")
    byrow = dict(rows)
    domain = sum(2**x for x in byrow)
    observed = sum(2**x for x,y in rows if y)
    s = submission
    work = Counter()
    choices = []
    surviving = set()
    require(len(s["families"]) == 4, "family scope")
    for f, entries in enumerate(lib):
        fits = 0
        cover = s["families"][f]["exclusion"]
        if cover is not None:
            require(type(cover) is list and len(set(cover)) == len(cover)
                    and all(type(x) is int and x in byrow for x in cover), "exclusion evidence")
            cover_mask = sum(2**x for x in cover)
        for m,(_, tables) in enumerate(entries):
            for r,table in enumerate(tables):
                difference = (table ^ observed) & domain
                work["signature_tests"] += 1
                if not difference:
                    fits += 1
                    choices.append((WIDTH[f], f, m, r))
                    surviving.add(table)
                if cover is not None:
                    work["cover_tests"] += 1
                    require(difference & cover_mask, "description survives exclusion")
        require(s["families"][f]["fits"] == fits and (cover is None) == bool(fits), "family fits")
    require(len(surviving) == s["distinct_fits"], "function count")
    program = list(min(choices)[1:]) if choices else None
    require(s["program"] == program and (program is None or all(type(i) is int for i in s["program"])),
            "illegal or unselected program")
    forecast = None
    if program is not None:
        f,m,r = program
        forecast = lib[f][m][1][r]
    require(s["forecast"] == forecast, "incorrect published prediction")
    weights = [set() for _ in range(7)]
    for x,y in rows:
        weights[x.bit_count()].add(y)
    loss = any(len(cell)>1 for cell in weights)
    witness = s["old_collision"]
    require(loss == (witness is not None), "missing or spurious diagnosis")
    if loss:
        a,b = witness
        require(a in byrow and b in byrow and a.bit_count() == b.bit_count() and byrow[a] != byrow[b],
                "false witness")
    expected_measurement = None
    if loss:
        if program is not None:
            expected_measurement = program[:2]
        else:
            for f in (2,3,1):
                for m,(vals,_) in enumerate(lib[f]):
                    if consistent(vals, rows, work):
                        expected_measurement = [f,m]
                        break
                if expected_measurement is not None:
                    break
    require(s["measurement"] == expected_measurement, "incorrect representation claim")
    if expected_measurement is not None:
        f,m = expected_measurement
        vals = lib[f][m][0]
        require(vals[a] != vals[b] and consistent(vals, rows, work), "insufficient measurement")
    ambiguity = s["ambiguity"]
    complete = cap == 64
    require(s["disposition"] == ("insufficient observations" if not complete else
            "portfolio excluded" if program is None else "proposed"), "release disposition")
    if complete:
        require(ambiguity is None and (forecast is None or forecast == observed), "complete certificate")
    else:
        require(type(ambiguity) is list and len(ambiguity)==3, "missing ambiguity")
        first,second,x = ambiguity
        require(all(type(n) is int and 0<=n<2**64 for n in (first,second))
                and x in range(64) and x not in byrow and first^second == 1<<x
                and (first^observed)&domain == 0, "invalid completion pair")
    work["coverage_rows"] = cap
    return dict(diagnosis=loss, qualified_representation=complete and expected_measurement is not None,
                exact_program=complete and program is not None, certified_repair=complete and loss and program is not None,
                withheld=not complete or program is None, work=dict(work))
