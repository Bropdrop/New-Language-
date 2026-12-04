"""Drive the actual release APIs as black boxes against an independently derived census."""
from .audit import check, hull
from .world import catalogue, restricted_session, raw_session


def exercise(design, setup):
    paths = setup[-1]
    programs = catalogue()
    check(set(programs) == set(paths["minimax"]), "broker family differs from census")
    checked = provisional = 0
    for name, leaves in paths.items():
        tree = design["policies"][name]["tree"]
        for t, log in leaves.items():
            for budget in (8, 16):
                observed, release = restricted_session(programs[t], tree, budget)
                prefix = log[:budget]
                check([2*q+y for q,y in observed] == prefix, "runtime policy or broker")
                lo, hi = hull(prefix)
                if lo == hi:
                    check(release == {"status":"exact_given_monotonicity","table":t}, "runtime release")
                else:
                    check(release == {"status":"provisional","completions":[lo,hi]}, "runtime uncertainty")
                    provisional += 1
                checked += 1
    # In the unrestricted CLI's public numeric order, try every possible raw rule on both
    # sides of the release threshold. The arbitrary adaptive-order lower bound is written.
    for t in range(65536):
        def label(q):
            return t >> q & 1

        _, early = raw_session(label, 15)
        _, full = raw_session(label, 16)
        low = t & 32767
        check(early == {"status":"provisional","completions":[low,low+32768]}, "raw overclaim")
        check(full == {"status":"exact_unrestricted","table":t}, "raw incorrect release")
    return {"restricted_sessions": checked, "restricted_provisional": provisional,
            "raw_tables":65536, "raw_sessions":131072, "raw_exact_at_15":0,"raw_exact_at_16":65536}
