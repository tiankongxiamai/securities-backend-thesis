"""One small HTTP client used by experiments, tests and the UI.

Every experiment talks to the three backends ONLY through this class, i.e. only
through HTTP/FastAPI. That keeps the measurement path identical for all systems.
"""
import time
from dataclasses import dataclass
import requests
from eth_account import Account
from eth_account.messages import encode_defunct
from web3 import Web3

SYSTEMS = {
    'sqlite': 'http://127.0.0.1:8000',
    'blockchain': 'http://127.0.0.1:8001',
    'postgresql': 'http://127.0.0.1:8002',
}


@dataclass
class Call:
    status: int
    body: object
    ms: float               # total client-observed latency (prepare + sign + submit)
    prepare_ms: float = 0   # step 2: time spent fetching the payload to sign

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
        self._modes = None

    @property
    def modes(self):
        if self._modes is None:
            self._modes = self.health().body
        return self._modes

    @property
    def auth_mode(self):
        return self.modes.get('auth_mode', 'none')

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

    # ------------------------------------------------------------ step 2: signing
    def prepare_transfer(self, security_id, sender_address, new_owner):
        return self.call('GET', f'/securities/{security_id}/transfer-payload',
                         params={'sender': sender_address, 'new_owner': new_owner})

    @staticmethod
    def sign(payload: dict, signer) -> str:
        """Sign what the backend asked for, with the signer's PRIVATE KEY (never sent anywhere)."""
        if payload['kind'] == 'message':      # databases: EIP-191 message signature
            signed = Account.sign_message(encode_defunct(text=payload['message']), signer.key)
            return Web3.to_hex(signed.signature)
        if payload['kind'] == 'tx':           # blockchain: a complete signed transaction
            signed = Account.sign_transaction(payload['tx'], signer.key)
            return Web3.to_hex(signed.raw_transaction)
        raise ValueError(payload)

    def submit_transfer(self, security_id, sender_address, new_owner, signature=None):
        return self.call('POST', f'/securities/{security_id}/transfer',
                         {'sender': sender_address, 'new_owner': new_owner, 'signature': signature})

    def transfer(self, security_id, new_owner, sender):
        """Normal, honest transfer. `sender` is an eth_account LocalAccount (address + key).

        AUTH_MODE=none:      1 HTTP request  (original prototype)
        AUTH_MODE=signature: prepare -> sign locally -> submit (2 HTTP requests)"""
        if self.auth_mode == 'none':
            return self.submit_transfer(security_id, sender.address, new_owner)
        start = time.perf_counter()
        prep = self.prepare_transfer(security_id, sender.address, new_owner)
        if not prep.ok:
            return prep
        result = self.submit_transfer(security_id, sender.address, new_owner, self.sign(prep.body, sender))
        result.prepare_ms = prep.ms
        result.ms = (time.perf_counter() - start) * 1000
        return result

    # ------------------------------------------------------------ step 3: audit
    def history(self, security_id):
        return self.call('GET', f'/securities/{security_id}/history')

    def head(self):
        return self.call('GET', '/audit/head')

    def verify(self, checkpoint=None, **extra):
        params = dict(extra)
        if checkpoint:
            params.update(checkpoint_seq=checkpoint['seq'], checkpoint_hash=checkpoint['hash'])
        return self.call('GET', '/audit/verify', params=params)

    def tamper(self, security_id, kind, fake_owner='0x000000000000000000000000000000000000dEaD'):
        return self.call('POST', '/admin/tamper', {'security_id': security_id, 'kind': kind, 'fake_owner': fake_owner})

    # ------------------------------------------------------------ step 5: DvP
    def _signed_call(self, prepare_path, params, submit_path, body, signer):
        """prepare -> sign -> submit, or a single submit when AUTH_MODE=none."""
        start = time.perf_counter()
        prep_ms = 0
        if self.auth_mode != 'none':
            prep = self.call('GET', prepare_path, params=params)
            if not prep.ok:
                return prep
            prep_ms = prep.ms
            body = {**body, 'signature': self.sign(prep.body, signer)}
        result = self.call('POST', submit_path, body)
        result.prepare_ms = prep_ms
        result.ms = (time.perf_counter() - start) * 1000
        return result

    def mint(self, account_address, amount):
        return self.call('POST', '/cash/mint', {'to': account_address, 'amount': amount})

    def cash_balance(self, account_address):
        return self.call('GET', f'/cash/{account_address}')

    def get_offer(self, security_id):
        return self.call('GET', f'/securities/{security_id}/offer')

    def offer(self, security_id, buyer_address, price, seller):
        return self._signed_call(f'/securities/{security_id}/offer-payload',
                                 {'sender': seller.address, 'buyer': buyer_address, 'price': price},
                                 f'/securities/{security_id}/offer',
                                 {'sender': seller.address, 'buyer': buyer_address, 'price': price}, seller)

    def accept(self, security_id, buyer, inject_fault=False):
        return self._signed_call(f'/securities/{security_id}/accept-payload', {'sender': buyer.address},
                                 f'/securities/{security_id}/accept',
                                 {'sender': buyer.address, 'inject_fault': inject_fault}, buyer)
