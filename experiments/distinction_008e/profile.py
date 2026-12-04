"""A VCE-specific resource profile over two pinned, unmodified WolfAlibi components."""
import hashlib
import json
import os
from collections import Counter
from contextlib import contextmanager
from pathlib import Path

import alibi
from wolfalibi.education_target import _DurableTarget
from wolfalibi.history_authority import HistoryAuthority
from wolfalibi.voidcell002 import _file_id, _private_directory, _sync_directory
from experiments.distinction_008b.wire import PROOF, parse
from .broker import GRANT, ORDER, RECEIPT, ZERO, digest, sign

HERE = Path(__file__).resolve().parent
PEER = dict(pid=1, uid=1000, gid=1000, start_ticks=1, boot_id="0"*8+"-0000-0000-0000-"+"0"*12,
            exe_sha256="01"*32, argv_sha256="02"*32, source_sha256="03"*32)
LOCAL = ("PROTOCOL.md", "image_files.json", "profile.py", "broker.py")


def priced(n):
    return n + 64*((n+72)//64)


def checked(key, raw, domain, layout):
    if (type(raw) is not bytes or len(raw) != layout.size+69 or raw[:5] != domain+b"\0" or
            not alibi.verify_sig(key, domain, raw[5:-64], raw[-64:])):
        raise ValueError("invalid signed statement")
    return layout.unpack(raw[5:-64])


class Image:
    def __init__(self, root):
        self.root = root
        self.meter = Counter()

    def measure(self):
        # Include the list itself, the running profile, and the loaded upstream source tree.
        files = json.loads((HERE/"image_files.json").read_bytes())
        wolf = Path(alibi.__file__).resolve().parent
        rows = []
        legacy = None
        for prefix, base, names in (("", self.root, files["worker"]), ("profile/", HERE, LOCAL),
                                    ("wolf/", wolf, files["upstream"])):
            for name in names:
                data = (base/name).read_bytes()
                rows.append(hashlib.sha256(data).hexdigest()+"  "+prefix+name+"\n")
                self.meter["sha_ticks"] += priced(len(data))
                self.meter["file_reads"] += 1
                if len(rows) == 19:
                    legacy = "".join(rows).encode()
        material = "".join(rows).encode()
        self.meter["sha_ticks"] += priced(len(legacy))+priced(len(material))
        self.meter["scans"] += 1
        return digest(legacy), digest(material)


def control(db):
    row = db.execute("SELECT binding FROM decisions WHERE kind='control' AND subject='current'").fetchone()
    return json.loads(row[0])


class Admission(_DurableTarget):
    """Run upstream _access on the transaction's connection; no second authorization database."""
    _actions = ("dispatch", "publish")
    _snapshot_packet = staticmethod(lambda packet: packet)

    def __init__(self, store, db):
        self.store, self._db = store, db
        self._peer, self._scope, self._keys = PEER, store._policy, {}
        _, self.now, self.epoch, self.fence, self.disabled = control(db)

    def _witness_head(self):
        self.legacy, head = self.store.image.measure()
        return head

    def _checked_now(self):
        return self.now

    def _observe_time(self, now):
        return self._db.execute("SELECT watermark FROM configuration WHERE id=1").fetchone() == (now,)

    def _check_packet(self, packet, *, expected_scope, peer, now, witness_head):
        job, live, proof, raw, output = packet
        if (type(job) is not int or not 0 <= job < 2**32 or type(live) is not bytes or
                type(proof) is not bytes or not PROOF.size <= len(proof) <= PROOF.size+540 or
                (output is not None and (type(output) is not bytes or len(output)!=32))):
            raise ValueError("request encoding")
        gen, self.start, self.end, scope, certified, system = checked(self.store.owner, raw, b"W8EG", GRANT)
        epoch, _, _, price, _, legacy, _ = parse(live)
        if (self.disabled or (gen, scope, certified, system) !=
                (self.epoch, digest(live), digest(proof), self.store.approved) or
                gen!=epoch or (legacy, system)!=(self.legacy, witness_head)):
            raise ValueError("inactive scope, generation or image")
        self._check_admission_time(packet, now)
        self.active = int(price == 8192 and PROOF.unpack_from(proof)[2] > 0)
        return digest(raw).hex()

    def _check_admission_time(self, packet, now):
        if not self.start <= now < self.end:
            raise ValueError("expired")
        return self.end

    def _apply(self, action, packet, peer, now, deadline, head):
        job, _, _, raw, output = packet
        serial = digest(raw)
        rows = dict(self._db.execute("SELECT kind,binding FROM decisions WHERE subject=?",(str(job),)))
        if action=="dispatch" and rows:
            return {"outcome":"DENIED","reason":"already dispatched"}
        if action=="publish":
            if "dispatch" not in rows or "publish" in rows:
                return {"outcome":"DENIED","reason":"no pending dispatch"}
            opened = RECEIPT.unpack(bytes.fromhex(rows["dispatch"])[5:-64])
            if opened[5] != serial or opened[3] != self.epoch:
                return {"outcome":"DENIED","reason":"different grant"}
        wire = sign(self.store._signer,b"W8ER",RECEIPT,job,1 if action=="dispatch" else 2,
                    self.active,self.epoch,now,serial,ZERO if output is None else output)
        self._db.execute("INSERT INTO decisions VALUES(?,?,?)",(action,str(job),wire.hex()))
        return {"outcome":"COMMITTED","receipt":wire}


class Store(HistoryAuthority):
    """Profile enrollment specializes the atomic signed-head store for deployment instead of finance."""
    def __init__(self, directory, root, owner, admin, recorder, approved, *, create=False):
        self.root, self.owner, self.admin = root, owner, admin
        self._signer, self.public, self.approved = recorder, recorder.pub, approved
        if len({owner, admin, recorder.pub}) != 3:
            raise ValueError("distinct roles")
        self.image = Image(root)
        self._policy = digest(b"W8E1"+owner+admin+recorder.pub+approved+alibi.canon(PEER)).hex()
        self._db, self._head = (directory/sub/"ledger" for sub in ("authority","head"))
        for p in (self._db, self._head):
            if create:
                p.parent.mkdir(mode=0o700)
                _sync_directory(directory)
            _private_directory(p.parent)
            if create:
                fd = os.open(p, os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW, 0o600)
                os.close(fd)
                _sync_directory(p.parent)
        self._file_ids = (_file_id(self._db), _file_id(self._head))
        with self._transaction(initialize=create) as db:
            if create:
                db.execute("CREATE VIEW revoked AS SELECT subject AS grant_id FROM decisions WHERE kind='revoked'")
                db.execute("INSERT INTO decisions VALUES('control','current',?)",(json.dumps([0,0,1,0,0]),))

    def apply(self, command):
        seq, op, value, subject = checked(self.admin,command,b"W8EA",ORDER)
        with self._transaction() as db:
            old, now, epoch, fence, disabled = control(db)
            if seq!=old+1:
                raise ValueError("administrative sequence")
            if op==1 and value>=now and subject==ZERO:
                now = value
                db.execute("UPDATE configuration SET watermark=? WHERE id=1",(now,))
            elif op==2 and value==epoch+1 and subject==ZERO:
                epoch = value
            elif op==3 and value==0:
                db.execute("INSERT OR IGNORE INTO decisions VALUES('revoked',?,'')",(subject.hex(),))
            elif op in (4,5) and value==0 and subject==ZERO:
                disabled, fence = 1, fence+int(op==5)
            else:
                raise ValueError("invalid administrative transition")
            db.execute("UPDATE decisions SET binding=? WHERE kind='control'",(json.dumps([seq,now,epoch,fence,disabled]),))

    def protect(self, job, live, proof, signed, output=None):
        with self._transaction() as db:
            admission = Admission(self, db)
            result = admission._access("dispatch" if output is None else "publish",
                                       (job,live,proof,signed,output), PEER, admission.now)
            if result["outcome"]!="COMMITTED":
                raise ValueError(result["reason"])
        return result["receipt"]

    def history(self, job):
        with self._transaction() as db:
            rows = dict(db.execute("SELECT kind,binding FROM decisions WHERE subject=?",(str(job),)))
        return tuple(bytes.fromhex(rows[k]) if k in rows else None for k in ("dispatch","publish"))
