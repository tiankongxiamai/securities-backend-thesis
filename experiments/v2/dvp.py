"""DvP experiment (dimension D): atomic settlement vs. two-leg settlement across two databases.

Each trial: issue a security to the seller, give the buyer cash, seller offers, buyer accepts.
With probability --crash the settlement process "crashes" (fault injection), with
probability --race the seller concurrently transfers the security to someone else
while the buyer is accepting.

After each trial we look at BOTH ledgers:
    settled              paid and delivered        (ok)
    rejected_clean       neither paid nor delivered (ok)
    paid_not_delivered   buyer lost money           (INCONSISTENT)
    delivered_not_paid   seller lost the security   (INCONSISTENT)

    ENABLE_FAULTS=1 scripts/start_all.sh
    python experiments/v2/dvp.py --trials 100 --crash 0.1 --race 0.2
"""
import argparse
import random
import threading
import uuid

from common import clients, new_run_dir, write_csv, write_metadata, backend_mode
from client.accounts import account
from client.sdk import BackendClient

SELLER, BUYER, OTHER = account(3), account(4), account(5)
PRICE = 100


def balance(c, who):
    return c.cash_balance(who.address).body['balance']


def trial(c, crash, race):
    sid = f'DVP_{uuid.uuid4().hex[:12]}'
    assert c.issue(sid, 1000, SELLER.address).ok
    assert c.mint(BUYER.address, PRICE).ok
    o = c.offer(sid, BUYER.address, PRICE, SELLER)
    assert o.ok, o.error
    before = balance(c, BUYER), balance(c, SELLER)

    side = {}
    if race:   # seller tries to sell the same security to OTHER at the same moment
        other_client = BackendClient(c.name)
        barrier = threading.Barrier(2)

        def sell_elsewhere():
            barrier.wait()
            side['res'] = other_client.transfer(sid, OTHER.address, SELLER)
        t = threading.Thread(target=sell_elsewhere)
        t.start()
        barrier.wait()
    res = c.accept(sid, BUYER, inject_fault=crash)
    if race:
        t.join()

    after = balance(c, BUYER), balance(c, SELLER)
    owner = c.get(sid).body['owner'].lower()
    paid = after[0] - before[0] == -PRICE and after[1] - before[1] == PRICE
    delivered = owner == BUYER.address.lower()
    outcome = {(True, True): 'settled', (False, False): 'rejected_clean',
               (True, False): 'paid_not_delivered', (False, True): 'delivered_not_paid'}[(paid, delivered)]
    return dict(system=c.name, mode=backend_mode(c), security_id=sid, crash_injected=crash, race=race,
                race_transfer_ok=side['res'].ok if race else '', accept_status=res.status,
                compensated='refunded' in res.error, outcome=outcome,
                consistent=outcome in ('settled', 'rejected_clean'), operation='accept',
                latency_ms=round(res.ms, 3), success=res.ok, error=res.error)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--trials', type=int, default=50)
    parser.add_argument('--crash', type=float, default=0.1)
    parser.add_argument('--race', type=float, default=0.2)
    parser.add_argument('--systems', nargs='*', default=None)
    parser.add_argument('--seed', type=int, default=1)
    args = parser.parse_args()
    random.seed(args.seed)
    systems = clients(args.systems)
    out = new_run_dir('dvp')
    write_metadata(out, systems, trials=args.trials, crash=args.crash, race=args.race, seed=args.seed)
    plan = [(random.random() < args.crash, random.random() < args.race) for _ in range(args.trials)]
    rows = []
    for c in systems:
        for i, (crash, race) in enumerate(plan, 1):   # same plan for every backend
            rows.append(trial(c, crash, race))
        counts = {}
        for r in rows:
            if r['system'] == c.name:
                counts[r['outcome']] = counts.get(r['outcome'], 0) + 1
        print(f'{c.name:11} {counts}')
    write_csv(out / 'raw.csv', rows)
    print(f'Saved {out}\n  analyse: python experiments/v2/analyze.py {out} --by system outcome')


if __name__ == '__main__':
    main()
