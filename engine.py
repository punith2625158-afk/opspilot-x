from dataclasses import dataclass
from math import isfinite
@dataclass(frozen=True)
class Action:
    name: str
    evidence: float
    benefit: float
    risk: float
    cost: float
    def __post_init__(self):
        if not all(isfinite(x) and 0 <= x <= 1 for x in (self.evidence,self.benefit,self.risk,self.cost)):
            raise ValueError("invalid score")
def rank(actions,risk=.6,cost=.3):
    if not all(isfinite(x) and 0 <= x <= 1 for x in (risk,cost)):
        raise ValueError("invalid weight")
    return sorted(actions,key=lambda a:(-(.5*a.evidence+.5*a.benefit-risk*a.risk-cost*a.cost),a.name))
def detect(latencies,errors):
    if not latencies or any(not isfinite(x) or x<0 for x in latencies) or not isfinite(errors) or not 0<=errors<=1:
        raise ValueError("invalid telemetry")
    return sum(latencies)/len(latencies)>500 or errors>.05
