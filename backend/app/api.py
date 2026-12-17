"""HTTP API used by the dashboard frontend."""
from __future__ import annotations

import io
import logging
import os
from typing import Any

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from .analysis import analyze, parse_now
from .drafts import detect_language, generate

log = logging.getLogger(__name__)

app = FastAPI(title="Bazarcheh Support Triage", version="0.3.0")

# The dashboard calls the API on its own origin (nginx and the Vite dev server
# proxy /api), so no CORS is needed. Allowing "*" let any web page spend the
# LLM quota through /api/draft. Set CORS_ORIGINS to allow specific origins.
_cors = [o.strip() for o in os.environ.get("CORS_ORIGINS", "").split(",") if o.strip()]
if _cors:
    app.add_middleware(CORSMiddleware, allow_origins=_cors, allow_methods=["GET", "POST"],
                       allow_headers=["Content-Type"])


@app.get("/api/health")
def health() -> dict[str, str]:
    return {"status": "ok"}


# Plain `def`: FastAPI runs it in a worker thread, so a slow LLM call does not
# block the event loop (and /api/draft) for everyone else.
@app.post("/api/analyze")
def analyze_upload(
    file: UploadFile = File(...),
    now: str | None = Query(default=None, description="ISO-8601 UTC timestamp"),
) -> dict[str, Any]:
    content = file.file.read()
    if not content:
        raise HTTPException(status_code=400, detail="uploaded file is empty")
    try:
        reference_time = parse_now(now)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=f"invalid 'now': {exc}") from exc
    try:
        return analyze(io.BytesIO(content), now=reference_time, include_details=True)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


class DraftRequest(BaseModel):
    message_id: str = Field(min_length=1, max_length=64)
    customer_id: str | None = Field(default=None, max_length=64)
    subject: str = Field(default="", max_length=500)
    body: str = Field(default="", max_length=10_000)


@app.post("/api/draft")
def draft_reply(req: DraftRequest) -> dict[str, Any]:
    """AI draft for one message, made on demand. Always 200: problems come back as
    ``blocked: true`` with ``warnings`` (the QA contract)."""
    try:
        return generate(req.message_id, req.subject, req.body)
    except Exception:  # never a 500 for Sara: the reply is just not available
        log.exception("draft generation failed for %s", req.message_id)
        return {
            "message_id": req.message_id,
            "draft": "",
            "language": detect_language(req.subject, req.body),
            "blocked": True,
            "warnings": ["Something went wrong while drafting. Write the reply by hand."],
        }
