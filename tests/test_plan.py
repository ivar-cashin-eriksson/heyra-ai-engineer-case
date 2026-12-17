"""Checks on the week the engine returns, and on what the API hands the web app."""

import random
from datetime import date

import pytest
from fastapi.testclient import TestClient

from engine.build_library import load_products
from engine.plan import DAYS, PlanError, find_options, load_library, make_plan, pick_random
from webapp.api import app


@pytest.fixture(scope="module")
def products():
    return load_products()


@pytest.fixture(scope="module")
def plan(products):
    return make_plan(pick_random(find_options(load_library(), products), random.Random(1)), products)


def dishes(plan):
    return [dish for day in plan.days for dish in (day.meat, day.veggie)]


def test_a_week_has_ten_different_recipes(plan):
    assert [day.day for day in plan.days] == DAYS
    assert len({dish.recipe_id for dish in dishes(plan)}) == 10


def test_tracks_are_respected(plan):
    for day in plan.days:
        assert any(i.dietary_class == "meat" and i.role == "protein" for i in day.meat.ingredients)
        assert all(i.dietary_class != "meat" for i in day.veggie.ingredients)


def test_dish_figures_come_from_the_catalogue(plan, products):
    for dish in dishes(plan):
        rows = [(i, products[i.product_id]) for i in dish.ingredients]
        cost = sum(i.grams * float(p["cost_per_100g_eur"]) / 100 for i, p in rows)
        kcal = sum(i.grams * float(p["energy_kcal_per_100g"]) / 100 for i, p in rows)
        assert dish.cost_eur == pytest.approx(cost, abs=0.01)
        assert dish.kcal == pytest.approx(kcal, abs=1)
        for allergen in ("gluten", "nuts", "dairy"):
            flagged = any(p[f"allergen_{allergen}"] for _, p in rows)
            assert (allergen in dish.allergens) == flagged


def test_amounts_are_whole_grams_unless_tiny(plan):
    grams = [i.grams for dish in dishes(plan) for i in dish.ingredients]
    assert all(g == round(g) for g in grams if g >= 10)
    assert all(g > 0 for g in grams)


def test_same_seed_gives_same_week(products):
    weeks = [
        [r["id"] for r in pick_random(find_options(load_library(), products), random.Random(7))["meat"]]
        for _ in range(2)
    ]
    assert weeks[0] == weeks[1]


def test_week_starts_next_monday(products):
    picks = pick_random(find_options(load_library(), products), random.Random(1))
    assert make_plan(picks, products, today=date(2026, 12, 17)).week_of == date(2026, 12, 21)
    assert make_plan(picks, products, today=date(2026, 12, 21)).week_of == date(2026, 12, 28)


def test_unavailable_products_rule_a_recipe_out(products):
    """With all meat sold out, say which track can't be filled and how short it is."""
    sold_out = {
        i: {**p, "is_available": 0} if p["dietary_class"] == "meat" else p
        for i, p in products.items()
    }
    with pytest.raises(PlanError, match="meat track needs 5 dishes, but only 0"):
        find_options(load_library(), sold_out)


def test_api_returns_the_plan_and_its_photos():
    client = TestClient(app)
    plan = client.post("/plan").json()
    for day in plan["days"]:
        for track in ("meat", "veggie"):
            photo = client.get(day[track]["image"])
            assert photo.status_code == 200
            assert photo.headers["content-type"] == "image/jpeg"


def test_api_explains_a_failure(monkeypatch):
    def fail(*_):
        raise PlanError("The meat track needs 5 dishes, but only 2 can be made.")

    monkeypatch.setattr("webapp.api.find_options", fail)
    response = TestClient(app).post("/plan")
    assert response.status_code == 422
    assert "only 2 can be made" in response.json()["detail"]
