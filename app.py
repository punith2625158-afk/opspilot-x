from typing import Literal
import os, sqlite3, secrets
from contextlib import closing
from fastapi import FastAPI, Header, HTTPException, Depends
from pydantic import BaseModel, Field
from engine import detect, Action, rank
from dataclasses import asdict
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
    c.execute("CREATE INDEX IF NOT EXISTS idx_telemetry_incident ON telemetry(incident,id)")
    c.execute("CREATE TABLE IF NOT EXISTS incident_state(incident_id INTEGER PRIMARY KEY, status TEXT NOT NULL CHECK(status IN ('acknowledged','resolved')))")
    c.execute("CREATE TABLE IF NOT EXISTS incident_audit(id INTEGER PRIMARY KEY, incident_id INTEGER NOT NULL, previous TEXT NOT NULL, current TEXT NOT NULL, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)")
    return c
@app.get("/api/health")
def health(): return {"status":"ok","mode":"sandbox"}
@app.get("/api/ready")
def ready():
    try:
        with closing(connect()) as c:
            c.execute("SELECT 1 FROM telemetry LIMIT 1").fetchall()
    except sqlite3.Error:
        raise HTTPException(503,"Database unavailable")
    return {"status":"ready"}
@app.post("/api/telemetry",dependencies=[Depends(authorize)])
def ingest(t:Telemetry):
    incident=detect([t.latency],t.errors)
    with closing(connect()) as c, c:
        cursor=c.execute("INSERT INTO telemetry(service,latency,errors,incident) VALUES(?,?,?,?)",(t.service,t.latency,t.errors,int(incident)))
        return {"id":cursor.lastrowid,"incident":incident}
@app.get("/api/incidents",dependencies=[Depends(authorize)])
def incidents():
    with closing(connect()) as c:
        return [dict(row) for row in c.execute("SELECT t.*, COALESCE(s.status, 'open') AS status FROM telemetry t LEFT JOIN incident_state s ON s.incident_id=t.id WHERE t.incident=1 ORDER BY t.id DESC LIMIT 100")]

@app.get("/api/incidents/{incident_id}/recommendations",dependencies=[Depends(authorize)])
def recommendations(incident_id:int):
    with closing(connect()) as c:
        row=c.execute("SELECT * FROM telemetry WHERE id=? AND incident=1",(incident_id,)).fetchone()
    if row is None:
        raise HTTPException(404,"Incident not found")
    latency=min(1.0,row["latency"]/1000)
    errors=min(1.0,row["errors"]/.1)
    candidates=[Action("inspect_latency",latency,.6,.05,.1),Action("inspect_errors",errors,.6,.05,.1)]
    return {"incident_id":incident_id,"mode":"advisory","actions":[asdict(a) for a in rank(candidates)],"note":"Heuristic scores, not calibrated probabilities; no execution"}

class Transition(BaseModel):
    status: Literal["acknowledged","resolved"]
@app.post("/api/incidents/{incident_id}/transition",dependencies=[Depends(authorize)])
def transition(incident_id:int, request:Transition):
    with closing(connect()) as c, c:
        c.execute("BEGIN IMMEDIATE")
        if not c.execute("SELECT 1 FROM telemetry WHERE id=? AND incident=1",(incident_id,)).fetchone():
            raise HTTPException(404,"Incident not found")
        row=c.execute("SELECT status FROM incident_state WHERE incident_id=?",(incident_id,)).fetchone()
        previous=row["status"] if row else "open"
        if previous==request.status:
            return {"status":previous,"changed":False}
        if (previous,request.status) not in {("open","acknowledged"),("acknowledged","resolved")}:
            raise HTTPException(409,"Invalid state transition")
        c.execute("INSERT INTO incident_state VALUES(?,?) ON CONFLICT(incident_id) DO UPDATE SET status=excluded.status",(incident_id,request.status))
        c.execute("INSERT INTO incident_audit(incident_id,previous,current) VALUES(?,?,?)",(incident_id,previous,request.status))
        return {"status":request.status,"changed":True}
@app.get("/api/incidents/{incident_id}/audit",dependencies=[Depends(authorize)])
def audit(incident_id:int):
    with closing(connect()) as c:
        if not c.execute("SELECT 1 FROM telemetry WHERE id=? AND incident=1",(incident_id,)).fetchone():
            raise HTTPException(404,"Incident not found")
        return [dict(row) for row in c.execute("SELECT * FROM incident_audit WHERE incident_id=? ORDER BY id",(incident_id,))]
