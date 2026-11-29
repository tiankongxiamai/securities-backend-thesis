"""SQLite operations needed by backend/dvp_flow.py (step 5)."""
from . import repository as repo


class SQLiteDvPStore:
    def securities_tx(self, write=True):
        return repo.connect(write=write)

    def cash_tx(self, write=True):
        return repo.connect(write=write, path=repo.CASH_DB_PATH)

    fetch = staticmethod(repo.fetch)
    lock = staticmethod(repo.fetch)          # BEGIN IMMEDIATE already locked the whole database
    set_owner = staticmethod(repo.set_owner)

    def get_offer(self, con, sid):
        rows = repo._rows(con.execute('SELECT * FROM offers WHERE security_id=?', (sid,)))
        return rows[0] if rows else None

    def put_offer(self, con, sid, seller, buyer, price, version, message, signature):
        con.execute('INSERT OR REPLACE INTO offers VALUES (?,?,?,?,?,?,?)',
                    (sid, seller, buyer, price, version, message, signature))

    def delete_offer(self, con, sid):
        con.execute('DELETE FROM offers WHERE security_id=?', (sid,))

    def balance(self, con, account):
        row = con.execute('SELECT amount FROM balances WHERE account=?', (account,)).fetchone()
        return row[0] if row else 0

    def add_balance(self, con, account, delta):
        con.execute('INSERT INTO balances(account, amount) VALUES (?, 0) ON CONFLICT(account) DO NOTHING', (account,))
        con.execute('UPDATE balances SET amount = amount + ? WHERE account=?', (delta, account))


store = SQLiteDvPStore()
