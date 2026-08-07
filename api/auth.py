# auth.py
from fastapi import Request, Security, HTTPException, Depends
from fastapi.security.api_key import APIKeyHeader
import hashlib
import sqlite3
from logger import logger
from db import API_DB
from access_logging import access_log
import time
from collections import defaultdict
# from auth import verify_write_perm

rate_limit_store = defaultdict(list)
RATE_LIMIT = 60  # počet požadavků
RATE_WINDOW = 60  # časové okno v sekundách
API_KEY_NAME = "X-API-Key"
API_KEY_HEADER = APIKeyHeader(name=API_KEY_NAME, auto_error=False)

def key_hashed(key):
    if key:
        return hashlib.sha256(key.encode()).hexdigest()
    return False

def key_exists(key_hash):
    # check if api key exists
    conn = sqlite3.connect(API_DB)
    cur = conn.cursor()
    cur.execute('SELECT name FROM api_keys WHERE hash = ?', (key_hash,))
    key_name = cur.fetchone()
    conn.close()
    if key_name:
        return key_name[0]
    return False

def key_endpoint_perm(key_hash, request: Request):
    conn = sqlite3.connect(API_DB)
    cur = conn.cursor()
    cur.execute('SELECT permissions FROM api_keys WHERE hash = ?', (key_hash,))
    perms = cur.fetchone()
    conn.close()
    
    if not perms:
        return False

    key_perms = perms[0].split(',')
    # request.state.api_permissions = key_perms

    endpoint = request.scope["endpoint"].__name__
    if endpoint not in key_perms:
        return False
    return True

def key_endpoint_list(key_hash):
    conn = sqlite3.connect(API_DB)
    cur = conn.cursor()
    cur.execute('SELECT permissions FROM api_keys WHERE hash = ?', (key_hash,))
    perms = cur.fetchone()
    conn.close()
    if not perms:
        return False
    return perms[0].split(",")


def key_rate_limit(key_hash):
    now = time.time()
    window_start = now - RATE_WINDOW
    requests = rate_limit_store[key_hash]

    # delete old requests out of time-frame
    rate_limit_store[key_hash] = [t for t in requests if t > window_start]

    if len(rate_limit_store[key_hash]) >= RATE_LIMIT:
        rate_limit_store[key_hash].append(now)
        return True
    else:
        rate_limit_store[key_hash].append(now)
        return False   
    
def check_write_perms(request: Request, api_key: str = Security(API_KEY_HEADER)):
    if True:
        return True
    return False


def authenticate(request: Request, api_key: str = Security(API_KEY_HEADER)):
    if not api_key:
        logger.info(f"Attempt to access without key, from {request.client.host}, request method: {request.method}, request path: {request.url.path}")
        access_log('info', request.client.host, request.method, False, request.url.path, request.scope["endpoint"].__name__, 401, 'Attempt to access without API key.')
        raise HTTPException(status_code=401, detail="Missing API key.")
    else:
        key_hash = key_hashed(api_key)
        key_name = key_exists(key_hash) # check if key exists
        if key_name:
            if not key_rate_limit(key_hash): # check key rate
                if not key_endpoint_perm(key_hash, request): # check key permissions
                    logger.warning(f"API key {key_name} from {request.client.host}, does not have permissions for endpoint: {request.scope["endpoint"].__name__}, URL: {request.url.path}")
                    access_log('warning', request.client.host, request.method, key_hash, request.url.path, request.scope["endpoint"].__name__, 403, 'This API key does not have permission for this endpoint.')
                    raise HTTPException(status_code=403, detail="This API key does not have permissions for this.")
                else:
                    logger.info(f"Authorized access to {request.scope["endpoint"].__name__} to API key: {key_name}")
                    access_log('info', request.client.host, request.method, key_hash, request.url.path, request.scope["endpoint"].__name__, 200, 'Authorized access to endpoint.')
            else:
                logger.warning(f"Api key {key_name} exhausted rate limit.")
                access_log('warning', request.client.host, request.method, key_hash, request.url.path, request.scope["endpoint"].__name__, 429, 'This API key exhausted rate limit.')
                raise HTTPException(status_code=429, detail="Rate limit exhausted. Try again later.")
        else:
            # api key was not found in db
            logger.warning(f"Unknown API key {api_key} from {request.client.host}, request method: {request.method}, request path: {request.url.path}")
            access_log('warning', request.client.host, request.method, False, request.url.path, request.scope["endpoint"].__name__, 401, f'Invalid API key: {api_key}')
            raise HTTPException(status_code=401, detail="This API key is not valid.")
