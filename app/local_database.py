"""Local database discovery; never copies, merges, resets or silently replaces accounts."""
import argparse
import os
import sys
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]

def select_file(root=ROOT,explicit=None):
    root=Path(root).resolve()
    if explicit:
        path=Path(explicit).expanduser()
        if not path.is_absolute():path=root/path
        path=path.resolve()
        if not path.is_file():raise RuntimeError('Selected local database file does not exist; check its path.')
        return path
    legacy=root/'supplymind.db'
    current=root/'.local'/'supplymind.db'
    existing=[p for p in (legacy,current) if p.is_file()]
    if len(existing)>1:
        raise RuntimeError('Two local database files exist: supplymind.db and .local/supplymind.db. Stop the server and use -DatabaseFile to select the database containing your existing account. Neither file was changed.')
    return existing[0] if existing else current

def sqlite_url(path):
    return 'sqlite:///'+Path(path).as_posix()

def default_url():
    path=select_file()
    path.parent.mkdir(parents=True,exist_ok=True)
    return sqlite_url(path)

def prepare(explicit=None):
    path=select_file(explicit=explicit)
    path.parent.mkdir(parents=True,exist_ok=True)
    url=sqlite_url(path)
    os.environ.update({'DATABASE_URL':url,'APP_ENV':'development','RENDER':'false'})
    from sqlalchemy import inspect
    from .db import Base,engine
    from alembic import command
    from alembic.config import Config
    try:
        inspector=inspect(engine);tables=set(inspector.get_table_names())
        if tables and 'alembic_version' not in tables:
            # Older local instructions used SQLAlchemy create_all without Alembic.
            # Use only if all current model tables and columns already exist.
            # Do not stamp an unknown schema or attempt destructive repair.
            missing=[]
            for name,table in Base.metadata.tables.items():
                if name not in tables:missing.append(name);continue
                present={c['name'] for c in inspector.get_columns(name)}
                missing.extend(name+'.'+c.name for c in table.columns if c.name not in present)
            if missing:
                raise RuntimeError('Existing unversioned local database requires a reviewed schema upgrade. Original records preserved. Missing tables/columns: '+', '.join(missing[:12]))
            with engine.connect() as connection:
                if connection.exec_driver_sql('PRAGMA foreign_key_check').first():raise RuntimeError('Existing local database has foreign key violations; preserve it for review.')
            print('Using existing unversioned local database; required tables and columns present. No migration stamp or data change.',file=sys.stderr)
        else:
            config=Config(str(ROOT/'alembic.ini'))
            config.set_main_option('script_location',str(ROOT/'migrations'))
            command.upgrade(config,'head')
        return url
    finally:engine.dispose()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--file',help='Existing local SQLite file to use explicitly')
    args=parser.parse_args()
    try:print(prepare(args.file))
    except Exception as exc:
        # A local error is useful, but never print a database connection URI.
        if isinstance(exc,RuntimeError):print(str(exc),file=sys.stderr)
        else:print('Local database preparation failed: '+type(exc).__name__+'. Preserve the original file and review the migration logs.',file=sys.stderr)
        raise SystemExit(1) from None

if __name__=='__main__':main()
