"""Launch one public policy, or export it with its standalone standard-library runner."""
import argparse
from pathlib import Path
import shutil
import sys

from experiments.distinction_006c.wire import ARMS, digest, read, require, save
from .design import HERE, STRATEGIES, artifact, library
from .runtime import interact


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--checkpoint",type=int,choices=range(8),default=0)
    parser.add_argument("--memory",choices=ARMS,default="learned")
    parser.add_argument("--strategy",choices=STRATEGIES,default="joint_stop")
    parser.add_argument("--export",type=Path,metavar="NEW_DIRECTORY")
    args = parser.parse_args()
    model = artifact(library(args.checkpoint,args.memory),args.strategy)
    freeze = read(HERE/"evidence"/"freeze.json")
    require(digest(model)==freeze["checkpoints"][args.checkpoint][args.memory][args.strategy],"policy freeze mismatch")
    if args.export:
        args.export.mkdir(exist_ok=False)
        save(args.export/"policy.json",model)
        shutil.copyfile(HERE/"runtime.py",args.export/"runtime.py")
    else:
        interact(model,sys.stdin,sys.stdout)


if __name__=="__main__":
    main()
