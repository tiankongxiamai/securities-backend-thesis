"""Integration tests; require Anvil and both FastAPI servers running."""
import json
import unittest
import uuid
from urllib.request import Request, urlopen
from urllib.error import HTTPError, URLError

URLS = ('http://127.0.0.1:8000', 'http://127.0.0.1:8001')
ALICE = '0xf39Fd6e51aad88F6F4ce6aB8827279cffFb92266'
BOB = '0x70997970C51812dc3A010C7d01b50e0d17dc79C8'
OTHER = '0x3C44CdDdB6a900fa2b585dd299e03d12FA4293BC'
ZERO = '0x0000000000000000000000000000000000000000'

def call(base, method, path, payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = Request(base + path, data=data, method=method, headers={'Content-Type': 'application/json'})
    try:
        with urlopen(req, timeout=40) as response:
            return response.status, json.loads(response.read())
    except HTTPError as exc:
        return exc.code, json.loads(exc.read())

def issue(base, security_id, owner=ALICE):
    return call(base, 'POST', '/securities', {'security_id': security_id, 'nominal_value': 1000, 'owner': owner})

class HTTPBackendIntegrationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        for base in URLS:
            try:
                status, response = call(base, 'GET', '/health')
            except (URLError, TimeoutError) as exc:
                raise RuntimeError(f'Start both API servers before running tests: {base}: {exc}') from exc
            if status != 200:
                raise RuntimeError(f'Health check failed at {base}: {status} {response}')

    def test_issue_read_transfer_read(self):
        for base in URLS:
            with self.subTest(base=base):
                sid = 'HTTP_TEST_' + uuid.uuid4().hex[:12]
                status, data = issue(base, sid)
                self.assertEqual(status, 201, data)
                self.assertEqual(data['owner'].lower(), ALICE.lower())
                status, data = call(base, 'GET', f'/securities/{sid}')
                self.assertEqual(status, 200, data)
                self.assertEqual(data['owner'].lower(), ALICE.lower())
                status, data = call(base, 'POST', f'/securities/{sid}/transfer', {'sender': ALICE, 'new_owner': BOB})
                self.assertEqual(status, 200, data)
                self.assertEqual(data['owner'].lower(), BOB.lower())
                status, data = call(base, 'GET', f'/securities/{sid}')
                self.assertEqual(status, 200, data)
                self.assertEqual(data['owner'].lower(), BOB.lower())

    def test_duplicate_issue_rejected(self):
        for base in URLS:
            with self.subTest(base=base):
                sid = 'HTTP_DUP_' + uuid.uuid4().hex[:12]
                self.assertEqual(issue(base, sid)[0], 201)
                self.assertEqual(issue(base, sid)[0], 409)

    def test_zero_owner_rejected(self):
        for base in URLS:
            with self.subTest(base=base):
                sid = 'HTTP_ZERO_' + uuid.uuid4().hex[:12]
                self.assertEqual(issue(base, sid, ZERO)[0], 422)

    def test_missing_security_rejected(self):
        for base in URLS:
            with self.subTest(base=base):
                sid = 'HTTP_MISSING_' + uuid.uuid4().hex[:12]
                self.assertEqual(call(base, 'GET', f'/securities/{sid}')[0], 404)

    def test_unauthorized_transfer_rejected(self):
        for base in URLS:
            with self.subTest(base=base):
                sid = 'HTTP_UNAUTH_' + uuid.uuid4().hex[:12]
                self.assertEqual(issue(base, sid)[0], 201)
                status, _ = call(base, 'POST', f'/securities/{sid}/transfer', {'sender': OTHER, 'new_owner': BOB})
                self.assertIn(status, (403, 409))
                self.assertEqual(call(base, 'GET', f'/securities/{sid}')[1]['owner'].lower(), ALICE.lower())

    def test_zero_new_owner_rejected(self):
        for base in URLS:
            with self.subTest(base=base):
                sid = 'HTTP_BADTRANSFER_' + uuid.uuid4().hex[:12]
                self.assertEqual(issue(base, sid)[0], 201)
                self.assertEqual(call(base, 'POST', f'/securities/{sid}/transfer', {'sender': ALICE, 'new_owner': ZERO})[0], 422)

if __name__ == '__main__':
    unittest.main()
