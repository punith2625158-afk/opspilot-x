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
