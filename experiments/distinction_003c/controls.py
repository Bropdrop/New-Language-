"""Refutations of incomplete certificates and counterexamples to relaxed assumptions."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
from verify import check_basis, check_example, direct_target, equal, measurements, rank


def run(d):
    certs = json.loads((d/"bases.json").read_text())["domains"]
    cert = certs[-1]
    contrasts = [p["delta"] for p in cert["basis"]]
    results = {}

    def reject(name, reason, fn):
        try:
            fn()
        except ValueError as exc:
            equal(str(exc),reason,name)
            results[name] = reason
        else:
            raise ValueError("control unexpectedly passed: "+name)

    bad = deepcopy(cert)
    bad["basis"].pop()
    bad.update(rank=2,endpoints=4,minor_columns=[0,1],signed_minor=-2)
    reject("independent_proper_subset","basis does not span domain",lambda:check_basis(bad,contrasts))
    bad = deepcopy(cert)
    bad["basis"][-1] = bad["basis"][0]
    reject("duplicate_pair","dependent basis",lambda:check_basis(bad,contrasts))
    bad = deepcopy(cert)
    bad["basis"][0]["a"]["F"][0] += 1
    reject("tampered_feature","false endpoint measurements",lambda:check_basis(bad,contrasts))
    bad = deepcopy(cert)
    bad["signed_minor"] *= -1
    reject("altered_minor","altered rank minor",lambda:check_basis(bad,contrasts))
    bad = deepcopy(certs[0])
    for side,s in (("a","110100"*2),("b","101100"*2)):
        r,f = measurements(s)
        bad["basis"][0][side] = dict(state=s,R2=list(r),F=list(f))
    a,b = (bad["basis"][0][side]["R2"] for side in ("a","b"))
    equal(a[:-1],b[:-1],"equal without f2")
    equal([a[-1],b[-1]],[0,-2],"f2 distinguishes fixture")
    reject("omit_f2","unequal full representation",lambda:check_basis(bad,[]))

    family = json.loads((d/"family.json").read_text())
    bad = deepcopy(family["example"])
    bad["populations"][0] += 1
    reject("false_endpoint_target","altered sample targets",
           lambda:check_example(family["global_states_per_table"],bad))

    pair = cert["basis"][0]
    a,b = [pair[side]["state"] for side in ("a","b")]
    ra,fa = measurements(a)
    rb,fb = measurements(b)
    equal((ra,fa[1:]),(rb,fb[1:]),"projected collision")
    table = 34816  # 11?1 product
    y = [direct_target(table,s) for s in (a,b)]
    equal(y,[fa[0],fb[0]],"true product populations")
    if y[0]==y[1]:
        raise ValueError("expected projected ambiguity")
    results["omit_first_feature"] = dict(states=[a,b],true_populations=y,table=table)
    def wrong(s):
        return measurements(s)[1][0]+len(s)-14
    equal([wrong(a),wrong(b)],y,"fits observed pair")
    equal([wrong("0"),direct_target(table,"0")],[-13,0],"wrong predictor")
    results["separating_feature_incorrect_predictor"] = dict(pair_predictions=y,state="0",prediction=-13,true=0)

    # 40960 reads 1?11. Its target is invisible to the entire rank-one 12-cell domain.
    table = 40960
    differences = [[direct_target(table,p["a"]["state"])-direct_target(table,p["b"]["state"])
                    for p in c["basis"]] for c in certs[:2]]
    equal(differences,[[0],[-2,0]],"outside domain witness")
    results["outside_length_12"] = dict(table=table,basis_differences_at_12_and_13=differences)

    f = (0,1,2)
    y = [x*(x-1)//2 for x in f]
    equal(y,[0,0,1],"nonlinear values")
    results["nonlinear_single_fibre"] = dict(F=f,Y=y,tested=[0,1],missed=[0,2])
    y = [[theta*x for x in (0,1)] for theta in (0,1)]
    equal(y,[[0,0],[0,1]],"fibre-dependent theta")
    results["fibre_specific_coefficients"] = dict(F_in_each_fibre=[0,1],Y=y,tested_fibre=0,missed_fibre=1)
    rows = [(0,0,0),(1,0,0),(0,1,0)]
    spans = [rank([rows[1]]),rank([rows[1],rows[2],(1,-1,0)])]
    equal(spans,[1,2],"including incidental pairs")
    results["incidental_contrasts"] = dict(queried_features=rows,selected_rank=1,observed_rank=2)
    equal(measurements("00")[0],measurements("000")[0],"length key fixture")
    equal([direct_target(65535,s) for s in ("00","000")],[2,3],"distinct lengths")
    results["length_key_required"] = dict(states=["00","000"],table=65535,targets=[2,3])

    stop = json.loads((d/"policy.json").read_text())["original_14_constructor"]
    equal([stop["exhausted"],stop["spent"]["priority_hashes"],stop["observations"]],
          ["priority_hashes",8192,0],"pre-coverage resource stop")
    results["exhausted_before_coverage"] = dict(spanning_rank=cert["rank"],observed_rank=0,
                                               terminal_reason="priority_hashes")
    return results


if __name__=="__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("evidence",type=Path)
    print(json.dumps(run(p.parse_args().evidence),indent=2))
