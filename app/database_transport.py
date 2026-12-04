"""Database transport policy for local and hosted environments."""
import os
from pathlib import Path
from sqlalchemy.engine import make_url

def connect_options(url,hosted):
    parsed=make_url(url)
    if parsed.get_backend_name()=='sqlite':
        if hosted:raise RuntimeError('Hosted service requires PostgreSQL')
        return {'check_same_thread':False}
    if parsed.get_backend_name()=='postgresql' and hosted:
        # libpq verifies the server hostname using the operating system CA store.
        # Do not fall back to sslmode=require or disable certificate verification.
        # An explicit provider CA file can override the system store when required.
        return {'sslmode':'verify-full',
                'sslrootcert':str(parsed.query.get('sslrootcert') or os.getenv('PGSSLROOTCERT') or ('/etc/ssl/certs/ca-certificates.crt' if Path('/etc/ssl/certs/ca-certificates.crt').is_file() else 'system')),
                'connect_timeout':8}
    return {}
