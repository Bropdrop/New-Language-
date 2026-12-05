"""Authority-owned lifecycle. Only signed, closed operations can change the protected ledger."""
import argparse
import json
from pathlib import Path
import sqlite3
import subprocess
from tempfile import TemporaryDirectory
import time
from .checker import assess
from .evolve import evaluate,evolve
from .public import HERE,ROOT,check,data,goals,hashbytes,source

NEXT={"empty":"evolve","evolve":"assess","assess":"publish","publish":"dispatch"}
ZERO="0"*64


def verify_image(pin):
    manifest=(HERE/"DESIGN.sha256").read_bytes()
    check(hashbytes(manifest)==pin,"policy pin mismatch")
    for line in manifest.decode().splitlines():
        expected,name=line.split("  ",1)
        check(hashbytes((ROOT/name).read_bytes())==expected,"runtime image changed")


def verify_signature(key,signature,msg):
    # Key paths are enrolled by the service owner. The request supplies only signature bytes.
    with TemporaryDirectory() as tmp:
        body=Path(tmp)/"message"
        sig=Path(tmp)/"signature"
        body.write_bytes(data(msg))
        sig.write_bytes(bytes.fromhex(signature))
        result=subprocess.run(["openssl","pkeyutl","-verify","-rawin","-pubin","-inkey",str(key),
                               "-sigfile",str(sig),"-in",str(body)],capture_output=True)
        check(result.returncode==0,"invalid role signature")


def identity(key):
    der=subprocess.check_output(["openssl","pkey","-pubin","-in",str(key),"-outform","DER"])
    check(der.startswith(bytes.fromhex("302a300506032b6570032100")) and len(der)==44,"Ed25519 root required")
    return hashbytes(der)


def executable(archive,assessment,release):
    dispatch=[]
    for d,(item,s) in enumerate(zip(release,source())):
        if item is None:
            dispatch.append(None)
            continue
        line=archive[d]["archive"]
        node=line["nodes"][line["champion"]]
        check(item==node["rules"],"published policy mismatch")
        result=evaluate(s["observations"],s["discovery"]["proposals"],item,goals(s["observations"],"reserved",d))
        expected=assessment[d]["archive"]
        check(result["answers"]==expected["answers"] and result["fitness"]==expected["work"],"dispatch proof")
        dispatch.append(result["answers"])
    return dispatch


def effect(op,history):
    if op=="revoke":
        return {"revoked":True}
    if op=="evolve":
        return evolve()
    archive=history["evolve"]
    if op=="assess":
        result=assess(archive)
        for d,(arms,s) in enumerate(zip(result,source())):
            for arm,expected in arms.items():
                outcome=evaluate(s["observations"],s["discovery"]["proposals"],expected["winner"],
                                 goals(s["observations"],"reserved",d))
                check(outcome["answers"]==expected["answers"] and outcome["fitness"]==expected["work"],
                      "reserved execution mismatch")
        return result
    assessment=history["assess"]
    if op=="publish":
        return [a["archive"]["winner"] if a["archive"]["work"]<a["archive"]["baseline"] else None
                for a in assessment]
    check(op=="dispatch","unsupported effect")
    return executable(archive,assessment,history["publish"])


def transact(directory,envelope,clock=time.time):
    root=Path(directory)
    conf=json.loads((root/"enrollment.json").read_bytes())
    keys={role:root/(role+".pem") for role in ("governor","auditor")}
    ids={r:identity(k) for r,k in keys.items()}
    check(ids==conf["keys"] and ids["governor"]!=ids["auditor"],"trust root mismatch or same role")
    verify_image(conf["policy"])
    check(set(envelope)=={"message","signatures"},"invalid envelope")
    m=envelope["message"]
    check(set(m)=={"run","audience","policy","previous","sequence","operation","expires"} and
          all(m[k]==conf[k] for k in ("run","audience","policy")),"wrong scope")
    op=m["operation"]
    check(op in ("evolve","assess","publish","dispatch","revoke") and type(m["sequence"]) is int
          and type(m["expires"]) is int,"invalid capability")
    roles={"governor","auditor"} if op=="publish" else {"governor"}
    check(set(envelope["signatures"])==roles,"missing or extra approval")
    for role in sorted(roles):
        verify_signature(keys[role],envelope["signatures"][role],m)
    db=sqlite3.connect(root/"journal.sqlite",timeout=30)
    try:
        db.execute("BEGIN IMMEDIATE")
        db.execute("CREATE TABLE IF NOT EXISTS journal (seq INTEGER PRIMARY KEY, op TEXT, row BLOB)")
        history={}
        previous,phase,count=ZERO,"empty",0
        for seq,recorded,raw in db.execute("SELECT seq,op,row FROM journal ORDER BY seq"):
            row=json.loads(raw)
            prior=row["message"]
            check(seq==count and prior["previous"]==previous and prior["sequence"]==seq and
                  recorded==prior["operation"] and hashbytes(data(row["value"]))==row["value_hash"],
                  "damaged journal")
            check(all(prior[k]==conf[k] for k in ("run","audience","policy")) and phase!="revoke" and
                  (recorded=="revoke" or NEXT.get(phase)==recorded),"invalid historical transition")
            signers={"governor","auditor"} if recorded=="publish" else {"governor"}
            check(set(row["signatures"])==signers,"invalid historical authority")
            for role in signers:
                verify_signature(keys[role],row["signatures"][role],prior)
            previous=hashbytes(data([prior,row["value_hash"]]))
            check(previous==row["head"],"broken journal chain")
            count+=1
            phase=recorded
            history[phase]=row["value"]
        check(m["previous"]==previous and m["sequence"]==count,"stale checkpoint")
        check(phase!="revoke" and (op=="revoke" or NEXT.get(phase)==op),"forbidden phase")
        check(clock()<m["expires"],"expired capability")
        value=effect(op,history)
        vh=hashbytes(data(value))
        head=hashbytes(data([m,vh]))
        row=dict(**envelope,value=value,value_hash=vh,head=head)
        verify_image(conf["policy"])
        check(clock()<m["expires"],"expired before commit")
        db.execute("INSERT INTO journal VALUES (?,?,?)",(count,op,data(row)))
        db.commit()
        return row
    finally:
        db.close()


def main():
    p=argparse.ArgumentParser(description="Owner-operated protected lifecycle endpoint")
    p.add_argument("enrolled_directory",type=Path)
    p.add_argument("signed_envelope",type=Path)
    args=p.parse_args()
    row=transact(args.enrolled_directory,json.loads(args.signed_envelope.read_bytes()))
    print(json.dumps({k:row[k] for k in ("message","value_hash","head")}))


if __name__=="__main__":
    main()
