"""Failures that could change an identifiability verdict or a paired estimate."""
from copy import deepcopy
from fractions import Fraction

from .audit import MAX_WORK, WORDS, Support, classify, packet, require, strict_json
from .counterexample import target
from .score import ARMS, digest, encoded, score


def run(layout_archive, allocation_raw, submission_raw, opening_raw):
    rejected=[]
    def reject(label, fn):
        try:
            fn()
        except ValueError:
            rejected.append(label)
        else:
            raise ValueError("accepted "+label)

    labels=[[w,target(w)] for w in WORDS]
    graph={"n":3,"edges":[[1,0,1],[0,1,2]]}
    support=Support(labels)
    full,_=classify(support,graph,enumerate_all=True)
    early,_=classify(support,graph)
    require(early["status"]=="certified_ambiguous" and not early["full_coverage"],"positive contrast requires no census")
    # Run exactly the work needed for the first compatible program. It yields a matrix but cannot certify it.
    from .audit import Meter, matrix
    meter=Meter(MAX_WORK)
    matrix(graph,next(support.programs()),meter)
    partial,_=classify(support,graph,sum(meter.counters.values()))
    require(partial["graph_programs_completed"]==partial["matrices_seen"]==1 and
            partial["status"]=="resource_exhausted" and "matrix" not in partial,"one candidate masqueraded as consensus")
    zero,_=classify(support,graph,0)
    require(zero["status"]=="resource_exhausted" and not zero["graph_programs_completed"],"zero budget")
    excluded,_=classify(Support(layout_archive[-1]["observations"]),graph)
    require(excluded["status"]=="source_class_excluded" and excluded["source_count_collision"],"unsupported source")
    count_only=Support(layout_archive[12]["observations"])
    require(count_only.witness is None and sum(count_only.by_arity)>0,"spurious source contradiction")
    reject("source row removed",lambda:Support(labels[:-1]))
    reject("private field in audit packet",lambda:packet(dict(graph=graph,observations=labels,truth=[]),0))
    reject("duplicate wire key",lambda:strict_json('{"n":3,"n":2}'))
    reject("Boolean masquerading as source bit",lambda:Support([[labels[0][0],True],*labels[1:]]))
    reject("graph edge out of range",lambda:classify(support,{"n":1,"edges":[[0,0,1]]}))

    a,s,o=map(strict_json,(allocation_raw,submission_raw,opening_raw))
    def rescore(alloc,subs,opened):
        aa=encoded(alloc)
        ss=encoded(dict(subs,allocation_sha256=digest(aa)))
        oo=encoded(dict(opened,allocation_sha256=digest(aa),submission_sha256=digest(ss)))
        return score(aa,ss,oo,digest(aa),digest(ss))
    reject("changed frozen submission",lambda:score(allocation_raw,submission_raw+b" ",opening_raw,
                                                    digest(allocation_raw),digest(submission_raw)))
    altered=deepcopy(s)
    altered["tasks"].pop()
    reject("omitted reserved task",lambda:rescore(a,altered,o))
    altered=deepcopy(s)
    del altered["tasks"][0]["arms"]["matched23"]
    reject("omitted matched permutation",lambda:rescore(a,altered,o))
    altered=deepcopy(o)
    altered["tasks"].reverse()
    reject("reordered truth",lambda:rescore(a,s,altered))
    altered=deepcopy(s)
    altered["tasks"][0]["arms"]["identity"]["matrix"][0]=0
    reject("false identity",lambda:rescore(a,altered,o))
    altered=deepcopy(s)
    altered["tasks"][0]["arms"]["learned"]={"status":"predicted","matrix":[True]}
    reject("malformed matrix",lambda:rescore(a,altered,o))

    from .origins import audit as check_origins
    from .development import public_packets
    alloc,subs=deepcopy(a),deepcopy(s)
    alloc["tasks"]=alloc["tasks"][:1]
    subs["tasks"]=subs["tasks"][:1]
    ah=digest(encoded(alloc))
    subs["allocation_sha256"]=ah
    pub=public_packets()
    def origins_for(small,limit):
        raw=encoded(small)
        return check_origins(encoded(alloc),raw,pub.__getitem__,ah,digest(raw),limit)
    require(origins_for(subs,0)["tasks"][0]["pending"]["learned"]=="independent verifier exhausted",
            "incomplete verification credited")
    subs["tasks"][0]["arms"]["matched23"]["matrix"][0]^=1
    reject("forged matched output under fresh hashes",lambda:origins_for(subs,MAX_WORK))

    # Arithmetic fixture only: one successful task in A, two failures in B.
    # A task-weighted mean would be 1/3; the required family-weighted mean is 1/2.
    alloc,subs,opened=map(deepcopy,(a,s,o))
    for item in (alloc,subs,opened):
        item["tasks"]=item["tasks"][:3]
    for i,(row,pred,truth) in enumerate(zip(alloc["tasks"],subs["tasks"],opened["tasks"])):
        row.update(family="A" if i==0 else "B",block=str(i),compatible=i!=2,n=None if i==2 else 1)
        truth["matrix"]=None if i==2 else [1]
        pred["arms"]={arm:{"status":"incompatible" if i==2 else "resource_exhausted"} for arm in ARMS}
        if i==0:
            pred["arms"]["learned"]={"status":"predicted","matrix":[1]}
    scorecard=rescore(alloc,subs,opened)
    require(scorecard["families"]["B"]["tasks"]==2 and
            Fraction(scorecard["family_weighted_effects"]["learned_minus_matched"])==Fraction(1,2) and
            Fraction(scorecard["family_weighted_effects"]["learned_minus_label_free"])==Fraction(1,2) and
            not scorecard["meets_minimum_cohort_shape"],"failure denominators or family weights")
    return dict(rejected=rejected,early_conflict=early,one_candidate_cutoff=partial,zero_work=zero,
                class_exclusion=excluded["status"],count_only_witness=count_only.witness,
                unequal_family_weights=scorecard["family_weighted_effects"],full_fixture_coverage=full["full_coverage"])
