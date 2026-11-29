import json
import logging
import os
from collections import deque
from contextlib import closing
from math import ceil
from threading import Lock
from time import monotonic

from fastapi import FastAPI, HTTPException
from fastapi.encoders import jsonable_encoder
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse

from backend.models.script_input import ScriptInput
from backend.workflows.graph import build_workflow


logger = logging.getLogger(__name__)
WORKFLOW_STAGES = {"analyzer", "improver", "evaluation"}

ANALYSIS_REQUESTS_PER_MINUTE = int(os.getenv("ANALYSIS_REQUESTS_PER_MINUTE", "2"))
if ANALYSIS_REQUESTS_PER_MINUTE < 1:
    raise ValueError("ANALYSIS_REQUESTS_PER_MINUTE must be a positive integer.")

analysis_requests: deque[float] = deque()
analysis_requests_lock = Lock()

app = FastAPI(
    title="CreatorVoice AI",
    description="AI-powered script analysis and improvement API",
    version="1.0.0"
)

cors_allowed_origins = [
    origin.strip()
    for origin in os.getenv("CORS_ALLOWED_ORIGINS", "http://localhost:5173").split(",")
    if origin.strip()
]
if "*" in cors_allowed_origins:
    raise ValueError("CORS_ALLOWED_ORIGINS must list explicit origins.")

app.add_middleware(
    CORSMiddleware,
    allow_origins=cors_allowed_origins,
    allow_credentials=False,
    allow_methods=["GET", "POST"],
    allow_headers=["Content-Type"],
    expose_headers=["Retry-After"],
)

workflow = build_workflow()


def check_analysis_rate_limit():
    with analysis_requests_lock:
        now = monotonic()
        while analysis_requests and now - analysis_requests[0] >= 60:
            analysis_requests.popleft()

        if len(analysis_requests) >= ANALYSIS_REQUESTS_PER_MINUTE:
            retry_after = max(1, ceil(60 - (now - analysis_requests[0])))
            raise HTTPException(
                status_code=429,
                detail="The analysis service is busy. Please try again shortly.",
                headers={"Retry-After": str(retry_after)},
            )

        analysis_requests.append(now)


@app.get("/health")
def health_check():
    return {"status": "ok"}


@app.post("/api/analyze")
def analyze_script(script: ScriptInput):
    check_analysis_rate_limit()

    initial_state = {
        "script_input": script,
        "workflow_status": "running"
    }

    result = workflow.invoke(initial_state)

    return result


def encode_event(event: dict) -> str:
    return json.dumps(event, ensure_ascii=False) + "\n"


def stream_analysis_events(script: ScriptInput):
    final_state = None

    try:
        with closing(workflow.stream(
            {"script_input": script, "workflow_status": "running"},
            stream_mode=["tasks", "updates", "values"],
            version="v2",
        )) as events:
            for event in events:
                mode, data = event["type"], event["data"]

                if mode == "values":
                    final_state = data
                elif mode == "tasks" and data.get("name") in WORKFLOW_STAGES:
                    stage = data["name"]
                    if "triggers" in data:
                        yield encode_event({"type": "stage", "stage": stage, "status": "started"})
                    elif data.get("error"):
                        yield encode_event({"type": "stage", "stage": stage, "status": "failed"})
                elif mode == "updates":
                    for stage, update in data.items():
                        if stage not in WORKFLOW_STAGES or not isinstance(update, dict):
                            continue
                        # Handled node failures return an update instead of raising a task error.
                        failed = update.get("error") or update.get("workflow_status") in {"partial", "failed"}
                        yield encode_event({
                            "type": "stage",
                            "stage": stage,
                            "status": "failed" if failed else "completed",
                        })

        if final_state is None or final_state.get("workflow_status") not in {"complete", "partial", "failed"}:
            raise RuntimeError("Workflow ended without a terminal state.")
        yield encode_event({"type": "result", "result": jsonable_encoder(final_state)})
    except Exception as error:
        # Headers are already sent. Keep unexpected failures out of the client payload.
        logger.error("Analysis stream failed (%s)", type(error).__name__)
        yield encode_event({"type": "error", "code": "stream_failed"})


@app.post("/api/analyze/stream")
def analyze_script_stream(script: ScriptInput):
    check_analysis_rate_limit()
    return StreamingResponse(
        stream_analysis_events(script),
        media_type="application/x-ndjson",
        headers={"Cache-Control": "no-cache, no-transform", "X-Accel-Buffering": "no"},
    )
