"""Sequential workload-size scaling; does not delete/reset any prior state."""
import csv
import json
import sys
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from experiments.phase6.adapters import SQLiteV2, BlockchainV2
from experiments.phase6.config import WORKLOAD_SIZES, REPEATS_PER_SIZE, NOMINAL_VALUE


def main():
    chain = BlockchainV2()
    systems = [SQLiteV2(), chain]
    alice, bob = chain.w3.eth.accounts[:2]
    run_tag = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S') + '_' + uuid.uuid4().hex[:6]
    out = ROOT / 'results' / 'phase6' / run_tag
    out.mkdir(parents=True, exist_ok=False)
    rows = []
    summaries = []
    for size in WORKLOAD_SIZES:
        for repeat in range(1, REPEATS_PER_SIZE + 1):
            for system in systems:
                batch_start = time.perf_counter()
                success_count = 0
                for index in range(size):
                    security_id = f'P6_{uuid.uuid4().hex}'
                    operations = [('issue', lambda: system.issue(security_id, NOMINAL_VALUE, alice)),
                                  ('read_after_issue', lambda: system.get(security_id)),
                                  ('transfer', lambda: system.transfer(security_id, bob, sender=alice)),
                                  ('read_after_transfer', lambda: system.get(security_id))]
                    for op_name, action in operations:
                        start = time.perf_counter()
                        try:
                            result = action()
                            if op_name == 'read_after_issue' and (result[2].lower() != alice.lower()):
                                raise AssertionError('Owner mismatch after issue')
                            if op_name == 'read_after_transfer' and (result[2].lower() != bob.lower()):
                                raise AssertionError('Owner mismatch after transfer')
                            ok, error = True, ''
                            success_count += 1
                        except Exception as exc:
                            ok, error = False, f'{type(exc).__name__}: {exc}'
                        latency = (time.perf_counter() - start) * 1000
                        rows.append(dict(run_tag=run_tag, workload_size=size, repeat=repeat, system=system.name,
                                         security_id=security_id, operation=op_name, latency_ms=round(latency, 6), success=ok, error=error))
                        if not ok:
                            break
                duration = time.perf_counter() - batch_start
                summaries.append(dict(run_tag=run_tag, workload_size=size, repeat=repeat, system=system.name,
                                      batch_seconds=round(duration, 6), successful_operations=success_count,
                                      operations_per_second=round(success_count / duration, 4) if duration else 0))
                print(f'{system.name:12} size={size:4} repeat={repeat} ops={success_count:4} elapsed={duration:.2f}s')
    for filename, data in [('raw.csv', rows), ('batch_summary.csv', summaries)]:
        with (out / filename).open('w', newline='', encoding='utf-8') as f:
            writer = csv.DictWriter(f, fieldnames=list(data[0]))
            writer.writeheader()
            writer.writerows(data)
    metadata = dict(run_tag=run_tag, workload_sizes=WORKLOAD_SIZES, repeats_per_size=REPEATS_PER_SIZE,
                    nominal_value=NOMINAL_VALUE, rpc_url='http://127.0.0.1:8545',
                    sqlite_file='data/phase6_centralized.db', sequential=True,
                    note='Local SQLite embedded calls versus Web3/Anvil RPC. Not production-equivalent environments.')
    (out / 'metadata.json').write_text(json.dumps(metadata, indent=2), encoding='utf-8')
    print(f'\nResults saved to {out}')

if __name__ == '__main__':
    main()
