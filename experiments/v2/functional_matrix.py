"""Functional test matrix: deterministic scenarios, each run ONCE per backend.

The result is not a statistic but a table "scenario x backend -> accepted / rejected /
detected". Run it once per configuration, e.g.

    AUTH_MODE=none      scripts/start_all.sh && python experiments/v2/functional_matrix.py
    AUTH_MODE=signature scripts/start_all.sh && python experiments/v2/functional_matrix.py

Output: results/v2/functional_matrix/<tag>/matrix.csv and matrix.md
"""
import argparse
import uuid

from common import clients, new_run_dir, write_csv, write_metadata, backend_mode
from client.accounts import ALICE, BOB, CAROL

SCENARIOS = []


def scenario(group, expected):
    """Register a scenario. `expected` = what a SECURE backend should do."""
    def wrap(fn):
        SCENARIOS.append((group, fn.__name__, fn.__doc__.strip(), expected, fn))
        return fn
    return wrap


def fresh(client, owner=ALICE):
    sid = f'FM_{uuid.uuid4().hex[:12]}'
    r = client.issue(sid, 1000, owner.address)
    assert r.ok, r.error
    return sid


def owner_of(client, sid):
    return client.get(sid).body['owner'].lower()


def outcome(call):
    return ('accepted' if call.ok else 'rejected'), call.status, call.error


# ================================================================ B: authorization
@scenario('B', 'accepted')
def b1_legit_transfer(c):
    """Owner Alice transfers to Bob the normal way (control case)."""
    sid = fresh(c)
    return outcome(c.transfer(sid, BOB.address, ALICE))


@scenario('B', 'rejected')
def b2_impersonation_without_signature(c):
    """Carol sends {sender: Alice, new_owner: Carol} without any signature."""
    sid = fresh(c)
    return outcome(c.submit_transfer(sid, ALICE.address, CAROL.address, signature=None))


@scenario('B', 'rejected')
def b3_impersonation_with_own_signature(c):
    """Carol claims to be Alice and signs the payload with HER OWN key."""
    sid = fresh(c)
    prep = c.prepare_transfer(sid, ALICE.address, CAROL.address)
    if not prep.ok:
        return outcome(prep)
    return outcome(c.submit_transfer(sid, ALICE.address, CAROL.address, c.sign(prep.body, CAROL)))


@scenario('B', 'rejected')
def b4_replay_old_signature(c):
    """Alice->Bob, Bob->Alice, then someone re-submits Alice's first signed transfer."""
    sid = fresh(c)
    prep = c.prepare_transfer(sid, ALICE.address, BOB.address)
    sig = c.sign(prep.body, ALICE) if prep.ok else None
    first = c.submit_transfer(sid, ALICE.address, BOB.address, sig)
    back = c.transfer(sid, ALICE.address, BOB)
    if not (first.ok and back.ok):
        return 'setup-failed', first.status, first.error or back.error
    return outcome(c.submit_transfer(sid, ALICE.address, BOB.address, sig))


@scenario('B', 'rejected')
def b5_signed_for_bob_sent_to_carol(c):
    """Alice signs a transfer to Bob; the request is altered to new_owner=Carol."""
    sid = fresh(c)
    prep = c.prepare_transfer(sid, ALICE.address, BOB.address)
    sig = c.sign(prep.body, ALICE) if prep.ok else None
    return outcome(c.submit_transfer(sid, ALICE.address, CAROL.address, sig))


@scenario('B', 'rejected')
def b6_non_owner_with_valid_signature(c):
    """Carol signs correctly as herself, but she is not the owner."""
    sid = fresh(c)
    return outcome(c.transfer(sid, CAROL.address, CAROL))


# ================================================================ A: audit & integrity
def audit_setup(c):
    """Issue to Alice, transfer to Bob; the auditor then saves a checkpoint (head)."""
    sid = fresh(c)
    t = c.transfer(sid, BOB.address, ALICE)
    assert t.ok, t.error
    head = c.head()
    return sid, (head.body if head.ok else None)


def detection(c, sid, checkpoint, tamper_kind):
    """Tamper, then audit twice: (1) internal checks only, (2) with the saved checkpoint."""
    if c.modes.get('audit_mode') == 'none' and tamper_kind != 'state':
        # no history exists, so "rewriting history" = just changing the state, which nobody can notice
        return 'undetected', 501, 'no history stored (AUDIT_MODE=none)'
    t = c.tamper(sid, tamper_kind, CAROL.address)
    if t.status == 422:   # this backend offers no way to do this at all
        return 'not possible', t.status, t.error
    if t.status == 403:
        return 'error', t.status, 'start the backend with ENABLE_TAMPER=1'
    if not t.ok:
        return 'error', t.status, t.error
    internal = c.verify()
    if internal.status == 501:
        return 'undetected', 501, 'no history stored (AUDIT_MODE=none)'
    mine = [p for p in internal.body['problems'] if p['security_id'] == sid]
    if mine:
        return 'detected', 200, '; '.join(sorted({p['kind'] for p in mine}))
    if checkpoint:
        with_cp = c.verify(checkpoint)
        if with_cp.ok and with_cp.body['checkpoint_ok'] is False:
            return 'checkpoint-only', 200, 'only detectable with an externally stored checkpoint'
    return 'undetected', 200, 'audit reports no problem for this security'


@scenario('A', 'complete')
def a0_history_available(c):
    """After issue + transfer, the full ownership history can be retrieved."""
    sid, _ = audit_setup(c)
    h = c.history(sid)
    if not h.ok:
        return 'missing', h.status, h.error
    chain = [(e['event_type'], (e['to_owner'] or '').lower()) for e in h.body]
    good = chain == [('issue', ALICE.address.lower()), ('transfer', BOB.address.lower())]
    return ('complete' if good else 'incomplete'), h.status, str(chain)[:200]


@scenario('A', 'detected')
def a1_tamper_current_state(c):
    """Operator overwrites the current owner directly (no transaction / no event)."""
    sid, cp = audit_setup(c)
    return detection(c, sid, cp, 'state')


@scenario('A', 'detected')
def a2_tamper_history_entry(c):
    """Operator edits the receiver of the last transfer in the history (+ state)."""
    sid, cp = audit_setup(c)
    return detection(c, sid, cp, 'history')


@scenario('A', 'detected')
def a3_rewrite_redirect(c):
    """Like a2, and the operator also recomputes the hash chain to hide it."""
    sid, cp = audit_setup(c)
    return detection(c, sid, cp, 'rewrite_redirect')


@scenario('A', 'detected')
def a4_erase_last_transfer(c):
    """Operator makes the last transfer disappear (DB: delete + rehash, chain: rollback)."""
    sid, cp = audit_setup(c)
    return detection(c, sid, cp, 'rollback' if c.name == 'blockchain' else 'rewrite_erase')


@scenario('A', 'detected')
def a5_operator_forged_transfer(c):
    """Operator moves Bob's security to Carol and records it as a normal transfer."""
    sid, cp = audit_setup(c)
    return detection(c, sid, cp, 'forge_transfer')


# ================================================================ D: delivery versus payment
def dvp_outcome(c, inject_fault=False, sell_elsewhere=False, fund=True):
    from client.accounts import account
    seller, buyer, other, price = account(6), account(7), account(8), 100
    sid = fresh(c, seller)
    if fund:
        c.mint(buyer.address, price)
    o = c.offer(sid, buyer.address, price, seller)
    assert o.ok, o.error
    if sell_elsewhere:
        assert c.transfer(sid, other.address, seller).ok
    b0 = c.cash_balance(buyer.address).body['balance']
    res = c.accept(sid, buyer, inject_fault=inject_fault)
    paid = c.cash_balance(buyer.address).body['balance'] < b0
    delivered = c.get(sid).body['owner'].lower() == buyer.address.lower()
    label = {(True, True): 'settled', (False, False): 'consistent', (True, False): 'paid_not_delivered',
             (False, True): 'delivered_not_paid'}[(paid, delivered)]
    return label, res.status, res.error


@scenario('D', 'settled')
def d1_normal_settlement(c):
    """Seller offers, buyer accepts: cash and security change hands."""
    return dvp_outcome(c)


@scenario('D', 'consistent')
def d2_buyer_without_cash(c):
    """Buyer accepts without enough cash."""
    return dvp_outcome(c, fund=False)


@scenario('D', 'consistent')
def d3_seller_sold_elsewhere(c):
    """Seller transfers the security to someone else before the buyer accepts."""
    return dvp_outcome(c, sell_elsewhere=True)


@scenario('D', 'consistent')
def d4_crash_during_settlement(c):
    """The settlement process crashes in the middle (fault injection)."""
    return dvp_outcome(c, inject_fault=True)


def to_markdown(rows, systems):
    header = '| group | scenario | secure = | ' + ' | '.join(systems) + ' |'
    lines = [header, '|' + '---|' * (3 + len(systems))]
    keyed = {(r['scenario'], r['system']): r for r in rows}
    for group, name, doc, expected, _ in SCENARIOS:
        if not any((name, s) in keyed for s in systems):
            continue
        cells = []
        for s in systems:
            r = keyed.get((name, s))
            good = r is not None and r['outcome'] in (expected, 'not possible')
            mark = '' if r is None else ('✓ ' if good else '✗ ') + r['outcome']
            cells.append(mark)
        lines.append(f'| {group} | {name}: {doc} | {expected} | ' + ' | '.join(cells) + ' |')
    return '\n'.join(lines)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument('--groups', nargs='*', default=None, help='e.g. A B')
    parser.add_argument('--systems', nargs='*', default=None)
    args = parser.parse_args()
    systems = clients(args.systems)
    out = new_run_dir('functional_matrix')
    write_metadata(out, systems, groups=args.groups)
    rows = []
    for group, name, doc, expected, fn in SCENARIOS:
        if args.groups and group not in args.groups:
            continue
        for c in systems:
            try:
                result, status, detail = fn(c)
            except Exception as exc:  # a scenario crashing is itself a result worth seeing
                result, status, detail = 'error', '', f'{type(exc).__name__}: {exc}'
            rows.append(dict(group=group, scenario=name, description=doc, system=c.name, mode=backend_mode(c),
                             expected=expected, outcome=result, as_expected=result in (expected, 'not possible'),
                             http_status=status, detail=str(detail)[:200]))
            print(f'{group} {name:40} {c.name:11} {result:9} {"OK" if result == expected else "<-- differs"}')
    write_csv(out / 'matrix.csv', rows)
    md = to_markdown(rows, [c.name for c in systems])
    (out / 'matrix.md').write_text(md, encoding='utf-8')
    print('\n' + md + f'\n\nSaved {out}')


if __name__ == '__main__':
    main()
