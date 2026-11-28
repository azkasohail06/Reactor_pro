"""FastAPI application: REST API plus the built React app."""
import threading
from contextlib import asynccontextmanager
from pathlib import Path
from typing import Literal

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import db, service

busy = threading.Semaphore(1)       # one heavy optimization at a time


class RunRequest(BaseModel):
    strategy: Literal["ucb", "ei", "greedy", "explore", "random"]
    iterations: int = Field(40, ge=1, le=60)
    noise: float = Field(1.0, ge=0, le=10)
    kappa: float = Field(2.0, ge=0, le=10)
    seed: int = Field(0, ge=0, le=9999)


class PredictRequest(BaseModel):
    x: list[float] = Field(min_length=4, max_length=4)


@asynccontextmanager
async def lifespan(_app):
    db.init()
    yield


app = FastAPI(title="Reactor Optimizer API", version="2.0", lifespan=lifespan)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])


@app.middleware("http")
async def json_only(request: Request, call_next):
    # stops other websites from silently posting to this local server
    kind = request.headers.get("content-type", "")
    if request.method == "POST" and not kind.startswith("application/json"):
        return JSONResponse({"detail": "JSON body required"}, status_code=415)
    return await call_next(request)


def find(run_id):
    run = db.get(run_id)
    if run is None:
        raise HTTPException(404, "run not found")
    return run


@app.get("/api/config")
def config():
    return service.CFG["bounds"]


@app.get("/api/model")
def model_report():
    return service.model_report()


@app.get("/api/runs")
def list_runs():
    return [service.summary(r) for r in db.recent()]


@app.get("/api/runs/{run_id}")
def get_run(run_id: int):
    return find(run_id)


@app.post("/api/runs", status_code=201)
def create_run(req: RunRequest):        # plain def: runs in a worker thread
    if not busy.acquire(blocking=False):
        raise HTTPException(429, "Another optimization is running")
    try:
        run = service.run_campaign(**req.model_dump())
    finally:
        busy.release()
    return {"id": db.save(run), **run}


@app.post("/api/runs/{run_id}/predict")
def predict(run_id: int, req: PredictRequest):
    try:
        return service.predict(find(run_id), req.x)
    except ValueError as err:
        raise HTTPException(422, str(err))


DIST = Path(__file__).parent.parent / "frontend" / "dist"
if DIST.exists():                       # must be mounted after the API routes
    app.mount("/", StaticFiles(directory=DIST, html=True), name="web")
