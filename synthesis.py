"""Counterexample-ledger ablation. No learned model is called by this code."""
from collections import defaultdict
import random
import time
from world import evolve, parity_count, templates


def candidate_order(seed, horizon):
    rng = random.Random(200000 + 1000 * seed + horizon)
    groups = defaultdict(list)
    for item in templates():
        groups[(len(item), max(item))].append(item)
    ordered = []
    for key in sorted(groups):
        rng.shuffle(groups[key])
        ordered.extend(groups[key])
    return ordered


def solve(horizon, mode='ledger', seed=0, n=12, nonlinear=False, keep_trace=False,
          initial_examples=()):
    if mode not in ('ledger', 'restart'):
        raise ValueError(mode)
    start = time.perf_counter()
    states = list(range(1 << n))
    random.Random(700000 + 1000 * seed + horizon).shuffle(states)
    oracle_cache = {}
    feature_cache = {}
    counterexamples = list(dict.fromkeys(initial_examples))
    if any(not isinstance(w, int) or not 0 <= w < (1 << n) for w in counterexamples):
        raise ValueError('Invalid initial example')
    trace = []
    calls = reads = updates = oracle_queries = 0
    full_verifications = prefiltered = considered = 0
    winner = None

    def oracle(word):
        nonlocal updates, oracle_queries
        if word not in oracle_cache:
            oracle_cache[word] = evolve(word, n, horizon, nonlinear).bit_count()
            oracle_queries += 1
            updates += n * horizon
        return oracle_cache[word]

    def predict(offsets, word):
        nonlocal calls, reads
        key = (offsets, word)
        if key not in feature_cache:
            feature_cache[key] = parity_count(word, n, offsets)
            calls += 1
            reads += n * len(offsets)
        return feature_cache[key]

    for offsets in candidate_order(seed, horizon):
        considered += 1
        failure = None
        stage = 'scan'
        if mode == 'ledger':
            for word in counterexamples:
                if predict(offsets, word) != oracle(word):
                    failure = word
                    stage = 'ledger'
                    prefiltered += 1
                    break
        if failure is None:
            full_verifications += 1
            for word in states:
                if predict(offsets, word) != oracle(word):
                    failure = word
                    break
        if failure is None:
            winner = offsets
            break
        if failure not in counterexamples:
            counterexamples.append(failure)
        if keep_trace:
            trace.append({'candidate': list(offsets), 'word': failure,
                          'expected': oracle(failure), 'predicted': predict(offsets, failure),
                          'source': stage})

    return {'horizon': horizon, 'mode': mode, 'seed': seed, 'n': n,
            'nonlinear': nonlinear, 'initial_examples': list(initial_examples),
            'status': 'certified' if winner else 'grammar_exhausted',
            'winner': list(winner) if winner else None,
            'candidate_count': considered, 'full_verifications': full_verifications,
            'prefiltered': prefiltered, 'counterexample_count': len(counterexamples),
            'oracle_queries': oracle_queries, 'oracle_cell_updates': updates,
            'feature_evaluations': calls, 'feature_cell_reads': reads,
            'total_cell_work': updates + reads,
            'wall_seconds': time.perf_counter() - start,
            'trace': trace if keep_trace else None}
