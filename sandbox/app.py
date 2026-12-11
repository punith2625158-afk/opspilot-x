import os, sqlite3, secrets, statistics
from contextlib import contextmanager
from pathlib import Path
from fastapi import FastAPI, HTTPException, Header, Depends
from fastapi.staticfiles import StaticFiles
from starlette.responses import JSONResponse
from pydantic import BaseModel, Field
from engine import Action, rank, detect, ALLOW
MAX_BODY_BYTES = 64 * 1024

class BoundedApiBody:
    """Bound request bodies before JSON parsing, including chunked writes."""
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http" or not scope["path"].startswith("/api/") or scope["method"] not in ("POST", "PUT", "PATCH"):
            return await self.app(scope, receive, send)
        async def reject(status, detail):
            await JSONResponse({"detail": detail}, status_code=status,
                headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"})(scope, receive, send)
        for key, value in scope.get("headers", []):
            if key == b"content-length":
                try:
                    length = int(value)
                except ValueError:
                    return await reject(400, "Invalid content length")
                if length < 0:
                    return await reject(400, "Invalid content length")
                if length > MAX_BODY_BYTES:
                    return await reject(413, "Request body too large")
        body = bytearray()
        while True:
            message = await receive()
            if message["type"] == "http.disconnect":
                return
            chunk = message.get("body", b"")
            if len(body) + len(chunk) > MAX_BODY_BYTES:
                return await reject(413, "Request body too large")
            body.extend(chunk)
            if not message.get("more_body", False):
                break
        replayed = False
        async def replay():
            nonlocal replayed
            if replayed:
                return await receive()
            replayed = True
            return {"type": "http.request", "body": bytes(body), "more_body": False}
        return await self.app(scope, replay, send)

app=FastAPI(title='OpsPilot X',version='0.5.0')
app.add_middleware(BoundedApiBody)
DB=os.getenv('OPS_DB','opspilot.db'); TOKEN=os.getenv('OPS_TOKEN','')
@contextmanager
def db():
    c=sqlite3.connect(DB,timeout=10); c.row_factory=sqlite3.Row
    try:
        c.execute('PRAGMA foreign_keys=ON')
        c.execute('CREATE TABLE IF NOT EXISTS incidents(id INTEGER PRIMARY KEY, service TEXT, latency REAL, errors REAL, cause TEXT, status TEXT DEFAULT "open")')
        c.execute('CREATE TABLE IF NOT EXISTS audit(key TEXT PRIMARY KEY, incident INTEGER, action TEXT, outcome TEXT)')
        c.execute('CREATE TABLE IF NOT EXISTS telemetry(id INTEGER PRIMARY KEY, service TEXT NOT NULL, latency REAL NOT NULL, errors REAL NOT NULL, created TEXT DEFAULT CURRENT_TIMESTAMP)')
        c.execute('CREATE INDEX IF NOT EXISTS telemetry_service_id ON telemetry(service,id DESC)')
        c.execute('CREATE TABLE IF NOT EXISTS telemetry_classification(telemetry_id INTEGER PRIMARY KEY REFERENCES telemetry(id), incident INTEGER NOT NULL CHECK(incident IN (0,1)))')
        c.execute('CREATE INDEX IF NOT EXISTS incidents_service_status ON incidents(service,status)')
        c.commit()
        with c: yield c
    finally: c.close()
class Telemetry(BaseModel):
    service:str=Field(min_length=1,max_length=80,pattern=r'^[a-zA-Z0-9_.-]+$')
    latency:float=Field(ge=0,le=100000,allow_inf_nan=False)
    errors:float=Field(ge=0,le=1,allow_inf_nan=False)
class Approval(BaseModel):
    key:str=Field(min_length=8,max_length=100)
    approved:bool=False
    simulate_failure:bool=False
    action:str|None=None
    risk:float=Field(default=.6,ge=0,le=1,allow_inf_nan=False)
    cost:float=Field(default=.3,ge=0,le=1,allow_inf_nan=False)
def operator(authorization:str=Header(default='')):
    if len(TOKEN) < 32: raise HTTPException(503,'Configure OPS_TOKEN')
    if len(authorization)>4096 or not secrets.compare_digest(authorization.encode(),('Bearer '+TOKEN).encode()): raise HTTPException(401,'Operator token required')
@app.middleware('http')
async def security(request,call_next):
    response=await call_next(request)
    response.headers['X-Content-Type-Options']='nosniff'; response.headers['X-Frame-Options']='DENY'; response.headers['Referrer-Policy']='no-referrer'
    if request.url.path.startswith('/api/'): response.headers['Cache-Control']='no-store'
    if request.url.path in ('/', '/index.html', '/dashboard.js', '/dashboard.css'):
        response.headers['Content-Security-Policy']="default-src 'self'; script-src 'self'; style-src 'self'; connect-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'self'"
    return response
@app.get('/api/health')
def health(): return {'status':'ok','mode':'sandbox','storage':'sqlite','configured':len(TOKEN)>=32}
@app.get('/api/ready', include_in_schema=False)
def readiness():
    if len(TOKEN) < 32:
        raise HTTPException(503, 'Sandbox not configured')
    try:
        with db() as connection:
            connection.execute('BEGIN IMMEDIATE')
            connection.rollback()
    except sqlite3.Error:
        raise HTTPException(503, 'Storage unavailable') from None
    return {'status': 'ready', 'mode': 'sandbox'}

@app.get('/api/incidents',dependencies=[Depends(operator)])
def incidents():
    with db() as c: return [dict(r) for r in c.execute('SELECT * FROM incidents ORDER BY id DESC LIMIT 100')]
@app.get('/api/audit',dependencies=[Depends(operator)])
def audit():
    with db() as c: return [dict(r) for r in c.execute('SELECT * FROM audit ORDER BY rowid DESC LIMIT 100')]
@app.post('/api/telemetry',dependencies=[Depends(operator)])
def ingest(t:Telemetry):
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        history=[r[0] for r in c.execute('SELECT t.latency FROM telemetry t JOIN telemetry_classification f ON f.telemetry_id=t.id WHERE t.service=? AND f.incident=0 ORDER BY t.id DESC LIMIT 50',(t.service,))]
        adaptive=False
        if len(history)>=10:
            med=statistics.median(history); mad=statistics.median(abs(x-med) for x in history)
            adaptive=t.latency>med+max(50,6*1.4826*mad)
        flagged=bool(detect([t.latency],t.errors) or adaptive)
        sample=c.execute('INSERT INTO telemetry(service,latency,errors) VALUES(?,?,?)',(t.service,t.latency,t.errors))
        c.execute('INSERT INTO telemetry_classification(telemetry_id,incident) VALUES(?,?)',(sample.lastrowid,int(flagged)))
        if not flagged: return {'incident':False}
        cause='Elevated error rate' if t.errors>.05 else 'Elevated latency'
        old=c.execute('SELECT id FROM incidents WHERE service=? AND status="open" ORDER BY id DESC LIMIT 1',(t.service,)).fetchone()
        if old: return {'incident':True,'id':old['id'],'deduplicated':True}
        cur=c.execute('INSERT INTO incidents(service,latency,errors,cause) VALUES(?,?,?,?)',(t.service,t.latency,t.errors,cause)); return {'incident':True,'id':cur.lastrowid,'adaptive':adaptive}
def candidates(r,risk=.6,cost=.3):
    # Illustrative sandbox priors, not calibrated probabilities.
    return rank([Action('restart_replica',.9,.8,.35,.15),Action('scale_workers',.85,.85,.15,.65),Action('clear_cache',.9,.65,.08,.05)],risk,cost)
@app.get('/api/incidents/{id}/diagnosis',dependencies=[Depends(operator)])
def diagnosis(id:int):
    with db() as c: r=c.execute('SELECT * FROM incidents WHERE id=?',(id,)).fetchone()
    if not r: raise HTTPException(404,'Incident not found')
    return {'hypothesis':r['cause'],'evidence':{'latency_ms':r['latency'],'error_rate':r['errors']},'method':'threshold and historical baseline; root cause unverified','candidates':[a.__dict__ for a in candidates(r)],'execution':'sandbox only; illustrative scores', 'eligible_actions':[a.name for a in candidates(r) if a.evidence>=.9 and a.name in ALLOW and a.simulated]}
@app.post('/api/incidents/{id}/simulate',dependencies=[Depends(operator)])
def simulate(id:int,a:Approval):
    if not a.approved: raise HTTPException(403,'Explicit approval required')
    with db() as c:
        c.execute('BEGIN IMMEDIATE')
        r=c.execute('SELECT * FROM incidents WHERE id=?',(id,)).fetchone()
        if not r: raise HTTPException(404,'Incident not found')
        if c.execute('SELECT 1 FROM audit WHERE key=?',(a.key,)).fetchone(): raise HTTPException(409,'Duplicate request')
        if r['status']!='open': raise HTTPException(409,'Incident already simulated')
        eligible=[x for x in candidates(r,a.risk,a.cost) if x.name in ALLOW and x.evidence>=.9 and x.simulated]
        if a.action is not None: eligible=[x for x in eligible if x.name==a.action]
        if not eligible: raise HTTPException(422,'No eligible sandbox action')
        action=eligible[0]
        outcome='rollback_simulated' if a.simulate_failure else 'recovery_simulated'
        c.execute('INSERT INTO audit VALUES(?,?,?,?)',(a.key,id,action.name,outcome))
        c.execute('UPDATE incidents SET status=? WHERE id=?',('open' if a.simulate_failure else outcome,id))
        return {'outcome':outcome,'action':action.name,'real_changes':False}
app.mount('/',StaticFiles(directory=Path(__file__).parent/'web',html=True),name='web')
