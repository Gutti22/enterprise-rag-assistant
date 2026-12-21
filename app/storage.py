import contextlib
import hashlib
import hmac
import json
import os
import secrets
import sqlite3
import time
from pathlib import Path

@contextlib.contextmanager
def db():
    path = Path(os.getenv("RAG_DB", "data/rag.db"))
    path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(path, timeout=10)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys=ON")
    conn.executescript("""
    CREATE TABLE IF NOT EXISTS users(id INTEGER PRIMARY KEY, username TEXT UNIQUE, password TEXT);
    CREATE TABLE IF NOT EXISTS sessions(token TEXT PRIMARY KEY, user_id INTEGER REFERENCES users(id) ON DELETE CASCADE, expires REAL);
    CREATE TABLE IF NOT EXISTS docs(id INTEGER PRIMARY KEY, owner INTEGER REFERENCES users(id), name TEXT, visibility TEXT CHECK(visibility IN ('private','shared')));
    CREATE TABLE IF NOT EXISTS chunks(id INTEGER PRIMARY KEY, doc_id INTEGER REFERENCES docs(id) ON DELETE CASCADE, location TEXT, content TEXT);
    CREATE TABLE IF NOT EXISTS vectors(chunk_id INTEGER REFERENCES chunks(id) ON DELETE CASCADE, model TEXT, vector TEXT, PRIMARY KEY(chunk_id,model));
    CREATE TABLE IF NOT EXISTS history(id INTEGER PRIMARY KEY, user_id INTEGER REFERENCES users(id), question TEXT, result TEXT, created REAL);
    """)
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()

def password_hash(password: str, salt: bytes | None = None) -> str:
    salt = salt or secrets.token_bytes(16)
    return salt.hex() + ":" + hashlib.pbkdf2_hmac("sha256",password.encode(),salt,300_000).hex()

def verify_password(password: str, stored: str) -> bool:
    return hmac.compare_digest(password_hash(password,bytes.fromhex(stored.split(":")[0])),stored)

def new_session(conn, user_id: int) -> str:
    token = secrets.token_urlsafe(32)
    conn.execute("DELETE FROM sessions WHERE expires < ?",(time.time(),))
    conn.execute("INSERT INTO sessions VALUES(?,?,?)",(hashlib.sha256(token.encode()).hexdigest(),user_id,time.time()+8*3600))
    return token

def accessible_chunks(conn, user_id):
    return [dict(row) for row in conn.execute("""SELECT chunks.id,chunks.content,chunks.location,docs.name,docs.id AS doc_id FROM chunks JOIN docs ON docs.id=chunks.doc_id
        WHERE docs.owner=? OR docs.visibility='shared'""",(user_id,))]
