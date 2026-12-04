"""Disjoint source acquisition, target fitting, archive and evaluator work reports."""
from collections import Counter
from . import verify as v


def accounts(folder,report):
    source=v.read(folder,"source.json")
    memory=v.read(folder,"memory.json")
    targets=v.read(folder,"target.json")
    totals=report["totals"]
    source_work=Counter()
    for row in source[:12]:
        source_work.update(row["submission"]["work"])
    observed=[w for row in source[:12] for w,_ in row["observed"]]
    source_bits=sum(len(row["submission"]["wire"] or "") for row in source[:12])
    def measure(arm):
        if arm=="mixture":
            return 0
        return sum(1+(2+len(t)*2*(len(t)-1).bit_length() if t else 0) for block in memory
                   for t in [block["arms"][arm]])
    costs={}
    for arm,row in totals.items():
        trained=arm in ("learned","shuffled")
        costs[arm]=dict(source_labels=len(observed) if trained else 0,
                        target_labels=84*16,install_bits=measure(arm),
                        archive_bits_including_install=row["lossless_bits_including_memory"],
                        archive_plus_source_reply_bits=row["lossless_bits_including_memory"]+(len(observed) if trained else 0))
    witness_types=Counter()
    for trial in report["transfer"]:
        verdict=trial["arms"]["learned"]
        if verdict["witness"]:
            witness_types[trial["kind"]+"_observed"]+=1
            if verdict["status"]=="exact":
                witness_types[trial["kind"]+"_witnessed_exact"]+=1
    estimates=[r["learned"]-sum(r["matched"+str(k)] for k in range(4))/4 for r in report["by_block"]]
    policy,prior=v.posterior()
    # Logical packed table if materialized: 16 signature bits and 5 length bits per wire (<=25 bits).
    table_bits=sum(16+5+len(w) for w in policy.values())
    sizes={name:(v.HERE/name).stat().st_size for name in
           ("investigator.py","execute.py","allocation.py","collect.py","prior.py","checker_worlds.py","verify.py")}
    return dict(source_queries=len(observed),source_input_symbols=sum(map(len,observed)),
                source_query_word_bits_3bit_length=sum(3+len(w) for w in observed),
                source_submitted_program_bits=source_bits,source_work=source_work,
                source_control_queries=sum(len(r["observed"]) for r in source[12:]),
                distinct_physical_target_labels=sum(len(r["observed"]) for batch in targets["blocks"] for r in batch),
                per_arm=costs,paired_related_differences=estimates,learned_obstructions=witness_types,
                mixture_policy_bits_if_materialized=table_bits,mixture_compilation=prior,
                matched_constructor_graph_syntaxes={str(s):s**(2*s) for s in sorted({len(t["arms"]["learned"])
                      for t in memory if t["arms"]["learned"]})},
                source_code_bytes=sizes,one_operator_no_model_calls=True)
