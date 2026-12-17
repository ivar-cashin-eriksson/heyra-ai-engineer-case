"""A short Claude call before the picking: can these wishes go together at all?

It only sees the wishes, so it's cheap, and it saves paying for a week that is bound to
break one of them. Whether our recipes can meet a wish is not its business.
"""

from __future__ import annotations

import logging

import anthropic
from pydantic import BaseModel, TypeAdapter, ValidationError

from engine.llm import ask, make_client, object_schema, text_of

log = logging.getLogger("planner")

SYSTEM = """You read a canteen's wishes for next week's lunch menu, before anyone plans it, and \
look for contradictions.

The canteen serves two dishes every day from Monday to Friday: one on the meat track, which always \
contains meat or fish, and one on the vegetarian track, which never does. Guests choose one.

A contradiction is when no menu at all could meet the wishes: two wishes rule each other out, or a \
wish goes against how the two tracks work, such as chicken in the vegetarian dish.

- Only report real contradictions. Wishes that are hard, unusual or vague are fine.
- Wishes for different days or different tracks usually go together. Fish on Friday fits on the \
meat track, for example.
- Don't judge whether the recipes or products for it exist. You can't see them.
- For each contradiction, quote the wishes involved in a few words, and ask the canteen one short \
question that would settle it.
- Return an empty list when the wishes can go together."""

CONFLICT = object_schema(
    {"wishes": {"type": "array", "items": {"type": "string"}}, "question": {"type": "string"}}
)
SCHEMA = object_schema({"contradictions": {"type": "array", "items": CONFLICT}})


class Conflict(BaseModel):
    """Wishes that can't be met together, and what to ask the canteen about them."""

    wishes: list[str]
    question: str


ANSWER = TypeAdapter(dict[str, list[Conflict]])


def find_conflicts(wishes: str, client: anthropic.Anthropic | None = None) -> list[Conflict]:
    prompt = f"<request>\n{wishes.strip()}\n</request>"
    response = ask(client or make_client(), SYSTEM, [{"role": "user", "content": prompt}], SCHEMA)
    try:
        return ANSWER.validate_json(text_of(response)).get("contradictions", [])
    except ValidationError:
        # Not worth stopping for: the finished week is checked against the wishes anyway.
        log.warning("Couldn't read the answer about contradicting wishes")
        return []
