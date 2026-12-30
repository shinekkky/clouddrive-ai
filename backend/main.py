"""CloudDrive AI backend entrypoint.

Run locally:
    uvicorn backend.main:app --reload --port 8000
"""

from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.api.router import api_router
from backend.core.config import settings
from backend.core.database import init_db
from backend.core.status import FeatureNotImplemented


@asynccontextmanager
async def lifespan(app: FastAPI):
    init_db()
    yield


app = FastAPI(
    title="CloudDrive AI API",
    description="Personal cloud AI search & file management — Round 1 skeleton.",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(FeatureNotImplemented)
async def feature_not_implemented_handler(request: Request, exc: FeatureNotImplemented) -> JSONResponse:
    return JSONResponse(
        status_code=501,
        content={"feature": exc.feature, "detail": exc.detail, "status": "not_implemented"},
    )


app.include_router(api_router)
