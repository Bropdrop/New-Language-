"""Render the independently checked results as one sortable row per matched condition."""
import csv
import sys
from .contract import HERE, read


def write(stream):
    d = HERE/"evidence"
    results = read(d/"evaluation.json")
    costs = read(d/"verification.json")["per_run"]
    out = csv.writer(stream, lineterminator="\n")
    out.writerow(("world","length","seed","policy","query_length_witness_pairs","availability",
                  "queries","rotation_orbits","first_observed_witness","feature_separates",
                  "development_correct","development_checked","reserved_correct","reserved_checked",
                  "exact","certified_extension","status","priority_hashes","computed_signatures",
                  "orbit_rotations","partner_tests","planning_motif_literal_visits","edge_tests",
                  "contrast_coordinates","rank_cells","fit_matrix_cells","failed_fit_stages"))
    for t,c in zip(results["trials"],costs,strict=True):
        w,n,seed,arm = t["condition"]
        if t["condition"] != c["condition"]:
            raise ValueError("misaligned accounting")
        reach = results["domains"][n-1]["census"][w]["unequal_target_pairs"]
        work = c["discovery"]
        scores = []
        for split in ("development","reserved"):
            s = (t["splits"] or {}).get(split)
            scores.extend((s["checked"]-s["errors"],s["checked"]) if s else ("",""))
        out.writerow((w,n,seed,arm,reach,t["availability"],t["queries"],t["orbits"],
                      t["witness_at"],(t["certificate"] or {}).get("information_added"),*scores,
                      t["exact"],t["primary"],t["status"],work["priority_hashes"],
                      work["signature_states"],work["orbit_rotations"],work["partner_tests"],
                      work["profile_literal_visits"],work["edge_tests"],work["contrast_coordinates"],
                      work["rank_cells"],work["matrix_updates"],work["failed_fits"]))


if __name__ == "__main__":
    write(sys.stdout)
