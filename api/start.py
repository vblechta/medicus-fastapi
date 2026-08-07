import os
import sys
import subprocess
from db import init_api_db

# Načtení a ověření základních environment proměnných pro DB
required_env_vars = [
    'API_SSL', # povoli/zakaze SSL na API serveru (bere hodnoty true/false)
    'API_PORT' # port na kterem api pobezi
]

missing_vars = [var for var in required_env_vars if not os.getenv(var)]
if missing_vars:
    print(f"Chybi nasledujici environment promenne: {', '.join(missing_vars)}")
    sys.exit(1)

use_ssl = os.getenv('API_SSL', 'true').lower() in ['1', 'true', 'yes']
if use_ssl:
    if not os.getenv('API_HOSTNAME'): # pokud je zapnuto SSL, kontroluje se pritomnost promenne API_HOSTNAME
        print(f"Pro fungovani SSL je vyzadovana enviroment promenna API_HOSTNAME")
        sys.exit(1)

api_hostname = os.getenv('API_HOSTNAME')
api_port = os.getenv('API_PORT')

# SSL certifikáty
ssl_cert = 'ssl/cert.pem'
ssl_key = 'ssl/key.pem'


def generate_self_signed_cert():
    print("Generuji self-signed SSL certifikat...")
    subprocess.run([
        'openssl', 'req', '-x509', '-nodes', '-days', '365',
        '-newkey', 'rsa:2048',
        '-keyout', ssl_key,
        '-out', ssl_cert,
        '-subj', f'/CN={api_hostname}'
    ], check=True)


def ensure_ssl_certificates():
    if not os.path.exists(ssl_cert) or not os.path.exists(ssl_key):
        print("Nebyl nalezen SSL certifikat")
        generate_self_signed_cert()


if __name__ == '__main__':
    init_api_db()
    if use_ssl:
        ensure_ssl_certificates()
        subprocess.run([
            'uvicorn',
            'main:app', 
            '--reload', 
            '--host', '0.0.0.0', 
            '--port', f'{api_port}',
            '--ssl-keyfile=ssl/key.pem',
            '--ssl-certfile=ssl/cert.pem'
        ], check=True)

    else:
        subprocess.run([
            'uvicorn', 
            'main:app',
            '--reload', 
            '--host', '0.0.0.0', 
            '--port', f'{api_port}'
            
        ], check=True)
    