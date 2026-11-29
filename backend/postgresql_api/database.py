import os
from sqlalchemy import create_engine, text
from sqlalchemy.engine import URL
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

def initialize():
    with engine.begin() as con:
        con.execute(text("""CREATE TABLE IF NOT EXISTS securities (
            security_id TEXT PRIMARY KEY,
            nominal_value BIGINT NOT NULL CHECK (nominal_value >= 0),
            owner TEXT NOT NULL
        )"""))

def info():
    with engine.connect() as con:
        isolation = con.execute(text('SHOW transaction_isolation')).scalar_one()
        return {'isolation': isolation, 'pool': engine.pool.status()}
