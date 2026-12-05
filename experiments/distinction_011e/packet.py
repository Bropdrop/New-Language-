"""Stage a fresh public-only handoff without evaluator files."""
from pathlib import Path
import sys
from .wire import HERE, manifest, require

FILES = ("monitor.py","score.py","CUSTODY.md")


def export(dest):
    checksum = manifest(HERE,FILES)
    require(checksum == (HERE/"PACKET.sha256").read_text(), "changed packet")
    dest.mkdir(exist_ok=False)
    for name in FILES:
        (dest/name).write_bytes((HERE/name).read_bytes())
    (dest/"PACKET.sha256").write_text(checksum)


if __name__ == "__main__":
    export(Path(sys.argv[1]))
