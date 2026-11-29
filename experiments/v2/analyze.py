"""Summarise any v2 raw.csv: n, success rate, mean/median/p95/stdev latency per group.

    python experiments/v2/analyze.py results/v2/baseline/<run_tag>
    python experiments/v2/analyze.py results/v2/concurrency/<run_tag> --by system mode workers conflict operation
"""
import argparse
import csv
import statistics
from collections import defaultdict
from pathlib import Path


def percentile(values, p):
    values = sorted(values)
    index = (len(values) - 1) * p
    lo = int(index)
    hi = min(lo + 1, len(values) - 1)
    weight = index - lo
    return values[lo] * (1 - weight) + values[hi] * weight


def summarise(rows, keys, value='latency_ms'):
    groups = defaultdict(list)
    totals = defaultdict(lambda: [0, 0])
    for row in rows:
        key = tuple(row.get(k, '') for k in keys)
        ok = str(row.get('success', 'True')).lower() == 'true'
        totals[key][1] += 1
        if ok:
            totals[key][0] += 1
            if row.get(value) not in (None, ''):
                groups[key].append(float(row[value]))
    out = []
    for key in sorted(totals):
        vals = groups[key]
        ok, n = totals[key]
        out.append({**dict(zip(keys, key)), 'n': n, 'success_rate': round(ok / n, 4),
                    'mean_ms': round(statistics.mean(vals), 3) if vals else '',
                    'median_ms': round(statistics.median(vals), 3) if vals else '',
                    'p95_ms': round(percentile(vals, .95), 3) if vals else '',
                    'stdev_ms': round(statistics.stdev(vals), 3) if len(vals) > 1 else 0})
    return out


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('run_dir')
    parser.add_argument('--file', default='raw.csv')
    parser.add_argument('--by', nargs='*', default=['system', 'mode', 'operation'])
    args = parser.parse_args()
    path = Path(args.run_dir) / args.file
    with path.open(newline='', encoding='utf-8') as f:
        rows = list(csv.DictReader(f))
    summary = summarise(rows, args.by)
    dest = path.with_name('summary.csv')
    with dest.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=list(summary[0]))
        writer.writeheader()
        writer.writerows(summary)
    for r in summary:
        label = ' '.join(f'{r[k]}' for k in args.by)
        print(f"{label:55} n={r['n']:<5} ok={r['success_rate']:.0%} median={r['median_ms']} p95={r['p95_ms']}")
    print(f'\nSaved {dest}')


if __name__ == '__main__':
    main()
