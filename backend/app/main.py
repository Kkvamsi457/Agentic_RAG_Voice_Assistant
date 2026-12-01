"""FastAPI application composition root.

Feature endpoints are registered from app.api.routes; business logic remains in
focused auth, chat, agent, ingestion, logging and voice modules.
"""
from contextlib import asynccontextmanager
import uuid

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from . import auth
from . import logging_service as app_logs
from .chat_service import initialize_chat_storage
from .agent import initialize_mcp, shutdown_mcp
from .api.router import api_router

@asynccontextmanager
async def lifespan(app: FastAPI):
    auth.seed_database()
    initialize_chat_storage()
    app_logs.initialize_logging()

    from seed_prompts import seed_prompts
    seed_prompts()
    await initialize_mcp()
    try:
        yield
    finally:
        await shutdown_mcp()


app = FastAPI(title="Atlas Agentic RAG Assistant", lifespan=lifespan)
app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.middleware("http")
async def attach_trace_id(request: Request, call_next):
    trace_id = request.headers.get("x-trace-id") or str(uuid.uuid4())
    request.state.trace_id = trace_id
    response = await call_next(request)
    response.headers["X-Trace-ID"] = trace_id
    return response


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception):
    trace_id = getattr(request.state, "trace_id", str(uuid.uuid4()))
    app_logs.log_error(
        "ERR.ATLAS.API.REQUEST.UNHANDLED_EXCEPTION",
        "Unhandled exception while processing request",
        request=request, trace_id=trace_id, exc=exc,
        source_name="exception_handler",
    )
    return JSONResponse(
        status_code=500,
        content={"detail": "An unexpected error occurred. Please try again.", "trace_id": trace_id},
        headers={"X-Trace-ID": trace_id},
    )
