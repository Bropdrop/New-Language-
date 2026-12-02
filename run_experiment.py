#!/usr/bin/env python3
"""Reproduce the exact obstruction, synthesis ablation and transfer checks."""
import csv
import hashlib
import json
from collections import Counter, defaultdict
from pathlib import Path
import platform
import random
import statistics
import time
from synthesis import solve
from world import evolve, parity_count, parse_state, polynomial_support, spectrum, step, text_state

ROOT = Path(__file__).resolve().parent
OUT = ROOT / 'results'


def write_json(name, data):
    (OUT / name).write_text(json.dumps(data, indent=2, sort_keys=True) + '\n')


def census(n, horizon=3, details=False):
    buckets = defaultdict(Counter)
    representatives = {}
    for word in range(1 << n):
        key = spectrum(word, n)
        value = evolve(word, n, horizon).bit_count()
        buckets[key][value] += 1
        representatives.setdefault((key, value), word)
    correct = sum(max(hist.values()) for hist in buckets.values())
    ambiguous = [(key, hist) for key, hist in buckets.items() if len(hist) > 1]
    result = {'n': n, 'horizon': horizon, 'states': 1 << n, 'feature_classes': len(buckets),
              'ambiguous_classes': len(ambiguous), 'optimal_correct': correct,
              'unavoidable_errors': (1 << n) - correct,
              'optimal_accuracy': correct / (1 << n)}
    if details:
        result['ambiguous_histograms'] = [
            {'features': list(key), 'outcomes': dict(sorted(hist.items())),
             'representatives': {str(y): text_state(representatives[(key, y)], n) for y in sorted(hist)}}
            for key, hist in ambiguous]
    return result


def collision(n=12):
    seen = {}
    for word in range(1 << n):
        key = spectrum(word, n)
        value = evolve(word, n, 3).bit_count()
        if key in seen and seen[key][1] != value:
            pair = (seen[key][0], word)
            states = []
            for initial in pair:
                trajectory = [initial]
                for _ in range(3):
                    trajectory.append(step(trajectory[-1], n))
                states.append({'initial': text_state(initial, n), 'word': initial,
                               'trajectory': [text_state(w, n) for w in trajectory],
                               'populations': [w.bit_count() for w in trajectory],
                               'full_mismatches': [parity_count(initial, n, (0, d)) for d in range(n)],
                               'repair_count': parity_count(initial, n, (0, 1, 2, 3))})
            return {'n': n, 'horizon': 3, 'features': list(key), 'states': states,
                    'repair_offsets': [0, 1, 2, 3]}
        seen.setdefault(key, (word, value))
    return None


def lifts(witness):
    records = []
    a, b = (s['initial'] for s in witness['states'])
    for factor in (1, 2, 4, 8, 16):
        for repeats in (1, 2, 3, 7):
            texts = [''.join(c * factor for c in source) * repeats for source in (a, b)]
            n = len(texts[0])
            words = [parse_state(t) for t in texts]
            sigs = [spectrum(w, n) for w in words]
            outcomes = [evolve(w, n, 3 * factor).bit_count() for w in words]
            assert sigs[0] == sigs[1]
            assert outcomes == [4 * factor * repeats, 8 * factor * repeats]
            records.append({'block_factor': factor, 'repeats': repeats, 'n': n,
                            'horizon': 3 * factor, 'outcomes': outcomes})
    return records


def transfer(solutions, protocol):
    checks = failures = 0
    per_size = []
    samples = protocol['transfer_samples_per_size']
    for n in protocol['transfer_exhaustive_ring_sizes'] + protocol['transfer_sampled_ring_sizes']:
        exhaustive = n in protocol['transfer_exhaustive_ring_sizes']
        if exhaustive:
            states = range(1 << n)
        else:
            rng = random.Random(910000 + n)
            states = [rng.getrandbits(n) for _ in range(samples)]
        size_checks = size_failures = 0
        for word in states:
            future = word
            for h in range(1, 8):
                future = step(future, n)
                expected = future.bit_count()
                predicted = parity_count(word, n, solutions[h])
                size_checks += 1
                size_failures += predicted != expected
        checks += size_checks
        failures += size_failures
        per_size.append({'n': n, 'exhaustive': exhaustive, 'checks': size_checks,
                         'failures': size_failures})
    return {'checks': checks, 'failures': failures, 'per_size': per_size}


def main():
    started = time.perf_counter()
    OUT.mkdir(exist_ok=True)
    protocol_bytes = (ROOT / 'PROTOCOL.json').read_bytes()
    protocol = json.loads(protocol_bytes)
    print('Census of all states on rings 1..16', flush=True)
    rows = [census(n, details=(n == 12)) for n in protocol['exhaustive_ring_sizes']]
    witness = collision()
    certificates = {'experiment': protocol['experiment'], 'witness': witness,
                    'census': rows, 'lift_checks': lifts(witness)}
    write_json('certificates.json', certificates)
    print('Witness:', [s['initial'] for s in witness['states']], flush=True)
    print('Paired synthesis ablation: 7 horizons x 20 seeds x 2 strategies', flush=True)
    runs, canonical = [], []
    for h in protocol['synthesis_horizons']:
        for seed in protocol['seeds']:
            for mode in protocol['strategies']:
                result = solve(h, mode, seed, keep_trace=(seed == 0))
                assert result['status'] == 'certified'
                assert tuple(result['winner']) == polynomial_support(h)
                if seed == 0 and mode == 'ledger':
                    canonical.append(result)
                runs.append(result)
    write_json('synthesis_runs.json', runs)
    write_json('canonical_discoveries.json', canonical)
    fields = [k for k in runs[0] if k not in ('winner', 'trace', 'initial_examples')]
    with (OUT / 'benchmark.csv').open('w', newline='') as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, lineterminator='\n')
        writer.writeheader()
        writer.writerows({k: run[k] for k in fields} for run in runs)
    by_task_seed = {(r['horizon'], r['seed'], r['mode']): r for r in runs}
    comparisons = []
    for h in protocol['synthesis_horizons']:
        ratios = []
        eval_ratios = []
        for seed in protocol['seeds']:
            ledger = by_task_seed[h, seed, 'ledger']
            restart = by_task_seed[h, seed, 'restart']
            ratios.append(ledger['total_cell_work'] / restart['total_cell_work'])
            eval_ratios.append(ledger['feature_evaluations'] / restart['feature_evaluations'])
        comparisons.append({'horizon': h, 'median_total_work_ratio': statistics.median(ratios),
                            'min_total_work_ratio': min(ratios), 'max_total_work_ratio': max(ratios),
                            'median_feature_evaluation_ratio': statistics.median(eval_ratios)})
    solutions = {item['horizon']: tuple(item['winner']) for item in canonical}
    triggered = solve(3, 'ledger', 0, keep_trace=True,
                      initial_examples=[item['word'] for item in witness['states']])
    assert triggered['winner'] == [0, 1, 2, 3]
    triggered['trigger'] = 'Exact collision under the complete population-plus-pair-spectrum representation'
    triggered['interpretation'] = 'Uses the automatically found collision as initial evidence. Higher-arity parity syntax is supplied by the author, not invented by an LLM.'
    write_json('triggered_repair.json', triggered)
    print('Checking transfer to unseen sizes', flush=True)
    transferred = transfer(solutions, protocol)
    write_json('transfer.json', transferred)
    print('Running nonlinear negative control', flush=True)
    negative = solve(1, 'ledger', 0, nonlinear=True, keep_trace=True)
    assert negative['status'] == 'grammar_exhausted'
    write_json('negative_control.json', negative)
    total_ledger = sum(r['total_cell_work'] for r in runs if r['mode'] == 'ledger')
    total_restart = sum(r['total_cell_work'] for r in runs if r['mode'] == 'restart')
    summary = {'experiment': protocol['experiment'], 'version': protocol['version'],
               'protocol_sha256': hashlib.sha256(protocol_bytes).hexdigest(),
               'python': platform.python_version(), 'platform': platform.platform(),
               'smallest_obstruction_n_in_exhaustive_range': next(r['n'] for r in rows if r['unavoidable_errors']),
               'ring12': rows[11], 'ring16': rows[15],
               'canonical_solutions': {str(h): list(a) for h, a in solutions.items()},
               'benchmark_runs': len(runs), 'benchmark_paired_comparisons': len(runs) // 2,
               'benchmark': comparisons,
               'aggregate_total_work_ratio': total_ledger / total_restart,
               'aggregate_ledger_work': total_ledger, 'aggregate_restart_work': total_restart,
               'transfer': transferred,
               'negative_control_status': negative['status'],
               'elapsed_seconds': time.perf_counter() - started,
               'model_calls': 0, 'paid_inference_calls': 0,
               'scope': 'Deterministic program-synthesis pilot with a supplied parity grammar; no LLM creativity test.'}
    write_json('summary.json', summary)
    print(json.dumps({'summary': str(OUT / 'summary.json'),
                      'work_ratio': summary['aggregate_total_work_ratio'],
                      'transfer_checks': transferred['checks'],
                      'transfer_failures': transferred['failures'],
                      'seconds': summary['elapsed_seconds']}, indent=2), flush=True)


if __name__ == '__main__':
    main()
