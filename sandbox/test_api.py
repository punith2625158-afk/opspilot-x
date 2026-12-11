import pytest
from fastapi.testclient import TestClient
import app
@pytest.fixture
def client(tmp_path,monkeypatch):
    monkeypatch.setattr(app,'TOKEN','test-only-operator-token-at-least-32-bytes'); monkeypatch.setattr(app,'DB',str(tmp_path/'test.db')); return TestClient(app.app)
def test_flow(client):
    h={'Authorization':'Bearer '+app.TOKEN}; t={'service':'payments','latency':800,'errors':.1}
    assert client.post('/api/telemetry',json=t).status_code==401
    r=client.post('/api/telemetry',json=t,headers=h); assert r.status_code==200
    i=r.json()['id']; assert client.get('/api/incidents',headers=h).json()[0]['id']==i
    assert client.get(f'/api/incidents/{i}/diagnosis',headers=h).json()['evidence']['latency_ms']==800
    p=f'/api/incidents/{i}/simulate'; a={'key':'test-key-123','approved':True}
    assert client.post(p,json=a,headers=h).json()['real_changes'] is False
    assert client.post(p,json=a,headers=h).status_code==409
    assert client.post(p,json={'key':'another-key'},headers=h).status_code==403
    assert client.get('/').status_code==200
@pytest.mark.parametrize('latency,errors',[(-1,0),(1,2),(100001,0)])
def test_validation(client,latency,errors):
    assert client.post('/api/telemetry',json={'service':'x','latency':latency,'errors':errors},headers={'Authorization':'Bearer '+app.TOKEN}).status_code==422

def test_protected_reads(client):
    for p in ['/api/incidents','/api/audit','/api/incidents/1/diagnosis']:
        assert client.get(p).status_code==401

def test_adaptive_and_lifecycle(client):
    h={'Authorization':'Bearer '+app.TOKEN}
    def ingest(latency): return client.post('/api/telemetry',headers=h,json={'service':'api','latency':latency,'errors':0}).json()
    for _ in range(10): assert not ingest(100)['incident']
    r=ingest(200); assert r['adaptive']; i=r['id']; assert ingest(300)['id']==i
    p=f'/api/incidents/{i}/simulate'
    assert client.post(p,headers=h,json={'key':'first-key','approved':True}).status_code==200
    assert client.post(p,headers=h,json={'key':'second-key','approved':True}).status_code==409
    assert client.get('/api/audit',headers=h).json()[0]['incident']==i
    assert client.get('/api/incidents',headers=h).json()[0]['status']=='recovery_simulated'

def test_unconfigured(client,monkeypatch):
    monkeypatch.setattr(app,'TOKEN',''); assert client.get('/api/incidents').status_code==503

def test_policy_and_rollback_retry(client):
    h={'Authorization':'Bearer '+app.TOKEN}
    i=client.post('/api/telemetry',headers=h,json={'service':'api','latency':800,'errors':.1}).json()['id']
    p=f'/api/incidents/{i}/simulate'
    for action in ['arbitrary_shell','scale_workers']:
        assert client.post(p,headers=h,json={'key':'invalid-key','approved':True,'action':action}).status_code==422
    assert client.post(p,headers=h,json={'key':'rollback-key','approved':True,'simulate_failure':True}).json()['outcome']=='rollback_simulated'
    assert client.get('/api/incidents',headers=h).json()[0]['status']=='open'
    assert client.post(p,headers=h,json={'key':'rollback-key','approved':True}).status_code==409
    assert client.post(p,headers=h,json={'key':'recovery-key','approved':True,'action':'clear_cache'}).json()['action']=='clear_cache'


def test_readiness_requires_configured_writable_store(client, tmp_path, monkeypatch):
    monkeypatch.setattr(app, 'TOKEN', 'short')
    assert client.get('/api/ready').status_code == 503
    monkeypatch.setattr(app, 'TOKEN', 'x' * 32)
    assert client.get('/api/ready').json() == {'status': 'ready', 'mode': 'sandbox'}
    monkeypatch.setattr(app, 'DB', str(tmp_path / 'missing-directory' / 'db.sqlite3'))
    failure = client.get('/api/ready')
    assert failure.status_code == 503
    assert failure.json() == {'detail': 'Storage unavailable'}


def test_weak_token_fails_closed(client, monkeypatch):
    monkeypatch.setattr(app, 'TOKEN', 'short')
    assert client.get('/api/incidents', headers={'Authorization': 'Bearer short'}).status_code == 503
    assert client.get('/api/health').json()['configured'] is False


def test_dashboard_security_headers(client):
    response = client.get('/')
    assert response.status_code == 200
    assert "script-src 'self'" in response.headers['Content-Security-Policy']
    assert "frame-ancestors 'none'" in response.headers['Content-Security-Policy']
    assert client.get('/api/health').headers['Cache-Control'] == 'no-store'
    assert client.get('/api/incidents', headers={'Authorization': 'Bearer ' + 'x' * 5000}).status_code == 401

def test_adaptive_incidents_do_not_poison_baseline(client):
    headers={'Authorization':'Bearer '+app.TOKEN}
    def submit(latency):
        return client.post('/api/telemetry',headers=headers,json={'service':'baseline','latency':latency,'errors':0}).json()
    for _ in range(10):
        assert submit(100)['incident'] is False
    initial=submit(200)
    assert initial['adaptive'] is True
    for _ in range(30):
        assert submit(200)['incident'] is True
    assert client.post(f"/api/incidents/{initial['id']}/simulate",headers=headers,json={'key':'baseline-recovery','approved':True}).status_code==200
    final=submit(200)
    assert final['adaptive'] is True
    assert final['id'] != initial['id']

def test_unclassified_legacy_samples_are_not_training_data(client):
    headers={'Authorization':'Bearer '+app.TOKEN}
    with app.db() as c:
        c.executemany('INSERT INTO telemetry(service,latency,errors) VALUES(?,?,?)',[('legacy',100,0)]*20)
    response=client.post('/api/telemetry',headers=headers,json={'service':'legacy','latency':200,'errors':0})
    assert response.status_code==200 and response.json()['incident'] is False


def test_oversized_body_is_rejected_before_database_access(client):
    headers={'Authorization':'Bearer '+app.TOKEN,'Content-Type':'application/json'}
    response=client.post('/api/telemetry',headers=headers,content=b'x'*(app.MAX_BODY_BYTES+1))
    assert response.status_code==413
    assert not __import__('pathlib').Path(app.DB).exists()

def test_chunked_body_limit():
    import asyncio
    asyncio.run(_exercise_chunked_body_limit())

async def _exercise_chunked_body_limit():
    # Exercise the ASGI middleware directly so content-length cannot mask the limit.
    messages=iter([
        {'type':'http.request','body':b'x'*40000,'more_body':True},
        {'type':'http.request','body':b'x'*30000,'more_body':False},
    ])
    sent=[]
    async def receive(): return next(messages)
    async def send(message): sent.append(message)
    async def downstream(scope,receive,send): raise AssertionError('Oversized body reached downstream')
    await app.BoundedApiBody(downstream)({'type':'http','path':'/api/telemetry','method':'POST','headers':[]},receive,send)
    assert sent[0]['status']==413
