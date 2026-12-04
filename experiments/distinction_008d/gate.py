"""One transaction per protected effect; all authority tables and immutable claims are namespace-scoped."""
from collections import Counter
from experiments.distinction_008b.wire import PROOF,parse
from experiments.distinction_008c.gate import Gate as Original
from experiments.distinction_008c.statements import (CLOCK,DISABLE,EPOCH,FENCE,GRANT,ORDER,RECEIPT,REVOKE,ZERO,
                                                    Denied,digest,sign,verified)
from .image import Image
from .receipt import expand,pack


class Gate(Original):
    def __init__(self,path,keys,recorder,root,profile):
        super().__init__(path,keys,recorder,root)
        if type(profile) is not str or len(profile)!=4 or set(profile)-{"0","1"}:
            raise ValueError("invalid profile")
        self.events,self.cache,self.compact,self.shared = (c=="1" for c in profile)
        self.image = Image(root,self.events)
        self.ns = digest(b"V8D1"+self.identity+profile.encode())
        self.meter = Counter()

    def close(self):
        self.image.close()
        self.db.close()

    def setup(self,expected):
        with self.transaction():
            if not self.shared and self.db.execute("SELECT 1 FROM sqlite_master WHERE type='table'").fetchone():
                raise Denied("dedicated store occupied")
            schemas = {"state":"ns BLOB PRIMARY KEY, seq INTEGER, clock INTEGER, epoch INTEGER, fence INTEGER, disabled INTEGER, image BLOB",
                       "denylist":"ns BLOB, id BLOB, PRIMARY KEY(ns,id)",
                       "claims":"ns BLOB, id BLOB, body BLOB, PRIMARY KEY(ns,id)",
                       "jobs":"ns BLOB, job INTEGER, id BLOB, fence INTEGER, opened BLOB, closed BLOB, result BLOB, PRIMARY KEY(ns,job)"}
            for name,schema in schemas.items():
                self.db.execute(f"CREATE TABLE IF NOT EXISTS {name}({schema}) WITHOUT ROWID")
            self.db.execute("INSERT INTO state VALUES(?,0,0,1,0,0,?)",(self.ns,expected))

    def state(self):
        row = self.db.execute("SELECT seq,clock,epoch,fence,disabled,image FROM state WHERE ns=?",(self.ns,)).fetchone()
        if row is None:
            raise Denied("trust roots")
        return row

    def apply(self,cmd):
        seq,op,val,sub = verified(cmd,ORDER,b"V8CA",self.admin)
        with self.transaction():
            old,now,ep,fence,off,_ = self.state()
            if seq!=old+1:
                raise Denied("order sequence")
            if op==CLOCK and val>=now and sub==ZERO:
                now = val
            elif op==EPOCH and val==ep+1 and sub==ZERO:
                ep = val
            elif op==REVOKE and not val:
                self.db.execute("INSERT OR IGNORE INTO denylist VALUES(?,?)",(self.ns,sub))
            elif op in (DISABLE,FENCE) and not val and sub==ZERO:
                off = 1
                fence += int(op==FENCE)
            else:
                raise Denied("invalid order")
            self.db.execute("UPDATE state SET seq=?,clock=?,epoch=?,fence=?,disabled=? WHERE ns=?",
                            (seq,now,ep,fence,off,self.ns))

        if op==FENCE:
            self.image.close()

    def authenticated(self,grant,serial):
        if self.cache:
            hit = self.db.execute("SELECT body FROM claims WHERE ns=? AND id=?",(self.ns,serial)).fetchone()
            if hit:
                self.meter["hits"] += 1
                return GRANT.unpack(hit[0])[1:]
        fields = verified(grant,GRANT,b"V8CG",self.issuer)
        self.meter["grant_verifies"] += 1
        if self.cache:
            self.db.execute("INSERT INTO claims VALUES(?,?,?)",(self.ns,serial,grant[:-64]))
        return fields

    def protect(self,job,live,packet,grant,output=None):
        if type(job) is not int or not 0<=job<2**32 or (output is not None and
                                                        (type(output) is not bytes or len(output)!=32)):
            raise Denied("broker input")
        if type(grant) is not bytes or len(grant)!=GRANT.size+64:
            raise Denied("encoding")
        if type(packet) is not bytes or not PROOF.size<=len(packet)<=PROOF.size+540:
            raise Denied("packet length")
        with self.transaction():
            _,now,epoch,fence,off,image = self.state()
            serial = digest(grant)
            g,start,end,scope,proof,expected = self.authenticated(grant,serial)
            if off or self.db.execute("SELECT 1 FROM denylist WHERE ns=? AND id=?",(self.ns,serial)).fetchone():
                raise Denied("revoked")
            if g!=epoch or not start<=now<end:
                raise Denied("inactive")
            if digest(live)!=scope or digest(packet)!=proof:
                raise Denied("binding")
            version,_,_,price,_,legacy,_ = parse(live)
            if version!=g or expected!=image or self.image.measure()!=(legacy,image):
                raise Denied("runtime or contract")
            active = int(price==8192 and PROOF.unpack_from(packet)[2]>0)
            row = self.db.execute("SELECT id,fence,closed FROM jobs WHERE ns=? AND job=?",(self.ns,job)).fetchone()
            if output is None and row is not None:
                raise Denied("already dispatched")
            if output is not None and row!=(serial,fence,None):
                raise Denied("no matching pending dispatch")
            phase = 1 if output is None else 2
            full = sign(self.receipt_key,RECEIPT.pack(b"V8CR",job,phase,active,g,now,serial,
                                                     ZERO if output is None else output))
            wire = pack(full,self.compact)
            if phase==1:
                self.db.execute("INSERT INTO jobs VALUES(?,?,?,?,?,NULL,NULL)",(self.ns,job,serial,fence,wire))
            else:
                self.db.execute("UPDATE jobs SET closed=?,result=? WHERE ns=? AND job=?",
                                (wire,output if self.compact else None,self.ns,job))
        return wire

    def history(self,job):
        row = self.db.execute("SELECT id,opened,closed,result FROM jobs WHERE ns=? AND job=?",(self.ns,job)).fetchone()
        if row is None:
            return None
        serial,opened,closed,result = row
        return (expand(opened,self.compact,job,1,serial,ZERO),
                expand(closed,self.compact,job,2,serial,result) if closed else None)
