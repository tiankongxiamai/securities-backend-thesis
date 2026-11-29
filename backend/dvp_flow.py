"""Delivery-versus-payment (step 5, dimension D) for the two DATABASE backends.

Setting: the securities register and the cash ledger belong to two different
institutions, so they are two different databases. One database transaction cannot
span both. The settlement therefore runs in two legs:

    1. payment leg   (cash database)        commit
       -- a crash here leaves "paid but not delivered" --
    2. delivery leg  (securities database)  commit
       if the delivery leg fails for a business reason, a *compensating* transaction
       refunds the payment (saga pattern). A crash cannot be compensated.

On the blockchain both legs are inside ONE transaction (SecurityRegistry.acceptOffer),
so this intermediate state does not exist.

The flow is written once; each backend passes an object (`store`) with the small set of
SQL operations it needs (see centralized_api/dvp_store.py and postgresql_api/dvp_store.py).
"""
from fastapi import HTTPException

from backend.auth import offer_message, accept_message, require_signature
from backend.common import validate_id, validate_owner
from backend.config import ENABLE_FAULTS


def mint(store, payload):
    to = validate_owner(payload.to)
    with store.cash_tx() as con:
        store.add_balance(con, to, payload.amount)
        return {'account': to, 'balance': store.balance(con, to)}


def balance(store, account):
    account = validate_owner(account)
    with store.cash_tx(write=False) as con:
        return {'account': account, 'balance': store.balance(con, account)}


def prepare_offer(store, sid, sender, buyer, price):
    with store.securities_tx(write=False) as con:
        row = store.fetch(con, validate_id(sid))
    if row is None:
        raise HTTPException(404, 'Security does not exist')
    return {'kind': 'message', 'message': offer_message(sid, validate_owner(buyer), price, row['version'])}


def offer(store, sid, payload):
    sid, seller, buyer = validate_id(sid), validate_owner(payload.sender), validate_owner(payload.buyer)
    with store.securities_tx() as con:
        row = store.lock(con, sid)
        if row is None:
            raise HTTPException(404, 'Security does not exist')
        message = offer_message(sid, buyer, payload.price, row['version'])
        require_signature(message, payload.signature, seller)
        if row['owner'].lower() != seller.lower():
            raise HTTPException(403, 'Only current owner can offer')
        store.put_offer(con, sid, seller, buyer, payload.price, row['version'], message, payload.signature)
    return {'security_id': sid, 'seller': seller, 'buyer': buyer, 'price': payload.price, 'active': True}


def get_offer(store, sid):
    with store.securities_tx(write=False) as con:
        o = store.get_offer(con, validate_id(sid))
    if o is None:
        raise HTTPException(404, 'No active offer')
    return {'security_id': sid, 'seller': o['seller'], 'buyer': o['buyer'], 'price': o['price'], 'active': True}


def prepare_accept(store, sid, sender):
    with store.securities_tx(write=False) as con:
        o = store.get_offer(con, validate_id(sid))
    if o is None:
        raise HTTPException(404, 'No active offer')
    return {'kind': 'message', 'message': accept_message(sid, o['seller'], o['price'], o['version'])}


def accept(store, sid, payload, append_event):
    sid, buyer = validate_id(sid), validate_owner(payload.sender)

    # ---- 0) checks (read only)
    with store.securities_tx(write=False) as con:
        o = store.get_offer(con, sid)
        row = store.fetch(con, sid)
    if o is None:
        raise HTTPException(404, 'No active offer')
    if o['buyer'].lower() != buyer.lower():
        raise HTTPException(403, 'Only the buyer can accept')
    message = accept_message(sid, o['seller'], o['price'], o['version'])
    require_signature(message, payload.signature, buyer)
    if row['owner'].lower() != o['seller'].lower() or row['version'] != o['version']:
        raise HTTPException(409, 'Seller no longer owns the security')

    # ---- 1) payment leg: its own transaction in the CASH database
    with store.cash_tx() as con:
        if store.balance(con, buyer) < o['price']:
            raise HTTPException(409, 'Insufficient cash')
        store.add_balance(con, buyer, -o['price'])
        store.add_balance(con, o['seller'], o['price'])

    if payload.inject_fault:
        if not ENABLE_FAULTS:
            raise HTTPException(403, 'Fault injection disabled (ENABLE_FAULTS=0)')
        # simulates the settlement process dying here: no delivery, no refund
        raise HTTPException(500, 'Simulated crash after payment leg')

    # ---- 2) delivery leg: its own transaction in the SECURITIES database
    try:
        with store.securities_tx() as con:
            row = store.lock(con, sid)
            still = store.get_offer(con, sid)
            if row['owner'].lower() != o['seller'].lower() or row['version'] != o['version'] or still is None:
                raise HTTPException(409, 'Seller no longer owns the security')
            store.set_owner(con, sid, buyer)
            store.delete_offer(con, sid)
            signed = payload.signature and o['signature']
            append_event(con, 'settle', sid, from_owner=o['seller'], to_owner=buyer, price=o['price'],
                         auth_message=f"{o['message']}\n{message}" if signed else None,
                         signature=f"{o['signature']},{payload.signature}" if signed else None)
            result = store.fetch(con, sid)
    except HTTPException as exc:
        # ---- 3) compensation: give the money back (a NEW transaction, after the fact)
        with store.cash_tx() as con:
            store.add_balance(con, o['seller'], -o['price'])
            store.add_balance(con, buyer, o['price'])
        raise HTTPException(409, f'Delivery failed ({exc.detail}); payment refunded by compensation') from exc
    return {'settled': True, 'security': result, 'price': o['price']}
