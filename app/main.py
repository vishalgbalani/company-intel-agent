import json
import uuid
import os
import time
from collections import defaultdict
from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, StreamingResponse, JSONResponse

from app.models import CompanyRequest
from app.pipeline import run_pipeline

app = FastAPI(title="PM Market Intelligence Agent")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

RATE_LIMIT = 3
WINDOW = 86400  # 24 hours in seconds
# Maps IP -> list of request timestamps within the current window
_request_log: dict[str, list[float]] = defaultdict(list)


def _check_rate_limit(ip: str) -> bool:
    """Returns True if the request is allowed, False if limit exceeded."""
    now = time.time()
    cutoff = now - WINDOW
    timestamps = [t for t in _request_log[ip] if t > cutoff]
    _request_log[ip] = timestamps
    if len(timestamps) >= RATE_LIMIT:
        return False
    _request_log[ip].append(now)
    return True


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/briefing")
async def generate_briefing(request: CompanyRequest, http_request: Request):
    ip = http_request.headers.get("x-forwarded-for", http_request.client.host).split(",")[0].strip()
    if not _check_rate_limit(ip):
        return JSONResponse(
            status_code=429,
            content={"error": "Daily limit reached (3 briefings per day). This is a free demo — thanks for trying it!"},
        )

    session_id = str(uuid.uuid4())

    async def event_stream():
        yield f"data: {json.dumps({'session_id': session_id, 'stage': 'started', 'message': 'Starting research pipeline...'})}\n\n"

        async for event in run_pipeline(request.company_name, request.product_name):
            yield f"data: {json.dumps(event)}\n\n"

        yield "data: [DONE]\n\n"

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={
            "Cache-Control": "no-cache",
            "X-Accel-Buffering": "no",
            "Connection": "keep-alive",
        },
    )


@app.get("/", response_class=HTMLResponse)
async def index():
    with open("index.html") as f:
        return f.read()
