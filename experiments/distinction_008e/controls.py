"""Benign lifecycle and interrupted-commit tests on temporary, locally enrolled targets."""
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
import json
import os
from pathlib import Path
import sqlite3
from tempfile import TemporaryDirectory
from threading import Barrier, Event
from types import SimpleNamespace
from unittest.mock import patch

import alibi
from wolfalibi import history_authority
from experiments.distinction_008d import controls as prior
from . import broker
from .profile import Image, Store


def require(value, message):
    if not value:
        raise AssertionError(message)


def deny(fn, reason):
    try:
        fn()
    except ValueError as error:
        require(str(error)==reason, f"expected {reason}, got {error}")
    else:
        raise AssertionError("unexpected permission")


class Case:
    def __init__(self, root, store):
        self.root,self.directory = root,store
        self.issuer,self.admin,self.recorder = (alibi.Signer() for _ in range(3))
        self.approved = Image(root).measure()
        self.g = self.open(create=True)
        schedule = json.loads((prior.OLD/"schedule.json").read_bytes())
        row = schedule["packages"][schedule["visits"][1][0]]
        self.live,self.packet = (bytes.fromhex(row[k]) for k in ("contract","proof"))
        self.grant = broker.grant(self.issuer,self.live,self.packet,self.approved,0,6)
        self.seq = 0

    def open(self,create=False):
        return Store(self.directory,self.root,self.issuer.pub,self.admin.pub,self.recorder,self.approved[1],create=create)

    def use(self,job=1,output=None):
        return self.g.protect(job,self.live,self.packet,self.grant,output)

    def order(self,op,val=0,sub=broker.ZERO):
        self.seq += 1
        raw = broker.sign(self.admin,b"W8EA",broker.ORDER,self.seq,op,val,sub)
        self.g.apply(raw)
        return raw


@contextmanager
def fixture():
    with TemporaryDirectory() as tmp, TemporaryDirectory(dir="/dev/shm") as img:
        prior.copy_image(Path(img))
        yield Case(Path(img),Path(tmp))


def states():
    panel = []
    for name in prior.DENIED:
        for position in range(3):
            for reopen in (False,True):
                with fixture() as f:
                    if position>=1:
                        f.use()
                    if position==2:
                        f.use(output=prior.RESULT)
                    prior.Case.event(f,name)
                    if reopen:
                        f.g = f.open()
                    why = "OWNER_GRANT_REVOKED" if name=="revocation" else "AUTHORIZATION_OR_QUALIFICATION_UNVERIFIED"
                    deny(lambda:f.use(2),why)
                    if position==1:
                        deny(lambda:f.use(output=prior.RESULT),why)
                    n = sum(x is not None for x in f.g.history(1))
                    require(n==position and f.g.history(2)==(None,None),"incorrect durable effects")
                    panel.append([name,position,reopen,n])
    return panel


def crashes():
    results = []
    for phase in (1,2):
        for after in (False,True):
            with fixture() as f:
                if phase==2:
                    f.use()
                pid = os.fork()
                if pid==0:
                    try:
                        f.g = f.open()
                        class Cut(sqlite3.Connection):
                            def commit(self):
                                if after:
                                    super().commit()
                                os._exit(78)
                        def connect(*args,**kw):
                            return sqlite3.connect(*args,factory=Cut,**kw)
                        with patch.object(history_authority,"sqlite3",SimpleNamespace(connect=connect)):
                            f.use(output=prior.RESULT if phase==2 else None)
                    finally:
                        os._exit(79)
                require(os.waitstatus_to_exitcode(os.waitpid(pid,0)[1])==78,"missed real commit")
                f.g = f.open()
                n = sum(raw is not None for raw in f.g.history(1))
                require(n==phase-1+after,"recovered divergent state")
                if n==0:
                    f.use()
                if n<2:
                    f.use(output=prior.RESULT)
                deny(lambda:f.use(),"already dispatched")
                deny(lambda:f.use(output=prior.RESULT),"no pending dispatch")
                results.append(n)
    return results


def races():
    with fixture() as f:
        pairs = []
        for result in (None,prior.RESULT):
            barrier = Barrier(2)
            def race(_):
                barrier.wait()
                try:
                    f.use(output=result)
                except ValueError as exc:
                    return str(exc)
                return "committed"
            with ThreadPoolExecutor(2) as workers:
                observed = sorted(workers.map(race,range(2)))
            require(observed.count("committed")==1,"duplicate commit")
            pairs.append(observed)
        return pairs


def revocation_serialization(arm):
    """Hold the first transaction just before commit while the other client enters its transaction."""
    outcomes = []
    for revokes_first in (False,True):
        test = fixture() if arm=="wolf" else prior.fixture("1110")
        with test as f:
            f.use()
            hold,competing = Event(),Event()
            def act(revoke,first):
                g = f.open()
                method = "_transaction" if arm=="wolf" else "transaction"
                original = getattr(g,method)
                @contextmanager
                def ordered():
                    if not first:
                        require(hold.wait(8),"first transaction missing")
                        competing.set()
                    with original() as tx:
                        yield tx
                        if first:
                            hold.set()
                            require(competing.wait(8),"second transaction missing")
                setattr(g,method,ordered)
                try:
                    if revoke:
                        if arm=="wolf":
                            cmd = broker.sign(f.admin,b"W8EA",broker.ORDER,1,3,0,broker.digest(f.grant))
                        else:
                            cmd = prior.order(f.keys[1],1,3,0,broker.digest(f.grant))
                        g.apply(cmd)
                        return "revoked"
                    try:
                        g.protect(1,f.live,f.packet,f.grant,prior.RESULT)
                        return "published"
                    except ValueError as exc:
                        require(str(exc) in ("revoked","OWNER_GRANT_REVOKED"),"unexpected refusal")
                        return "denied"
                finally:
                    if arm=="vce":
                        g.close()
            # Open both clients before the hold; Wolf's constructor also authenticates a transaction.
            # A per-thread constructor is required by the VCE sqlite connection.
            ready = Barrier(2)
            original_open = f.open
            def opened():
                g = original_open()
                ready.wait(timeout=10)
                return g
            f.open = opened
            with ThreadPoolExecutor(2) as pool:
                pending = [pool.submit(act,revokes_first,True),pool.submit(act,not revokes_first,False)]
                result = [p.result(timeout=20) for p in pending]
            require(result==(["revoked","denied"] if revokes_first else ["published","revoked"]),"linearization order")
            require((f.g.history(1)[1] is None)==revokes_first,"durable publication")
            outcomes.append(result)
    return outcomes


def interrupted_revocation(arm):
    outcomes = []
    for after in (False,True):
        with (fixture() if arm=="wolf" else prior.fixture("1110")) as f:
            f.use()
            if arm=="vce":
                f.g.close()
            pid = os.fork()
            if pid==0:
                try:
                    f.g = f.open()
                    if arm=="vce":
                        if not after:
                            f.g.db.set_trace_callback(lambda sql:os._exit(81) if sql=="COMMIT" else None)
                        f.order(3,sub=broker.digest(f.grant))
                    else:
                        class Cut(sqlite3.Connection):
                            def commit(self):
                                if after:
                                    super().commit()
                                os._exit(81)
                        def connect(*args,**kw):
                            return sqlite3.connect(*args,factory=Cut,**kw)
                        with patch.object(history_authority,"sqlite3",SimpleNamespace(connect=connect)):
                            f.order(3,sub=broker.digest(f.grant))
                    os._exit(81)
                finally:
                    os._exit(82)
            require(os.waitstatus_to_exitcode(os.waitpid(pid,0)[1])==81,"missed revocation cut")
            f.g = f.open()
            if after:
                deny(lambda:f.use(output=prior.RESULT),"OWNER_GRANT_REVOKED" if arm=="wolf" else "revoked")
            else:
                f.use(output=prior.RESULT)
            require((f.g.history(1)[1] is None)==after,"effective revocation lost on restart")
            outcomes.append("denied" if after else "published")
    return outcomes

def check():
    vce = {"orderings":prior.schedules("1110"),"crashes":prior.crashes("1110"),"races":prior.race("1110"),
           "bindings":prior.special("1110")}
    with prior.fixture("1110") as f:
        from experiments.distinction_008b.wire import parse
        from experiments.distinction_008d import worker
        targets = [parse(f.live)[-1][0]]*96
        def revoke_after_stage(active):
            trace = worker.execute(f.root,f.live,f.packet,targets,active)
            require([r[1] for r in trace["tasks"]]==targets,"incomplete VCE private work")
            f.order(3,sub=broker.digest(f.grant))
            return trace
        deny(lambda:worker.serve(f.g,9,f.live,f.packet,f.grant,revoke_after_stage),"revoked")
        require(f.g.history(9)[1] is None,"revoked VCE publication")
        vce.update(private_results_then_revoked=96,publications_after_revocation=0)
    wolf = {"orderings":states(),"crashes":crashes(),"races":races()}
    require(wolf["orderings"]==vce["orderings"] and wolf["crashes"]==vce["crashes"],"different protected histories")
    with fixture() as f:
        wrong = broker.grant(alibi.Signer(),f.live,f.packet,f.approved,0,6)
        deny(lambda:f.g.protect(1,f.live,f.packet,wrong),"AUTHORIZATION_OR_QUALIFICATION_UNVERIFIED")
        deny(lambda:f.g.protect(1,f.live,f.packet[:-1],f.grant),"AUTHORIZATION_OR_QUALIFICATION_UNVERIFIED")
        deny(lambda:f.g.protect(1,f.live[:-1],f.packet,f.grant),"AUTHORIZATION_OR_QUALIFICATION_UNVERIFIED")
        deny(lambda:f.use(output=prior.RESULT),"no pending dispatch")
        cmd = f.order(1,1)
        deny(lambda:f.g.apply(cmd),"administrative sequence")
        opened = f.use()
        alternative = broker.grant(f.issuer,f.live,f.packet,f.approved,0,5)
        deny(lambda:f.g.protect(1,f.live,f.packet,alternative,prior.RESULT),"different grant")
        deny(lambda:broker.consume(f.g.public,opened,1,2,f.grant,prior.RESULT),"receipt binding")
        closed = f.use(output=prior.RESULT)
        deny(lambda:broker.consume(f.g.public,closed,1,2,f.grant,broker.ZERO),"receipt binding")
        f.order(3,sub=broker.digest(f.grant))
        require(f.open().history(1)==(opened,closed),"lost history after revocation")
        deny(lambda:f.use(2),"OWNER_GRANT_REVOKED")
        # A missing trusted head must never be silently reinitialized by a restart.
        f.g._head.unlink()
        try:
            f.open()
        except FileNotFoundError:
            wolf["missing_head"] = "refused reopen"
        else:
            raise AssertionError("missing head accepted")
    with fixture() as f:
        from experiments.distinction_008b.wire import parse
        targets = [parse(f.live)[-1][0]]*96
        def invalidate(trace):
            require([r[1] for r in trace["tasks"]]==targets,"incomplete private work")
            f.order(3,sub=broker.digest(f.grant))
        deny(lambda:broker.serve(f.g,9,f.live,f.packet,f.grant,targets,invalidate),"OWNER_GRANT_REVOKED")
        require(f.g.history(9)[1] is None,"revoked publication")
        wolf["private_results_then_revoked"] = 96
        wolf["publications_after_revocation"] = 0
    for arm,panel in (("vce",vce),("wolf",wolf)):
        panel["concurrent_publication_and_revocation"] = revocation_serialization(arm)
        panel["revocation_commit_crashes"] = interrupted_revocation(arm)
    return {"vce":vce,"wolf":wolf}
