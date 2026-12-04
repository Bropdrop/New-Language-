"""Controlled image changes, interleavings and journal failures on owned temporary fixtures."""
import os
from contextlib import contextmanager
from pathlib import Path
from tempfile import TemporaryDirectory
from experiments.distinction_008c import controls as old
from experiments.distinction_008c.statements import (CLOCK,DISABLE,EPOCH,FENCE,REVOKE,ZERO,Denied,
                                                     digest,issue,keygen,order,public)
from .gate import Gate
from .image import FILES,ROOT
from .run import OLD,PROFILES,copy_image
from .receipt import consume
import json

DENIED = {"revocation":"revoked","issuer_retirement":"revoked","expiry":"inactive",
          "new_generation":"inactive","measured_drift":"runtime or contract","managed_change_restore":"revoked"}
RESULT = digest(b"staged output")
HELPER = "experiments/distinction_008b/run.py"


class Case:
    def __init__(self,root,path,profile):
        self.root,self.path,self.profile = root,path,profile
        self.keys = [keygen() for _ in range(3)]
        self.pubs = [public(k) for k in self.keys]
        self.g = self.open()
        self.approved = self.g.image.measure()
        self.g.setup(self.approved[1])
        schedule = json.loads((OLD/"schedule.json").read_bytes())
        rec = schedule["packages"][schedule["visits"][1][0]]
        self.live,self.packet = (bytes.fromhex(rec[k]) for k in ("contract","proof"))
        self.grant = issue(self.keys[0],self.live,self.packet,self.approved,0,6)
        self.seq = 0

    def open(self):
        return Gate(self.path,self.pubs[:2],self.keys[2],self.root,self.profile)

    def reopen(self):
        self.g.close()
        self.g = self.open()

    def use(self,job=1,output=None):
        return self.g.protect(job,self.live,self.packet,self.grant,output)

    def order(self,op,val=0,sub=ZERO):
        self.seq += 1
        raw = order(self.keys[1],self.seq,op,val,sub)
        self.g.apply(raw)
        return raw

    def event(self,name):
        if name=="revocation":
            self.order(REVOKE,sub=digest(self.grant))
        elif name=="issuer_retirement":
            self.order(DISABLE)
        elif name=="expiry":
            self.order(CLOCK,6)
        elif name=="new_generation":
            self.order(EPOCH,2)
        elif name=="measured_drift":
            replace(self.root,b"# drift\n")
        elif name=="managed_change_restore":
            self.order(FENCE)
            original = (self.root/HELPER).read_bytes()
            replace(self.root,b"# change\n")
            replace(self.root,original)


def replace(root,raw):
    path = root/HELPER
    other = path.with_suffix(".staged")
    other.write_bytes(raw)
    os.replace(other,path)


@contextmanager
def fixture(profile,shm=True):
    with TemporaryDirectory(dir="/dev/shm" if shm else None) as tmp:
        root = Path(tmp)/"image"
        copy_image(root)
        case = Case(root,Path(tmp)/"authority.db",profile)
        try:
            yield case
        finally:
            case.g.close()


def schedules(profile):
    states = []
    for event,reason in DENIED.items():
        for pos in range(3):
            for reopen in (False,True):
                with fixture(profile) as f:
                    if pos>=1:
                        f.use()
                    if pos==2:
                        f.use(output=RESULT)
                    f.event(event)
                    if reopen:
                        f.reopen()
                    old.deny(lambda:f.use(2),reason)
                    if pos==1:
                        old.deny(lambda:f.use(output=RESULT),reason)
                    row = f.g.history(1)
                    count = 0 if row is None else 1+int(row[1] is not None)
                    assert count==pos and f.g.history(2) is None
                    states.append([event,pos,reopen,count])
    return states


def special(profile):
    with fixture(profile) as f:
        opened = f.use()
        assert not consume(opened,f.g.compact,f.pubs[2],1,1,f.grant)
        old.deny(lambda:consume(opened,f.g.compact,f.pubs[2],2,1,f.grant),"signature" if f.g.compact else "receipt binding")
        old.deny(lambda:f.g.protect(4,f.live,f.packet[:-1],f.grant),"binding")
        old.deny(lambda:f.g.protect(4,f.live[:-1],f.packet,f.grant),"binding")
        foreign = issue(keygen(),f.live,f.packet,f.approved,0,6)
        old.deny(lambda:f.g.protect(2,f.live,f.packet,foreign),"signature")
        old.deny(lambda:f.use(2,RESULT),"no matching pending dispatch")
        old.deny(lambda:f.use(),"already dispatched")
        cmd = f.order(CLOCK,1)
        old.deny(lambda:f.g.apply(cmd),"order sequence")
        closed = f.use(output=RESULT)
        old.deny(lambda:consume(closed,f.g.compact,f.pubs[2],1,2,f.grant,ZERO),
                 "signature" if f.g.compact else "receipt binding")
        f.reopen()
        row = f.g.history(1)
        assert not consume(row[1],False,f.pubs[2],1,2,f.grant,RESULT)
        old.deny(lambda:f.use(output=RESULT),"no matching pending dispatch")
        f.order(REVOKE,sub=digest(f.grant))
        f.reopen()
        old.deny(lambda:f.use(3),"revoked")
        if f.g.shared:
            # A live collocated tenant gets its own signed authority and independent job IDs.
            other = Case(f.root,f.path,profile)
            other.use()
            old.deny(lambda:other.g.protect(3,f.live,f.packet,f.grant),"signature")
            assert other.g.history(1)[1] is None and f.g.history(1)[1] is not None
            other.g.close()
        else:
            other = Gate(f.path,[public(keygen()),public(keygen())],keygen(),f.root,profile)
            old.deny(other.state,"trust roots")
            other.close()
    with fixture(profile) as f:
        # Replacement with identical bytes is valid; differing bytes at equal length must fail.
        path = f.root/HELPER
        content = path.read_bytes()
        f.use()
        replace(f.root,content)
        f.use(2)
        replace(f.root,bytes([content[0]^1])+content[1:])
        old.deny(lambda:f.use(3),"runtime or contract")
        path.unlink()
        old.deny(lambda:f.use(3),"image unavailable")
    return "passed"


def lease_controls():
    with fixture("1111") as f:
        path = f.root/HELPER
        assert len(f.g.image.held)==len(FILES),"Linux tmpfs read leases unavailable for primary arm"
        try:
            fd = os.open(path,os.O_WRONLY|os.O_NONBLOCK)
        except BlockingIOError:
            pass
        else:
            os.close(fd)
            raise AssertionError("expected protected inode")
        before = f.g.image.meter["file_reads"]
        f.use()
        assert f.g.image.meter["file_reads"]>before  # an actual break request invalidated cached evidence
        cached_positive = f.g.image.measure()
        f.g.image.close()
        with path.open("r+b") as writer:
            f.use(2)
            assert HELPER not in f.g.image.held
            writer.write(b"!")
            writer.flush()
            old.deny(lambda:f.use(2,RESULT),"runtime or contract")
        # A naive positive-only cache would still return the original image.
        assert cached_positive==f.approved and f.g.image.measure()!=cached_positive
    with fixture("1111",shm=False) as f:
        if not f.g.image.events:
            f.use()
            assert not f.g.image.held
            replace(f.root,b"# changed")
            old.deny(lambda:f.use(2),"runtime or contract")
    return ["break remeasured","outstanding writer reread","stale positive excluded"]


def crashes(profile):
    counts = []
    for phase in (1,2):
        for after in (False,True):
            with fixture(profile) as f:
                if phase==2:
                    f.use()
                f.g.close()
                pid = os.fork()
                if not pid:
                    try:
                        f.g = f.open()
                        if not after:
                            f.g.db.set_trace_callback(lambda sql:os._exit(75) if sql=="COMMIT" else None)
                        f.use(output=RESULT if phase==2 else None)
                        os._exit(76)
                    except BaseException:
                        os._exit(77)
                _,status = os.waitpid(pid,0)
                assert os.waitstatus_to_exitcode(status)==75+after
                f.g = f.open()
                row = f.g.history(1)
                count = 0 if row is None else 1+int(row[1] is not None)
                assert count==phase-1+after
                if count==0:
                    f.use()
                if count<2:
                    f.use(output=RESULT)
                old.deny(lambda:f.use(),"already dispatched")
                old.deny(lambda:f.use(output=RESULT),"no matching pending dispatch")
                counts.append(count)
    return counts


def race(profile):
    with fixture(profile) as f:
        # Each request uses a separate SQLite connection and its own set of leases.
        from threading import Barrier
        from concurrent.futures import ThreadPoolExecutor
        result = []
        for output in (None,RESULT):
            start = Barrier(2)
            def attempt(_):
                g = f.open()
                try:
                    start.wait()
                    g.protect(91,f.live,f.packet,f.grant,output)
                    return "committed"
                except Denied as e:
                    return str(e)
                finally:
                    g.close()
            with ThreadPoolExecutor(max_workers=2) as threads:
                outcomes = sorted(threads.map(attempt,range(2)))
            assert outcomes.count("committed")==1
            result.append(outcomes)
        return result


def check():
    return {"profiles":{p:{"orderings":schedules(p),"special":special(p),"crashes":crashes(p),
                            "races":race(p)} for p in PROFILES},"lease":lease_controls()}
