"""Exercise the authority, consumer, broker, and arithmetic on actual frozen packets."""
import json
import subprocess
import sys
from copy import deepcopy
from . import authority, verify
from .edge import dispatch
from .registry import Registry
from .wire import PROOF, contract, parse, sha256


def rejects(expected,fn):
    try:
        fn()
    except ValueError as err:
        if str(err)==expected:
            return str(err)
        raise
    raise AssertionError("accepted invalid control: "+expected)


def invoice(report,records,shutdown):
    for side,label in enumerate(("shared","uncached")):
        removed = [rec["retired"][side] for rec in records]+[shutdown[side]]
        ticks = sum(576*count+size for count,size in removed)
        result = report[label+"_lifecycle"]
        verify.require(result["ticks"]["invalidation"]==ticks,"missing invalidation charge")
        verify.require(result["evicted"]==sum(n for n,_ in removed)==result["issued"],"lost certificate")
        verify.require(result["total"]==sum(result["ticks"].values()),"incomplete invoice")
    reported = report["primary"]
    actual = report["shared_lifecycle"]["total"]-report["counts"]["backend_savings"]
    verify.require(reported["shared_minus_price"]==reported["shared_total"]-reported["price_total"]==actual,
                   "false economic result")


def checks(folder,report):
    plan = json.loads((folder/"schedule.json").read_bytes())
    records = verify.old.read_gzip(folder/"sessions.json.gz")
    shutdown = json.loads((folder/"shutdown.json").read_bytes())
    def bytes_at(i):
        pin = plan["visits"][i][0]
        entry = plan["packages"][pin]
        return bytes.fromhex(entry["contract"]),bytes.fromhex(entry["proof"]),bytes.fromhex(pin)
    live,pkt,pin = bytes_at(1)
    epoch,n,h,price,locked,image,support = parse(live)
    reg = Registry(image)
    reg.advance(epoch)
    reg.publish(live,pkt)
    assert reg.resolve(live)==(pkt,pin) and dispatch(live,pkt,pin)==(False,True)
    key = sha256(live).digest()
    magic,_,upper = PROOF.unpack_from(pkt)
    fake = PROOF.pack(magic,key,upper+1)+pkt[PROOF.size:]
    bad = {}
    bad["authority_false_arithmetic"] = rejects("false economic bound",lambda:authority.validate(live,fake))
    bad["authority_false_row"] = rejects("false depth proof",lambda:authority.validate(live,pkt[:-1]+bytes([pkt[-1]^1])))
    _,pool,weights,paths,lengths,fees = verify.prior.public()
    def minima(t):
        row = lengths[t]
        return tuple(j for j,v in enumerate(row) if v==min(row))
    other = next(t for t in pool if minima(t)!=minima(support[0]))
    pair = sorted((other,support[0]))
    unsupported = contract(epoch,True,price,pair,image)
    correct_depths = bytes(v for t in pair for v in lengths[t])
    false_lemma = PROOF.pack(magic,sha256(unsupported).digest(),upper)+correct_depths
    bad["true_depths_but_different_minima"] = rejects("different minimizing trees",
                                                      lambda:reg.publish(unsupported,false_lemma))
    for name,descriptor,packet,reply in (
        ("changed_packet",live,fake,pin),("no_registry",live,pkt,b""),
        ("another_scope",live,pkt,bytes_at(3)[2]),("old_version_at_new_broker",bytes_at(129)[0],pkt,pin),
        ("changed_support",contract(epoch,locked,price,support[:-1],image),pkt,pin),
        ("changed_image",contract(epoch,locked,price,support,bytes(32)),pkt,pin),
        ("changed_tariff",contract(epoch,locked,128,support,image),pkt,pin)):
        fallback = parse(descriptor)[3]==8192
        assert dispatch(descriptor,packet,reply)==(fallback,False),name
        bad[name] = "price-only fallback"
    old_entry = reg.advance(2)
    assert old_entry==[1,len(live)+len(pkt)+64] and reg.resolve(live)==(b"",b"")
    bad["old_publication"] = rejects("inactive contract",lambda:reg.publish(live,pkt))
    bad["version_rollback"] = rejects("generation rollback",lambda:reg.advance(epoch))
    new,packet,_ = bytes_at(129)
    reg.publish(new,packet)
    bad["duplicate_publication"] = rejects("duplicate publication",lambda:reg.publish(new,packet))

    # Mail a real proof on the binary wire, denying all derivation/qualification imports.
    script = """
import builtins
real=builtins.__import__
def guard(name,*args,**kwargs):
    if name.endswith(('.authority','.issuer','.registry','.permit','.bounds','.adaptive')) or name in ('issuer','authority','registry'):
        raise AssertionError('unnecessary deployment import')
    return real(name,*args,**kwargs)
builtins.__import__=guard
from experiments.distinction_008b.host import main
main()
"""
    def receive(t):
        return subprocess.run([sys.executable,"-c",script,"shared"],capture_output=True,
                              input=len(live).to_bytes(2,"big")+live+pin+pkt+verify.encode([t]*96))
    accepted = receive(support[0])
    assert accepted.returncode==0,accepted.stderr
    header,stream = map(json.loads,accepted.stdout.splitlines())
    assert header["accepted"] and not header["optional_loaded"] and len(stream["tasks"])==96
    failed = receive(next(t for t in range(65536) if t not in support))
    assert failed.returncode and len(failed.stdout.splitlines())==1 and b"broker scope violation" in failed.stderr
    bad["outside_program"] = "rejected before release"
    seed = (folder/"seed.txt").read_text().strip()
    truth = next(verify.old.truths(seed,1,dict(profile="stable",n=1,h=96),list(support),weights))
    wrong = deepcopy(records[1]["shared"][1])
    wrong["tasks"][0][1] ^= 1
    bad["fabricated_release"] = rejects("incorrect release",lambda:verify.old.stream_invoice(wrong,truth,False,paths,lengths,fees))
    invoice(report,records,shutdown)
    altered = deepcopy(report)
    altered["shared_lifecycle"]["ticks"]["invalidation"] -= 576
    bad["missing_retirement"] = rejects("missing invalidation charge",lambda:invoice(altered,records,shutdown))
    altered = deepcopy(report)
    altered["primary"]["shared_minus_price"] -= 1
    bad["fabricated_saving"] = rejects("false economic result",lambda:invoice(altered,records,shutdown))
    return {"negative_controls":bad,"delivery_with_derivation_and_optional_imports_disabled":"96 exact releases",
            "ordinary_price_gross_savings":sum(report["groups"][k]["gross_savings"]
                                              for k in ("general/128","restricted/128"))}
