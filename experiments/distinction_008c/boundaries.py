"""Fault boundaries of the real broker and isolated backend. No external services."""
import json
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest.mock import patch
from experiments.distinction_008b.wire import PROOF,parse
from . import bridge,controls,verify
from .statements import REVOKE,ZERO,digest,issue


def kill_waiting_worker(mode,live,packet,pin,line):
    with subprocess.Popen([sys.executable,"-m","experiments.distinction_008b.host",mode],
                          stdin=subprocess.PIPE,stdout=subprocess.PIPE) as worker:
        worker.stdin.write(len(live).to_bytes(2,"big")+live+pin+packet)
        worker.stdin.flush()
        launch = json.loads(worker.stdout.readline())
        assert launch["accepted"] and not launch["adaptive"]
        worker.kill()
        output,_ = worker.communicate()
        assert worker.returncode<0 and not output
    raise InterruptedError("worker interrupted before receiving targets")


def check():
    with TemporaryDirectory() as tmp:
        f = controls.Fixture(Path(tmp))
        targets = [parse(f.live)[-1][0]]*96
        alternate = issue(f.keys[0],f.live,f.packet,f.measured,0,5)
        def serve(job):
            return bridge.serve(f.gate,job,f.live,f.packet,f.grant,targets)

        with patch.object(bridge,"deploy",kill_waiting_worker):
            try:
                serve(42)
            except InterruptedError:
                pass
            else:
                raise AssertionError("interrupted backend published")
        f.reopen()
        assert f.gate.history(42)[1] is None
        controls.deny(lambda:serve(42),"already dispatched")
        original = bridge.deploy
        def retire_after_private_work(*args):
            result = original(*args)
            assert len(result[1]["tasks"])==96
            f.change(REVOKE,subject=digest(f.grant))
            return result
        with patch.object(bridge,"deploy",retire_after_private_work):
            controls.deny(lambda:serve(43),"revoked")
        assert f.gate.history(43)[1] is None
        f.gate.protect(44,f.live,f.packet,alternate)
        # A packet with correct shape and plausible altered economic claim still fails issuance.
        tag,key,upper = PROOF.unpack_from(f.packet)
        wrong = PROOF.pack(tag,key,upper+1)+f.packet[PROOF.size:]
        try:
            issue(f.keys[0],f.live,wrong,f.measured,0,6)
        except ValueError as e:
            assert str(e)=="false economic bound"
        else:
            raise AssertionError("signed false arithmetic")
        opened = f.gate.history(42)[0]
        damaged = opened[:-1]+bytes([opened[-1]^1])
        independent = verify.OpenSSL(Path(tmp),[v.hex() for v in f.pubs])
        try:
            independent.check("gate",damaged.hex(),opened[:-64])
        except ValueError as e:
            assert str(e)=="independent signature check"
        else:
            raise AssertionError("altered original signature")
        f.gate.db.close()
    return {"worker_killed_at_ready":{"dispatch":1,"published":0,"new_targets":0},
            "revoked_after_private_result":{"dispatch":1,"staged_targets":96,"published":0},
            "duplicate_worker_restart":"denied","other_unrevoked_grant":"accepted",
            "false_economic_amount":"refused issuance","damaged_receipt_signature":"independently rejected"}
