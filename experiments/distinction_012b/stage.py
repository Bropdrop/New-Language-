"""Export the policy-pinned development workload and authority runtime, without identities."""
import argparse
from pathlib import Path
from .public import HERE,ROOT,check,hashbytes


def stage(destination):
    manifest=(HERE/"DESIGN.sha256").read_bytes()
    destination.mkdir(exist_ok=False)
    for line in manifest.decode().splitlines():
        expected,path=line.split("  ",1)
        source=ROOT/path
        content=source.read_bytes()
        check(hashbytes(content)==expected,"changed runtime source")
        target=destination/path
        target.parent.mkdir(parents=True,exist_ok=True)
        target.write_bytes(content)
    (destination/"experiments/distinction_012b/DESIGN.sha256").write_bytes(manifest)
    return hashbytes(manifest)


if __name__=="__main__":
    p=argparse.ArgumentParser()
    p.add_argument("new_directory",type=Path)
    print(stage(p.parse_args().new_directory))
