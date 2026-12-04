"""Preallocation reference-machine costing. The unit is a logical tariff tick."""
from collections import Counter

COMMON=("broker.py","family.py","panels.py","tariff.py","proof.py","verify.py","controls.py","replay.py")


def invoices(public, submissions, opened, sizes):
    result={}
    for arm in submissions[0]["forecasts"]:
        synthesizes=arm in ("learner","raw_matched","permuted")
        catalogues=arm in ("catalogue","source_free")
        cost=Counter(code_bytes=sum(sizes[n] for n in COMMON))
        if synthesizes or arm=="catalogue":
            cost["code_bytes"]+=sizes["learner.py"]
        if synthesizes:
            cost["grammar_construction"]=sum(public["grammar_classes"].values())
            cost["grammar_storage_bits"]=public["library_bits"]
            cost["certificate_census"]=16*public["grammar_classes"]["descriptions"]
        if catalogues:
            cost["prior_compilation"]=17*public["catalogue_descriptions"]
            cost["prior_storage_bits"]=public["catalogue_bits"]
        cost["public_panel_compilation"]=sum(public["board_work"].values())+6*2*5*4*32
        if arm=="source_free":
            cost["mode_construction"]=sum(public["mode_work"].values())
            cost["mode_installation_bits"]=6*2*7
        for sub,truth in zip(submissions[:16],opened[:16],strict=True):
            proposal=sub["forecasts"][arm]
            q=len(proposal["queries"])
            if synthesizes or arm=="catalogue":
                session=sub["catalogue" if arm=="catalogue" else "learner"]
                cost["selection"]=cost.get("selection",0)+sum(session["work"].values())
                if synthesizes:
                    cost["exclusion_validation"]+=public["functions"]*(q+4)
                    cost["witness_validation"]+=3*q
            cost["observations"]+=37*q
            cost["storage_bits"]+=proposal["installed_bits"]
            cost["execution"]+=sum(proposal["work"].values())
            if proposal["table"] is not None:
                cost["independent_source_gate"]+=16*(37+1)
            for kind,conditions in truth["target"].items():
                for ref in conditions.values():
                    # Direct checker units, per board, include wiring and local truth evaluation.
                    cost["independent_panel_check"]+=6*(64*4*6 if kind=="constraints" else 32*3*5*6)
                    cost["publication_bits"]+=6*7
                    if proposal["profile"] is None or proposal["profile"][kind]!=ref["profile"]:
                        cost["correction"]+=256
        result[arm]=dict(total=sum(cost.values()),items=dict(cost))
    return result
