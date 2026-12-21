"""One small storage interface. MongoDB when configured; SQLite for local demos."""
import json, sqlite3, threading
from pathlib import Path
from pymongo import MongoClient
from pymongo.errors import DuplicateKeyError

class Store:
    def __init__(self, uri, path, db_name="companion"):
        self.lock=threading.RLock()
        self.mongo=None
        if uri:
            self.client=MongoClient(uri, serverSelectionTimeoutMS=5000)
            self.client.admin.command("ping")
            self.mongo=self.client[db_name].users
            self.mongo.create_index("email",unique=True)
            self.mode="MongoDB"
        else:
            self.path=Path(path)
            self.path.parent.mkdir(parents=True,exist_ok=True)
            with self.connect() as db:
                db.execute("CREATE TABLE IF NOT EXISTS users (id TEXT PRIMARY KEY, email TEXT UNIQUE NOT NULL, data TEXT NOT NULL)")
            self.mode="SQLite (local demo)"
    def connect(self):
        return sqlite3.connect(self.path,timeout=10)
    def get(self, id):
        if self.mongo is not None:
            return self.mongo.find_one({"_id":id})
        with self.connect() as db:
            row=db.execute("SELECT data FROM users WHERE id=?",(id,)).fetchone()
            return json.loads(row[0]) if row else None
    def email(self,email):
        if self.mongo is not None: return self.mongo.find_one({"email":email})
        with self.connect() as db:
            row=db.execute("SELECT data FROM users WHERE email=?",(email,)).fetchone()
            return json.loads(row[0]) if row else None
    def add(self,user):
        try:
            if self.mongo is not None: self.mongo.insert_one(user)
            else:
                with self.connect() as db: db.execute("INSERT INTO users VALUES(?,?,?)",(user["_id"],user["email"],json.dumps(user)))
            return True
        except (sqlite3.IntegrityError,DuplicateKeyError): return False
    def save(self,user):
        if self.mongo is not None: self.mongo.replace_one({"_id":user["_id"]},user)
        else:
            with self.connect() as db: db.execute("UPDATE users SET data=? WHERE id=?",(json.dumps(user),user["_id"]))
    def delete(self,id):
        if self.mongo is not None: self.mongo.delete_one({"_id":id})
        else:
            with self.connect() as db: db.execute("DELETE FROM users WHERE id=?",(id,))

class GuestStore:
    """For one worker only. Discard inactive sessions on access and cap memory."""
    mode = "Temporary sessions"
    def __init__(self):
        from time import monotonic
        self.clock = monotonic
        self.lock = threading.RLock()
        self.rows = {}

    def prune(self):
        cutoff = self.clock() - 3600
        for key, (seen, _) in list(self.rows.items()):
            if seen <= cutoff:
                del self.rows[key]

    def get(self, id):
        with self.lock:
            self.prune()
            if id not in self.rows:
                return None
            _, value = self.rows[id]
            self.rows[id] = (self.clock(), value)
            return value

    def add(self, user):
        with self.lock:
            self.prune()
            if len(self.rows) >= 64:
                return False
            self.rows[user["_id"]] = (self.clock(), user)
            return True

    def save(self, user):
        with self.lock:
            user["history"] = user["history"][-60:]
            user["events"] = user["events"][-100:]
            while len(user["checkins"]) > 31:
                del user["checkins"][next(iter(user["checkins"]))]
            self.rows[user["_id"]] = (self.clock(), user)

    def delete(self, id):
        with self.lock:
            self.rows.pop(id, None)
