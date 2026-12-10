from dataclasses import dataclass
from math import isfinite
from threading import Lock
@dataclass(frozen=True)
class Action:
    name:str
    evidence:float
    benefit:float
    risk:float
    cost:float
    simulated:bool=True
    def __post_init__(self):
        if not all(isfinite(x) and 0<=x<=1 for x in (self.evidence,self.benefit,self.risk,self.cost)): raise ValueError('invalid score')
ALLOW={'clear_cache','restart_replica','scale_workers','rollback_deployment'}
def rank(actions,risk=.6,cost=.3):
    if not all(isfinite(x) and 0<=x<=1 for x in (risk,cost)): raise ValueError('invalid weight')
    return sorted(actions,key=lambda a:(-(.5*a.evidence+.5*a.benefit-risk*a.risk-cost*a.cost),a.name))
def detect(latencies,errors):
    if not latencies or any(not isfinite(x) or x<0 for x in latencies) or not isfinite(errors) or not 0<=errors<=1: raise ValueError('invalid telemetry')
    return sum(latencies)/len(latencies)>500 or errors>.05
class Controller:
    def __init__(self): self.seen=set(); self.audit=[]; self.lock=Lock()
    def execute(self,a,key,role='viewer',mode='approval',approved=False,threshold=.9,healthy_after=True):
        with self.lock:
            reason='executed_simulated'
            if not key or role!='operator' or mode not in ('approval','auto') or a.name not in ALLOW: reason='denied'
            elif not isfinite(threshold) or not .7<=threshold<=1 or a.evidence<threshold or not a.simulated: reason='denied'
            elif key in self.seen: reason='duplicate'
            elif (mode=='approval' or a.risk>.2) and not approved: reason='approval_required'
            else:
                self.seen.add(key)
                if not healthy_after: reason='rollback_simulated'
            self.audit.append((key,a.name,reason)); return reason
