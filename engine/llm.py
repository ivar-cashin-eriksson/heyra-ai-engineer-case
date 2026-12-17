"""The one place that talks to Claude, with every way a call can fail put in plain words.

Calls cost money. The API only makes them when a request asks for it with `use_llm`.
"""

from __future__ import annotations

import logging
import os

import anthropic

from engine.plan import PlanError

log = logging.getLogger("planner")

DEFAULT_MODEL = "claude-opus-5-5"
# The most one call can write, so no single call can get expensive.
MAX_OUTPUT_TOKENS = 4000


def make_client() -> anthropic.Anthropic:
    if not os.getenv("ANTHROPIC_API_KEY"):
        raise PlanError("There is no Anthropic API key. Add ANTHROPIC_API_KEY to .env and restart the API.")
    return anthropic.Anthropic(max_retries=1, timeout=90)


def ask(
    client: anthropic.Anthropic, system: str, messages: list[dict], schema: dict
) -> anthropic.types.Message:
    """One call that has to answer in the shape of `schema`."""
    try:
        response = client.messages.create(
            model=os.getenv("LLM_MODEL") or DEFAULT_MODEL,
            max_tokens=MAX_OUTPUT_TOKENS,
            system=system,
            messages=messages,
            output_config={"effort": "low", "format": {"type": "json_schema", "schema": schema}},
        )
    except anthropic.AuthenticationError as e:
        raise PlanError("The Anthropic API key is missing or wrong. Check ANTHROPIC_API_KEY in .env.") from e
    except anthropic.RateLimitError as e:
        raise PlanError("The LLM is busy right now. Try again in a minute.") from e
    except anthropic.APIStatusError as e:  # includes running out of credits
        raise PlanError(f"The LLM refused the request: {e.message}") from e
    except anthropic.APIConnectionError as e:
        raise PlanError("Couldn't reach the LLM. Check the internet connection.") from e
    log.info("LLM call: %s tokens in, %s out", response.usage.input_tokens, response.usage.output_tokens)
    if response.stop_reason == "refusal":
        raise PlanError("The LLM declined to answer. Try wording the wishes differently.")
    if response.stop_reason == "max_tokens":
        raise PlanError("The LLM ran out of room before it finished. Try shorter wishes.")
    return response


def text_of(response: anthropic.types.Message) -> str:
    return next((b.text for b in response.content if b.type == "text"), "")


def object_schema(properties: dict) -> dict:
    """A JSON schema where every property is required and nothing else is allowed."""
    return {
        "type": "object",
        "properties": properties,
        "required": list(properties),
        "additionalProperties": False,
    }
