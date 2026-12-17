"""Thin HTTP layer for the web app.

VIBED: for now `POST /plan` returns the fixture week (`fixtures/week_plan.json`)
after a short pause, so the page has a loading state to show. When the planning
engine exists, this endpoint calls it instead and the page needs no change.

Run from the repo root:  uv run uvicorn vibed.api:app --port 8010 --reload
"""

from __future__ import annotations

import asyncio
import json
from pathlib import Path

from fastapi import FastAPI

FIXTURE = Path(__file__).resolve().parent.parent / "fixtures" / "week_plan.json"

app = FastAPI(title="Canteen menu planner")


@app.get("/health")
def health() -> dict:
    return {"ok": True}


@app.post("/plan")
async def plan() -> dict:
    await asyncio.sleep(1.2)  # stand-in for the engine's run time
    return json.loads(FIXTURE.read_text(encoding="utf-8"))
