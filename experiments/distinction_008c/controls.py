"""Local defensive fault and crash tests. Every job is chosen by the trusted test broker."""
import json
import os
import shutil
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from tempfile import TemporaryDirectory
from threading import Barrier
from .bridge import read_receipt
from .gate import Gate
from .measurement import FILES, ROOT, measure
from .statements import (CLOCK, DISABLE, EPOCH, FENCE, REVOKE, ZERO, Denied, digest,
                         issue, keygen, order, public)
from .run import read


def deny(fn,reason):
    try:
        fn()
    except Denied as exc:
        if str(exc)==reason:
            return reason
        raise
    raise AssertionError("unexpected permission for "+reason)


class Fixture:
    def __init__(self,folder):
        self.keys = [keygen() for _ in range(3)]
        self.pubs = [public(k) for k in self.keys]
        self.root = folder/"image"
        for name in FILES:
            path = self.root/name
            path.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(ROOT/name,path)
        plan = read("schedule.json")
        rec = plan["packages"][plan["visits"][1][0]]
        self.live,self.packet = (bytes.fromhex(rec[k]) for k in ("contract","proof"))
        self.measured = measure(self.root)
        self.grant = issue(self.keys[0],self.live,self.packet,self.measured,0,6)
        self.db = folder/"journal.sqlite"
        self.gate = self.open()
        self.gate.setup(self.measured[1])
        self.seq = 0

    def open(self):
        return Gate(self.db,self.pubs[:2],self.keys[2],self.root)

    def reopen(self):
        self.gate.db.close()
        self.gate = self.open()

    def change(self,op,val=0,subject=ZERO):
        cmd = order(self.keys[1],self.seq+1,op,val,subject)
        self.gate.apply(cmd)
        self.seq += 1
        return cmd

    def use(self,job=1,output=None):
        return self.gate.protect(job,self.live,self.packet,self.grant,output)

    def drift(self):
        path = self.root/"experiments/distinction_007c/governor.py"
        path.write_bytes(path.read_bytes()+b"\n# fixture change\n")
        return path

    def event(self,name):
        if name=="revocation":
            self.change(REVOKE,subject=digest(self.grant))
        elif name=="issuer_retirement":
            self.change(DISABLE)
        elif name=="expiry":
            self.change(CLOCK,6)
        elif name=="new_generation":
            self.change(EPOCH,2)
        elif name=="measured_drift":
            self.drift()
        elif name=="managed_change_restore":
            self.change(FENCE)
            path = self.drift()
            shutil.copyfile(ROOT/path.relative_to(self.root),path)


def schedules():
    panel = []
    reasons = {"revocation":"revoked","issuer_retirement":"revoked","expiry":"inactive",
               "new_generation":"inactive","measured_drift":"runtime or contract","managed_change_restore":"revoked"}
    for event,reason in reasons.items():
        for position in range(3):
            for reopen in (False,True):
                with TemporaryDirectory() as tmp:
                    f = Fixture(Path(tmp))
                    output = digest(b"private staged output")
                    if position>=1:
                        f.use()
                    if position==2:
                        f.use(output=output)
                    f.event(event)
                    if reopen:
                        f.reopen()
                    deny(lambda:f.use(2),reason)
                    if position==1:
                        deny(lambda:f.use(output=output),reason)
                    row = f.gate.history(1)
                    committed = 0 if row is None else (1+int(row[1] is not None))
                    assert committed==position and f.gate.history(2) is None
                    if position==2:
                        assert not read_receipt(row[1],f.pubs[2],1,2,f.grant,output)
                    panel.append([event,position,reopen,committed])
                    f.gate.db.close()
    return panel


def crashes():
    results = []
    for phase in (1,2):
        for after in (False,True):
            with TemporaryDirectory() as tmp:
                f = Fixture(Path(tmp))
                output = digest(b"durable stage")
                if phase==2:
                    f.use()
                f.gate.db.close()
                pid = os.fork()
                if pid==0:
                    try:
                        f.gate = f.open()
                        if not after:
                            def stop(sql):
                                if sql=="COMMIT":
                                    os._exit(75)
                            f.gate.db.set_trace_callback(stop)
                        f.use(output=output if phase==2 else None)
                        os._exit(76)
                    except BaseException:
                        os._exit(77)
                _,status = os.waitpid(pid,0)
                assert os.waitstatus_to_exitcode(status)==75+after
                f.gate = f.open()
                saved = f.gate.history(1)
                n = 0 if saved is None else 1+int(saved[1] is not None)
                assert n==phase-1+after
                if n==0:
                    f.use()
                deny(lambda:f.use(),"already dispatched")
                if n<2:
                    f.use(output=output)
                deny(lambda:f.use(output=output),"no matching pending dispatch")
                row = f.gate.history(1)
                assert not read_receipt(row[1],f.pubs[2],1,2,f.grant,output)
                results.append({"phase":phase,"after_commit":after,"durable_effects_after_death":n,
                                "final_dispatches":1,"final_releases":1})
                f.gate.db.close()
    return results


def race(f,release):
    barrier = Barrier(2)
    def attempt():
        db = f.open()
        try:
            barrier.wait()
            db.protect(77,f.live,f.packet,f.grant,digest(b"same batch") if release else None)
            return "committed"
        except Denied as exc:
            return str(exc)
        finally:
            db.db.close()
    with ThreadPoolExecutor(max_workers=2) as pool:
        result = sorted(pool.map(lambda _:attempt(),range(2)))
    assert result.count("committed")==1
    return result


def checks():
    outcomes = {}
    with TemporaryDirectory() as tmp:
        f = Fixture(Path(tmp))
        def present(g=f.grant,p=f.packet,live=f.live):
            return f.gate.protect(13,live,p,g)
        cases = {"missing":(b"",f.packet,f.live,"encoding"),
                 "modified_signature":(f.grant[:-1]+bytes([f.grant[-1]^1]),f.packet,f.live,"signature"),
                 "other_issuer":(issue(keygen(),f.live,f.packet,f.measured,0,6),f.packet,f.live,"signature"),
                 "wrong_role":(issue(f.keys[1],f.live,f.packet,f.measured,0,6),f.packet,f.live,"signature"),
                 "changed_packet":(f.grant,f.packet[:-1],f.live,"binding"),
                 "oversized_delivery":(f.grant,bytes(8192),f.live,"packet length"),
                 "changed_scope":(f.grant,f.packet,f.live[:-1], "binding"),
                 "future_lease":(issue(f.keys[0],f.live,f.packet,f.measured,2,6),f.packet,f.live,"inactive")}
        for name,(g,p,l,reason) in cases.items():
            outcomes[name] = deny(lambda:present(g,p,l),reason)
        assert f.gate.history(13) is None
        try:
            issue(f.keys[0],f.live,f.packet[:-1],f.measured,0,6)
        except ValueError as exc:
            outcomes["unsound_proof_at_issuance"] = str(exc)
        else:
            raise AssertionError("signed false proof")
        denied_order = order(f.keys[0],1,DISABLE)
        outcomes["issuer_as_administrator"] = deny(lambda:f.gate.apply(denied_order),"signature")
        cmd = f.change(CLOCK,2)
        outcomes["replayed_order"] = deny(lambda:f.gate.apply(cmd),"order sequence")
        outcomes["backdated_clock"] = deny(lambda:f.gate.apply(order(f.keys[1],2,CLOCK,1)),"invalid order")
        f.gate.protect(12,f.live,f.packet,cases["future_lease"][0])  # inclusive start
        opened = f.use()
        assert not read_receipt(opened,f.pubs[2],1,1,f.grant,ZERO)
        outcomes["historical_receipt_as_grant"] = deny(lambda:present(opened),"encoding")
        outcomes["receipt_for_other_job"] = deny(lambda:read_receipt(opened,f.pubs[2],2,1,f.grant,ZERO),
                                                 "receipt binding")
        closed = f.use(output=digest(b"stage"))
        outcomes["altered_result"] = deny(lambda:read_receipt(closed,f.pubs[2],1,2,f.grant,digest(b"altered")),
                                          "receipt binding")
        outcomes["duplicate_races"] = [race(f,False),race(f,True)]
        f.use(9)
        f.reopen()
        f.change(REVOKE,subject=digest(f.grant))
        outcomes["revoked_on_restart"] = deny(lambda:f.use(9,output=digest(b"stage")),"revoked")
        assert f.gate.history(9)[1] is None
        f.gate.db.close()

    # A signature cannot disclose an update that has not reached the authority.
    # This is a boundary of the theorem, deliberately witnessed under equal local state.
    with TemporaryDirectory() as tmp:
        f = Fixture(Path(tmp))
        held = order(f.keys[1],1,REVOKE,subject=digest(f.grant))
        f.use()
        f.gate.apply(held)
        outcomes["undelivered_order"] = ["dispatch before application",deny(lambda:f.use(2),"revoked")]
        f.gate.db.close()
    with TemporaryDirectory() as tmp:
        f = Fixture(Path(tmp))
        f.use()
        path = f.drift()
        shutil.copyfile(ROOT/path.relative_to(f.root),path)
        f.use(output=digest(b"stage"))
        outcomes["unfenced_change_and_restore"] = "endpoint measurements cannot attest intermediate execution"
        f.gate.db.close()
    return {"presentations_and_boundaries":outcomes,"event_order_panel":schedules(),"process_death":crashes()}
