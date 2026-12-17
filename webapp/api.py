"""Thin HTTP layer for the web app.

`POST /plan` returns a week from the engine, and `/images` serves the recipe photos
it points to. Everything about the plan itself lives in `engine/`.

The week is picked at random unless LLM_ENABLED=true in `.env`.

Run from the repo root:  uv run uvicorn webapp.api:app --port 8010 --reload
"""

from __future__ import annotations

import logging
import random

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from engine.build_library import RECIPES, ROOT, load_products
from engine.llm_pick import llm_enabled, pick_with_llm
from engine.plan import PlanError, WeekPlan, find_options, load_library, make_plan, pick_random

load_dotenv(ROOT / ".env")
logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Canteen menu planner")
app.mount("/images", StaticFiles(directory=RECIPES / "images"), name="images")


class PlanRequest(BaseModel):
    wishes: str = Field(default="", max_length=500)


@app.get("/health")
def health() -> dict:
    return {"ok": True, "recipes": len(load_library()), "llm_enabled": llm_enabled()}


@app.post("/plan")
def plan(request: PlanRequest | None = None) -> WeekPlan:
    wishes = request.wishes.strip() if request else ""
    products = load_products()
    try:
        options = find_options(load_library(), products)
        if llm_enabled():
            picks, reason = pick_with_llm(options, products, wishes)
            return make_plan(picks, products, source="llm", note=reason)
    except PlanError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    note = "The LLM is switched off, so your wishes were not used." if wishes else None
    return make_plan(pick_random(options, random.Random()), products, note=note)
