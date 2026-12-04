"""Score already frozen memories. Target truth never flows back to a worker."""
from hashlib import sha256
import json
from . import dense, execution, proof, specs, tariff
from .source import encode, memories
from .source_audit import certify


def grid(width):
    return [j*((1<<width)-1)//255 for j in range(256)]


def score(folder):
    data = (folder/"submissions.json").read_bytes()
    if sha256(data).hexdigest() != (folder/"freeze.txt").read_text().strip():
        raise ValueError("changed frozen submissions")
    submitted = json.loads(data)
    certify(submitted)
    arms = memories(submitted)
    if any(m is None for m in arms.values()):
        raise ValueError("missing predeclared control or proposal; retain failed freeze")
    records = []
    for n in (8,12,16,20):
        for task in ("queues","brackets"):
            expected = [specs.labels(task,n,reversed_) for reversed_ in (False,True)]
            for labels,_ in expected:
                table = dense.pack(labels)
                if any(dense.get(table,x)!=y for x,y in enumerate(labels)):
                    raise ValueError("dense release mismatch")
            trials = [{},{}]
            for arm,memory in arms.items():
                predictions,batch = execution.profile(memory,task,n)
                calls = [execution.service(memory,task,n,x) for x in grid(n)]
                if [y for y,_ in calls]!=[predictions[x] for x in grid(n)]:
                    raise ValueError("batch and deployment disagree")
                digest = sha256(predictions).hexdigest()
                for rev,(labels,oracle) in enumerate(expected):
                    misses = sum(y!=z for y,z in zip(labels,predictions,strict=True))
                    witness = next(([x,predictions[x],labels[x]] for x in range(len(labels))
                                    if labels[x]!=predictions[x]),None)
                    authorized,ops = proof.authorize(memory,task,n,bool(rev),proof.installed_digest())
                    if authorized and misses:
                        raise ValueError("unsound structural proof")
                    trials[rev][arm] = dict(errors=misses,first_error=witness,prediction_sha256=digest,
                        tariff_inputs=dict(width=n,exact=not misses,authorized=authorized,proof_ops=ops,
                            oracle_work=oracle,batch_work=batch,service_ops=sum(v for _,v in calls)))
            for rev,(labels,oracle) in enumerate(expected):
                trials[rev]["dense"] = dict(errors=0,first_error=None,prediction_sha256=sha256(labels).hexdigest(),
                    tariff_inputs=dict(width=n,exact=True,authorized=False,proof_ops=0,oracle_work=oracle,
                                       batch_work=0,service_ops=256))
                records.append(dict(width=n,task=task,reverse=bool(rev),rows=len(labels),
                                    true_count=sum(labels),truth_sha256=sha256(labels).hexdigest(),arms=trials[rev]))
    invoices = {}
    for rev in (False,True):
        group = [rec for rec in records if rec["reverse"]==rev]
        for width in (0,8,12,16,20):
            selected = [p for p in group if width in (0,p["width"])]
            for arm,memory in {**arms,"dense":None}.items():
                inputs = [p["arms"][arm]["tariff_inputs"] for p in selected]
                for contract in ("structural","unrestricted"):
                    key = f"{int(rev)}/{width}/{arm}/{contract}"
                    invoices[key] = tariff.quote(arm,contract,memory,submitted,inputs)
    report = dict(freeze=sha256(data).hexdigest(),memories=arms,panels=records,invoices=invoices)
    (folder/"report.json").write_bytes(encode(report))
