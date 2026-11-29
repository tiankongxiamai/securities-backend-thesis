"""Concurrency experiment (dimension C): throughput, latency and CORRECTNESS under parallel load.

Two knobs:
  --workers   how many client threads send requests at the same time
  --group     conflict group size g: every security receives g simultaneous transfer
              attempts from its real owner to g different receivers.
              g = 1  -> no conflicts (pure throughput)
              g > 1  -> exactly ONE attempt may succeed, the others must be rejected

After each batch the invariants are checked:
  * exactly one successful transfer per security   (more than one = double spend)
  * final owner == receiver of the successful attempt
  * history contains exactly issue + one transfer   (if the backend stores history)

    python experiments/v2/concurrency.py --workers 1 4 16 --group 1 2 8 --securities 30 --repeats 3

Note: every security gets its OWN owner account. On the blockchain one account's
transactions are ordered by its nonce, so sharing an owner between securities would add
nonce collisions that have nothing to do with the conflict being measured.
"""
import argparse
import random
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

from common import clients, new_run_dir, write_csv, write_metadata, backend_mode
from client.accounts import accounts
from client.sdk import BackendClient

_local = threading.local()


def thread_client(name):
    """requests.Session is not meant to be shared between threads -> one client per thread."""
    if not hasattr(_local, 'clients'):
        _local.clients = {}
    if name not in _local.clients:
        _local.clients[name] = BackendClient(name)
    return _local.clients[name]


def error_class(call):
    if call.ok:
        return ''
    text = call.error.lower()
    for needle, label in [('nonce', 'nonce_conflict'), ('signature', 'stale_or_bad_signature'),
                          ('only current owner', 'not_owner'), ('revert', 'reverted'),
                          ('locked', 'db_locked'), ('timeout', 'timeout')]:
        if needle in text:
            return label
    return f'http_{call.status}'


def run_batch(client, workers, group, n_securities, pool, repeat, mode):
    owners, receivers = pool[1:1 + n_securities], pool[1 + n_securities:]
    if len(receivers) < group:
        raise SystemExit(f'Not enough accounts: start anvil with more (--accounts), need {1 + n_securities + group}')
    # ---- setup (not measured): one security per owner
    sids = []
    for owner in owners:
        sid = f'CC_{uuid.uuid4().hex[:12]}'
        r = client.issue(sid, 1000, owner.address)
        assert r.ok, r.error
        sids.append((sid, owner))
    # ---- tasks: the g attempts for the same security are adjacent, so they really overlap
    tasks = []
    for sid, owner in sids:
        for target in random.sample(receivers, group):
            tasks.append((sid, owner, target))

    def attempt(task):
        sid, owner, target = task
        c = thread_client(client.name)
        start = time.perf_counter()
        res = c.transfer(sid, target.address, owner)
        return task, res, start

    t0 = time.perf_counter()
    with ThreadPoolExecutor(max_workers=workers) as ex:
        results = list(ex.map(attempt, tasks))
    wall = time.perf_counter() - t0

    rows = []
    for (sid, owner, target), res, start in results:
        rows.append(dict(system=client.name, mode=mode, workers=workers, group=group, repeat=repeat,
                         security_id=sid, receiver=target.address, operation='transfer',
                         start_offset_ms=round((start - t0) * 1000, 3), latency_ms=round(res.ms, 3),
                         success=res.ok, http_status=res.status, error_class=error_class(res), error=res.error))

    # ---- invariants
    violations = {'double_success': 0, 'no_success': 0, 'owner_mismatch': 0, 'history_mismatch': 0}
    for sid, _ in sids:
        mine = [r for r in rows if r['security_id'] == sid]
        winners = [r for r in mine if r['success']]
        final = client.get(sid).body['owner'].lower()
        if len(winners) > 1:
            violations['double_success'] += 1
        if not winners:
            violations['no_success'] += 1
        elif final not in {w['receiver'].lower() for w in winners} or (len(winners) == 1 and final != winners[0]['receiver'].lower()):
            violations['owner_mismatch'] += 1
        h = client.history(sid)            # 501 when AUDIT_MODE=none -> skipped
        if h.ok and len(h.body) != 1 + len(winners):   # issue + one event per accepted transfer
            violations['history_mismatch'] += 1
    ok = sum(r['success'] for r in rows)
    batch = dict(system=client.name, mode=mode, workers=workers, group=group, repeat=repeat,
                 securities=len(sids), attempts=len(tasks), successes=ok, wall_s=round(wall, 4),
                 throughput_tps=round(ok / wall, 3) if wall else 0,
                 attempts_per_s=round(len(tasks) / wall, 3) if wall else 0, **violations)
    return rows, batch


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--workers', nargs='*', type=int, default=[1, 4, 16])
    parser.add_argument('--group', nargs='*', type=int, default=[1, 2, 4])
    parser.add_argument('--securities', type=int, default=30)
    parser.add_argument('--repeats', type=int, default=3)
    parser.add_argument('--accounts', type=int, default=60, help='must not exceed anvil --accounts')
    parser.add_argument('--systems', nargs='*', default=None)
    args = parser.parse_args()
    systems = clients(args.systems)
    pool = accounts(args.accounts)
    out = new_run_dir('concurrency')
    write_metadata(out, systems, **{k: v for k, v in vars(args).items() if k != "systems"}, system_names=args.systems)
    rows, batches = [], []
    for repeat in range(1, args.repeats + 1):
        for workers in args.workers:
            for group in args.group:
                for c in random.sample(systems, len(systems)):
                    r, b = run_batch(c, workers, group, args.securities, pool, repeat, backend_mode(c))
                    rows += r
                    batches.append(b)
                    print(f"{c.name:11} w={workers:3} g={group} rep={repeat}  tps={b['throughput_tps']:8}  "
                          f"ok={b['successes']}/{b['attempts']}  double={b['double_success']} lost={b['no_success']}")
    write_csv(out / 'raw.csv', rows)
    write_csv(out / 'batches.csv', batches)
    audits = {c.name: (lambda v: v.body.get('ok') if v.ok else v.error)(c.verify()) for c in systems}
    (out / 'audit_after.txt').write_text(str(audits))
    print(f'audit after experiment: {audits}\nSaved {out}')
    print(f'  analyse: python experiments/v2/analyze.py {out} --by system mode workers group')


if __name__ == '__main__':
    main()
