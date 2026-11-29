"""Matching business operations for SQLite and the existing Solidity contract."""
import sqlite3
from pathlib import Path
from experiments.blockchain_adapter import BlockchainAdapter

ROOT = Path(__file__).resolve().parents[2]
DB_PATH = ROOT / 'data' / 'phase6_centralized.db'
ZERO_ADDRESS = '0x' + '0' * 40


def valid_owner(owner):
    return isinstance(owner, str) and owner.startswith('0x') and len(owner) == 42 and owner.lower() != ZERO_ADDRESS.lower() and all(c in '0123456789abcdef' for c in owner[2:].lower())


class SQLiteV2:
    name = 'centralized'

    def __init__(self):
        DB_PATH.parent.mkdir(parents=True, exist_ok=True)
        with sqlite3.connect(DB_PATH) as db:
            db.execute('CREATE TABLE IF NOT EXISTS securities (security_id TEXT PRIMARY KEY, nominal_value INTEGER NOT NULL, owner TEXT NOT NULL)')

    def issue(self, security_id, nominal_value, owner, sender=None):
        if not valid_owner(owner):
            raise ValueError('Invalid owner')
        with sqlite3.connect(DB_PATH) as db:
            db.execute('INSERT INTO securities VALUES (?, ?, ?)', (security_id, nominal_value, owner))
        return True

    def get(self, security_id):
        with sqlite3.connect(DB_PATH) as db:
            row = db.execute('SELECT security_id, nominal_value, owner FROM securities WHERE security_id=?', (security_id,)).fetchone()
        if row is None:
            raise ValueError('Security does not exist')
        return row

    def transfer(self, security_id, new_owner, sender=None):
        if not valid_owner(new_owner):
            raise ValueError('Invalid new owner')
        if sender is None:
            raise ValueError('Sender required for authorization')
        with sqlite3.connect(DB_PATH) as db:
            # Conditional UPDATE enforces authorization atomically.
            cursor = db.execute('UPDATE securities SET owner=? WHERE security_id=? AND owner=?', (new_owner, security_id, sender))
            if cursor.rowcount == 0:
                exists = db.execute('SELECT 1 FROM securities WHERE security_id=?', (security_id,)).fetchone()
                raise PermissionError('Only current owner can transfer') if exists else ValueError('Security does not exist')
        return True


class BlockchainV2(BlockchainAdapter):
    def issue(self, security_id, nominal_value, owner, sender=None):
        tx = self.contract.functions.issueSecurity(security_id, nominal_value, owner).transact({'from': sender or self.sender})
        receipt = self.w3.eth.wait_for_transaction_receipt(tx)
        if receipt['status'] != 1:
            raise RuntimeError('Issue transaction reverted')
        return True

    def transfer(self, security_id, new_owner, sender=None):
        tx = self.contract.functions.transferSecurity(security_id, new_owner).transact({'from': sender or self.sender})
        receipt = self.w3.eth.wait_for_transaction_receipt(tx)
        if receipt['status'] != 1:
            raise RuntimeError('Transfer transaction reverted')
        return True
