"""Recompute both development experiments and their scope using independent numerical checks."""
from collections import Counter
from fractions import Fraction
from hashlib import sha256
import json
from zipfile import ZipFile
from pathlib import Path
from .check_source import require, sources
from .check_graph import NAMES, score_all
from .layout.audit import check_layouts
from .layout.transfer import evaluate

HERE=Path(__file__).resolve().parent


def read(folder,name):
    return json.loads((folder/name).read_bytes())


def manifest(root,file):
    for entry in file.read_text().splitlines():
        expected,path=entry.split("  ",1)
        require(sha256((root/path).read_bytes()).hexdigest()==expected,"changed "+path)


def paired(rows,arm_names,layout=False):
    out={}
    field="family" if layout else "generator"
    kind="kind" if layout else "stratum"
    for arm in arm_names:
        counts=Counter()
        for row in rows:
            result=row["arms"][arm]
            status=("exact" if result["exact"] else "refuted") if layout else result["status"]
            counts["/".join((row[field],row[kind],status))]+=1
            counts[row[kind]+"/"+status]+=1
            counts[status]+=1
        out[arm]=dict(sorted(counts.items()))
    matched=[a for a in arm_names if a.startswith("matched")]
    differences=[]
    for block in range(1,13):
        successes=Counter()
        for row in rows:
            if row["block"]!=block or row[kind]!="related":
                continue
            for a in ["learned",*matched]:
                result=row["arms"][a]
                successes[a]+=result["exact"] if layout else result["status"]=="exact"
        differences.append(str(successes["learned"]-Fraction(sum(successes[a] for a in matched),len(matched))))
    return dict(by_arm=out,paired_related_differences=differences,
                matched_related_mean=str(Fraction(sum(out[a].get("related/exact",0) for a in matched),len(matched))),
                matched_fresh_mean=str(Fraction(sum(out[a].get("fresh/exact",0) for a in matched),len(matched))))


def counts(folder,graph_rows,layout_rows):
    primary=read(folder,"sources.json")
    targets=read(folder,"graphs.json")
    layouts=read(folder,"layouts.json")
    work={}
    for phase,records in (("clause",primary),("layout",layouts)):
        for key,cohort in (("twelve_sources",records[:12]),("three_controls",records[12:])):
            costs=Counter()
            for sample in cohort:
                words=sample.get("observed",sample.get("observations"))
                costs["responses"]+=len(words)
                costs["input_symbols"]+=sum(len(w) for w,_ in words)
                costs["definition_bits"]+=sample["submission"].get("bits",0)
                costs.update(sample["submission"]["work"])
            work[phase+"_"+key]=dict(costs)
    primary_arms={}
    for a in NAMES:
        data=Counter()
        for row,outcome in zip(targets,graph_rows,strict=True):
            sub=row["arms"][a]
            data.update(sub["work"])
            data["observations"]+=len(row["observations"])
            verdict=outcome["arms"][a]
            data["certification_cells"]+=verdict["checked_cells"]
            data["submitted_payload_bits"]+=(row["graph"]["n"]**2 if a=="prior" else 4)
        data["installed_definition_bits"]=0 if a in ("empty","prior") else work["clause_twelve_sources"]["definition_bits"]
        primary_arms[a]=dict(data)
    other_arms={}
    for a in layout_rows[0]["arms"]:
        data=Counter()
        for row in layout_rows:
            data.update(row["arms"][a]["work"])
            data["certification_cells"]+=row["graph"]["n"]**2
        data["installed_definition_bits"]=0 if a in ("empty","prior") else work["layout_twelve_sources"]["definition_bits"]
        data["target_observations"]=0
        other_arms[a]=dict(data)
    with ZipFile(HERE/"frozen-design.zip") as z:
        acquisition_bytes={p.filename:p.file_size for p in z.infolist() if p.filename.endswith(".py")}
    return dict(frozen_source_bytes=acquisition_bytes,source=work,graph_arms=primary_arms,layout_graph_arms=other_arms,
                retrospective_layout_replies_are_replayed=True,
                source_bytes={str(p.relative_to(HERE)):p.stat().st_size for p in sorted(HERE.rglob("*.py"))})


def audit(folder):
    for seed,commit in (("seed.txt","commitment.txt"),("layout-seed.txt","layout-commitment.txt")):
        value=bytes.fromhex((folder/seed).read_text().strip())
        require(len(value)==32 and sha256(value).hexdigest()==(folder/commit).read_text().strip(),"seed commitment")
    for f in ("source.sha256","target.sha256","layout.sha256"):
        manifest(folder,folder/f)
    src,mem=sources(folder,read)
    graphs=score_all((folder/"seed.txt").read_text().strip(),folder,read,mem)
    layouts=check_layouts(read(folder,"layouts.json"))
    fresh=evaluate((folder/"layout-seed.txt").read_text().strip(),[r["program"] for r in layouts[:12]])
    require(len(graphs)==96 and len(fresh)==48,"incomplete evaluation")
    summary=dict(primary=paired(graphs,NAMES),layout_transfer=paired(fresh,list(fresh[0]["arms"]),True),
                 source_status=dict(Counter(s["status"] for s in src)),layout_status=dict(Counter(s["status"] for s in layouts)),
                 independent_families=0,experimental_model_calls=0,paid_inference_calls=0)
    return {"source-verification.json":src,"graph-verification.json":graphs,"layout-census.json":layouts,
            "layout-graphs.json":fresh,"summary.json":summary,"costs.json":counts(folder,graphs,fresh)}
