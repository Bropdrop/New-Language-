"""Refute corrupted records using the same numerical predicates as the main audit."""
from copy import deepcopy
from . import verify as v, proof


def run(folder):
    subs=v.readfile(folder,"submissions.json")
    opened=v.readfile(folder,"opening.json")
    i=next(i for i,row in enumerate(opened) if row["kind"]=="nest")
    sub=subs[i]
    xs=v.words(0,4)
    k,p=opened[i]["kind"],opened[i]["perm"]
    labels=[v.truth(k,p,x) for x in xs]
    records={}
    def rejects(name,action):
        try:
            action()
        except ValueError as e:
            records[name]=str(e)
            return
        raise AssertionError("control accepted "+name)
    for name,key,value in [("fabricated witness","witness",[0,1]),("undercharged diagnosis","diagnostic_keys",0)]:
        corrupt=deepcopy(sub)
        corrupt["fit"][key]=value
        rejects(name,lambda:v.source_check(corrupt,xs,labels,v.census()))
    for name,key,value in [("truncated census","admissible",1),("invented uniqueness","compatible",0),
                          ("false repair","program",dict(rules=[],read=2,bits=5))]:
        corrupt=deepcopy(sub)
        corrupt["fit"]["rewrite"][key]=value
        rejects(name,lambda:v.source_check(corrupt,xs,labels,v.census()))
    wrong=deepcopy(sub)
    wrong["labels"][2]^=1
    rejects("changed observation",lambda:v.source_check(wrong,xs,labels,v.census()))
    rejects("unbounded rewrite",lambda:v.legal(dict(rules=[["0","00"]],bits=12,read=2)))
    rejects("unauthorized oracle",lambda:v.legal(dict(rules=[["oracle",""]],bits=8,read=2)))
    pg=deepcopy(sub["fit"]["rewrite"]["program"])
    pg["rules"].pop()
    if proof.certify(k,p,pg)["all_lengths"]:
        raise AssertionError("accepted missing bracket type")
    records["incomplete cancellation certificate"]="unresolved"
    pack=next(i for i,row in enumerate(opened) if row["kind"]=="packet")
    cert=proof.certify("packet",opened[pack]["perm"],subs[pack]["fit"]["rewrite"]["program"])
    if cert["primary"]=="irreducible overapproximation failed":
        if cert["irreducible_counterexamples"][1] is None:
            raise AssertionError("missing failed primary invariant")
        records["unreachable irreducible retained"]=cert["irreducible_counterexamples"][1]
    baseline=opened[i]["rewrite"]
    short=dict(baseline,cases=baseline["cases"]-1)
    rejects("missing reserved case",lambda:v.equal(short,baseline,"reserved coverage and outcomes"))
    return records
