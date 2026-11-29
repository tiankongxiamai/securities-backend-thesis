"""Experiment switches, read once from environment variables (see scripts/start_all.sh).

Each switch turns ONE guarantee on or off, so the same code base can measure
"backend without guarantee X" versus "backend with guarantee X".
"""
import os

# none      = original prototype: the request just *says* who the sender is.
# signature = the sender must prove it with an Ethereum signature (private key).
AUTH_MODE = os.getenv('AUTH_MODE', 'signature')

# none      = only the current owner is stored (original prototype).
# log       = every issue/transfer is also appended to an ownership_events table.
# hashchain = like log, and every event contains the hash of the previous event.
AUDIT_MODE = os.getenv('AUDIT_MODE', 'hashchain')

# PostgreSQL only. for_update = row lock (original, correct). none = read-then-write
# without lock, deliberately unsafe, to show what the lock protects against.
PG_LOCKING = os.getenv('PG_LOCKING', 'for_update')

# Experiment-only endpoints. Never enable in anything that is not a local test.
ENABLE_TAMPER = os.getenv('ENABLE_TAMPER', '0') == '1'
ENABLE_FAULTS = os.getenv('ENABLE_FAULTS', '0') == '1'

assert AUTH_MODE in ('none', 'signature'), AUTH_MODE
assert AUDIT_MODE in ('none', 'log', 'hashchain'), AUDIT_MODE
assert PG_LOCKING in ('for_update', 'none'), PG_LOCKING


def modes():
    return {'auth_mode': AUTH_MODE, 'audit_mode': AUDIT_MODE, 'pg_locking': PG_LOCKING,
            'tamper_enabled': ENABLE_TAMPER, 'faults_enabled': ENABLE_FAULTS}
