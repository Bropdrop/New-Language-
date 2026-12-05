"""Exercise the frozen monitor with a reset instrument per session. No reserved scoring."""
from itertools import product
from .instrument import Instrument
from .monitor import run
from .wire import HERE, ORIG, digest, encode, read, require, save


def execute(folder):
    public = read(folder,"public.json")
    seal = read(folder,"freeze.json")
    require(digest(encode(public)) == seal["public"] and
            all(digest((HERE/s).read_bytes()) == h for s,h in seal["files"].items()), "changed design")
    filename = "submissions.jsonl"
    with (folder/filename).open("wb") as out:
        for policy, access, cap, index in product(("active","coverage"), ("open","ordered"), (1,8), range(37)):
            instrument = Instrument(index, public["words"], access, cap)
            record = run(public, policy, access, cap, instrument.purchase)
            out.write(encode([policy,access,cap,index,record]))
    save(folder,"submission-seal.json",{filename: digest((folder/filename).read_bytes())})


if __name__ == "__main__":
    execute(ORIG)
