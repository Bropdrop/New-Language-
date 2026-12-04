"""Supplementary authority namespace binding the four transitively imported broker helpers."""
from struct import Struct
from .gate import Gate
from .measurement import measure
from .statements import Denied, digest, public, sign, verified

EXTRA = tuple("experiments/distinction_"+part for part in (
    "007b/experiment.py","007c/collect.py","008a/run.py","008b/run.py","008c/qualified.py"))
PROFILE = Struct(">4s32s32s32s")


def extension(root):
    manifest = b"".join(digest((root/name).read_bytes())+name.encode()+b"\n" for name in EXTRA)
    return digest(manifest)


def commission(admin,issuer,receipt_key,approved_base,approved_extension):
    roles = digest(issuer+public(admin)+receipt_key)
    return sign(admin,PROFILE.pack(b"V8CX",roles,approved_base,approved_extension))


class QualifiedGate(Gate):
    def __init__(self,path,keys,receipt_key,root,profile):
        super().__init__(path,keys,receipt_key,root)
        roles,self.base,self.extension = verified(profile,PROFILE,b"V8CX",self.admin)
        if roles!=self.identity:
            raise Denied("qualification roles")
        self.identity = digest(self.identity+digest(profile))

    def setup(self,image):
        if image!=self.base or measure(self.root)[1]!=image or extension(self.root)!=self.extension:
            raise Denied("commissioned broker image")
        super().setup(image)

    def state(self):
        row = super().state()
        if row[-1]!=self.base or extension(self.root)!=self.extension:
            raise Denied("commissioned broker image")
        return row
