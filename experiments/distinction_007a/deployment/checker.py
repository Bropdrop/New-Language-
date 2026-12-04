"""Independent bottom-up synthesis audit on all 81 coordinate subcubes."""
from collections import Counter
from functools import lru_cache
import gzip
from hashlib import sha256
import json
from itertools import product
from pathlib import Path
import sys

from experiments.distinction_006a.independent import storage
from experiments.distinction_006b.grid_verify import POINTS, calc, vocabulary
from experiments.distinction_006c.wire import digest, encoded, read, require, save
from ..audit import HERE, audit, catalog, dictionaries, projection
from ..verify import grid_panel


def mask(indices):
    return sum(2**i for i in indices)


CUBES = tuple(mask(i for i,row in enumerate(POINTS) if all(v==2 or v==bit for v,bit in zip(spec,row)))
              for spec in product(range(3),repeat=4))
LANE = tuple(mask(i for i,row in enumerate(POINTS) if row[j]) for j in range(4))


class Auditor:
    def __init__(self,lib):
        paths,_ = catalog(lib)
        self.tables = list(paths)
        self.paths = list(paths.values())
        self.vocab = vocabulary(lib)
        self.all = 2**len(paths)-1
        self.column = tuple(mask(i for i,t in enumerate(self.tables) if (t>>q)&1) for q in range(16))

    @lru_cache(maxsize=32768)
    def flat(self,known,yes):
        available = self.all
        count = 0
        while known and available:
            bit = known & -known
            column = self.column[bit.bit_length()-1]
            available &= column if yes&bit else ~column
            known -= bit
            count += 1
        winner = (available&-available).bit_length()-1
        return (self.paths[winner] if available else None),count

    def optimum(self,known,yes):
        feasible = {}
        accounting = {}
        # Proper children always contain fewer observed input points.
        for current in sorted({cube&known for cube in CUBES}-{0},key=int.bit_count):
            path,tests = self.flat(current,current&yes)
            choice = None
            if path is not None:
                bits = 6*len(path)+2*(len(path)+1).bit_length()
                choice = (bits,("p",*path))
            children = []
            if choice is None or choice[0]>7:
                for j,ones in enumerate(LANE):
                    left,right = current&~ones,current&ones
                    if left and right:
                        children.append((left,right))
                        a,l = feasible[left]
                        b,r = feasible[right]
                        if choice is None or 3+a+b<choice[0]:
                            choice = (3+a+b,("if",j,l,r))
            require(choice is not None,"no feasible decision circuit")
            feasible[current] = choice
            accounting[current] = tests,children
        visited = set()
        todo = [known]
        work = Counter(states=0,flat_intersections=0,splits=0)
        while todo:
            c = todo.pop()
            if c not in visited:
                visited.add(c)
                tests,children = accounting[c]
                work.update(states=1,flat_intersections=tests,splits=len(children))
                for left,right in children:
                    todo.extend((left,right))
        return feasible[known],work

    def execute(self,expr):
        result = switches = primitives = 0
        for i,row in enumerate(POINTS):
            node = expr
            while node[0]=="if":
                _,coordinate,low,high = node
                node = high if row[coordinate] else low
                switches += 1
            require(node[0]=="p","wrong leaf syntax")
            body = sum((self.vocab[k] for k in node[1:]),())
            result |= calc(body,row)<<i
            primitives += len(body)
        return result,switches,primitives


def verify(records):
    public = grid_panel()
    expected = [i for i in range(65536) if (public>>i)&1]
    others = set(range(65536))-set(expected)
    expected += sorted(others,key=lambda i:(sha256(b"VCE-007A-deployment/"+str(i).encode()).hexdigest(),i))[:64]
    require(records["worlds"]==expected,"task coverage")
    libs = dictionaries(0)
    require(set(records["arms"])=={"learned","restart","control0"},"arm coverage")
    reports = {}
    example = None
    for name,rows in records["arms"].items():
        lib = libs[name]
        reviewer = Auditor(lib)
        initial = audit(lib,"joint")
        require(digest(initial)==read(HERE/"evidence"/"freeze.json")["checkpoints"][0][name]["joint"],"unknown initial policy")
        cohorts = {}
        for cohort in ("grid","additional"):
            cohorts[cohort] = dict(stages={n:Counter(archive_bits=storage(lib)) for n in (8,12,16)},work=Counter())
        for idx,(table,row) in enumerate(zip(expected,rows,strict=True)):
            cohort = cohorts["grid" if idx<960 else "additional"]
            node = initial["policy"]["root"]
            known = yes = 0
            expressions = iter(row["revisions"])
            seen = []
            phases = []
            agreed = reviewer.all
            work = Counter(states=0,splits=0,flat_intersections=0,query_scores=0)
            fit = None
            require(len(row["transcript"])==16,"incomplete transcript")
            for n,(q,y) in enumerate(row["transcript"],1):
                if n<=8:
                    ask = node["ask"]
                else:
                    available = [p for p in range(16) if not known&(2**p)]
                    def against(p):
                        disagree = ~reviewer.column[p] if fit["table"]&(2**p) else reviewer.column[p]
                        return (agreed&disagree).bit_count()
                    ask = min(available,key=lambda p:(-against(p),p))
                    work["query_scores"] += len(available)
                require(q==ask and y==((table>>q)&1) and not known&(1<<q),"wrong request/reply chronology")
                seen.append([q,y])
                known |= 2**q
                yes |= y<<q
                agreed &= reviewer.column[q] if y else ~reviewer.column[q]
                if n<=8:
                    node = node["answers"][y]
                if n==8 or (fit is not None and ((fit["table"]>>q)&1)!=y):
                    fit = next(expressions)
                    (cost,optimal),effort = reviewer.optimum(known,yes)
                    predicted,switches,primitives = reviewer.execute(optimal)
                    require(encoded(fit)==encoded(dict(after=n,program=optimal,table=predicted,bits=cost)),
                            "nonoptimal or unverified revision")
                    work.update(effort)
                if n in (8,12,16):
                    correct = int(fit["table"]==table)
                    unseen = 65535-known
                    status = "verified" if n==16 else "provisional"
                    representation = projection(dict(seen))
                    expected_stage = dict(status=status,program=fit["program"],bits=fit["bits"],representation=representation,
                                          unrestricted_alternative=fit["table"]^(unseen&-unseen) if unseen else None)
                    phases.append(expected_stage)
                    tally = cohort["stages"][n]
                    tally.update(tasks=1,exact=correct,repairs=correct*int(representation["witness"] is not None),
                                 observed_labels=n,branch_programs=int(fit["program"][0]=="if"),flat_excluded=int(not agreed),
                                 submitted_bits=fit["bits"],archive_bits=1+(fit["bits"] if correct else 16),
                                 native_steps=primitives,branch_tests=switches)
            require(next(expressions,None) is None and known==65535 and fit["table"]==table,"false release")
            require(encoded(phases)==encoded(row["stages"]) and work==row["work"],"false stage/reported work")
            cohort["work"].update(work)
            cohort["work"].update(fits=len(row["revisions"]),counterexamples=len(row["revisions"])-1)
            if name=="learned" and not agreed and example is None:
                example = dict(table=table,transcript=row["transcript"],revisions=row["revisions"])
        reports[name] = cohorts
    return dict(cohorts=reports,example=example,scope="development only",independent_families=0,
                experimental_model_calls=0,paid_inference_calls=0)


if __name__=="__main__":
    path = HERE/"deployment"/"evidence"/"sessions.json.gz"
    save(Path(sys.argv[1]),verify(json.loads(gzip.decompress(path.read_bytes()))))
