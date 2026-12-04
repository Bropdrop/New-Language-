"""Single local authority. Every externally visible grant is linearized by SQLite commit."""
import sqlite3
from contextlib import contextmanager
from experiments.distinction_008b.wire import PROOF, parse
from .measurement import measure
from .statements import (CLOCK, DISABLE, EPOCH, FENCE, GRANT, ORDER, RECEIPT, REVOKE, ZERO,
                         Denied, digest, public, sign, verified)


class Gate:
    def __init__(self,path,keys,receipt_key,root):
        self.db = sqlite3.connect(path,isolation_level=None,timeout=10)
        self.db.execute("PRAGMA synchronous=FULL")
        self.issuer,self.admin = keys
        self.receipt_key = receipt_key
        self.receipt_public = public(receipt_key)
        self.identity = digest(self.issuer+self.admin+self.receipt_public)
        if len({self.issuer,self.admin,self.receipt_public})!=3:
            raise Denied("distinct roles required")
        self.root = root

    @contextmanager
    def transaction(self):
        self.db.execute("BEGIN IMMEDIATE")
        try:
            yield
            self.db.execute("COMMIT")
        except BaseException:
            if self.db.in_transaction:
                self.db.execute("ROLLBACK")
            raise

    def setup(self,image):
        # Fresh initialization only. Reopening never recreates missing authority state.
        with self.transaction():
            self.db.execute("CREATE TABLE state(seq INTEGER,clock INTEGER,epoch INTEGER,fence INTEGER,disabled INTEGER,system BLOB,roles BLOB)")
            self.db.execute("CREATE TABLE revoked(serial BLOB PRIMARY KEY)")
            self.db.execute("CREATE TABLE jobs(job INTEGER PRIMARY KEY,serial BLOB,fence INTEGER,opened BLOB,closed BLOB)")
            self.db.execute("INSERT INTO state VALUES(0,0,1,0,0,?,?)",(image,self.identity))

    def state(self):
        row = self.db.execute("SELECT * FROM state").fetchone()
        if row is None or row[-1]!=self.identity:
            raise Denied("trust roots")
        return row[:-1]

    def apply(self,command):
        seq,op,value,subject = verified(command,ORDER,b"V8CA",self.admin)
        with self.transaction():
            old,now,epoch,fence,disabled,system = self.state()
            if seq!=old+1:
                raise Denied("order sequence")
            if op==CLOCK and value>=now and subject==ZERO:
                now = value
            elif op==EPOCH and value==epoch+1 and subject==ZERO:
                epoch = value
            elif op==REVOKE and value==0:
                self.db.execute("INSERT OR IGNORE INTO revoked VALUES(?)",(subject,))
            elif op==DISABLE and value==0 and subject==ZERO:
                disabled = 1
            elif op==FENCE and value==0 and subject==ZERO:
                fence += 1
                # A change invalidates even an identical later file snapshot. Fresh
                # commissioning under a new authority namespace is required to resume.
                disabled = 1
            else:
                raise Denied("invalid order")
            self.db.execute("UPDATE state SET seq=?,clock=?,epoch=?,fence=?,disabled=?",(seq,now,epoch,fence,disabled))

    def protect(self,job,live,packet,grant,output=None):
        """Trusted broker supplies job, live and (on completion) its private staged digest."""
        if type(job) is not int or not 0<=job<2**32 or (output is not None and
                                                        (type(output) is not bytes or len(output)!=32)):
            raise Denied("broker input")
        if type(packet) is not bytes or not PROOF.size<=len(packet)<=PROOF.size+540:
            raise Denied("packet length")
        with self.transaction():
            _,now,epoch,fence,disabled,system = self.state()
            g,begin,end,scope,proof,expected = verified(grant,GRANT,b"V8CG",self.issuer)
            serial = digest(grant)
            if disabled or self.db.execute("SELECT 1 FROM revoked WHERE serial=?",(serial,)).fetchone():
                raise Denied("revoked")
            if epoch!=g or not begin<=now<end:
                raise Denied("inactive")
            if digest(live)!=scope or digest(packet)!=proof:
                raise Denied("binding")
            version,_,_,price,_,image,_ = parse(live)
            if g!=version or expected!=system or measure(self.root)!=(image,system):
                raise Denied("runtime or contract")
            _,_,upper = PROOF.unpack_from(packet)
            adaptive = int(upper>0 and price==8192)
            prior = self.db.execute("SELECT serial,fence,closed FROM jobs WHERE job=?",(job,)).fetchone()
            if output is None and prior is not None:
                raise Denied("already dispatched")
            if output is not None and (prior is None or prior!=(serial,fence,None)):
                raise Denied("no matching pending dispatch")
            phase = 1 if output is None else 2
            receipt = sign(self.receipt_key,RECEIPT.pack(b"V8CR",job,phase,adaptive,epoch,now,serial,
                                                        ZERO if output is None else output))
            if output is None:
                self.db.execute("INSERT INTO jobs VALUES(?,?,?,?,NULL)",(job,serial,fence,receipt))
            else:
                self.db.execute("UPDATE jobs SET closed=? WHERE job=?",(receipt,job))
        return receipt

    def history(self,job):
        return self.db.execute("SELECT opened,closed FROM jobs WHERE job=?",(job,)).fetchone()
