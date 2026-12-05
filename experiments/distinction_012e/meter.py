"""Outer prices supplement the unchanged v1 service invoices."""
from ..distinction_012d.wire import ROOT, enc
from .allocation import HERE

# Deployment includes the v1 image via its old bill. These are new components.
CORE = ("allocation.py", "meter.py", "instrument.py", "run.py", "TARIFF.md", "PROTOCOL.md")
REFERENCE = ROOT / "benchmarks/validation_optimizer.py"
ISO = 720 * (24 + 4)
HISTORICAL = 24  # four 012A and twenty 012D devices


def image_bytes(trained):
    base = REFERENCE.stat().st_size + sum((HERE/f).stat().st_size for f in CORE)
    return base + (HERE/"learner.py").stat().st_size if trained else base


def source_extras(rec, rules):
    return dict(new_image=image_bytes(True), freshness=ISO, record_io=2*len(enc(rec)),
                extract=12*len(rules)+64)


def fitting_fee(panels, model, shuffled):
    n = sum(len(p["rules"]) for p in panels)
    # Across eight folds each record trains seven tables and scores five forecasts.
    return dict(fit=(8*12 + 5*20 + (2 if shuffled else 0))*n + 8*5*32,
                source_records=2*len(enc(panels)), model_archive=2*len(enc(model)))


def deployment_extras(rec, arm, n, model):
    trained = arm in ("learned", "shuffled")
    # Historical census is common fleet setup. Each device pays its exact share.
    price = dict(new_image=image_bytes(trained), freshness=ISO + HISTORICAL*ISO//24,
                 record_io=2*len(enc(rec)))
    if arm in ("learned", "shuffled", "one"):
        price["predict_and_rank"] = 128 + n*(24 if trained else 5) + 2*n*max(1,n.bit_length())
    if trained:
        price["installation"] = 2*len(enc(model)) + 64
    return price
