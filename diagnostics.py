from fastapi import FastAPI
from pydantic import BaseModel, Field
from engine import Action, rank
app = FastAPI(title="OpsPilot advisory diagnostics")
class Metrics(BaseModel):
    latency: float = Field(ge=0, le=100000)
    errors: float = Field(ge=0, le=1)
@app.post("/recommend")
def recommend(metrics: Metrics):
    actions = rank([Action("inspect_latency", min(1, metrics.latency/1000), .6, .05, .1), Action("inspect_errors", min(1, metrics.errors/.1), .6, .05, .1)])
    return {"mode":"advisory", "actions":[a.name for a in actions]}

from adaptive import assess
class BaselineMetrics(Metrics):
    history: list[float] = Field(max_length=500)
@app.post("/assess")
def assess_metrics(metrics: BaselineMetrics):
    try:
        return assess(metrics.history, metrics.latency, metrics.errors)
    except ValueError:
        from fastapi import HTTPException
        raise HTTPException(status_code=422, detail="Invalid baseline")
