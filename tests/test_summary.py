"""The weekly summary handed to the chef."""

import random

import pytest
from fastapi.testclient import TestClient

from engine.build_library import load_products
from engine.plan import WishCheck, find_options, load_library, make_plan, pick_random
from engine.summary import summary_html
from webapp.api import app


@pytest.fixture
def plan():
    products = load_products()
    return make_plan(pick_random(find_options(load_library(), products), random.Random(3)), products)


def test_it_has_cost_allergens_and_calories_per_track(plan):
    html = summary_html(plan)
    for track in ("meat", "veggie"):
        dishes = [getattr(day, track) for day in plan.days]
        assert f"€{sum(d.cost_eur for d in dishes):.2f} total" in html
        assert f"from {min(d.kcal for d in dishes)} to {max(d.kcal for d in dishes)} kcal" in html
        assert f"{sum('dairy' in d.allergens for d in dishes)} of 5" in html


def test_broken_wishes_are_shown_and_text_is_escaped(plan):
    plan.wish_checks = [
        WishCheck(
            wish="No <b>pork</b>",
            problems=[{"day": "Monday", "track": "meat", "explanation": "Has bacon <script>"}],
        ),
        WishCheck(wish="Soup on Friday", problems=[]),
        WishCheck(wish="Halal", problems=[], cannot_confirm="Check the meat."),
    ]
    html = summary_html(plan)
    assert "No &lt;b&gt;pork&lt;/b&gt;: not met." in html
    assert "Monday, meat: Has bacon" in html
    assert "Soup on Friday: met" in html
    assert "Halal: can't confirm." in html
    assert "Halal: met" not in html
    assert "<script>" not in html


def test_the_api_takes_back_the_plan_it_sent():
    client = TestClient(app)
    response = client.post("/summary", json=client.post("/plan").json())
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/html")
    assert "Lunch menu, week of" in response.text
