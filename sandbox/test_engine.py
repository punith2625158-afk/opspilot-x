import pytest
from engine import *
from concurrent.futures import ThreadPoolExecutor
@pytest.mark.parametrize('lat,err,expected',[([100,200],0,False),([501],0,True),([100],.06,True),([500],.05,False)])
def test_detect(lat,err,expected): assert detect(lat,err)==expected
@pytest.mark.parametrize('lat,err',[([],0),([-1],0),([float('nan')],0),([1],-1),([1],2),([1],float('nan'))])
def test_invalid_telemetry(lat,err):
    with pytest.raises(ValueError): detect(lat,err)
@pytest.mark.parametrize('v',[-1,2,float('nan'),float('inf')])
def test_invalid_score(v):
    with pytest.raises(ValueError): Action('clear_cache',v,.8,.1,.1)
@pytest.mark.parametrize('risk',[0,.3,.6,1])
@pytest.mark.parametrize('cost',[0,.3,.6,1])
def test_rank(risk,cost):
    a=Action('clear_cache',.95,.9,.1,.1); b=Action('restart_replica',.8,.7,.4,.5)
    assert rank([b,a],risk,cost)==[a,b]
@pytest.mark.parametrize('kwargs,expected',[({},'approval_required'),({'approved':True},'executed_simulated'),({'role':'viewer','approved':True},'denied'),({'mode':'observe','approved':True},'denied'),({'mode':'auto'},'executed_simulated'),({'threshold':.99,'approved':True},'denied'),({'approved':True,'healthy_after':False},'rollback_simulated')])
def test_policy(kwargs,expected):
    assert Controller().execute(Action('clear_cache',.95,.8,.1,.1),'x',**({'role':'operator'}|kwargs))==expected
@pytest.mark.parametrize('name,risk,simulated,expected',[('shell',.1,True,'denied'),('restart_replica',.5,True,'approval_required'),('clear_cache',.1,False,'denied')])
def test_safety(name,risk,simulated,expected): assert Controller().execute(Action(name,.95,.8,risk,.1,simulated),'x',role='operator',mode='auto')==expected
def test_concurrency():
    c=Controller(); a=Action('clear_cache',.95,.8,.1,.1)
    with ThreadPoolExecutor(max_workers=8) as pool: results=list(pool.map(lambda _:c.execute(a,'same',role='operator',mode='auto'),range(100)))
    assert results.count('executed_simulated')==1 and results.count('duplicate')==99 and len(c.audit)==100
