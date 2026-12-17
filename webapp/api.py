"""Thin HTTP layer for the web app.

AI-generated glue (see webapp/README.md). For now `POST /plan` returns the next sample week from `fixtures/weeks/`
after a short pause, so the page has a loading state and each click shows a
different week. When the planning engine exists, this endpoint calls it instead
and the page needs no change.

Run from the repo root:  uv run uvicorn webapp.api:app --port 8010 --reload
"""

from __future__ import annotations

import asyncio
import itertools
import json
from pathlib import Path

from fastapi import FastAPI

WEEKS = sorted((Path(__file__).resolve().parent.parent / "fixtures" / "weeks").glob("*.json"))
_next_week = itertools.cycle(WEEKS)

app = FastAPI(title="Canteen menu planner")


@app.get("/health")
def health() -> dict:
    return {"ok": True, "sample_weeks": len(WEEKS)}


@app.post("/plan")
async def plan() -> dict:
    await asyncio.sleep(1.2)  # stand-in for the engine's run time
    return json.loads(next(_next_week).read_text(encoding="utf-8"))
