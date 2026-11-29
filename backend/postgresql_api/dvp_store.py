"""PostgreSQL operations needed by backend/dvp_flow.py (step 5)."""
from contextlib import contextmanager
from sqlalchemy import text
from .database import engine, cash_engine
from . import repository as repo


class PostgresDvPStore:
    @contextmanager
    def securities_tx(self, write=True):
        with engine.begin() as con:
            yield con

    @contextmanager
    def cash_tx(self, write=True):
        with cash_engine.begin() as con:
            yield con

    fetch = staticmethod(repo.fetch)
    set_owner = staticmethod(repo.set_owner)

    def lock(self, con, sid):
        try:
            return repo.lock(con, sid)
        except repo.MissingSecurity:
            return None

    def get_offer(self, con, sid):
        row = con.execute(text('SELECT * FROM offers WHERE security_id=:sid FOR UPDATE'), {'sid': sid}).mappings().first()
        return dict(row) if row else None

    def put_offer(self, con, sid, seller, buyer, price, version, message, signature):
        con.execute(text("""INSERT INTO offers VALUES (:sid,:seller,:buyer,:price,:version,:message,:signature)
            ON CONFLICT (security_id) DO UPDATE SET seller=EXCLUDED.seller, buyer=EXCLUDED.buyer, price=EXCLUDED.price,
            version=EXCLUDED.version, message=EXCLUDED.message, signature=EXCLUDED.signature"""),
            dict(sid=sid, seller=seller, buyer=buyer, price=price, version=version, message=message, signature=signature))

    def delete_offer(self, con, sid):
        con.execute(text('DELETE FROM offers WHERE security_id=:sid'), {'sid': sid})

    def balance(self, con, account):
        return con.execute(text('SELECT amount FROM balances WHERE account=:a FOR UPDATE'), {'a': account}).scalar() or 0

    def add_balance(self, con, account, delta):
        # UPDATE first (row lock); only a brand-new account needs an INSERT.
        # (INSERT ... ON CONFLICT would check amount >= 0 on the *proposed* row, -price, and fail.)
        updated = con.execute(text('UPDATE balances SET amount = amount + :d WHERE account=:a'), {'a': account, 'd': delta})
        if updated.rowcount == 0:
            con.execute(text('INSERT INTO balances(account, amount) VALUES (:a, :d)'), {'a': account, 'd': delta})


store = PostgresDvPStore()
