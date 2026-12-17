"""Let Claude pick the week from the recipes that can be made.

One call per track, which only sees that track's recipes and answers with a recipe id
for each weekday. Code checks the ids and builds everything else, so the model can't
invent a dish, a product or a number.
"""

from __future__ import annotations

import logging
from concurrent.futures import ThreadPoolExecutor

import anthropic
from pydantic import TypeAdapter, ValidationError

from engine.llm import ask, make_client, object_schema, text_of
from engine.plan import DAYS, TRACKS, PlanError, make_dish

log = logging.getLogger("planner")

MAX_TRIES = 2  # per track

SYSTEM = """You plan one track of the weekly lunch menu for a university canteen.

Pick one dish for each weekday from the recipes you are given, and return its id for that day.

- Use only ids from the list, each at most once.
- Follow the canteen's wishes. When a wish names a day, the dish has to be on that day. Check \
every ingredient of a dish against the wishes, not just its name.
- The other track is planned separately. Skip a wish that these recipes can't meet, such as a \
fish dish on the veggie track.
- If wishes contradict each other, what people can't eat comes first: religion, allergies and diet.
- If you are shown your first week and what was wrong with it, fix those days. Keep the dishes \
nobody complained about, unless you need to swap days.
- Make the week varied: avoid the same main ingredient, carb or cuisine, above all on \
consecutive days."""

SCHEMA = object_schema({day: {"type": "integer"} for day in DAYS})
ANSWER = TypeAdapter(dict[str, int])


def pick_with_llm(
    options: dict[str, list[dict]],
    products: dict[int, dict],
    wishes: str = "",
    client: anthropic.Anthropic | None = None,
    complaints: dict[str, str] | None = None,
) -> dict[str, list[dict]]:
    """Five recipes for each track, Monday to Friday. With complaints, only for those tracks."""
    client = client or make_client()
    complaints = complaints or {}
    prompts = {
        track: write_prompt(track, options[track], products, wishes, complaints.get(track, ""))
        for track in complaints or TRACKS
    }
    with ThreadPoolExecutor() as pool:
        jobs = {t: pool.submit(pick_track, client, t, options[t], prompts[t]) for t in prompts}
    return {track: job.result() for track, job in jobs.items()}


def pick_track(
    client: anthropic.Anthropic, track: str, recipes: list[dict], prompt: str
) -> list[dict]:
    by_id = {r["id"]: r for r in recipes}
    messages = [{"role": "user", "content": prompt}]
    found: list[str] = []
    for _ in range(MAX_TRIES):
        response = ask(client, SYSTEM, messages, SCHEMA)
        try:
            week = ANSWER.validate_json(text_of(response))
            found = check_week(week, set(by_id))
        except ValidationError:
            found = ["the answer was not valid JSON in the agreed shape"]
        if not found:
            return [by_id[week[day]] for day in DAYS]
        log.warning("Rejected the model's %s week: %s", track, "; ".join(found))
        messages += [
            {"role": "assistant", "content": response.content},
            {"role": "user", "content": f"That week can't be used: {'; '.join(found)}. Fix it."},
        ]
    raise PlanError(
        f"The LLM didn't return a usable {track} week after {MAX_TRIES} tries: {'; '.join(found)}."
    )


def check_week(week: dict[str, int], allowed: set[int]) -> list[str]:
    """What is wrong with the picked ids, in words the model can act on."""
    found = [f"{day} has no dish" for day in DAYS if day not in week]
    ids = [week[day] for day in DAYS if day in week]
    if unknown := sorted({i for i in ids if i not in allowed}):
        found.append(f"{unknown} are not on the list of recipes")
    if repeated := sorted({i for i in ids if ids.count(i) > 1}):
        found.append(f"{repeated} appear more than once")
    return found


def write_prompt(
    track: str, recipes: list[dict], products: dict[int, dict], wishes: str, complaint: str = ""
) -> str:
    lines = [f"You are planning the {track} track.", "", "<recipes>"]
    for recipe in recipes:
        dish = make_dish(recipe, products)
        lines += [
            f"id {dish.recipe_id}: {dish.name} ({dish.category}, {dish.area or 'no set cuisine'})",
            f"  Description: {dish.description}",
            f"  All ingredients: {', '.join(i.product_name for i in dish.ingredients)}",
            f"  Per portion: {dish.kcal} kcal, {dish.cost_eur:.2f} euro. "
            f"Allergens: {', '.join(dish.allergens) or 'none flagged'}",
        ]
    lines += ["</recipes>", "", "<wishes>", wishes.strip() or "None this week.", "</wishes>"]
    if complaint:
        lines += ["", "<first_try>", complaint, "</first_try>"]
    return "\n".join(lines)
