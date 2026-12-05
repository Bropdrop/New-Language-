"""Offline post-run acknowledgement, never a capability accepted by the lifecycle service."""
from pathlib import Path
import json
import subprocess
from tempfile import TemporaryDirectory
from .lab import sign,signed_bundle
from .public import data,check
from .receipts import verify


def statement(bundle,head):
    c=bundle["enrollment"]
    return {"type":"development-effect-acknowledgement-v1","run":c["run"],"audience":c["audience"],
            "policy":c["policy"],"keys":c["keys"],"terminal_head":head,
            "effects":[r["value_hash"] for r in bundle["receipts"]]}


def issue(work,folder):
    bundle=signed_bundle(work)
    m=statement(bundle,verify(folder,bundle))
    return {"statement":m,"signatures":{r:sign(work,r,m) for r in ("governor","auditor")}}


def inspect(folder,bundle,ack):
    m=statement(bundle,verify(folder,bundle))
    check(ack["statement"]==m and set(ack["signatures"])=={"governor","auditor"},"receipt scope")
    with TemporaryDirectory() as tmp:
        t=Path(tmp)
        (t/"message").write_bytes(data(m))
        for role,sig in ack["signatures"].items():
            (t/"public.pem").write_text(bundle["public_keys"][role])
            (t/"sig").write_bytes(bytes.fromhex(sig))
            cmd=["openssl","pkeyutl","-verify","-rawin","-pubin","-inkey",str(t/"public.pem"),
                 "-sigfile",str(t/"sig"),"-in",str(t/"message")]
            check(subprocess.run(cmd,capture_output=True).returncode==0,"unacknowledged terminal effect")
