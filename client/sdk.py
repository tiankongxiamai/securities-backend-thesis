"""One small HTTP client used by experiments, tests and the UI.

Every experiment talks to the three backends ONLY through this class, i.e. only
through HTTP/FastAPI. That keeps the measurement path identical for all systems.
"""
import time
from dataclasses import dataclass
import requests

SYSTEMS = {
    'sqlite': 'http://127.0.0.1:8000',
    'blockchain': 'http://127.0.0.1:8001',
    'postgresql': 'http://127.0.0.1:8002',
}


@dataclass
class Call:
    status: int
    body: object
    ms: float

    @property
    def ok(self):
        return 200 <= self.status < 300

    @property
    def error(self):
        if self.ok:
            return ''
        if isinstance(self.body, dict):
            return str(self.body.get('detail', self.body))[:300]
        return str(self.body)[:300]


class BackendClient:
    def __init__(self, name, base_url=None, timeout=60):
        self.name = name
        self.base = base_url or SYSTEMS[name]
        self.timeout = timeout
        self.session = requests.Session()   # keep-alive: no new TCP connection per request

    # ------------------------------------------------------------ low level
    def call(self, method, path, json=None, params=None) -> Call:
        start = time.perf_counter()
        try:
            r = self.session.request(method, self.base + path, json=json, params=params, timeout=self.timeout)
            try:
                body = r.json()
            except ValueError:
                body = r.text
            status = r.status_code
        except requests.RequestException as exc:
            status, body = 0, {'detail': f'{type(exc).__name__}: {exc}'}
        return Call(status, body, (time.perf_counter() - start) * 1000)

    # ------------------------------------------------------------ business operations
    def health(self):
        return self.call('GET', '/health')

    def issue(self, security_id, nominal_value, owner):
        return self.call('POST', '/securities',
                         {'security_id': security_id, 'nominal_value': nominal_value, 'owner': owner})

    def get(self, security_id):
        return self.call('GET', f'/securities/{security_id}')

    def transfer(self, security_id, new_owner, sender):
        """`sender` is an eth_account LocalAccount (address + private key)."""
        return self.call('POST', f'/securities/{security_id}/transfer',
                         {'sender': sender.address, 'new_owner': new_owner})
