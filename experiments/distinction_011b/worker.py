"""Observation-only source worker. Executed in a directory with public interpreters only."""
import json
from itertools import combinations, product
from machine import accepts, bodies, fold
from catalogue import scalar


def fit(rows, mode):
    work = {"coverage":len(rows)}
    if [x for x,_,_ in rows] != list(range(64)):
        return {"status":"incomplete observations", "work":work}
    fibres = {}
    for _, mask, y in rows:
        if type(mask) != int or not 0 < mask < 16 or type(y) != int or y not in (0,1):
            raise ValueError("invalid observation")
        if fibres.setdefault(mask,y) != y:
            return {"status":"insufficient representation", "work":work}
    if mode == "raw_source":
        return {"status":"source cache", "cache":[fibres.get(i,0) for i in range(16)], "work":work}
    if mode == "prior":
        return {"status":"source-free", "macro":2, "work":{}}
    for polarity in (0,1):
        if all(y == (int(bool(mask&8))^polarity) for _,mask,y in rows):
            return {"status":"inherited sufficient","polarity":polarity,"work":work}
    pair = None
    for (a,ma,ya),(b,mb,yb) in combinations(rows,2):
        work["pair_tests"] = work.get("pair_tests",0)+1
        if a.bit_count()==b.bit_count() and (ma&8)==(mb&8) and ya!=yb:
            pair = [a,b]
            break
    if pair is None:
        return {"status":"missing joint collision","work":work}
    if mode not in ("catalogue","synthesize"):
        raise ValueError("unknown fit mode")
    chosen = alternate = None
    retained = None
    fits = 0
    masks = sorted(fibres)
    definitions = list(range(5)) if mode=="catalogue" else bodies()
    for definition in definitions:
        if mode == "catalogue":
            values = [scalar(definition,4,m) for m in masks]
            operations = 1
        else:
            values = [fold(definition,4,m) for m in masks]
            operations = 4 * (1 if definition[1]==-1 else 2) + 1
        work["scalar_ops"] = work.get("scalar_ops",0)+len(masks)*operations
        for rel,k in product(range(3),range(8)):
            head = [rel,k]
            work["head_tests"] = work.get("head_tests",0)+len(masks)
            if [int(accepts(head,v)) for v in values] != [fibres[m] for m in masks]:
                continue
            fits += 1
            program = {"definition":definition,"head":head}
            if chosen is None:
                chosen,retained = program,values
            elif mode=="synthesize" and alternate is None and values!=retained:
                if (chosen["definition"][1]==-1)==(definition[1]==-1):
                    alternate = program
    return {"status":"constructed" if chosen else "bounded exclusion", "witness":pair,
            "fibres":sorted(fibres.items()),"program":chosen,"alternate":alternate,
            "fitting_descriptions":fits,"work":work}


if __name__ == "__main__":
    packet = json.loads(input())
    print(json.dumps(fit(packet["rows"],packet["mode"])))
