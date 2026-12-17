"""Thin HTTP layer for the web app.

`POST /plan` returns a week from the engine, `POST /summary` turns that week into a page
for the chef, and `/images` serves the recipe photos. Everything about the plan itself lives in `engine/`.

The week is picked at random unless the request sets `use_llm`, because LLM calls cost money.

Run from the repo root:  uv run uvicorn webapp.api:app --port 8010 --reload
"""

from __future__ import annotations

import logging
import random

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.responses import HTMLResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from engine.build_library import RECIPES, ROOT, load_products
from engine.llm_pick import pick_with_llm
from engine.llm_review import review_week
from engine.llm_wishes import find_conflicts
from engine.plan import PlanError, WeekPlan, find_options, load_library, make_plan, pick_random
from engine.summary import summary_html

load_dotenv(ROOT / ".env")
logging.basicConfig(level=logging.INFO)

app = FastAPI(title="Canteen menu planner")
app.mount("/images", StaticFiles(directory=RECIPES / "images"), name="images")


class PlanRequest(BaseModel):
    use_llm: bool = False
    wishes: str = Field(default="", max_length=500)
    plan_anyway: bool = False  # even if the wishes contradict each other


@app.get("/health")
def health() -> dict:
    return {"ok": True, "recipes": len(load_library())}


@app.post("/plan")
def plan(request: PlanRequest = PlanRequest()) -> WeekPlan:
    wishes = request.wishes.strip()
    products = load_products()
    try:
        options = find_options(load_library(), products)
        if request.use_llm:
            if wishes and not request.plan_anyway and (conflicts := find_conflicts(wishes)):
                raise HTTPException(status_code=409, detail=[c.model_dump() for c in conflicts])
            week = make_plan(pick_with_llm(options, products, wishes), products, source="llm")
            return check_wishes(week, wishes) if wishes else week
    except PlanError as e:
        raise HTTPException(status_code=422, detail=str(e)) from e
    note = "The week was picked at random, so your wishes were not used." if wishes else None
    return make_plan(pick_random(options, random.Random()), products, note=note)


def check_wishes(week: WeekPlan, wishes: str) -> WeekPlan:
    """The picks are already paid for, so a failed check costs the check, not the week."""
    try:
        return week.model_copy(update={"wish_checks": review_week(week, wishes)})
    except PlanError as e:
        return week.model_copy(update={"note": f"This week was not checked against your wishes. {e}"})


@app.post("/summary", response_class=HTMLResponse)
def summary(week: WeekPlan) -> str:
    return summary_html(week)
