"""Post-freeze qualification sensitivity and physical, independently checked demonstrations."""
import json
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
from . import bridge, controls, qualified, verify
from .measurement import FILES,ROOT,measure
from .statements import ZERO,digest


def check():
    # Inventory a fresh worker/gate import including the optional adaptive backend.
    script = """
import json,sys
from pathlib import Path
from experiments.distinction_008c.qualified import QualifiedGate,Gate
from experiments.distinction_008c import bridge
from experiments.distinction_008b import host
from experiments.distinction_007d.adaptive import Adaptive
root=Path.cwd()
print(json.dumps(sorted(str(Path(m.__file__).relative_to(root)) for m in sys.modules.values()
                        if getattr(m,'__file__',None) and str(root)+'/' in m.__file__)))
"""
    loaded = json.loads(subprocess.check_output([sys.executable,"-c",script],cwd=ROOT))
    if set(loaded)-set(FILES)!=set(qualified.EXTRA):
        raise ValueError("unmeasured project import")
    with TemporaryDirectory() as name:
        folder = Path(name)
        f = controls.Fixture(folder)
        for dep in qualified.EXTRA:
            dst = f.root/dep
            dst.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/dep,dst)
        tag = qualified.commission(f.keys[1],f.pubs[0],f.pubs[2],f.measured[1],qualified.extension(f.root))
        gate = qualified.QualifiedGate(folder/"extended.db",f.pubs[:2],f.keys[2],f.root,tag)
        gate.setup(f.measured[1])
        targets = [43690]*96
        opened,closed,trace = bridge.serve(gate,7,f.live,f.packet,f.grant,targets)
        auditor = verify.OpenSSL(folder,[k.hex() for k in f.pubs])
        auditor.check("admin",tag.hex(),b"V8CX"+digest(b"".join(f.pubs))+f.measured[1]+qualified.extension(f.root))
        for phase,receipt in enumerate((opened,closed),1):
            expected = b"V8CR"+(7).to_bytes(4,"big")+bytes([phase,0,0,1])+bytes(4)+digest(f.grant)
            auditor.check("gate",receipt.hex(),expected+(ZERO if phase==1 else digest(verify.encode(trace))))
        _,_,_,paths,lens,fees = verify.prior.prior.public()
        verify.prior.old.stream_invoice(trace,targets,False,paths,lens,fees)
        refusals = []
        for dep in qualified.EXTRA[:-1]:
            path = f.root/dep
            good = path.read_bytes()
            path.write_bytes(good+b"\n# benign drift marker\n")
            # Inherited manifest is unchanged. The qualified gate measures inside its write transaction.
            assert measure(f.root)==f.measured
            controls.deny(lambda:gate.protect(8,f.live,f.packet,f.grant),"commissioned broker image")
            assert gate.history(8) is None
            refusals.append(dep)
            path.write_bytes(good)
        gate.db.close()
        f.gate.db.close()
    def hashed(n):
        return n+64*((n+72)//64)
    scan = sum(hashed((ROOT/dep).stat().st_size) for dep in qualified.EXTRA)
    scan += hashed(sum(33+len(dep.encode()) for dep in qualified.EXTRA))
    return {"projected_extra_measurement_ticks_for_779_checks":779*scan,
            "additional_measured_files":list(qualified.EXTRA),"detected_helper_changes":refusals,
            "clean_verified_task_results":96,"independently_verified_profile_and_receipts":3,
            "status":"post-freeze supplementary deployment; outside primary fleet denominator"}
