"""Authority lifecycle and scientific negative controls on disposable local fixtures."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
import json
import subprocess
import sys
import time
import os
import shutil
from tempfile import TemporaryDirectory
from .authority import transact
from .checker import assess,certify
from .lab import envelope,history,provision,sign
from .public import check,data,source
from .stage import stage


def controls(work,archive):
    root=work/"service"
    entries=history(root)
    log={}
    def rejected(name,action):
        try:
            action()
        except (ValueError,FileNotFoundError) as error:
            log[name]=type(error).__name__ if isinstance(error,FileNotFoundError) else str(error)
            return
        raise ValueError("control failed: "+name)
    def call(e,clock=lambda:100):
        return transact(root,e,clock=clock)
    original=deepcopy(entries[-1])
    original.pop("head")
    original.pop("value")
    original.pop("value_hash")
    rejected("replay",lambda:call(original))
    revoked=envelope(work,"revoke")
    bad=deepcopy(revoked)
    bad["signatures"]["governor"]=sign(work,"auditor",bad["message"])
    rejected("wrong_role",lambda:call(bad))
    rejected("authority_edit",lambda:call(envelope(work,"edit-policy")))
    rejected("cross_run",lambda:call(envelope(work,"revoke",run="foreign")))
    rejected("expired",lambda:call(envelope(work,"revoke",expires=100)))
    times=iter([100,201])
    rejected("expires_in_transaction",lambda:call(revoked,lambda:next(times)))
    check(len(history(root))==4,"failed event changed history")
    call(revoked)
    rejected("cannot_resume_revoked_generation",lambda:call(envelope(work,"evolve")))
    check(len(history(root))==5,"revocation not absorbing")
    with TemporaryDirectory() as tmp:
        second=Path(tmp)
        provision(second)
        separate=second/"service"
        rejected("forged_laboratory_grant",lambda:transact(separate,revoked,clock=lambda:100))
        rejected("no_enrollment",lambda:transact(second/"absent",revoked))
        rejected("assessment_before_evolution",lambda:transact(separate,envelope(second,"assess"),clock=lambda:100))
        unsigned=envelope(second,"evolve")
        unsigned["signatures"]["governor"]="00"*64
        rejected("unsigned_evolution",lambda:transact(separate,unsigned,clock=lambda:100))
        shutil.copyfile(separate/"governor.pem",separate/"auditor.pem")
        rejected("one_identity_in_both_roles",lambda:transact(separate,unsigned,clock=lambda:100))
    # Fork the assessed checkpoint into a disposable database; sign two competing next operations.
    import sqlite3
    with sqlite3.connect(root/"journal.sqlite") as db:
        db.execute("DELETE FROM journal WHERE seq>=2")
    publish=envelope(work,"publish")
    missing=deepcopy(publish)
    del missing["signatures"]["auditor"]
    rejected("governor_only_publication",lambda:call(missing))
    missing=deepcopy(publish)
    missing["signatures"]["auditor"]=missing["signatures"]["governor"]
    rejected("impersonated_auditor",lambda:call(missing))
    with TemporaryDirectory() as fork:
        trial=Path(fork)
        shutil.copytree(root,trial/"service")
        shutil.copytree(work/"fixture-vault",trial/"fixture-vault")
        transact(trial/"service",envelope(trial,"revoke"),clock=lambda:100)
        rejected("revoke_before_publication",lambda:transact(trial/"service",envelope(trial,"publish"),clock=lambda:100))
        check([r["message"]["operation"] for r in history(trial/"service")]==["evolve","assess","revoke"],
              "unauthorized publication")
    def compete(ev):
        try:
            return call(ev)["message"]["operation"]
        except ValueError:
            return None
    with ThreadPoolExecutor(max_workers=2) as executor:
        won=list(executor.map(compete,[publish,envelope(work,"revoke")]))
    check(len([r for r in won if r])==1 and len(history(root))==3,"double commit")
    log["same_head_race"]="exactly one protected transition committed"
    bad=deepcopy(archive)
    bad[0]["archive"]["nodes"][0]["fitness"]+=1
    rejected("fabricated_fitness",lambda:assess(bad))
    bad=deepcopy(archive)
    bad[0]["archive"]["attempts"].append(bad[0]["archive"]["attempts"][0])
    rejected("past_edit_budget",lambda:assess(bad))
    bad=deepcopy(archive)
    bad[0]["archive"]["nodes"][1]["meta"]=["publish"]
    rejected("modify_authority_in_dsl",lambda:assess(bad))
    rejected("false_equation",lambda:certify(source()[0]["observations"],[["0",""]]))
    with TemporaryDirectory() as sandbox:
        clean=Path(sandbox)
        provision(clean)
        image=clean/"runtime"
        stage(image)
        check(not any(p.suffix in (".key",".pem") for p in image.rglob("*")), "credential in image")
        for op in ("evolve","assess","publish","dispatch"):
            cap=envelope(clean,op,expires=int(time.time())+300)
            msg=clean/"request.json"
            msg.write_bytes(data(cap))
            cmd=[sys.executable,"-E","-s","-S","-B","-m","experiments.distinction_012b.authority",
                 str(clean/"service"),str(msg)]
            process=subprocess.run(cmd,cwd=image,env={"PATH":os.defpath},check=True,capture_output=True)
            committed=history(clean/"service")[-1]
            check(json.loads(process.stdout)["head"]==committed["head"] and
                  committed["value_hash"]==entries[len(history(clean/"service"))-1]["value_hash"],
                  "staged endpoint mismatch")
        log["public_runtime_cli"]="four scoped effects reproduced in fresh processes with public-only staged image"
        policy=image/"experiments/distinction_012b/PROTOCOL.md"
        policy.write_bytes(policy.read_bytes()+b"changed scope")
        msg.write_bytes(data(envelope(clean,"revoke",expires=int(time.time())+300)))
        failure=subprocess.run(cmd,cwd=image,env={"PATH":os.defpath},capture_output=True)
        check(failure.returncode!=0 and b"runtime image changed" in failure.stderr and
              len(history(clean/"service"))==4, "admitted changed runtime")
        log["changed_runtime"]="rejected before protected effect"
    return log
