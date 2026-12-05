"""Development-only signing fixture. The authority implementation has no signing operation."""
import argparse
import json
from pathlib import Path
import sqlite3
import subprocess
from tempfile import TemporaryDirectory
from .authority import ZERO,identity,transact
from .public import HERE,check,data,hashbytes

OPS=("evolve","assess","publish","dispatch")
EVIDENCE=HERE/"evidence"


def provision(work):
    vault=work/"fixture-vault"
    service=work/"service"
    vault.mkdir()
    service.mkdir()
    keys={}
    for role in ("governor","auditor"):
        path=vault/(role+".key")
        public=service/(role+".pem")
        subprocess.run(["openssl","genpkey","-algorithm","ED25519","-out",str(path)],check=True,capture_output=True)
        subprocess.run(["openssl","pkey","-in",str(path),"-pubout","-out",str(public)],check=True,capture_output=True)
        keys[role]=identity(public)
    conf=dict(run="012B-development-1",audience="offline-development",keys=keys,
              policy=hashbytes((HERE/"DESIGN.sha256").read_bytes()))
    (service/"enrollment.json").write_bytes(data(conf))


def sign(work,role,msg):
    with TemporaryDirectory() as tmp:
        path=Path(tmp)/"msg"
        path.write_bytes(data(msg))
        return subprocess.check_output(["openssl","pkeyutl","-sign","-rawin","-inkey",
                    str(work/"fixture-vault"/(role+".key")),"-in",str(path)]).hex()


def history(directory):
    dbfile=directory/"journal.sqlite"
    if not dbfile.exists():
        return []
    with sqlite3.connect(dbfile) as db:
        if not db.execute("SELECT 1 FROM sqlite_master WHERE name='journal'").fetchone():
            return []
        return [json.loads(x) for x, in db.execute("SELECT row FROM journal ORDER BY seq")]


def envelope(work,op,**changes):
    directory=work/"service"
    conf=json.loads((directory/"enrollment.json").read_bytes())
    entries=history(directory)
    msg={k:conf[k] for k in ("run","audience","policy")}
    msg.update(operation=op,sequence=len(entries),previous=entries[-1]["head"] if entries else ZERO,expires=200)
    msg.update(changes)
    roles=["governor","auditor"] if op=="publish" else ["governor"]
    return {"message":msg,"signatures":{r:sign(work,r,msg) for r in roles}}


def phase(work,op,out):
    event=transact(work/"service",envelope(work,op),clock=lambda:100)
    (out/(op+".json")).write_bytes(data(event["value"]))
    return event


def signed_bundle(work):
    service=work/"service"
    rows=history(service)
    return {"enrollment":json.loads((service/"enrollment.json").read_bytes()),
            "public_keys":{r:(service/(r+".pem")).read_text() for r in ("governor","auditor")},
            "receipts":[{k:v for k,v in row.items() if k!="value"} for row in rows]}


if __name__=="__main__":
    p=argparse.ArgumentParser(description="Offline development authority fixture only")
    p.add_argument("workspace",type=Path)
    p.add_argument("stage",choices=("freeze","finish"))
    args=p.parse_args()
    if args.stage=="freeze":
        provision(args.workspace)
        phase(args.workspace,"evolve",EVIDENCE)
    else:
        check((EVIDENCE/"evolve.json").read_bytes()==data(history(args.workspace/"service")[0]["value"]),
              "changed sealed archive")
        for operation in OPS[1:]:
            phase(args.workspace,operation,EVIDENCE)
        (EVIDENCE/"development-signatures.json").write_bytes(data(signed_bundle(args.workspace)))
