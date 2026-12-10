"""Internal Python scoring API; it cannot write incidents or execute actions."""
import os
import secrets
from typing import Annotated

from fastapi import Depends, FastAPI, Header, HTTPException
from pydantic import BaseModel, ConfigDict, Field

from ml.classifier import MAX_HISTORY, analyze

app = FastAPI(docs_url=None, redoc_url=None, openapi_url=None)


class Point(BaseModel):
    model_config = ConfigDict(extra="forbid")
    latency: Annotated[float, Field(ge=0, le=100000, allow_inf_nan=False)]
    errors: Annotated[float, Field(ge=0, le=1, allow_inf_nan=False)]

    def pair(self) -> tuple[float, float]:
        return (self.latency, self.errors)


class Request(BaseModel):
    model_config = ConfigDict(extra="forbid")
    current: Point
    history: Annotated[list[Point], Field(max_length=MAX_HISTORY)]


def token() -> str:
    value = os.environ.get("OPS_ANALYZER_TOKEN", "")
    if len(value) < 32:
        raise HTTPException(503, "Analyzer not configured")
    return value


def authorize(authorization: Annotated[str, Header()] = "") -> None:
    expected = ("Bearer " + token()).encode()
    if not secrets.compare_digest(expected, authorization.encode()):
        raise HTTPException(401, "Unauthorized")


@app.get("/ready")
def ready():
    token()
    return {"status": "ready"}


@app.post("/v1/analysis", dependencies=[Depends(authorize)])
def analysis(body: Request):
    return analyze(body.current.pair(), [sample.pair() for sample in body.history])
