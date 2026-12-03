"""All admitted base sums are covered by a relaxation on exact within-K differences."""
from collections import Counter, defaultdict
from hashlib import sha256
from itertools import product
from math import gcd
import json

from experiments.distinction_005a.audit import full_key


def primitive(v):
    g = gcd(*v)
    if not g:
        return ()
    if next(x for x in v if x)<0:
        g = -g
    return tuple(x//g for x in v)


def differences(values,pairs):
    return tuple(values[a]-values[b] for a,b in pairs)


def geometry(batch):
    anchors,pairs = {},[]
    for i,(state,key) in enumerate(batch):
        if full_key(state)!=key:
            raise ValueError("invalid full key")
        j = anchors.setdefault(tuple(key),i)
        if i!=j:
            pairs.append((i,j))
    supports = defaultdict(list)
    for size in range(11):
        for steps in product("SX",repeat=size):
            if steps.count("S")<=6:
                mask = 1
                for op in steps:
                    mask = mask<<1 if op=="S" else mask^1
                supports[mask].append("".join(steps))
    # Independent direct seven-bit windows, low bit at the displayed left.
    hist = []
    for s,_ in batch:
        wrapped = s+s[:6]
        hist.append(Counter(int(wrapped[i:i+7][::-1],2) for i in range(len(s))))
    reps = {}
    jobs = []
    zero = 0
    for mask,paths in sorted(supports.items()):
        values = [sum(mass for word,mass in h.items() if (mask&word).bit_count()%2) for h in hist]
        direction = primitive(differences(values,pairs))
        shortest = min(paths,key=lambda s:(len(s),s))
        size = len(shortest)
        # kind, sign, gamma(unit weight), gamma(length+1), two bits per step.
        cost = 3+(2*(size+1).bit_length()-1)+2*size
        if direction:
            if direction not in reps or cost<reps[direction][0]:
                reps[direction] = (cost,shortest)
        else:
            zero += len(paths)
        jobs.append(dict(mask=mask,paths=len(paths),representative=shortest,term_bit_lower_bound=cost,
                         direction_hash=sha256(json.dumps(direction).encode()).hexdigest()))
    ordered = sorted(reps.items(),key=lambda item:(*item[1],item[0]))
    minimum = min(price for price,_ in reps.values())
    meta = dict(all_base_paths=sum(map(len,supports.values())),distinct_supports=len(supports),
                zero_contrast_paths=zero,nonzero_rational_directions=len(reps),reference_pairs=len(pairs),
                min_informative_term_bits=minimum,min_two_informative_expression_bits=5+2*minimum,
                supports=jobs)
    if meta["min_two_informative_expression_bits"]<=40:
        raise ValueError("one-direction relaxation insufficient at this budget")
    return pairs,ordered,meta


def certify(labels,pairs,ordered):
    y = differences(labels,pairs)
    if not any(y):
        return dict(status="inconclusive",reason="all within-key differences zero")
    ref = next(k for k,v in enumerate(y) if v)
    minors = []
    for vector,(_,path) in ordered:
        row = next((k for k in range(len(y)) if y[ref]*vector[k]!=y[k]*vector[ref]),None)
        if row is None:
            return dict(status="inconclusive",reason="one relaxed direction spans target",path=path)
        minors.append(dict(representative=path,rows=[ref,row],det=y[ref]*vector[row]-y[row]*vector[ref]))
    return dict(status="base_impossible_within_40_bits",checked_directions=len(minors),minors=minors)
