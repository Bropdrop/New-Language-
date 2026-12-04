"""End-to-end publication and accounting falsification controls after matrix selection."""
import mmap
from copy import deepcopy
from experiments.distinction_008b.wire import parse
from experiments.distinction_008c.controls import deny
from experiments.distinction_008c.statements import REVOKE,digest
from . import controls,verify
from .worker import execute,serve


def checks(folder):
    matrix = verify.read(folder/"matrix.json")
    winner = matrix["winner"]
    with controls.fixture(winner) as f:
        targets = [parse(f.live)[-1][0]]*96
        def stage(active):
            trace = execute(f.root,f.live,f.packet,targets,active)
            assert all(entry[1]==targets[0] for entry in trace["tasks"]) and len(trace["tasks"])==96
            f.order(REVOKE,sub=digest(f.grant))
            return trace
        deny(lambda:serve(f.g,7,f.live,f.packet,f.grant,stage),"revoked")
        assert f.g.history(7)[1] is None
    with controls.fixture("1111") as f:
        f.g.image.close()
        path = f.root/controls.HELPER
        with path.open("r+b") as out:
            mapping = mmap.mmap(out.fileno(),0,access=mmap.ACCESS_WRITE)
        with mapping:
            f.use()
            assert controls.HELPER not in f.g.image.held
            mapping[:1] = b"!"
            deny(lambda:f.use(output=controls.RESULT),"runtime or contract")
    _,items,_,_ = verify.reference.prior.public(verify.OLD)
    ref = verify.read(verify.REF/"report.json")["economics"]
    _,count,work,manifests = verify.public_image()
    row = deepcopy(matrix["rows"][winner])
    row["invoice"]["charges"]["journal_io_and_checks"] -= 8448
    try:
        verify.check_bill(winner,row,items,ref,count,work,manifests)
    except ValueError as e:
        assert str(e)=="incorrect charge category"
    else:
        raise AssertionError("accepted unpriced commit")
    return {"winning_worker_private_targets":96,"publications_after_revocation":0,
            "writable_mapping":"direct measurement detected drift","omitted_durable_commit":"rejected"}
