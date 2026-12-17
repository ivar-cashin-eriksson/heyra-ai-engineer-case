"""Thin HTTP layer for the web app.

`POST /plan` returns a week from the engine, and `/images` serves the recipe photos
it points to. Everything about the plan itself lives in `engine/`.

Run from the repo root:  uv run uvicorn webapp.api:app --port 8010 --reload
"""

from __future__ import annotations

import random

from fastapi import FastAPI, HTTPException
from fastapi.staticfiles import StaticFiles

from engine.build_library import RECIPES, load_products
from engine.plan import PlanError, WeekPlan, load_library, make_plan, pick_random

app = FastAPI(title="Canteen menu planner")
app.mount("/images", StaticFiles(directory=RECIPES / "images"), name="images")


@app.get("/health")
def health() -> dict:
    return {"ok": True, "recipes": len(load_library())}


@app.post("/plan")
def plan() -> WeekPlan:
    products = load_products()
    try:
        picks = pick_random(load_library(), products, random.Random())
    except PlanError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    return make_plan(picks, products)
