"""Initialize only the private, local MariaDB instance inside the Codespace."""
import json, os, secrets, shlex, subprocess, sys
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
os.chdir(ROOT)
sys.path.insert(0,str(ROOT))
private=ROOT/'instance'
private.mkdir(exist_ok=True)
private.chmod(0o700)
config=private/'cloud-config.json'
if not config.exists():
    data={"NB_SECRET_KEY":secrets.token_hex(32),"NB_DB_PASSWORD":secrets.token_hex(24),
          "NB_DEMO_PASSWORDS":{k:secrets.token_urlsafe(24) for k in ('admin','customer','supplier1','supplier2','pending')}}
    fd=os.open(config,os.O_WRONLY|os.O_CREAT|os.O_EXCL,0o600)
    with os.fdopen(fd,'w') as f: json.dump(data,f)
else:
    data=json.loads(config.read_text())
    if not all(c in '0123456789abcdef' for c in data['NB_DB_PASSWORD']): raise ValueError('Invalid stored database credential')
    if len(data['NB_DB_PASSWORD'])!=48: raise ValueError('Invalid stored database credential')
env={**data,'NB_DB_MODE':'mysql','NB_DB_HOST':'127.0.0.1','NB_DB_PORT':'3306','NB_DB_USER':'nbcloud','NB_CLOUD_DEMO':'1','NB_DEMO_RESET':'0'}
env['NB_DEMO_PASSWORDS']=json.dumps(env['NB_DEMO_PASSWORDS'])
# Only a generated hexadecimal password is included in SQL; no external input.
pw=data['NB_DB_PASSWORD']
sql=f"""CREATE DATABASE IF NOT EXISTS nammabuild_mart CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
CREATE USER IF NOT EXISTS 'nbcloud'@'127.0.0.1' IDENTIFIED BY '{pw}';
ALTER USER 'nbcloud'@'127.0.0.1' IDENTIFIED BY '{pw}';
GRANT ALL PRIVILEGES ON nammabuild_mart.* TO 'nbcloud'@'127.0.0.1';
"""
subprocess.run(['sudo','mariadb','--protocol=socket'],input=sql,text=True,check=True,stdout=subprocess.DEVNULL)
os.environ.update(env)
from seed import setup
setup('mysql')
# Private server environment file, never included in Git.
path=private/'cloud.env'
fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_TRUNC,0o600)
with os.fdopen(fd,'w') as f:
    for key,value in env.items(): f.write(f'export {key}={shlex.quote(value)}\n')
print('Cloud demo database is ready. Private account details: instance/cloud-config.json')
