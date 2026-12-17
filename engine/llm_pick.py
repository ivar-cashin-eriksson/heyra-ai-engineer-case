"""Let Claude pick the week from the recipes that can be made.

It sees a short line per recipe and returns ten recipe ids. Code checks the ids and
builds everything else, so the model can't invent a dish, a product or a number.

Calls cost money, so they are off unless LLM_ENABLED=true (see .env.example).
"""

from __future__ import annotations

import logging
import os

import anthropic
from pydantic import BaseModel, ValidationError

from engine.plan import DAYS, TRACKS, PlanError, make_dish

log = logging.getLogger("planner")

DEFAULT_MODEL = "claude-opus-5-5"
# The most one click can spend: this many calls, each writing at most this much.
MAX_CALLS = 2
MAX_OUTPUT_TOKENS = 4000

SYSTEM = f"""You plan the weekly lunch menu for a university canteen.

Pick {len(DAYS)} meat dishes and {len(DAYS)} veggie dishes, in order from Monday to Friday, \
from the recipes you are given. Return their ids.

- Use only ids from the list, each at most once, and only on the track it is listed under.
- Make the week varied. Within a track, avoid dishes that would feel alike: the same main \
ingredient, the same carb or the same cuisine, above all on consecutive days.
- Follow the canteen's wishes where the recipes allow it. If a wish can't be met, say so in \
the reason.
- The reason is one or two plain sentences for the chef about why this week works."""

IDS = {"type": "array", "items": {"type": "integer"}}
SCHEMA = {
    "type": "object",
    "properties": {"meat": IDS, "veggie": IDS, "reason": {"type": "string"}},
    "required": ["meat", "veggie", "reason"],
    "additionalProperties": False,
}


class WeekPick(BaseModel):
    meat: list[int]
    veggie: list[int]
    reason: str


def llm_enabled() -> bool:
    return os.getenv("LLM_ENABLED", "false").strip().lower() == "true"


def pick_with_llm(
    options: dict[str, list[dict]],
    products: dict[int, dict],
    wishes: str = "",
    client: anthropic.Anthropic | None = None,
) -> tuple[dict[str, list[dict]], str]:
    """The picked recipes per track, and the model's reason for them."""
    if client is None:
        if not llm_enabled():
            raise PlanError("The LLM is switched off. Set LLM_ENABLED=true in .env to use it.")
        client = anthropic.Anthropic(max_retries=1, timeout=90)

    messages = [{"role": "user", "content": write_prompt(options, products, wishes)}]
    found: list[str] = []
    for _ in range(MAX_CALLS):
        response = ask(client, messages)
        text = next((b.text for b in response.content if b.type == "text"), "")
        try:
            pick = WeekPick.model_validate_json(text)
            found = check_pick(pick, options)
        except ValidationError:
            found = ["the answer was not valid JSON in the agreed shape"]
        if not found:
            by_id = {r["id"]: r for track in TRACKS for r in options[track]}
            return {t: [by_id[i] for i in getattr(pick, t)] for t in TRACKS}, pick.reason
        log.warning("Rejected the model's week: %s", "; ".join(found))
        messages += [
            {"role": "assistant", "content": response.content},
            {"role": "user", "content": f"That week can't be used: {'; '.join(found)}. Fix it."},
        ]
    raise PlanError(f"The LLM didn't return a usable week after {MAX_CALLS} tries: {'; '.join(found)}.")


def check_pick(pick: WeekPick, options: dict[str, list[dict]]) -> list[str]:
    """What is wrong with the picked ids, in words the model can act on."""
    found = []
    for track in TRACKS:
        ids = getattr(pick, track)
        allowed = {r["id"] for r in options[track]}
        if len(ids) != len(DAYS):
            found.append(f"the {track} track has {len(ids)} dishes instead of {len(DAYS)}")
        if unknown := [i for i in ids if i not in allowed]:
            found.append(f"{unknown} are not recipes on the {track} list")
        if repeated := sorted({i for i in ids if ids.count(i) > 1}):
            found.append(f"{repeated} appear more than once on the {track} track")
    return found


def write_prompt(options: dict[str, list[dict]], products: dict[int, dict], wishes: str) -> str:
    parts = ["id | dish | cuisine | main products | kcal | cost in euro | allergens"]
    for track in TRACKS:
        parts.append(f"\n<{track}_recipes>")
        for recipe in options[track]:
            dish = make_dish(recipe, products)
            parts.append(
                f"{recipe['id']} | {dish.name} | {dish.area or '-'} | {dish.description} | "
                f"{dish.kcal} | {dish.cost_eur:.2f} | {', '.join(dish.allergens) or '-'}"
            )
        parts.append(f"</{track}_recipes>")
    parts.append(f"\n<wishes>\n{wishes.strip() or 'None this week.'}\n</wishes>")
    return "\n".join(parts)


def ask(client: anthropic.Anthropic, messages: list[dict]) -> anthropic.types.Message:
    try:
        response = client.messages.create(
            model=os.getenv("LLM_MODEL") or DEFAULT_MODEL,
            max_tokens=MAX_OUTPUT_TOKENS,
            system=SYSTEM,
            messages=messages,
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": SCHEMA}},
        )
    except anthropic.AuthenticationError as e:
        raise PlanError("The Anthropic API key is missing or wrong. Check ANTHROPIC_API_KEY in .env.") from e
    except anthropic.RateLimitError as e:
        raise PlanError("The LLM is busy right now. Try again in a minute.") from e
    except anthropic.APIStatusError as e:  # includes running out of credits
        raise PlanError(f"The LLM refused the request: {e.message}") from e
    except anthropic.APIConnectionError as e:
        raise PlanError("Couldn't reach the LLM. Check the internet connection.") from e
    usage = response.usage
    log.info("LLM call: %s tokens in, %s out", usage.input_tokens, usage.output_tokens)
    if response.stop_reason == "refusal":
        raise PlanError("The LLM declined to plan this week. Try wording the wishes differently.")
    if response.stop_reason == "max_tokens":
        raise PlanError("The LLM ran out of room before it finished the week. Try shorter wishes.")
    return response
