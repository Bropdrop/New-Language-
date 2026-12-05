"""Stage the two established external tracks into disjoint new directories."""
import argparse
from pathlib import Path
from .wire import HERE,ROOT,digest,enc,need
from ..distinction_012b.stage import stage
from ..distinction_011e.packet import export


def prepare(out):
    out.mkdir(exist_ok=False)
    gov = out/"authority"
    policy = stage(gov)
    gov_doc = ROOT/"experiments/distinction_012b/GOVERNANCE.md"
    (out/"GOVERNANCE.md").write_bytes(gov_doc.read_bytes())
    external = out/"family-custody"
    export(external)
    need({p.name for p in external.iterdir()}==
         {"monitor.py","score.py","CUSTODY.md","PACKET.sha256"},"unexpected custody payload")
    (out/"HANDOFF.md").write_bytes((HERE/"HANDOFF.md").read_bytes())
    files = {str(p.relative_to(out)):digest(p.read_bytes()) for p in sorted(out.rglob("*")) if p.is_file()}
    manifest = dict(authority_policy=policy,authority_status="NOT_RUN",family_status="NOT_RUN",files=files)
    (out/"export.json").write_bytes(enc(manifest))
    return manifest


if __name__=="__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("new_directory",type=Path)
    print(prepare(parser.parse_args().new_directory)["authority_policy"])
