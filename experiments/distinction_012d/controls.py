"""Focused falsifications. Historical evidence and independently held-out domains are untouched."""
from copy import deepcopy
from pathlib import Path
from tempfile import TemporaryDirectory
from .audit import AuditDevice,audit_arm
from .handoff import prepare
from .market import Denied,Wallet,Services
from .reference import certify
from .roster import verify_roster
from .wire import read,need,digest


def controls(folder):
    cohort = read(folder,"cohort.json")
    memory = read(folder,"source.json")
    choices = read(folder,"selections.json")
    scores = read(folder,"assessment.json")
    parents = read(folder,"parents.json")
    result = {}

    def rejects(name,fn):
        try:
            fn()
        except ValueError as e:
            result[name] = str(e)
        else:
            raise AssertionError("accepted false evidence "+name)

    bad = deepcopy(cohort)
    bad["target"][0],bad["target"][1] = bad["target"][1],bad["target"][0]
    rejects("screened_or_reordered_roster",lambda:verify_roster(bad))

    i = 4
    d = AuditDevice(cohort["target"][i])
    q,r = divmod(memory["spent"],12)
    def check(arm,change):
        obj,opened = deepcopy(choices[i][arm]),deepcopy(scores[i][arm])
        change(obj,opened)
        audit_arm(d,parents[i],arm,q+int(i<r),memory["library"],obj,opened)

    rejects("changed_paired_solver",lambda:check("reset",lambda x,y:x.update(root="0"*64)))
    rejects("free_learning",lambda:check("carry",lambda x,y:x["bill"].pop("source_history")))
    rejects("free_independent_validation",lambda:check("carry",lambda x,y:x["bill"].update(certificates=0)))
    rejects("omitted_proposal",lambda:check("carry",lambda x,y:x["trials"].pop()))
    rejects("order_only_claims_batch",lambda:check("order_only",lambda x,y:x.update(trials=choices[i]["carry"]["trials"])))
    rejects("retrospective_champion",lambda:check("fixed_opt",lambda x,y:x.update(winner=[["0000",""]])))
    rejects("inflated_reserved_gain",lambda:check("carry",lambda x,y:y["stream"][0].update(material=True,gain=10**8)))
    rejects("missing_reserved_case",lambda:check("reset",lambda x,y:y["stream"].pop()))

    false_lhs = next(w for w in d.raw if len(w)==4 and d.raw[w]!=d.raw[""])
    rejects("false_constructor_equation",lambda:certify(d.raw,d.least,[(false_lhs,"")]))
    long_word = next(w for w,v in d.raw.items() if len(w)==5 and len(d.least[v])<5)
    rejects("expanded_rule_length",lambda:certify(d.raw,d.least,[(long_word,d.least[d.raw[long_word]])]))
    with TemporaryDirectory() as td:
        # The budget must be checked before construction, even for a harmless candidate.
        store = Path(td)
        svc = Services(d.rec["rows"],store)
        purse = Wallet(100)
        try:
            svc.certified(purse,[],[],None)
        except Denied:
            need(purse.spent==0 and not list(store.iterdir()),"unpaid catalogue written")
            result["insufficient_escrow"]="refused before build; no debit or object"
        else:
            raise AssertionError("unfunded service")
        manifest = prepare(store/"external")
        need(manifest["authority_status"]==manifest["family_status"]=="NOT_RUN","invented custody")
        need(all(digest((store/"external"/p).read_bytes())==h for p,h in manifest["files"].items()),"handoff")
        result["two_separate_public_handoffs"] = dict(files=len(manifest["files"]),authority=manifest["authority_policy"],
            independent_governance="NOT_RUN",independent_family_CEI="NOT_RUN")
    return result
