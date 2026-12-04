"""Observation-only program and library induction. No allocator, evaluator, or private IDs."""
from collections import deque
from itertools import combinations
import json
import sys

TOKENS = tuple(range(10))


def column(j,width=3):
    return sum(((i>>j)&1)<<i for i in range(1<<width))


def step(z,op,lanes,mask):
    if op==0:
        return z^mask
    b = lanes[(op-1)%3]
    return (z&b,z|b,z^b)[(op-1)//3]


def apply(z,body,lanes,mask):
    for op in body:
        z = step(z,op,lanes,mask)
    return z


def signature(body):
    return apply(column(3,4),body,[column(j,4) for j in range(3)],65535)


def catalogue(lib=()):
    lanes = [column(j) for j in range(3)]
    paths = {lanes[0]:()}
    todo = deque(paths)
    edges = 0
    definitions = [(t,) for t in TOKENS]+list(lib)
    while todo:
        z = todo.popleft()
        for op,body in enumerate(definitions):
            nxt = apply(z,body,lanes,255)
            edges += 1
            if nxt not in paths:
                paths[nxt] = paths[z]+(op,)
                todo.append(nxt)
    return paths,edges


def program_bits(length):
    return 4*length+2*(length+1).bit_length()-1


def definition_bits(lib):
    return 2+sum(3+4*len(body) for body in lib)


def segment(p,lib):
    best = [0]+[len(p)+1]*len(p)
    for i in range(len(p)):
        best[i+1] = min(best[i+1],best[i]+1)
        for body in lib:
            if tuple(p[i:i+len(body)])==body:
                best[i+len(body)] = min(best[i+len(body)],best[i]+1)
    return best[-1]


def observed(bits):
    if len(bits)!=8 or any(type(b) is not int or b not in (0,1) for b in bits):
        raise ValueError("each task requires eight binary replies")
    return sum(b<<i for i,b in enumerate(bits))


def learn(replies):
    paths,edges = catalogue()
    programs = [paths[observed(bits)] for bits in replies]
    fragments = {p[i:i+k] for p in programs for k in range(2,6) for i in range(len(p)-k+1)}
    blocked = {signature((t,)) for t in TOKENS}|{signature(())}
    candidates = {}
    for p in sorted(fragments,key=lambda v:(len(v),v)):
        s = signature(p)
        if s not in blocked:
            candidates.setdefault(s,p)
    trials = 0
    winner = None
    choices = sorted(candidates.values())
    for n in range(3):
        for lib in combinations(choices,n):
            lengths = [segment(p,lib) for p in programs]
            bits = definition_bits(lib)+sum(program_bits(k) for k in lengths)
            entry = (bits,n,lib)
            if winner is None or entry<winner:
                winner = entry
            trials += 1
    cost,_,library = winner
    return dict(library=library,training_bits=cost, restart_bits=2+sum(program_bits(len(p)) for p in programs),
                source_programs=programs,search_edges=edges,distinct_fragments=len(fragments),
                admissible_definitions=len(choices),libraries_scored=trials)


def arms(first,final):
    swapped = (0,1,3,2,4,6,5,7,9,8)
    libs = dict(restart=[],wave1=first,wave2=final,
                sham=[tuple(swapped[t] for t in body) for body in final])
    for i in range(len(final)):
        libs["remove"+str(i)] = final[:i]+final[i+1:]
    return libs


def solve(libraries,replies):
    result = {}
    for name,lib in arms(*libraries).items():
        paths,edges = catalogue(lib)
        rows = []
        for bits in replies:
            p = paths.get(observed(bits))
            witness = next(([i,j] for i in range(8) for j in range(i+1,8)
                            if (i&1)==(j&1) and bits[i]!=bits[j]),None)
            rows.append(dict(program=p,witness=witness,status="outside_closure" if p is None else
                             "exact_at_cap" if len(p)<=3 else "requires_longer_program"))
        result[name] = dict(library=lib,edges=edges,closure=len(paths),tasks=rows)
    return result


if __name__=="__main__":
    request = json.load(sys.stdin)
    if request["phase"]=="train":
        response = learn(request["replies"])
    elif request["phase"]=="transfer":
        response = solve(request["libraries"],request["replies"])
    else:
        raise ValueError("unknown phase")
    print(json.dumps(response,sort_keys=True,separators=(",",":")))
