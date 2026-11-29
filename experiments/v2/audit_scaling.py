"""Audit cost vs. history length (statistical part of dimension A).

For growing history sizes, measure
  * full audit  (GET /audit/verify)              - latency per run
  * history of one security (GET .../history)    - latency per run

Run on a FRESH backend (tamper experiments leave problems behind):
    FRESH=1 scripts/start_all.sh
    python experiments/v2/audit_scaling.py --sizes 200 500 1000 2000 --repeats 20
"""
import argparse
import random
import uuid

from common import clients, new_run_dir, write_csv, write_metadata, backend_mode
from client.accounts import ALICE, BOB


def grow(client, target_events, created):
    """Add issue+transfer pairs until the history has at least `target_events` events."""
    while 2 * len(created) < target_events:
        sid = f'AUD_{uuid.uuid4().hex[:12]}'
        assert client.issue(sid, 1000, ALICE.address).ok
        assert client.transfer(sid, BOB.address, ALICE).ok
        created.append(sid)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--sizes', nargs='*', type=int, default=[100, 300, 1000])
    parser.add_argument('--repeats', type=int, default=10)
    parser.add_argument('--systems', nargs='*', default=None)
    args = parser.parse_args()
    systems = clients(args.systems)
    out = new_run_dir('audit_scaling')
    write_metadata(out, systems, sizes=args.sizes, repeats=args.repeats)
    rows = []
    for c in systems:
        mode, created = backend_mode(c), []
        for size in sorted(args.sizes):
            grow(c, size, created)
            for rep in range(1, args.repeats + 1):
                v = c.verify()
                rows.append(dict(system=c.name, mode=mode, history_events=v.body.get('events_checked') if v.ok else '',
                                 target_size=size, repeat=rep, operation='verify_all', latency_ms=round(v.ms, 3),
                                 server_ms=v.body.get('server_ms') if v.ok else '', success=v.ok and v.body['ok'],
                                 error='' if v.ok else v.error))
                h = c.history(random.choice(created))
                rows.append(dict(system=c.name, mode=mode, history_events=2 * len(created), target_size=size,
                                 repeat=rep, operation='history_one', latency_ms=round(h.ms, 3), server_ms='',
                                 success=h.ok, error='' if h.ok else h.error))
            print(f'{c.name:11} size={size:6} verify≈{rows[-2]["latency_ms"]} ms')
    write_csv(out / 'raw.csv', rows)
    print(f'Saved {out}\n  analyse: python experiments/v2/analyze.py {out} --by system mode target_size operation')


if __name__ == '__main__':
    main()
