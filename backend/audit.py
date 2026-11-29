"""Audit logic shared by the SQLite and PostgreSQL backends (step 3).

An *event* is one row of the ownership_events table:
    seq, event_type ('issue' | 'transfer' | 'settle'), security_id, from_owner, to_owner,
    nominal_value, auth_message, signature, prev_hash, hash

hashchain mode: hash = SHA-256(prev_hash + canonical JSON of the event). Changing or
deleting any old event breaks every later link - unless the person who changes it also
recomputes all later hashes (which the operator of a database can do!). That is why the
verifier also supports an external *checkpoint* (a head hash the auditor saved earlier).
"""
import hashlib
import json

from eth_account import Account
from eth_account.messages import encode_defunct

GENESIS = '0' * 64
HASHED_FIELDS = ('seq', 'event_type', 'security_id', 'from_owner', 'to_owner',
                 'nominal_value', 'price', 'auth_message', 'signature', 'prev_hash')


def event_hash(event: dict) -> str:
    canonical = json.dumps({k: event.get(k) for k in HASHED_FIELDS}, sort_keys=True, separators=(',', ':'))
    return hashlib.sha256(canonical.encode()).hexdigest()


def _signer(msg, sig):
    try:
        return Account.recover_message(encode_defunct(text=msg), signature=sig).lower()
    except Exception:
        return None


def _signature_ok(ev):
    """Was this change really authorised by the right people, for exactly this security?

    transfer: one message  TRANSFER|sid|new_owner|vN          signed by from_owner
    settle:   two messages OFFER|sid|buyer|price|vN  (seller)  and
                           ACCEPT|sid|seller|price|vN (buyer), stored joined by '\n' / ','"""
    msg, sig = ev.get('auth_message'), ev.get('signature')
    if not msg or not sig:
        return None                                  # no signature stored (AUTH_MODE=none)
    sid, seller, buyer = ev['security_id'], (ev['from_owner'] or '').lower(), (ev['to_owner'] or '').lower()
    if ev['event_type'] == 'settle':
        try:
            (offer, accept), (s_sig, b_sig) = msg.split('\n'), sig.split(',')
        except ValueError:
            return False
        o, a = offer.split('|'), accept.split('|')
        return (_signer(offer, s_sig) == seller and _signer(accept, b_sig) == buyer
                and o[1] == sid and o[2] == buyer and a[1] == sid and a[2] == seller and o[3] == a[3])
    parts = msg.split('|')                           # TRANSFER|sid|new_owner|vN  (see backend/auth.py)
    return _signer(msg, sig) == seller and parts[1] == sid and parts[2] == buyer


def verify(events, state_rows, hashchain: bool, checkpoint=None, require_signatures=False, max_problems=50):
    """Check history integrity and that history explains the current state.

    events:      all rows of ownership_events, ordered by seq
    state_rows:  all rows of securities (the current state)
    checkpoint:  optional {'seq': int, 'hash': str} saved earlier by the auditor
    require_signatures: True when AUTH_MODE=signature, i.e. every transfer MUST be signed
    Returns a report dict; report['problems'] lists every inconsistency found."""
    problems = []

    def problem(kind, sid, detail):
        if len(problems) < max_problems:
            problems.append({'kind': kind, 'security_id': sid, 'detail': detail})

    # 1) hash chain: every event links to the previous one and its hash is correct
    prev = GENESIS
    if hashchain:
        for ev in events:
            if ev['prev_hash'] != prev:
                problem('broken_link', ev['security_id'], f"seq {ev['seq']}: prev_hash does not match previous event")
            if ev['hash'] != event_hash(ev):
                problem('hash_mismatch', ev['security_id'], f"seq {ev['seq']}: content was changed after writing")
            prev = ev['hash']

    # 2) signatures: every signed transfer was authorised by the owner at that time
    unsigned = 0
    for ev in events:
        if ev['event_type'] in ('transfer', 'settle'):
            ok = _signature_ok(ev)
            if ok is None:
                unsigned += 1
                if require_signatures:
                    problem('missing_signature', ev['security_id'], f"seq {ev['seq']}: transfer without owner signature")
            elif not ok:
                problem('bad_signature', ev['security_id'], f"seq {ev['seq']}: signature does not match the event")

    # 3) replay: history must lead exactly to the current state
    owners, nominal = {}, {}
    for ev in events:
        sid = ev['security_id']
        if ev['event_type'] == 'issue':
            owners[sid], nominal[sid] = ev['to_owner'], ev['nominal_value']
        else:
            if owners.get(sid, '').lower() != (ev['from_owner'] or '').lower():
                problem('invalid_transition', sid, f"seq {ev['seq']}: from_owner was not the owner at that time")
            owners[sid] = ev['to_owner']
    state = {r['security_id']: r for r in state_rows}
    for sid, row in state.items():
        if sid not in owners:
            problem('state_without_history', sid, 'security exists but was never issued in the history')
        elif row['owner'].lower() != owners[sid].lower():
            problem('state_mismatch', sid, f"current owner {row['owner']} but history says {owners[sid]}")
    for sid in owners.keys() - state.keys():
        problem('history_without_state', sid, 'history mentions a security that does not exist')

    # 4) external checkpoint: the event the auditor saw earlier must still be there, unchanged
    checkpoint_ok = None
    if checkpoint:
        match = next((ev for ev in events if ev['seq'] == checkpoint['seq']), None)
        seen = None if match is None else (match['hash'] or event_hash(match))
        checkpoint_ok = seen == checkpoint['hash']
        if not checkpoint_ok:
            problem('checkpoint_mismatch', match['security_id'] if match else None,
                    f"event {checkpoint['seq']} is {'missing' if match is None else 'different'} since the checkpoint")

    return {'ok': not problems, 'events_checked': len(events), 'securities_checked': len(state),
            'hash_chain_checked': hashchain, 'unsigned_transfers': unsigned,
            'checkpoint_ok': checkpoint_ok, 'problems': problems}


def head(events_tail):
    """Head of the log = what an auditor saves as a checkpoint."""
    if not events_tail:
        return {'seq': 0, 'hash': GENESIS}
    ev = events_tail
    return {'seq': ev['seq'], 'hash': ev['hash'] or event_hash(ev)}
