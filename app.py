import os, sqlite3, secrets
from contextlib import closing
from fastapi import FastAPI, Header, HTTPException, Depends
from pydantic import BaseModel, Field
from engine import detect
app=FastAPI(title="OpsPilot X")
def authorize(authorization:str=Header(default="")):
    token=os.getenv("OPS_TOKEN","")
    if not token: raise HTTPException(503,"Operator token not configured")
    if not secrets.compare_digest(authorization.encode(),("Bearer "+token).encode()):
        raise HTTPException(401,"Unauthorized")
class Telemetry(BaseModel):
    service:str=Field(min_length=1,max_length=80,pattern=r"^[a-zA-Z0-9_.-]+$")
    latency:float=Field(ge=0,le=100000,allow_inf_nan=False)
    errors:float=Field(ge=0,le=1,allow_inf_nan=False)
def connect():
    c=sqlite3.connect(os.getenv("OPS_DB","opspilot.db"),timeout=10)
    c.row_factory=sqlite3.Row
    c.execute("CREATE TABLE IF NOT EXISTS telemetry(id INTEGER PRIMARY KEY, service TEXT NOT NULL, latency REAL NOT NULL, errors REAL NOT NULL, incident INTEGER NOT NULL)")
    return c
@app.get("/api/health")
def health(): return {"status":"ok","mode":"sandbox"}
@app.post("/api/telemetry",dependencies=[Depends(authorize)])
def ingest(t:Telemetry):
    incident=detect([t.latency],t.errors)
    with closing(connect()) as c, c:
        cursor=c.execute("INSERT INTO telemetry(service,latency,errors,incident) VALUES(?,?,?,?)",(t.service,t.latency,t.errors,int(incident)))
        return {"id":cursor.lastrowid,"incident":incident}
@app.get("/api/incidents",dependencies=[Depends(authorize)])
def incidents():
    with closing(connect()) as c:
        return [dict(row) for row in c.execute("SELECT * FROM telemetry WHERE incident=1 ORDER BY id DESC LIMIT 100")]
