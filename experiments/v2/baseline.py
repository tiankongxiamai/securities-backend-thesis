"""Baseline workflow: issue -> read -> transfer -> read, sequentially, for all three backends.

Replaces experiments/http_benchmark.py + experiments/postgresql_http_benchmark.py
(same four operations, but one script, one CSV, three systems).

    python experiments/v2/baseline.py --runs 200
"""
import argparse
import random
import uuid

from common import clients, new_run_dir, write_csv, write_metadata, backend_mode
from client.accounts import ALICE, BOB

NOMINAL_VALUE = 1000


def one_workflow(client, run, mode):
    sid = f'BASE_{run}_{uuid.uuid4().hex[:10]}'
    rows = []
    steps = [
        ('issue', lambda: client.issue(sid, NOMINAL_VALUE, ALICE.address), ALICE.address),
        ('read_after_issue', lambda: client.get(sid), ALICE.address),
        ('transfer', lambda: client.transfer(sid, BOB.address, ALICE), BOB.address),
        ('read_after_transfer', lambda: client.get(sid), BOB.address),
    ]
    for op, action, expected_owner in steps:
        res = action()
        owner = res.body.get('owner', '') if isinstance(res.body, dict) else ''
        success = res.ok and owner.lower() == expected_owner.lower()
        rows.append(dict(run=run, system=client.name, mode=mode, security_id=sid, operation=op,
                         latency_ms=round(res.ms, 4), prepare_ms=round(res.prepare_ms, 4), http_status=res.status, success=success,
                         error='' if success else res.error))
        if not success:
            break
    return rows


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--runs', type=int, default=50)
    parser.add_argument('--systems', nargs='*', default=None, help='subset, e.g. sqlite postgresql')
    parser.add_argument('--warmup', type=int, default=5, help='runs discarded before measuring')
    args = parser.parse_args()

    systems = clients(args.systems)
    modes = {c.name: backend_mode(c) for c in systems}
    out = new_run_dir('baseline')
    write_metadata(out, systems, runs=args.runs, warmup=args.warmup)

    for w in range(args.warmup):
        for c in systems:
            one_workflow(c, -w, modes[c.name])

    rows = []
    for run in range(1, args.runs + 1):
        order = systems[:]
        random.shuffle(order)          # avoid "always measured first" bias
        for c in order:
            rows += one_workflow(c, run, modes[c.name])
        if run % 10 == 0:
            print(f'run {run}/{args.runs}')
    write_csv(out / 'raw.csv', rows)
    failed = sum(not r['success'] for r in rows)
    print(f'Saved {len(rows)} rows to {out} ({failed} failed)')


if __name__ == '__main__':
    main()
