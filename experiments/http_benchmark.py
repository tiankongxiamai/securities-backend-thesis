"""Run both live HTTP APIs; measure end-to-end client-observed latency."""
import csv
import json
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / 'results' / 'http_api'
URLS = {'centralized': 'http://127.0.0.1:8000', 'blockchain': 'http://127.0.0.1:8001'}
ALICE = '0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266'
BOB = '0x70997970C51812dc3A010C7d01b50e0d17dc79C8'
REPEATS = 5  # Start small; change later when both APIs are stable.

def call(base, method, path, payload=None):
    body = json.dumps(payload).encode() if payload is not None else None
    request = Request(base + path, data=body, method=method,
                      headers={'Content-Type': 'application/json'})
    start = time.perf_counter()
    try:
        with urlopen(request, timeout=45) as response:
            status = response.status
            data = json.loads(response.read())
    except HTTPError as exc:
        status = exc.code
        data = json.loads(exc.read())
    except URLError as exc:
        status = 0
        data = {'error': str(exc)}
    elapsed_ms = (time.perf_counter() - start) * 1000
    return status, data, elapsed_ms

def main():
    RESULTS.mkdir(parents=True, exist_ok=True)
    rows = []
    for run in range(1, REPEATS + 1):
        token = uuid.uuid4().hex[:10]
        for system, base in URLS.items():
            security_id = f'HTTP_{run}_{token}'
            operations = [
                ('issue', 'POST', '/securities', {'security_id': security_id, 'nominal_value': 1000, 'owner': ALICE}, 201),
                ('read_after_issue', 'GET', f'/securities/{security_id}', None, 200),
                ('transfer', 'POST', f'/securities/{security_id}/transfer', {'sender': ALICE, 'new_owner': BOB}, 200),
                ('read_after_transfer', 'GET', f'/securities/{security_id}', None, 200),
            ]
            for operation, method, path, payload, expected_status in operations:
                status, response, ms = call(base, method, path, payload)
                expected_owner = ALICE if operation in ('issue', 'read_after_issue') else BOB
                success = status == expected_status and response.get('owner', '').lower() == expected_owner.lower()
                rows.append({'run': run, 'system': system, 'security_id': security_id,
                             'operation': operation, 'latency_ms': round(ms, 4),
                             'http_status': status, 'success': success,
                             'error': '' if success else json.dumps(response)[:500]})
                print(f'{system:12} run={run} {operation:20} {ms:9.3f} ms status={status} success={success}')
                if not success:
                    print('Workflow stopped after failed operation:', response)
                    break
    timestamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%SZ')
    dest = RESULTS / f'http_benchmark_{timestamp}_{uuid.uuid4().hex[:6]}.csv'
    with dest.open('w', newline='', encoding='utf-8') as f:
        writer = csv.DictWriter(f, fieldnames=['run','system','security_id','operation','latency_ms','http_status','success','error'])
        writer.writeheader()
        writer.writerows(rows)
    print(f'\nSaved {len(rows)} measurements to {dest}')
    if not all(row['success'] for row in rows):
        raise SystemExit('Some HTTP operations failed; inspect the CSV')

if __name__ == '__main__':
    main()
