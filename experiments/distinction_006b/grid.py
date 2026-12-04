"""Developer-held grid fixture. The fitter runs separately from rule enumeration and dynamics."""
import json
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

from .experiment import HERE, OLD, read
from . import grid_learner


def depends(table,lane):
    return any((table>>i ^ table>>(i^(1<<lane)))&1 for i in range(16))


def focal(table,grid):
    h,w = len(grid),len(grid[0])
    return [[(table>>(grid[r][c]+2*grid[r][(c+1)%w]+4*grid[(r+1)%h][c]
                      +8*grid[(r+1)%h][(c+1)%w]))&1 for c in range(w)] for r in range(h)]


def collect_grid():
    paths,_ = grid_learner.search((),4)
    tables = sorted(t for t,p in paths.items() if len(p)==4 and all(depends(t,j) for j in range(4)))
    states = [[[i&1,i>>1&1],[i>>2&1,i>>3&1]] for i in range(16)]
    replies = [[focal(t,g)[0][0] for g in states] for t in tables]
    libraries = [r["waves"][-1]["library"] for r in read(OLD/"train.json")]
    results = []
    with tempfile.TemporaryDirectory() as workspace:
        shutil.copyfile(HERE/"grid_learner.py",Path(workspace)/"fit.py")
        for i,lib in enumerate(libraries):
            arms = {}
            for name,definitions in (("restart",[]),("memory",lib),("control",grid_learner.control(i,lib))):
                req = dict(library=definitions,replies=replies)
                p = subprocess.run([sys.executable,"-I","-S","-B","fit.py"],cwd=workspace,
                                   input=json.dumps(req),text=True,capture_output=True,check=True)
                arms[name] = json.loads(p.stdout)
            results.append(arms)
    return dict(tables=tables,replies=replies,arms=results)
