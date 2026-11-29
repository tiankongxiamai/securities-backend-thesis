import os
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL, make_url
from sqlalchemy.pool import QueuePool


def database_url():
    explicit = os.getenv('PG_DATABASE_URL')
    if explicit:
        return explicit
    return URL.create('postgresql+psycopg', username=os.getenv('PGUSER', 'postgres'),
                      password=os.getenv('PGPASSWORD', ''), host=os.getenv('PGHOST', '127.0.0.1'),
                      port=int(os.getenv('PGPORT', '5432')), database=os.getenv('PGDATABASE', 'thesis_securities'))

engine = create_engine(database_url(), poolclass=QueuePool,
                       pool_size=int(os.getenv('PG_POOL_SIZE', '5')),
                       max_overflow=int(os.getenv('PG_MAX_OVERFLOW', '5')),
                       pool_timeout=15, pool_pre_ping=True, future=True)

# step 5: the cash ledger is a SEPARATE database (= a different institution)
def cash_database_url():
    explicit = os.getenv('PG_CASH_DATABASE_URL')
    if explicit:
        return explicit
    return database_url().set(database=os.getenv('PGDATABASE_CASH', 'thesis_cash'))

cash_engine = create_engine(cash_database_url(), poolclass=QueuePool,
                            pool_size=int(os.getenv('PG_POOL_SIZE', '5')),
                            max_overflow=int(os.getenv('PG_MAX_OVERFLOW', '5')),
                            pool_timeout=15, pool_pre_ping=True, future=True)


def ensure_database(url):
    """Create the target database if it does not exist yet (needs CREATE DATABASE privilege)."""
    url = url if isinstance(url, URL) else make_url(url)
    admin = create_engine(url.set(database='postgres'), isolation_level='AUTOCOMMIT')
    with admin.connect() as con:
        exists = con.execute(text('SELECT 1 FROM pg_database WHERE datname=:d'), {'d': url.database}).first()
        if not exists:
            con.execute(text(f'CREATE DATABASE "{url.database}"'))
    admin.dispose()


def initialize():
    ensure_database(database_url())
    with engine.begin() as con:
        con.execute(text("""CREATE TABLE IF NOT EXISTS securities (
            security_id TEXT PRIMARY KEY,
            nominal_value BIGINT NOT NULL CHECK (nominal_value >= 0),
            owner TEXT NOT NULL
        )"""))
        # step 2: version counter (part of the signed transfer message)
        con.execute(text('ALTER TABLE securities ADD COLUMN IF NOT EXISTS version BIGINT NOT NULL DEFAULT 0'))
        # step 3: append-only ownership history
        con.execute(text("""CREATE TABLE IF NOT EXISTS ownership_events (
            seq BIGSERIAL PRIMARY KEY,
            event_type TEXT NOT NULL,
            security_id TEXT NOT NULL,
            from_owner TEXT,
            to_owner TEXT,
            nominal_value BIGINT,
            price BIGINT,
            auth_message TEXT,
            signature TEXT,
            prev_hash TEXT,
            hash TEXT,
            created_at TIMESTAMPTZ NOT NULL DEFAULT now()
        )"""))
        con.execute(text('CREATE INDEX IF NOT EXISTS idx_events_security ON ownership_events(security_id)'))
        # step 5: open DvP offers
        con.execute(text("""CREATE TABLE IF NOT EXISTS offers (
            security_id TEXT PRIMARY KEY, seller TEXT NOT NULL, buyer TEXT NOT NULL, price BIGINT NOT NULL,
            version BIGINT NOT NULL, message TEXT NOT NULL, signature TEXT)"""))
    ensure_database(cash_database_url())
    with cash_engine.begin() as con:
        con.execute(text('CREATE TABLE IF NOT EXISTS balances (account TEXT PRIMARY KEY, amount BIGINT NOT NULL CHECK (amount >= 0))'))

def info():
    with engine.connect() as con:
        isolation = con.execute(text('SHOW transaction_isolation')).scalar_one()
        return {'isolation': isolation, 'pool': engine.pool.status()}
