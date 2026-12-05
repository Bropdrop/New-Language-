"""Posted tariff in development ticks. Count setup once per stand-alone fleet."""
from .wire import HERE, encode, read

CODE = ("monitor.py","design.py","instrument.py","run.py","wire.py","verify.py","cost.py")


def invoices(folder, audit):
    seal = read(folder,"freeze.json")
    archive = HERE.parent/"distinction_011d/evidence"
    fixed = dict(**seal["work"],source_bytes=sum((HERE/s).stat().st_size for s in CODE),
                 inherited_archive_bytes=sum((archive/n).stat().st_size for n in ("sessions3.json","model.json")),
                 inherited_instrument_price=14, public_and_seal_bytes=sum((folder/n).stat().st_size
                 for n in ("public.json","freeze.json","submission-seal.json")),
                 checker_public_response_cells=3*37*(84+256), checker_coverage_candidates=seal["work"]["coverage_candidates"])
    result = {}
    for arm, m in audit.items():
        variable = {k:m[k] for k in ("screen","filter","decisions","instrument_ticks","receipt_bytes",
                    "checker_partition_cells","checker_receipt_cells","profile_addresses_checked","authority_comparisons")}
        variable["checker_disclosed_readings"] = m["queries"]
        variable["checker_decisions"] = m["decisions"]
        variable["audit_record_bytes"] = len(encode({arm:m}))
        result[arm] = {"variable":variable,"total":sum(fixed.values())+sum(variable.values())}
    return {"fixed_per_fleet":fixed,"arms":result}
