"""One-command reproduction with pinned upstream source trees and fresh authority identities."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory

from . import certify, verify

HERE = verify.HERE
ROOT = verify.ROOT
SECTOR = "5b0319e141dfc83b32a232399578096165b302af"
ACTION = "a951e1dc248111c73f83149759c3960d6ac9521f"
NATIVE_CASES = [
    "test_action_gate.AuthorityTests.test_separate_owner_grant_commits_one_effect_and_verifiable_past_receipt",
    "test_action_gate.TransactionTests.test_exact_retry_after_restart_expiry_and_revocation_returns_same_receipt",
    "test_action_gate.TransactionTests.test_revoke_racing_after_effect_transaction_waits_then_prevents_future_use",
    "test_authority_assurance.AuthorityAssuranceTests.test_lost_sqlite_commit_ack_recovers_without_contradictory_denial",
]


def checkout(path,sha):
    def git(*args):
        return subprocess.check_output(["git","-C",str(path),*args],text=True).strip()
    if git("rev-parse","HEAD")!=sha or git("status","--porcelain","--untracked-files=all"):
        raise ValueError("expected a clean pinned checkout: "+str(path))


def manifest():
    for name in ("baseline.sha256","DESIGN.sha256","SOURCE.sha256","EVIDENCE.sha256"):
        for line in (HERE/name).read_text().splitlines():
            expected,path = line.split("  ",1)
            if hashlib.sha256((ROOT/path).read_bytes()).hexdigest()!=expected:
                raise ValueError("altered file: "+path)


def python(args,include,cwd=ROOT,capture=False):
    env=dict(os.environ,PYTHONPATH=os.pathsep.join(map(str,include)),PYTHONDONTWRITEBYTECODE="1")
    return subprocess.run([sys.executable,*args],cwd=cwd,env=env,check=True,
                          stdout=subprocess.PIPE if capture else None).stdout


def native(wolf,action):
    python(["-m","unittest",*NATIVE_CASES],[action/"tests",action],cwd=action)
    python(["-m","unittest","test_finance_crash","test_history_crash"],[wolf],cwd=wolf)
    result = python([str(HERE/"native_probe.py")],[action,action/"tests"],capture=True)
    return dict(counter_probe=json.loads(result),action_gate_tests=4,sector_crash_tests=4,
                finance_postcommit_before_checkpoint="safe refusal to reopen; automatic availability lost",
                history_dual_store_postcommit="reopened with consumed challenge")


def fresh_wolf(folder,wolf):
    # The orchestration imports the old gate for the other arm. Make delegation impossible
    # while executing the Wolf arm. Its independently implemented profile must still work.
    script = """from pathlib import Path
from unittest.mock import patch
from experiments.distinction_008c.gate import Gate as C
from experiments.distinction_008d.gate import Gate as D
from experiments.distinction_008e.fleet import run
import sys
def forbidden(*args,**kw):
    raise AssertionError('delegation to VCE authority')
with patch.multiple(C,protect=forbidden,apply=forbidden), patch.multiple(D,protect=forbidden,apply=forbidden):
    run('wolf',Path(sys.argv[1]))"""
    python(["-c",script,str(folder)],[wolf])


def main(wolf,action):
    manifest()
    checkout(wolf,SECTOR)
    checkout(action,ACTION)
    archive = HERE/"evidence"
    expected = (archive/"report.json").read_bytes()
    if verify.prior.encode(verify.audit(archive,wolf))!=expected:
        raise ValueError("archived signed evidence mismatch")
    if native(wolf,action)!=verify.read(archive/"native.json"):
        raise ValueError("native probe mismatch")
    control = python(["-c","import json;from experiments.distinction_008e.controls import check;print(json.dumps(check()))"],
                     [wolf],capture=True)
    if json.loads(control)!=verify.read(archive/"controls.json"):
        raise ValueError("changed protected outcomes")
    with TemporaryDirectory() as tmp:
        folder=Path(tmp)
        python(["-m","experiments.distinction_008e.fleet","vce",str(folder)],[])
        fresh_wolf(folder,wolf)
        if verify.prior.encode(verify.audit(folder,wolf))!=expected:
            raise ValueError("fresh-key evidence or tariff mismatch")
        old = {k for a in ("vce","wolf") for k in verify.load_run(archive,a)["keys"]}
        new = {k for a in ("vce","wolf") for k in verify.load_run(folder,a)["keys"]}
        if len(old)!=6 or len(new)!=6 or old&new:
            raise ValueError("authority identities reused")
        if certify.controls(folder,wolf)!=verify.read(archive/"rejections.json"):
            raise ValueError("integrity challenge mismatch")
    print("008E passed native scope, dual authority effects, receipts, atomic recovery and fresh-key tariff replay.")


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("wolf",type=Path)
    parser.add_argument("action",type=Path)
    args=parser.parse_args()
    main(args.wolf.resolve(),args.action.resolve())
