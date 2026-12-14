"""Local React dashboard and streaming LangGraph bridge. Run with python web.py."""

import json
import os
import secrets
from pathlib import Path
from threading import BoundedSemaphore, Lock
from time import monotonic
from typing import Literal

import uvicorn
from pydantic import BaseModel, ConfigDict, Field, ValidationError
from starlette.applications import Starlette
from starlette.middleware.trustedhost import TrustedHostMiddleware
from starlette.responses import JSONResponse, StreamingResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

from talentscout.graph import build_graph, config, initial, resume
from talentscout.providers import Demo, Live, Settings
from talentscout.report import markdown

os.environ["LANGSMITH_TRACING"] = "false"
os.environ["LANGCHAIN_TRACING_V2"] = "false"
DIST = Path(__file__).parent / "frontend" / "dist"
paused = {}
lock = Lock()
slots = BoundedSemaphore(4)


class Start(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)
    query: str = Field(min_length=1, max_length=800)
    mode: Literal["demo", "live"]
    target: Literal[30, 100, 250] = 30
    approve: bool = False


class Continue(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True, str_strip_whitespace=True)
    token: str = Field(min_length=32, max_length=80)
    answer: str | bool = Field()


def prune():
    for key, (when, *_) in list(paused.items()):
        if monotonic() - when > 1800:
            del paused[key]


def line(**packet):
    return json.dumps(packet, ensure_ascii=False) + "\n"


def stream(spec):
    if not slots.acquire(blocking=False):
        yield line(error="Research queue full. Please try again shortly.")
        return
    try:
        if isinstance(spec, Start):
            try:
                provider = Demo() if spec.mode == "demo" else Live(Settings())
            except Exception:
                yield line(
                    error="Live mode needs valid Gemini and Adzuna settings. Check the .env file beside web.py."
                )
                return
            graph = build_graph(provider, 30 if provider.demo else spec.target)
            cfg = config()
            command = initial(spec.query, spec.approve)
        else:
            with lock:
                prune()
                record = paused.pop(spec.token, None)
            if not record:
                yield line(
                    error="This pause expired or has already resumed. Start a new run."
                )
                return
            _, graph, cfg, kind = record
            if (kind == "approve") != isinstance(spec.answer, bool):
                yield line(error="Invalid response type. Please restart the run.")
                return
            command = resume(spec.answer)
        for event in graph.stream(command, cfg, stream_mode="custom"):
            yield line(event=event)
        snap = graph.get_state(cfg)
        state = snap.values
        result = {
            key: state.get(key)
            for key in (
                "raw",
                "request",
                "history",
                "plan",
                "counts",
                "searches",
                "warnings",
                "events",
                "brief",
                "status",
                "as_of",
            )
        }
        if snap.interrupts:
            pause = snap.interrupts[0].value
            token = secrets.token_urlsafe(32)
            with lock:
                prune()
                if len(paused) >= 32:
                    paused.pop(next(iter(paused)))
                paused[token] = (monotonic(), graph, cfg, pause["kind"])
            result.update(pause=pause, token=token)
        if result["brief"]:
            result["markdown"] = markdown(result["brief"])
        yield line(result=result)
    except Exception:
        yield line(
            error="Research stopped. Check the provider configuration and try again."
        )
    finally:
        slots.release()


async def research(request):
    origin = request.headers.get("origin")
    if origin and origin != f"{request.url.scheme}://{request.headers['host']}":
        return JSONResponse({"error": "Invalid origin."}, 403)
    if request.headers.get("content-type", "").split(";")[0] != "application/json":
        return JSONResponse({"error": "Expected JSON."}, 415)
    try:
        body = bytearray()
        async for chunk in request.stream():
            body.extend(chunk)
            if len(body) > 8192:
                return JSONResponse({"error": "Request too large."}, 413)
        spec = (
            Continue if request.url.path.endswith("resume") else Start
        ).model_validate_json(body)
        if (
            isinstance(spec, Continue)
            and isinstance(spec.answer, str)
            and not 1 <= len(spec.answer) <= 500
        ):
            raise ValueError()
    except (ValidationError, ValueError):
        return JSONResponse({"error": "Check your request or answer."}, 422)
    return StreamingResponse(
        stream(spec),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-store", "X-Content-Type-Options": "nosniff"},
    )


app = Starlette(
    routes=[
        Route("/api/start", research, methods=["POST"]),
        Route("/api/resume", research, methods=["POST"]),
        Mount("/", app=StaticFiles(directory=DIST, html=True)),
    ]
)
app.add_middleware(TrustedHostMiddleware, allowed_hosts=["localhost", "127.0.0.1"])

if __name__ == "__main__":
    uvicorn.run(app, host="127.0.0.1", port=8000, access_log=False)
