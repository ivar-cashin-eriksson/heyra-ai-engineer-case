"""A last Claude call that checks the finished week against the canteen's wishes.

It is a separate call that isn't told how the dishes were picked, because the call that
picks a week tends to say it met every wish. It only flags; it never changes the week.
"""

from __future__ import annotations

import anthropic
from pydantic import TypeAdapter, ValidationError

from engine.llm import ask, make_client, object_schema, text_of
from engine.plan import DAYS, TRACKS, PlanError, WeekPlan, WishCheck

SYSTEM = """You check a canteen's weekly lunch menu against what the canteen asked for.

Split the request into its separate wishes and check each one against the menu. List a problem \
for every dish that breaks the wish.

- Read every ingredient. Bacon, ham and many sausages are pork, for example, even when the \
dish's name doesn't say so.
- Check the weekday when a wish names one.
- Every day has a meat dish and a vegetarian dish. A wish for something to be served, such as \
fish on Friday, is met when either of that day's dishes has it. The vegetarian dish never has to \
contain meat or fish.
- For a problem that isn't about a single dish, use "Whole week" as the day or "both" as the track.
- Leave the problems empty when no dish breaks the wish.
- The menu only tells you the products, calories, cost, and whether a dish contains gluten, nuts \
or dairy. Some wishes depend on more than that: halal and kosher depend on how the meat was \
slaughtered, for example, and other allergens or where a product comes from aren't listed. Never \
call such a wish met. Say in cannot_confirm, in one short sentence, what the chef has to check. \
Do this even if you also list problems. Otherwise leave cannot_confirm empty.
- The explanation is one short sentence for the chef, naming the ingredient or day that is wrong."""

PROBLEM = object_schema(
    {
        "day": {"type": "string", "enum": [*DAYS, "Whole week"]},
        "track": {"type": "string", "enum": [*TRACKS, "both"]},
        "explanation": {"type": "string"},
    }
)
WISH = object_schema(
    {
        "wish": {"type": "string"},
        "problems": {"type": "array", "items": PROBLEM},
        "cannot_confirm": {"type": "string"},
    }
)
SCHEMA = object_schema({"wishes": {"type": "array", "items": WISH}})
ANSWER = TypeAdapter(dict[str, list[WishCheck]])


def review_week(
    plan: WeekPlan, wishes: str, client: anthropic.Anthropic | None = None
) -> list[WishCheck]:
    """Each wish with the dishes that break it, and what the menu can't tell about it."""
    response = ask(
        client or make_client(),
        SYSTEM,
        [{"role": "user", "content": write_prompt(plan, wishes)}],
        SCHEMA,
    )
    try:
        checks = ANSWER.validate_json(text_of(response)).get("wishes")
    except ValidationError as e:
        raise PlanError("The LLM's answer was not in the agreed shape.") from e
    if not checks:
        raise PlanError("The LLM didn't find a wish to check.")
    return checks


def write_prompt(plan: WeekPlan, wishes: str) -> str:
    lines = ["<menu>"]
    for day in plan.days:
        for dish in (day.meat, day.veggie):
            lines += [
                f"{day.day}, {dish.track}: {dish.name} ({dish.category}, {dish.area or 'no set cuisine'})",
                f"  All ingredients: {', '.join(i.product_name for i in dish.ingredients)}",
                f"  Per portion: {dish.kcal} kcal, {dish.cost_eur:.2f} euro. "
                f"Allergens: {', '.join(dish.allergens) or 'none flagged'}",
            ]
    return "\n".join([*lines, "</menu>", "", "<request>", wishes.strip(), "</request>"])
