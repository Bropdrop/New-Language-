"""Population-only investigator. Public computations are reused by all three policies."""
from collections import Counter
from functools import lru_cache
from hashlib import sha256
from math import gcd
import json

from experiments.distinction_005a.investigator import combine, observe, witness_for
from experiments.distinction_005b.learner import CELL, MASK, bounded, reference, shift, word_ids


def anchors(batch):
    first, pairs = {}, []
    for i, (_, key) in enumerate(batch):
        a = first.setdefault(tuple(key), i)
        if a != i:
            pairs.append((a, i))
    return [pairs[j * (len(pairs) - 1) // 31] for j in range(32)]


def normalize(values):
    g = gcd(*values)
    if not g:
        return b""
    if next(v for v in values if v) < 0:
        g = -g
    return bytes(32 + v // g for v in values)


def planes(ids):
    counts = Counter(ids)
    return [sum(1 << k for k, v in counts.items() if (v >> bit) & 1)
            for bit in range(max(counts.values()).bit_length())]


def coverage(batch, labels, limit=1_500_000):
    pairs = anchors(batch)
    target = normalize([labels[a] - labels[b] for a,b in pairs])
    blocks = [[planes(word_ids(batch[i][0])) for i in pair] for pair in pairs]

    @lru_cache(maxsize=None)
    def project(sig):
        def total(masks):
            return sum((sig & m).bit_count() << i for i,m in enumerate(masks))
        return normalize([total(a) - total(b) for a,b in blocks])

    visited = 0
    records = []
    for table in [None, *range(16)]:
        layer = {(CELL, 0)}
        seen = set(layer)
        start = visited
        for _ in range(10):
            following = set()
            for sig, shifts in layer:
                new = [(sig ^ CELL, shifts)]
                if shifts < 6:
                    new.append((shift(sig), shifts + 1))
                if table is not None:
                    new.append((combine(sig, CELL, table, MASK), shifts))
                if visited + len(new) > limit:
                    return dict(status="coverage_exhausted",tables=records)
                visited += len(new)
                following.update(new)
            layer = following - seen
            seen.update(layer)
        functions = {sig for sig,_ in seen}
        directions = {project(sig) for sig in functions} - {b""}
        records.append(dict(table=table,directions=len(directions),
                            digest=sha256(b"".join(sorted(directions))).hexdigest(),
                            excluded=bool(target and target not in directions),
                            reachable_functions=len(functions),transitions=visited-start))
    return dict(status="covered",tables=records,pairs=pairs,projected_functions=project.cache_info().misses)


def nonlinear(sig):
    if sig & 1:
        return True
    for i in range(128):
        singleton_sum = sum((sig >> (1 << j)) & 1 for j in range(7) if i >> j & 1)
        if (sig >> i) & 1 != singleton_sum % 2:
            return True
    return False


def effective(entry):
    p = entry["expression"]
    t = p["operator_table"]
    if t in (None,0,6,10,12):
        return False
    for _,path in p["feature"]:
        sig = CELL
        for op in path:
            if op == "S":
                sig = shift(sig)
            elif op == "X":
                sig ^= CELL
            else:
                sig = combine(sig,CELL,t,MASK)
        if nonlinear(sig):
            return True
    return False


def select(base, extended, raised, witness, proof):
    if base:
        return "base40"
    if (witness and extended and proof["status"] == "covered" and proof["tables"][0]["excluded"]
            and effective(extended) and (raised is None or len(extended["wire"]) < len(raised["wire"]))):
        return "extended40"
    return "base256" if raised else "unresolved"


def investigate(diagnostic, calibration, ys, extra):
    samples, labels = diagnostic + calibration, ys + extra
    ref, fit = reference(samples,labels)
    base, base_work = bounded("base",samples,labels,ref)
    extended, ext_work = bounded("extended",samples,labels,ref)
    raised = base or (ref if ref and len(ref["wire"]) <= 256 else None)
    proof = coverage(diagnostic,ys)
    action = select(base,extended,raised,witness_for(diagnostic,ys),proof)
    return dict(base40=base,extended40=extended,base256=raised,reference=ref,action=action,
                coverage=proof,fit=fit,base_search=base_work,extended_search=ext_work)


def main():
    diagnostic, calibration = json.loads(input())
    if [len(diagnostic),len(calibration)] != [799,98]:
        raise ValueError("unexpected query schedule")
    ys = observe(dict(observe=[s for s,_ in diagnostic]))
    witness = witness_for(diagnostic,ys)
    extra = observe(dict(observe=[s for s,_ in calibration],witness=witness))
    print(json.dumps(investigate(diagnostic,calibration,ys,extra),sort_keys=True),flush=True)


if __name__ == "__main__":
    main()
