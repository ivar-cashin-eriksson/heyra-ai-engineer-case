"""Checks on the recipe library the planner picks from."""

import json
from collections import Counter

import pytest

from engine.build_library import RECIPES, load_products, problems
from engine.measures import Amount, Sizes, to_grams

ONION = Sizes(each=110, per_ml=0.6, unstated=30)
PARSLEY = Sizes(each=1, per_ml=0.2, unstated=3)


@pytest.mark.parametrize(
    ("measure", "grams"),
    [
        ("2 chopped", 220),
        ("½", 55),
        ("2 x 400g tins", 800),
        ("3 400g Cans", 1200),
        ("1.2 kg", 1200),
        ("12 ounces (340g)", 340),
        ("6oz/180g", 180),
        ("1 1/2 cups", 216),
        ("2-1/2 cups", 360),
        ("4 pounded to 1cm thickness", 440),
        ("2cm piece", 10),
        ("Can", 400),
    ],
)
def test_to_grams(measure, grams):
    assert to_grams(measure, ONION).grams == pytest.approx(grams)


def test_a_bag_of_herbs_is_small():
    assert to_grams("1/2 bag", PARSLEY).grams == 15


def test_unstated_amounts_are_per_portion():
    assert to_grams("to serve", ONION) == Amount(30, per_portion=True)


@pytest.fixture(scope="module")
def library():
    return json.loads((RECIPES / "library.json").read_text(encoding="utf-8"))


def test_fifty_recipes_per_track(library):
    assert Counter(r["track"] for r in library) == {"meat": 50, "veggie": 50}


def test_every_recipe_follows_the_rules(library):
    products = load_products()
    assert {r["name"]: p for r in library if (p := problems(r, products))} == {}


def test_every_recipe_has_its_photo(library):
    assert [r["name"] for r in library if not (RECIPES / r["image"]).exists()] == []


def test_meat_in_a_veggie_dish_is_caught(library):
    meat_dish = next(r for r in library if r["track"] == "meat")
    assert any("in a veggie dish" in p for p in problems({**meat_dish, "track": "veggie"}, load_products()))


def test_an_invented_product_is_caught(library):
    recipe = library[0]
    fake = {**recipe["ingredients"][0], "product_id": 999999}
    assert "product 999999 does not exist" in problems({**recipe, "ingredients": [fake]}, load_products())
