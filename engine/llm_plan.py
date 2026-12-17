"""Plan a week with Claude: pick, check against the wishes, and try once more if one is broken."""

from __future__ import annotations

import logging

import anthropic

from engine.llm import make_client
from engine.llm_pick import pick_with_llm
from engine.llm_review import review_week
from engine.plan import TRACKS, PlanError, WeekPlan, make_plan

log = logging.getLogger("planner")


def plan_with_llm(
    options: dict[str, list[dict]],
    products: dict[int, dict],
    wishes: str = "",
    client: anthropic.Anthropic | None = None,
) -> WeekPlan:
    client = client or make_client()
    picks = pick_with_llm(options, products, wishes, client)
    first = make_plan(picks, products, source="llm")
    if not wishes:
        return first
    # From here on there is a week to return, so a failed call costs that step, not the week.
    try:
        first.wish_checks = review_week(first, wishes, client)
    except PlanError as e:
        first.note = f"This week was not checked against your wishes. {e}"
        return first
    if not broken_wishes(first):
        return first

    try:
        picks |= pick_with_llm(options, products, wishes, client, complaints(first))
        second = make_plan(picks, products, source="llm")
        second.wish_checks = review_week(second, wishes, client)
    except PlanError as e:
        log.warning("The second try failed: %s", e)
        first.note = "Claude tried to fix the broken wishes, but the second try failed."
        return first
    if len(broken_wishes(second)) < len(broken_wishes(first)):
        second.note = f"Planned twice. The first week broke: {'; '.join(broken_wishes(first))}."
        return second
    first.note = "Claude tried once more to fix the broken wishes, but that week was no better."
    return first


def broken_wishes(week: WeekPlan) -> list[str]:
    return [check.wish for check in week.wish_checks or [] if check.problems]


def complaints(week: WeekPlan) -> dict[str, str]:
    """For each track with a problem: the week as it was, and what was wrong with it."""
    found = {}
    for track in TRACKS:
        problems = [
            f"- {check.wish}. {p.day}: {p.explanation}"
            for check in week.wish_checks or []
            for p in check.problems
            if p.track in (track, "both")
        ]
        if problems:
            dishes = [(day.day, getattr(day, track)) for day in week.days]
            found[track] = "\n".join(
                ["Your first week:"]
                + [f"- {day}: id {dish.recipe_id}, {dish.name}" for day, dish in dishes]
                + ["What was wrong with it:", *problems]
            )
    return found
