"""Offline PostgreSQL backup and guarded restoration using native client tools.

Run on a trusted administrator workstation, not inside the web service.
The connection URL is supplied in BACKUP_DATABASE_URL or RESTORE_DATABASE_URL.
No credentials appear in command arguments. Never restore into the live database.
"""
import argparse
import hashlib
import os
from pathlib import Path
import subprocess
import tempfile
from urllib.parse import urlsplit, unquote

def connection_env(name):
    raw=os.environ.get(name,'')
    u=urlsplit(raw)
    if u.scheme not in ('postgresql','postgresql+psycopg','postgres') or not u.hostname or not u.username or not u.password or not u.path.strip('/'):
        raise SystemExit('Set a valid PostgreSQL connection URL in '+name)
    env={k:v for k,v in os.environ.items() if not k.startswith('PG') and k not in ('DATABASE_URL','BACKUP_DATABASE_URL','RESTORE_DATABASE_URL')}
    env.update(PGHOST=u.hostname,PGPORT=str(u.port or 5432),PGUSER=unquote(u.username),PGDATABASE=unquote(u.path[1:]),PGSSLMODE='verify-full',PGCONNECT_TIMEOUT='15')
    if os.environ.get('BACKUP_SSL_ROOT_CERT'):
        env['PGSSLROOTCERT']=os.environ['BACKUP_SSL_ROOT_CERT']
    else:env['PGSSLROOTCERT']='system'
    return env,unquote(u.password)

def run(args,env,password):
    def escape(v):return v.replace('\\','\\\\').replace(':','\\:')
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)/'pgpass'
        fd=os.open(p,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
        with os.fdopen(fd,'w') as f:f.write(':'.join(escape(v) for v in (env['PGHOST'],env['PGPORT'],env['PGDATABASE'],env['PGUSER'],password))+'\n')
        subprocess.run(args,env={**env,'PGPASSFILE':str(p)},check=True)

def checksum(path):
    h=hashlib.sha256()
    with path.open('rb') as f:
        for block in iter(lambda:f.read(1024*1024),b''):h.update(block)
    return h.hexdigest()

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action',choices=['backup','restore'])
    parser.add_argument('file',type=Path)
    parser.add_argument('--confirm-target')
    args=parser.parse_args()
    path=args.file.resolve()
    manifest=Path(str(path)+'.sha256')
    if args.action=='backup':
        env,pw=connection_env('BACKUP_DATABASE_URL')
        if path.exists() or manifest.exists():raise SystemExit('Refusing to overwrite backup')
        fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600);os.close(fd)
        try:
            run(['pg_dump','--format=custom','--no-owner','--no-acl','--file',str(path)],env,pw)
            subprocess.run(['pg_restore','--list',str(path)],check=True,stdout=subprocess.DEVNULL)
            fd=os.open(manifest,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
            with os.fdopen(fd,'w') as f:f.write(checksum(path)+'\n')
        except BaseException:
            path.unlink(missing_ok=True)
            raise
        print('Backup created and archive readable. Store encrypted outside the repository.')
    else:
        env,pw=connection_env('RESTORE_DATABASE_URL')
        source,_=connection_env('BACKUP_DATABASE_URL')
        target=env['PGHOST']+'/'+env['PGDATABASE']
        if env['PGHOST']==source['PGHOST'] or not env['PGDATABASE'].endswith('_restore_test') or args.confirm_target!=target:
            raise SystemExit('Restore requires a different host and explicitly confirmed _restore_test database')
        if not path.is_file() or not manifest.is_file() or checksum(path)!=manifest.read_text().strip():raise SystemExit('Backup checksum verification failed')
        run(['pg_restore','--exit-on-error','--single-transaction','--no-owner','--no-acl','--dbname',env['PGDATABASE'],str(path)],env,pw)
        print('Restore completed into isolated test database.')

if __name__=='__main__':main()
