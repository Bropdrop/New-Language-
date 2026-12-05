"""Read actual predictions from the paid tables and compare them with raw execution."""
from ..distinction_012d.reference import enumerate_raw, inspect_table
from ..distinction_012d.wire import digest, need, read
from .run import roster


def certificates(folder, store):
    devices = roster(folder)
    results = []
    for row in read(folder,"selections.json"):
        rec = devices[row["group"]][row["id"]]
        _, least = enumerate_raw(rec["rows"])
        goals = rec["test"]["goals"]
        expected = [least.get(tuple(g)) for g in goals]
        hashes = {}
        for arm, entry in row["arms"].items():
            receipt = entry["certificate"] if entry["winner"] else row["parent"]["root"]
            key = receipt["table"]
            blob = (store/key).read_bytes()
            need(digest(blob)==key,"altered purchased table")
            table,_ = inspect_table(blob)
            need({v:w for v,(w,t) in table.items()}==least,"wrong least word or bounded exclusion")
            obtained = [table[tuple(g)][0] if tuple(g) in table else None for g in goals]
            need(obtained==expected,"incorrect release")
            hashes[arm] = key
        results.append(dict(group=row["group"],id=row["id"],least_words=expected,solver_tables=hashes))
    return results
