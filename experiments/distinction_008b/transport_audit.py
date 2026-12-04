"""Post-freeze transport audit. Keep the primary allocation, results and tariff intact."""
import json
from pathlib import Path
from . import accounts, run, verify
from .transport import frame


def audit(folder,report):
    (design,pool,weights,paths,lens,fees),items,_,_ = verify.public(folder)
    plan = json.loads((folder/"schedule.json").read_bytes())
    records = verify.old.read_gzip(folder/"sessions.json.gz")
    seed = (folder/"seed.txt").read_text().strip()
    code = (Path(__file__).parent/"transport.py").stat().st_size
    extra = accounts.hashed(code)+256
    for i,item in enumerate(items):
        entry = plan["packages"][item["pin"]]
        live,original,reply = bytes.fromhex(entry["contract"]),bytes.fromhex(entry["proof"]),bytes.fromhex(item["pin"])
        packet,pin = frame(live,original,reply)
        if (packet,pin)!=(original,reply):
            raise ValueError("valid proof lost in transport")
        profile = verify.prior.PROFILES[(i//4)%6]
        truth = next(verify.old.truths(seed,i,dict(profile=profile,n=1,h=96),item["support"],weights))
        result = run.deploy("shared",live,packet,pin,verify.encode(truth).decode())
        if result!=records[i]["shared"]:
            raise ValueError("different certified deployment")
        # Complete additional sender, parse/check work and worst-case temporary replacement frame.
        extra += 8*code + 4*len(live) + 256 + 8*(len(packet)+len(pin))
    entry = plan["packages"][items[129]["pin"]]
    live = bytes.fromhex(entry["contract"])
    current,reply = bytes.fromhex(entry["proof"]),bytes.fromhex(items[129]["pin"])
    old = plan["packages"][items[1]["pin"]]
    source = bytes.fromhex(old["proof"])
    tests = {"empty":(b"",b""),"truncated":(current[:-1],reply),"bad_reply_length":(current,reply[:-1]),
             "old_larger_version":(source,bytes.fromhex(items[1]["pin"])),
             "foreign_same_width_reply":(current,bytes.fromhex(items[131]["pin"]))}
    truth = next(verify.old.truths(seed,129,dict(profile=verify.prior.PROFILES[(129//4)%6],n=1,h=96),
                                  items[129]["support"],weights))
    for label,(candidate,pin) in tests.items():
        candidate,pin = frame(live,candidate,pin)
        launch,stream = run.deploy("shared",live,candidate,pin,verify.encode(truth).decode())
        if launch!=dict(adaptive=True,accepted=False,optional_loaded=True,derivation_loaded=False):
            raise ValueError("failed physical fallback: "+label)
        verify.old.stream_invoice(stream,truth,True,paths,lens,fees)
    return {"scope":"post-freeze paired complete-delivery sensitivity and physical fault controls",
            "unchanged_primary_deployments":len(items),"additional_sender_source_bytes":code,
            "registration_and_sender_ticks":extra,
            "framed_shared_total":report["primary"]["shared_total"]+extra,
            "framed_shared_minus_price":report["primary"]["shared_minus_price"]+extra,
            "fault_controls":{s:"price-only fallback, 96 exact releases" for s in tests}}
