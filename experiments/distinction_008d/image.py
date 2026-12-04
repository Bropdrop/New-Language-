"""Content evidence for local regular files. Continuity needs both inode identity and a live read lease."""
import errno
import fcntl
import os
import signal
import stat
from collections import Counter
from pathlib import Path
from experiments.distinction_008b.registry import INPUTS
from experiments.distinction_008c.measurement import FILES as BASE, ROOT
from experiments.distinction_008c.qualified import EXTRA
from experiments.distinction_008c.statements import Denied, digest

FILES = (*BASE,*EXTRA,*("experiments/distinction_008d/"+s for s in
                        ("PROTOCOL.md","image.py","gate.py","receipt.py","worker.py")))


def hashed(n):
    return n+64*((n+72)//64)


def local_tmpfs(root):
    shm = Path("/dev/shm")
    return (root.resolve().is_relative_to(shm) and
            any(line.split()[4]==str(shm) and line.split(" - ")[1].startswith("tmpfs ")
                for line in Path("/proc/self/mountinfo").read_text().splitlines()))


class Image:
    def __init__(self,root,events):
        self.root = root
        self.events = events and local_tmpfs(root)
        self.device = os.stat("/dev/shm").st_dev if self.events else None
        self.held = {}
        self.meter = Counter()

    def drop(self,name):
        item = self.held.pop(name,None)
        if item:
            os.close(item[0])

    def close(self):
        for name in list(self.held):
            self.drop(name)

    def sample(self,name):
        path = self.root/name
        if self.events and name in self.held:
            fd,identity,value = self.held[name]
            current = path.stat()
            self.meter["lease_checks"] += 1
            if ((current.st_dev,current.st_ino)==identity and
                    fcntl.fcntl(fd,fcntl.F_GETLEASE)==fcntl.F_RDLCK):
                return value
            self.drop(name)
        with path.open("rb") as stream:
            fd = stream.fileno()
            info = os.fstat(fd)
            leased = False
            if self.events and stat.S_ISREG(info.st_mode) and info.st_dev==self.device:
                self.meter["lease_attempts"] += 1
                try:
                    # SIGURG defaults to ignored. Correctness always checks kernel state;
                    # dropped/coalesced signal notifications never constitute evidence.
                    fcntl.fcntl(fd,fcntl.F_SETSIG,signal.SIGURG)
                    fcntl.fcntl(fd,fcntl.F_SETLEASE,fcntl.F_RDLCK)
                    leased = True
                except OSError as error:
                    if error.errno not in (errno.EAGAIN,errno.EINVAL,errno.EACCES,errno.EPERM,errno.ENOTSUP,errno.ENOLCK):
                        raise
            raw = stream.read()
            value = digest(raw)
            self.meter["file_hash_work"] += hashed(len(raw))
            self.meter["file_reads"] += 1
            if leased and fcntl.fcntl(fd,fcntl.F_GETLEASE)==fcntl.F_RDLCK:
                self.held[name] = os.dup(fd),(info.st_dev,info.st_ino),value
            return value

    def measure(self):
        try:
            rows = [self.sample(n).hex()+"  "+n+"\n" for n in FILES]
        except OSError as exc:
            self.close()
            raise Denied("image unavailable") from exc
        legacy = "".join(rows[:len(INPUTS)]).encode()
        complete = "".join(rows).encode()
        self.meter["manifest_work"] += hashed(len(legacy))+hashed(len(complete))
        self.meter["measurements"] += 1
        self.meter["held_at_check"] += len(self.held)
        return digest(legacy),digest(complete)
