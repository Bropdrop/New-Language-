"""Standalone investigator. The only problem-specific input is a 24-bit response stream."""
from collections import Counter
from functools import lru_cache
import json
import sys


def digits(number, width):
    return format(number, f"0{width}b") if width else ""


def fit(labels):
    if type(labels) is not list or len(labels)!=24 or any(type(x) is not int or x not in (0,1) for x in labels):
        raise ValueError("expected 24 ordered binary responses")
    work=Counter()
    signatures=[tuple(labels[i:i+3]) for i in range(0,24,3)]
    work["response_cells"]=24
    library=list(dict.fromkeys(signatures))
    classes=[library.index(s) for s in signatures]
    work["class_comparisons"]=sum(i+1 for i in classes)
    collision=None
    for j in range(8):
        for i in range(j):
            work["source_pair_tests"]+=1
            if collision is None and i.bit_count()==j.bit_count() and classes[i]!=classes[j]:
                c=next(c for c in range(3) if signatures[i][c]!=signatures[j][c])
                collision=dict(objects=[i,j],context=c,values=[signatures[i][c],signatures[j][c]])
    distinctions=[]
    for j,s in enumerate(library):
        for i in range(j):
            c=next(c for c in range(3) if library[i][c]!=s[c])
            distinctions.append([classes.index(i),classes.index(j),c])
            work["distinguishing_bits"]+=c+1
    k=len(library)
    width=(k-1).bit_length()

    @lru_cache(None)
    def tree(objects,remaining):
        work["tree_subproblems"]+=1
        first=classes[objects[0]]
        work["homogeneity_cells"]+=len(objects)
        if all(classes[x]==first for x in objects):
            return "0"+digits(first,width),0
        options=[]
        for bit in remaining:
            work["tree_branches"]+=1
            work["split_cells"]+=len(objects)
            child=tuple(i for i in remaining if i!=bit)
            left,a=tree(tuple(x for x in objects if not (x>>bit)&1),child)
            right,b=tree(tuple(x for x in objects if (x>>bit)&1),child)
            options.append(("1"+digits(bit,2)+left+right,len(objects)+a+b))
        return min(options,key=lambda p:(len(p[0]),p[1],p[0]))

    body,steps=tree(tuple(range(8)),(0,1,2))
    prefix=digits(k-1,3)
    table=prefix+"0"+"".join(digits(c,width) for c in classes)
    wire,total=min([(prefix+"1"+body,steps),(table,8)],key=lambda p:(len(p[0]),p[1],p[0]))
    return dict(witness=collision,encoder=wire,classes=classes,readout=library,distinctions=distinctions,
                decisions_on_domain=total,work=dict(work))


if __name__=="__main__":
    print(json.dumps(fit(json.load(sys.stdin)),sort_keys=True,separators=(",",":")))
