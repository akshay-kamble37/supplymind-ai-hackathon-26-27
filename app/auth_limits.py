"""Database-backed authentication request throttling for the demo service.

Only the ASGI peer address is used; this module never trusts raw forwarded
headers. A hosted reverse proxy must be configured and reviewed separately.
"""
import hashlib
import time
from sqlalchemy import case, delete
from sqlalchemy.dialects.postgresql import insert as pg_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert
from .db import AuthRateLimit, Session, engine

LIMITS = {
    '/api/v1/auth/login': (20, 60),
    '/api/v1/auth/register': (60, 3600),
    '/api/v1/auth/request-verification': (4, 600),
    '/api/v1/auth/request-password-reset': (4, 600),
    '/api/v1/auth/verify-email': (10, 600),
    '/api/v1/auth/reset-password': (10, 600),
    '/api/v1/auth/change-password': (10, 600),
}

def consume(path: str, peer: str) -> tuple[bool, int]:
    limit, window = LIMITS[path]
    now = int(time.time())
    key = hashlib.sha256((path + ':' + peer).encode()).hexdigest()
    table = AuthRateLimit.__table__
    insert = pg_insert if engine.dialect.name == 'postgresql' else sqlite_insert
    stmt = insert(table).values(key=key, attempts=1, expires=now+window)
    stale = table.c.expires <= now
    stmt = stmt.on_conflict_do_update(
        index_elements=[table.c.key],
        set_={
            'attempts': case((stale, 1), else_=case((table.c.attempts < limit+1, table.c.attempts+1), else_=table.c.attempts)),
            'expires': case((stale, now+window), else_=table.c.expires),
        },
    ).returning(table.c.attempts, table.c.expires)
    with Session.begin() as session:
        attempts, expires = session.execute(stmt).one()
    return attempts <= limit, max(1, expires-now)

def prune_expired() -> int:
    with Session.begin() as session:
        result = session.execute(delete(AuthRateLimit).where(AuthRateLimit.expires <= int(time.time())))
        return result.rowcount
