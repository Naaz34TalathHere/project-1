import os, json, datetime
from pymongo import MongoClient

MONGO_URI = os.environ.get("MONGO_URI", "mongodb://mongo:27017/")
DB_NAME = os.environ.get("MONGO_DB", "cognicore")
USE_FILE_FALLBACK = False
_client = None
_db = None

def connect():
    global _client, _db, USE_FILE_FALLBACK
    try:
        _client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=3000)
        _client.server_info()
        _db = _client[DB_NAME]
        USE_FILE_FALLBACK = False
    except Exception:
        USE_FILE_FALLBACK = True
        if not os.path.exists("data_fallback"):
            os.makedirs("data_fallback", exist_ok=True)
        for fn in ("users.json","analyses.json"):
            path = os.path.join("data_fallback", fn)
            if not os.path.exists(path):
                with open(path,"w",encoding="utf-8") as f:
                    json.dump([], f)

connect()

def create_user(user):
    if USE_FILE_FALLBACK:
        path = os.path.join("data_fallback","users.json")
        with open(path,"r+",encoding="utf-8") as f:
            arr = json.load(f)
            arr.append(user)
            f.seek(0); f.truncate(); json.dump(arr,f, default=str)
        return True
    users = _db.users
    users.insert_one(user)
    return True

def find_user_by_email(email):
    if USE_FILE_FALLBACK:
        path = os.path.join("data_fallback","users.json")
        with open(path,"r",encoding="utf-8") as f:
            arr = json.load(f)
            for u in arr:
                if u.get("email")==email:
                    return u
        return None
    users = _db.users
    return users.find_one({"email": email})

def save_analysis(record):
    record['timestamp'] = datetime.datetime.utcnow().isoformat()
    if USE_FILE_FALLBACK:
        path = os.path.join("data_fallback","analyses.json")
        with open(path,"r+",encoding="utf-8") as f:
            arr = json.load(f)
            arr.append(record)
            f.seek(0); f.truncate(); json.dump(arr,f, default=str)
        return True
    analyses = _db.analyses
    analyses.insert_one(record)
    return True

def get_analytics_summary():
    if USE_FILE_FALLBACK:
        path = os.path.join("data_fallback","analyses.json")
        with open(path,"r",encoding="utf-8") as f:
            arr = json.load(f)
    else:
        arr = list(_db.analyses.find().sort("timestamp",-1).limit(200))
    total = len(arr)
    ats_vals = [a.get("ats_score",{}).get("score") for a in arr if a.get("ats_score")]
    avg_ats = sum(ats_vals)/len(ats_vals) if ats_vals else None
    by_date = {}
    for a in arr:
        ts = a.get("timestamp","")
        date = ts.split("T")[0] if "T" in ts else ts
        by_date[date] = by_date.get(date,0) + 1
    return {"total_analyses": total, "average_ats": avg_ats, "by_date": by_date}
