#!/usr/bin/env python3
"""Independent replay: list cells and direct sums; imports no experiment modules."""
from collections import Counter, defaultdict
from copy import deepcopy
import json
from math import comb
from pathlib import Path
import random
import time

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'results'


class InvalidEvidence(Exception):
    pass


def require(condition, message):
    if not condition:
        raise InvalidEvidence(message)


def advance(cells, nonlinear=False):
    n = len(cells)
    if nonlinear:
        return [cells[(i - 1) % n] ^ (cells[i] | cells[(i + 1) % n]) for i in range(n)]
    return [cells[i] ^ cells[(i + 1) % n] for i in range(n)]


def direct_feature(cells, offsets):
    n = len(cells)
    return sum(sum(cells[(i + d) % n] for d in offsets) % 2 for i in range(n))


def direct_spectrum(cells):
    n = len(cells)
    return (sum(cells),) + tuple(sum(cells[i] != cells[(i + d) % n] for i in range(n))
                                for d in range(1, n // 2 + 1))


def validate_witness(witness):
    n = witness['n']
    require(n == 12 and witness['horizon'] == 3, 'Unexpected witness domain')
    require(len(witness['states']) == 2, 'Need two states')
    signatures, outcomes = [], []
    for record in witness['states']:
        text = record['initial']
        require(len(text) == n and set(text) <= {'0', '1'}, 'Bad state text')
        cells = list(map(int, text))
        require(sum(c << i for i, c in enumerate(cells)) == record['word'], 'Wrong state encoding')
        sig = direct_spectrum(cells)
        signatures.append(sig)
        require(list(sig) == witness['features'], 'Wrong feature signature')
        full = [sum(cells[i] != cells[(i + d) % n] for i in range(n)) for d in range(n)]
        require(full == record['full_mismatches'], 'Wrong or incomplete mismatch spectrum')
        trajectory, populations = [text], [sum(cells)]
        for _ in range(3):
            cells = advance(cells)
            trajectory.append(''.join(map(str, cells)))
            populations.append(sum(cells))
        require(trajectory == record['trajectory'], 'Invalid trajectory')
        require(populations == record['populations'], 'Invalid populations')
        repair = direct_feature(list(map(int, text)), witness['repair_offsets'])
        require(repair == record['repair_count'] == populations[-1], 'Invalid repair')
        outcomes.append(populations[-1])
    require(signatures[0] == signatures[1], 'Pair is distinguishable')
    require(outcomes[0] != outcomes[1], 'Pair does not have different outcomes')


def independent_census(n):
    buckets = defaultdict(Counter)
    for word in range(1 << n):
        cells = [(word // (2 ** i)) % 2 for i in range(n)]
        sig = direct_spectrum(cells)
        for _ in range(3):
            cells = advance(cells)
        buckets[sig][sum(cells)] += 1
    return {'states': 1 << n, 'feature_classes': len(buckets),
            'ambiguous_classes': sum(len(hist) > 1 for hist in buckets.values()),
            'optimal_correct': sum(max(hist.values()) for hist in buckets.values()),
            'unavoidable_errors': (1 << n) - sum(max(hist.values()) for hist in buckets.values())}


def match_census(record, calculated):
    for key, value in calculated.items():
        require(record[key] == value, f'Census mismatch: {key} at n={record["n"]}')


def validate_trace(run):
    count = 0
    n = run['n']
    for entry in run['trace'] or []:
        cells = [(entry['word'] // (2 ** i)) % 2 for i in range(n)]
        predicted = direct_feature(cells, entry['candidate'])
        future = cells
        for _ in range(run['horizon']):
            future = advance(future, run['nonlinear'])
        expected = sum(future)
        require(expected == entry['expected'], 'Bad counterexample outcome')
        require(predicted == entry['predicted'], 'Bad counterexample prediction')
        require(expected != predicted, 'Counterexample does not refute candidate')
        count += 1
    return count


def verify_transfer(solutions, records):
    checks = 0
    for record in records:
        n = record['n']
        if record['exhaustive']:
            words = range(1 << n)
        else:
            rng = random.Random(910000 + n)
            words = [rng.getrandbits(n) for _ in range(128)]
        size_checks = 0
        for word in words:
            cells = [(word // (2 ** i)) % 2 for i in range(n)]
            future = cells
            for h in range(1, 8):
                future = advance(future)
                predicted = direct_feature(cells, solutions[h])
                require(predicted == sum(future), f'Transfer failure n={n}, h={h}, state={word}')
                size_checks += 1
        require(record['checks'] == size_checks and record['failures'] == 0, 'Wrong transfer totals')
        checks += size_checks
    return checks


def mutation_checks(witness, census12, independently_counted12):
    cases = []
    bad = deepcopy(witness)
    bad['states'][0]['populations'][-1] += 1
    cases.append(('altered future population', lambda: validate_witness(bad)))
    # Bind each distinct mutation in a default argument: no late closure reuse.
    bad2 = deepcopy(witness)
    bad2['states'][0]['full_mismatches'].pop()
    cases.append(('missing distance', lambda item=bad2: validate_witness(item)))
    bad3 = deepcopy(witness)
    bad3['states'][0]['initial'] = '0' + bad3['states'][0]['initial'][1:]
    cases.append(('changed initial cell', lambda item=bad3: validate_witness(item)))
    bad4 = deepcopy(witness)
    bad4['repair_offsets'] = [0, 1, 2]
    cases.append(('incorrect repair', lambda item=bad4: validate_witness(item)))
    bad5 = deepcopy(census12)
    bad5['unavoidable_errors'] = 0
    cases.append(('false perfect pairwise accuracy', lambda item=bad5: match_census(item, independently_counted12)))
    rejected = []
    for name, check in cases:
        try:
            check()
        except InvalidEvidence:
            rejected.append(name)
        else:
            raise InvalidEvidence('Mutation escaped detection: ' + name)
    return rejected


def main():
    start = time.perf_counter()
    certificates = json.loads((OUT / 'certificates.json').read_text())
    canonical = json.loads((OUT / 'canonical_discoveries.json').read_text())
    transfers = json.loads((OUT / 'transfer.json').read_text())
    negative = json.loads((OUT / 'negative_control.json').read_text())
    triggered = json.loads((OUT / 'triggered_repair.json').read_text())
    summary = json.loads((OUT / 'summary.json').read_text())
    validate_witness(certificates['witness'])
    print('Independent census replay, rings 1..16', flush=True)
    census12 = None
    census_states = 0
    for record in certificates['census']:
        calculated = independent_census(record['n'])
        match_census(record, calculated)
        census_states += calculated['states']
        if record['n'] == 12:
            census12 = calculated
    solutions = {}
    refutations = 0
    for run in canonical:
        h = run['horizon']
        expected = [j for j in range(h + 1) if comb(h, j) % 2]
        require(run['winner'] == expected, 'Candidate differs from formal binomial expansion')
        solutions[h] = run['winner']
        refutations += validate_trace(run)
    print('Independent transfer replay using cell lists and direct parity sums', flush=True)
    transfer_checks = verify_transfer(solutions, transfers['per_size'])
    require(transfer_checks == transfers['checks'] == summary['transfer']['checks'], 'Summary count mismatch')
    negative_refutations = validate_trace(negative)
    triggered_refutations = validate_trace(triggered)
    require(triggered['winner'] == [0, 1, 2, 3], 'Wrong collision-triggered repair')
    require(triggered['initial_examples'] == [r['word'] for r in certificates['witness']['states']],
            'Collision evidence was not used as the initial ledger')
    require(negative['status'] == 'grammar_exhausted', 'Wrong negative-control result')
    require(negative_refutations == 128, 'Negative control did not reject all templates')
    print('Checking lifted certificates and deliberate evidence mutations', flush=True)
    seed_texts = [s['initial'] for s in certificates['witness']['states']]
    for lift in certificates['lift_checks']:
        factor, repeat = lift['block_factor'], lift['repeats']
        require(factor > 0 and factor & (factor - 1) == 0, 'Non-dyadic block factor')
        states = [list(map(int, ''.join(c * factor for c in text) * repeat)) for text in seed_texts]
        require(direct_spectrum(states[0]) == direct_spectrum(states[1]), 'Lifted spectra differ')
        outcomes = []
        for state in states:
            for _ in range(lift['horizon']):
                state = advance(state)
            outcomes.append(sum(state))
        require(outcomes == lift['outcomes'], 'Wrong lifted outcomes')
    mutations = mutation_checks(certificates['witness'], certificates['census'][11], census12)
    result = {'status': 'PASS', 'independent_census_states': census_states,
              'independent_transfer_checks': transfer_checks,
              'canonical_candidate_refutations': refutations,
              'nonlinear_candidate_refutations': negative_refutations,
              'triggered_repair_refutations': triggered_refutations,
              'lifted_certificates': len(certificates['lift_checks']),
              'mutations_rejected': mutations,
              'elapsed_seconds': time.perf_counter() - start,
              'implementation': 'Separate list-cell dynamics and direct sums; imports none of world.py, synthesis.py or run_experiment.py.',
              'proof_status': 'Executable finite verification plus separate written general proofs; no Lean or other proof-assistant compilation.'}
    (OUT / 'verification.json').write_text(json.dumps(result, indent=2, sort_keys=True) + '\n')
    print(json.dumps(result, indent=2), flush=True)


if __name__ == '__main__':
    main()
