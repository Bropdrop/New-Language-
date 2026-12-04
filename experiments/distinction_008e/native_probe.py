"""Probe the actual pinned counter authority. Run with its tests directory on sys.path."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory
from test_action_gate import GateFixture
from shirudo_adapter.action_gate import Gate, _action, verify_effect_receipt
from shirudo_adapter.model import AdapterError, digest


def run():
    with TemporaryDirectory() as tmp:
        f = GateFixture(Path(tmp))
        unsupported = {}
        for name in ("dispatch","publish"):
            try:
                _action({"name":name,"delta":1})
            except AdapterError as e:
                unsupported[name] = e.code
            else:
                raise AssertionError("native action grammar changed")
        _,action,req = f.operation()
        r = f.gate.execute(req)
        receipt = r["receipt"]
        verdict = verify_effect_receipt(receipt,f.identity["public_key"],expected_target=f.policy["target_id"],
            expected_gate_instance_id=f.gate.instance_id,expected_operation_id=req["operation_id"],
            expected_grant_id=req["grant"]["payload"]["grant_id"],expected_grant_sha256=digest(req["grant"]),
            expected_assessment_sha256=digest(req["assessment"]),expected_action_challenge=action)
        _,_,other = f.operation()
        f.gate.revoke_grant(other["grant"]["payload"]["grant_id"])
        try:
            f.gate.execute(other)
        except AdapterError as exc:
            assert exc.code=="GRANT_REVOKED"
        else:
            raise AssertionError("revocation ignored")
        reopened = Gate(f.state)
        reopened._clock = lambda:f.now
        historic = reopened.execute(req)
        assert historic["result"]=="ALREADY_COMMITTED" and historic["receipt"]==receipt
        assert f.oracle()==(1,1) and not verdict["current_authorization"]
        return dict(native_scope=receipt["payload"]["scope"],unsupported=unsupported,
                    durable_counter=1,verified_receipts=1,revoked_uncommitted_grant="denied",
                    identical_historical_receipt_on_reopen=True,attestation="upstream synthetic fixture")


if __name__=="__main__":
    print(json.dumps(run(),sort_keys=True))
