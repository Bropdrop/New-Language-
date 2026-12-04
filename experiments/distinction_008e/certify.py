"""Replay integrity challenges against one side of the comparison without calling either authority."""
import copy
from cryptography.exceptions import InvalidSignature
from . import verify as v


def controls(folder,wolf):
    auth = v.load_run(folder,"wolf")
    meter = v.read(folder/"wolf-meters.json")
    _,items,_,_ = v.prior.reference.prior.public(v.prior.OLD)
    plan = v.read(v.prior.OLD/"schedule.json")
    ref = v.read(v.prior.REF/"report.json")["economics"]
    traces = auth["physical_traces"]
    def corrupt(data,work,name):
        if name=="result_digest":
            wire = bytearray.fromhex(data["receipts"][0][1])
            wire[-65] ^= 1
            data["receipts"][0][1] = wire.hex()
        elif name=="missing_phase":
            data["receipts"][1].pop()
        elif name=="altered_final_checkpoint":
            data["head_signature"] = "00"*64
        elif name=="unpriced_state_hash":
            work["checkpoint"]["state_sha_ticks"] -= 1
    rejected=[]
    for name in ("result_digest","missing_phase","altered_final_checkpoint","unpriced_state_hash"):
        data,work=copy.deepcopy(auth),copy.deepcopy(meter)
        corrupt(data,work,name)
        try:
            v.wolf_check(data,work,items,plan,traces,ref,wolf)
        except (ValueError,InvalidSignature):
            rejected.append(name)
        else:
            raise AssertionError("accepted "+name)
    return rejected
