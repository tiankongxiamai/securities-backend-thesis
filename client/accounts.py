"""Test accounts shared by ALL three backends.

Anvil creates its accounts from a well-known test mnemonic. We derive the same
private keys here, so the SQLite and PostgreSQL backends use exactly the same
addresses as the blockchain. Never use these keys outside a local test setup.
"""
from functools import lru_cache
from eth_account import Account

ANVIL_MNEMONIC = 'test test test test test test test test test test test junk'
Account.enable_unaudited_hdwallet_features()


@lru_cache(maxsize=None)
def account(index: int):
    """Return the eth_account LocalAccount number `index` (0 = issuer/Alice)."""
    return Account.from_mnemonic(ANVIL_MNEMONIC, account_path=f"m/44'/60'/0'/0/{index}")


def accounts(n: int):
    return [account(i) for i in range(n)]


ISSUER = account(0)   # also "Alice" in the simple workflow
ALICE = account(0)
BOB = account(1)
CAROL = account(2)
