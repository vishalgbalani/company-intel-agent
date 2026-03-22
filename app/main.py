import json
import uuid
import os
from dotenv import load_dotenv

load_dotenv()

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, StreamingResponse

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


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/briefing")
async def generate_briefing(request: CompanyRequest):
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
