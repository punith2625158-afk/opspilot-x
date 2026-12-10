from math import isfinite
from statistics import median

def assess(history, latency, errors):
    if not isfinite(latency) or not 0 <= latency <= 100000 or not isfinite(errors) or not 0 <= errors <= 1:
        raise ValueError("invalid metrics")
    if len(history)>500 or any(not isfinite(x) or not 0 <= x <= 100000 for x in history):
        raise ValueError("invalid baseline")
    critical = latency > 500 or errors > .05
    if len(history)<20:
        return {"incident":critical,"adaptive":False,"score":None,"reason":"cold_start"}
    center=median(history)
    mad=median(abs(x-center) for x in history)
    scale=max(1.4826*mad,10.0,center*.05)
    score=max(0.0,(latency-center)/scale)
    adaptive=score>=6 and latency-center>=30
    return {"incident":critical or adaptive,"adaptive":adaptive,"score":round(score,3),"reason":"baseline_deviation" if adaptive else "fixed_threshold" if critical else "normal"}
