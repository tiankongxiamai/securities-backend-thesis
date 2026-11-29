"""v2 integration tests for all three backends (need scripts/start_all.sh running).

    pytest -q tests/test_v2_api.py

Works in every mode; checks that depend on a mode are skipped otherwise.
"""
import sys
import uuid
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from client.sdk import BackendClient, SYSTEMS          # noqa: E402
from client.accounts import ALICE, BOB, CAROL, account  # noqa: E402


@pytest.fixture(params=list(SYSTEMS))
def c(request):
    client = BackendClient(request.param)
    if not client.health().ok:
        pytest.skip(f'{request.param} not running')
    return client


def new_sid():
    return 'T_' + uuid.uuid4().hex[:12]


def test_issue_read_transfer_read(c):
    sid = new_sid()
    assert c.issue(sid, 1000, ALICE.address).status == 201
    assert c.get(sid).body['owner'] == ALICE.address
    assert c.transfer(sid, BOB.address, ALICE).ok
    assert c.get(sid).body['owner'] == BOB.address


def test_duplicate_and_missing(c):
    sid = new_sid()
    assert c.issue(sid, 1000, ALICE.address).ok
    assert c.issue(sid, 1000, ALICE.address).status == 409
    assert c.get(new_sid()).status == 404


def test_non_owner_cannot_transfer(c):
    sid = new_sid()
    c.issue(sid, 1000, ALICE.address)
    assert not c.transfer(sid, CAROL.address, CAROL).ok
    assert c.get(sid).body['owner'] == ALICE.address


def test_impersonation_rejected_with_signatures(c):
    if c.auth_mode != 'signature':
        pytest.skip('only meaningful with AUTH_MODE=signature')
    sid = new_sid()
    c.issue(sid, 1000, ALICE.address)
    assert c.submit_transfer(sid, ALICE.address, CAROL.address, signature=None).status == 401
    assert c.get(sid).body['owner'] == ALICE.address


def test_history_and_audit(c):
    if c.modes.get('audit_mode') == 'none':
        pytest.skip('AUDIT_MODE=none')
    sid = new_sid()
    c.issue(sid, 1000, ALICE.address)
    c.transfer(sid, BOB.address, ALICE)
    events = c.history(sid).body
    assert [e['event_type'] for e in events] == ['issue', 'transfer']
    report = c.verify().body
    # other tests/experiments may have tampered with OTHER securities; ours must be clean
    assert not [p for p in report['problems'] if p['security_id'] == sid]


def test_dvp_settlement(c):
    seller, buyer = account(6), account(7)
    sid = new_sid()
    c.issue(sid, 1000, seller.address)
    c.mint(buyer.address, 100)
    before = c.cash_balance(seller.address).body['balance']
    assert c.offer(sid, buyer.address, 100, seller).ok
    assert c.accept(sid, buyer).ok
    assert c.get(sid).body['owner'] == buyer.address
    assert c.cash_balance(seller.address).body['balance'] == before + 100
