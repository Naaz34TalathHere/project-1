import os, json, hashlib
USERS_JSON = os.path.join(os.path.dirname(__file__), 'users.json')
def _load_users():
    try:
        with open(USERS_JSON,'r') as f:
            return json.load(f)
    except Exception:
        return {}
def _save_users(d):
    with open(USERS_JSON,'w') as f:
        json.dump(d,f)
def create_user(username, password):
    d = _load_users()
    if username in d: 
        return False, "user exists"
    salt = os.urandom(8).hex()
    h = hashlib.sha256((salt+password).encode()).hexdigest()
    d[username] = {"salt":salt,"hash":h}
    _save_users(d)
    return True, "created"
def verify_user(username, password):
    d = _load_users()
    u = d.get(username)
    if not u: return False
    h = hashlib.sha256((u['salt']+password).encode()).hexdigest()
    return h == u['hash']
