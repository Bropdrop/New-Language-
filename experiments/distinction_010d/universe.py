"""Exercise the submitted implementation across every truth table, against an independent classifier."""
from collections import Counter
from . import algebraic,enumerator,gate,learner
from .independent import classify,check


def run():
    index,_,scopes=enumerator.compile_index()
    check(sum(scopes[:4]),204856,"inherited literal census")
    counts=Counter()
    work=Counter()
    old=set()
    accept=refuse=0
    for t in range(65536):
        dim,mode=classify(t)
        check(index[t],dim+4*min(mode,2),"enumeration vs algebraic classification")
        if dim<=1 and mode<=1:
            old.add(t)
        ys={i:(t>>i)&1 for i in range(16)}
        diff=learner.translations(ys,work)
        cube=learner.witness_face(ys,3,work)
        d=learner.build(ys,diff,cube,work)
        pg=gate.certify(list(ys.items()),d,work)
        counts[f"{dim}/{('affine','product','poly','outside')[mode]}"]+=1
        if mode==3:
            check(pg,None,"outside-language activation")
            refuse+=1
        else:
            check(len(pg["sensors"]),dim,"wrong dimension")
            check(pg["mode"],("affine","product","poly")[mode],"wrong mode")
            algebraic.check(pg,t,work)
            accept+=1
    prefixes={t&511 for t in old}
    for prefix in range(512):
        ys={i:(prefix>>i)&1 for i in range(9)}
        nine=learner.provisional(ys,work)
        completion=gate.nine_check(list(ys.items()),nine,work)
        check(completion is not None,prefix in prefixes,"nine-answer classification")
        if completion is not None:
            check(completion in old,True,"incorrect inherited completion")
    return dict(whole_tables=65536,released=accept,withheld=refuse,inherited=len(old),literal_scopes=scopes,
                classes=dict(counts),compatible_nine_prefixes=len(prefixes),
                excluding_nine_prefixes=512-len(prefixes),research_work=dict(work))
