"""Public trial constants. No instance material."""
SEEDS = ("cedar", "quartz")
LENGTHS = (12, 13)
ARMS = ("random", "legacy", "global", "contrast")
LIMITS = {
    "priority_hashes": 8192, "orbit_rotations": 110000, "signature_states": 8192,
    "partner_tests": 2000000, "edge_tests": 200000, "profile_literal_visits": 1000000,
    "contrast_coordinates": 1000000, "rank_cells": 3000000,
    "candidate_literal_visits": 120000, "matrix_updates": 200000,
    "witness_tests": 496,
}
CPU_SECONDS = 60
ADDRESS_BYTES = 256 << 20
WALL_SECONDS = 90
