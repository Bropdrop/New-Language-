"""Verify the archived *development* public keys, signatures, scope and payload chain."""
from pathlib import Path
import json
import subprocess
from tempfile import TemporaryDirectory
from .public import HERE,data,hashbytes,check


def verify(folder,bundle):
    conf=bundle["enrollment"]
    ops=("evolve","assess","publish","dispatch")
    check(conf["audience"]=="offline-development" and conf["run"]=="012B-development-1" and
          conf["policy"]==hashbytes((HERE/"DESIGN.sha256").read_bytes()),"development scope")
    check(len(bundle["receipts"])==4 and set(bundle["public_keys"])=={"auditor","governor"},"receipt roster")
    prior="0"*64
    with TemporaryDirectory() as tmp:
        temp=Path(tmp)
        for role,pem in bundle["public_keys"].items():
            (temp/role).write_text(pem)
            der=subprocess.check_output(["openssl","pkey","-pubin","-in",str(temp/role),"-outform","DER"])
            check(hashbytes(der)==conf["keys"][role],"public key fingerprint")
        check(len(set(conf["keys"].values()))==2,"identical roots")
        for i,(op,receipt) in enumerate(zip(ops,bundle["receipts"])):
            m=dict(run=conf["run"],policy=conf["policy"],audience=conf["audience"],
                   previous=prior,sequence=i,operation=op,expires=200)
            check(receipt["message"]==m,"signed checkpoint scope")
            roles={"auditor","governor"} if op=="publish" else {"governor"}
            check(set(receipt["signatures"])==roles,"incomplete approvals")
            (temp/"body").write_bytes(data(m))
            for role in roles:
                (temp/"sig").write_bytes(bytes.fromhex(receipt["signatures"][role]))
                cmd=["openssl","pkeyutl","-verify","-pubin","-inkey",str(temp/role),"-rawin",
                     "-in",str(temp/"body"),"-sigfile",str(temp/"sig")]
                check(subprocess.run(cmd,capture_output=True).returncode==0,"invalid archived signature")
            value=hashbytes((folder/(op+".json")).read_bytes())
            prior=hashbytes(data([m,value]))
            check(value==receipt["value_hash"] and prior==receipt["head"],"altered protected effect")
    return prior
