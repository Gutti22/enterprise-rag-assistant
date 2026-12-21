from pathlib import Path
import hashlib
import json
import os
import sqlite3
import time
from fastapi import FastAPI, Depends, HTTPException, Header, File, Form, UploadFile
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field
from . import ai
from .storage import db, password_hash, verify_password, new_session, accessible_chunks
from .documents import extract, MAX_BYTES
from .retrieval import retrieve, answer

app=FastAPI(title="Enterprise Knowledge Assistant",version="1.0.0")
ROOT=Path(__file__).resolve().parents[1]

class Credentials(BaseModel):
    username: str=Field(min_length=3,max_length=80,pattern=r"^[a-zA-Z0-9_.-]+$")
    password: str=Field(min_length=8,max_length=128)
class Question(BaseModel):
    question: str=Field(min_length=3,max_length=1000)
    language: str=Field(default="en",pattern="^(en|es)$")

def current_user(authorization: str=Header(default="")):
    if not authorization.startswith("Bearer "): raise HTTPException(401,"Sign in first")
    token=hashlib.sha256(authorization[7:].encode()).hexdigest()
    with db() as conn:
        user=conn.execute("SELECT users.id,username FROM users JOIN sessions ON sessions.user_id=users.id WHERE token=? AND expires>?",(token,time.time())).fetchone()
        if not user: raise HTTPException(401,"Session expired")
        return dict(user)

@app.get("/api/health")
def health(): return {"status":"ok","provider":ai.provider(),"vector_store":"pgvector" if os.getenv("VECTOR_DATABASE_URL") else "sqlite"}

@app.post("/api/register",status_code=201)
def register(data:Credentials):
    try:
        with db() as conn:
            uid=conn.execute("INSERT INTO users(username,password) VALUES(?,?)",(data.username.lower(),password_hash(data.password))).lastrowid
            return {"token":new_session(conn,uid),"username":data.username.lower()}
    except sqlite3.IntegrityError: raise HTTPException(409,"Username already registered")

@app.post("/api/login")
def login(data:Credentials):
    with db() as conn:
        row=conn.execute("SELECT * FROM users WHERE username=?",(data.username.lower(),)).fetchone()
        if not row or not verify_password(data.password,row["password"]): raise HTTPException(401,"Invalid credentials")
        return {"token":new_session(conn,row["id"]),"username":row["username"]}

@app.post("/api/logout")
def logout(authorization:str=Header(default=""),user=Depends(current_user)):
    with db() as conn: conn.execute("DELETE FROM sessions WHERE token=?",(hashlib.sha256(authorization[7:].encode()).hexdigest(),))
    return {"ok":True}

@app.get("/api/documents")
def documents(user=Depends(current_user)):
    with db() as conn:
        return [dict(r) for r in conn.execute("SELECT id,name,visibility,owner=? AS owned,(SELECT count(*) FROM chunks WHERE doc_id=docs.id) AS chunks FROM docs WHERE owner=? OR visibility='shared' ORDER BY id DESC",(user["id"],user["id"]))]

def save_document(user_id,name,visibility,parts):
    if visibility not in {"private","shared"}: raise HTTPException(400,"Invalid visibility")
    with db() as conn:
        doc_id=conn.execute("INSERT INTO docs(owner,name,visibility) VALUES(?,?,?)",(user_id,Path(name).name[:200],visibility)).lastrowid
        conn.executemany("INSERT INTO chunks(doc_id,location,content) VALUES(?,?,?)",[(doc_id,loc,txt) for loc,txt in parts])
    return {"id":doc_id,"chunks":len(parts)}

@app.post("/api/documents",status_code=201)
async def upload(file:UploadFile=File(...), visibility:str=Form("private"), user=Depends(current_user)):
    data=await file.read(MAX_BYTES+1)
    name=file.filename or "document"
    try: parts=extract(name,data)
    except Exception as exc: raise HTTPException(422,"Unable to extract document: "+str(exc)[:180])
    return save_document(user["id"],name,visibility,parts)

@app.post("/api/demo",status_code=201)
def sample(user=Depends(current_user)):
    name="Sample employee handbook.txt"
    return save_document(user["id"],name,"private",extract(name,(ROOT/"demo"/"handbook.txt").read_bytes()))

@app.delete("/api/documents/{doc_id}")
def delete_document(doc_id:int,user=Depends(current_user)):
    with db() as conn:
        if not conn.execute("DELETE FROM docs WHERE id=? AND owner=?",(doc_id,user["id"])).rowcount: raise HTTPException(404,"Document not found or not owned")
    return {"ok":True}

@app.post("/api/ask")
def ask(data:Question,user=Depends(current_user)):
    try:
        with db() as conn:
            result=answer(data.question,retrieve(conn,data.question,accessible_chunks(conn,user["id"])),data.language)
            conn.execute("INSERT INTO history(user_id,question,result,created) VALUES(?,?,?,?)",(user["id"],data.question,json.dumps(result,ensure_ascii=False),time.time()))
            return result
    except RuntimeError as exc: raise HTTPException(503,str(exc))

@app.get("/api/history")
def history(user=Depends(current_user)):
    with db() as conn:
        allowed={r["doc_id"] for r in accessible_chunks(conn,user["id"])}
        rows=conn.execute("SELECT id,question,result,created FROM history WHERE user_id=? ORDER BY id DESC LIMIT 50",(user["id"],))
        result=[]
        for r in rows:
            parsed=json.loads(r["result"])
            if any(c["doc_id"] not in allowed for c in parsed["citations"]): continue
            result.append({"id":r["id"],"question":r["question"],"created":r["created"],**parsed})
        return result

dist=ROOT/"frontend"/"dist"
if dist.exists():
    app.mount("/assets",StaticFiles(directory=dist/"assets"),name="assets")
    @app.get("/")
    def home(): return FileResponse(dist/"index.html")
