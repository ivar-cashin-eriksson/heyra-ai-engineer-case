"""Pick a week of recipes and turn them into the week plan the web app shows.

Picking and building are separate on purpose: `pick_random` here and `pick_with_llm`
in `llm_pick.py` only choose recipes, while `make_plan` works out every product,
amount, cost, calorie and allergen from the library and the catalogue.

Try it from the repo root:  uv run python -m engine.plan
"""

from __future__ import annotations

import json
import random
from datetime import date, datetime, timedelta
from typing import Literal

from pydantic import BaseModel, Field

from engine.build_library import RECIPES, load_products, problems

DAYS = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday"]
TRACKS = ("meat", "veggie")

Track = Literal["meat", "veggie"]
Allergen = Literal["gluten", "nuts", "dairy"]
Role = Literal["carb", "protein", "vegetable", "sauce", "other"]
ALLERGENS: tuple[Allergen, ...] = ("gluten", "nuts", "dairy")


class PlanError(Exception):
    """The week can't be planned. The message is written for the canteen."""


class Ingredient(BaseModel):
    product_id: int
    product_name: str
    ingredient_group: str
    dietary_class: Literal["vegan", "vegetarian", "meat"]
    role: Role
    grams: float = Field(gt=0)
    cost_eur: float
    kcal: float
    allergens: list[Allergen]
    recipe_ingredient: str | None  # what the recipe calls it; None for an added side
    match: Literal["match", "substitute", "side"]


class Dish(BaseModel):
    recipe_id: int
    track: Track
    name: str
    description: str
    image: str  # path on this API
    category: str
    area: str | None
    source_url: str
    ingredients: list[Ingredient]
    portion_grams: int
    cost_eur: float
    kcal: int
    allergens: list[Allergen]
    not_in_catalogue: list[str]  # recipe ingredients we can't supply, such as wine


class Day(BaseModel):
    day: str
    meat: Dish
    veggie: Dish


class WishProblem(BaseModel):
    day: Literal["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Whole week"]
    track: Literal["meat", "veggie", "both"]
    explanation: str


class WishCheck(BaseModel):
    """One of the canteen's wishes, what breaks it, and what our data can't tell about it."""

    wish: str
    problems: list[WishProblem]
    cannot_confirm: str = ""  # what somebody has to check, such as whether the meat is halal

    @property
    def status(self) -> Literal["met", "not met", "can't confirm"]:
        if self.problems:
            return "not met"
        return "can't confirm" if self.cannot_confirm else "met"


class WeekPlan(BaseModel):
    week_of: date
    generated_at: datetime
    source: str
    note: str | None = None
    wish_checks: list[WishCheck] | None = None  # None when nothing was checked
    days: list[Day] = Field(min_length=5, max_length=5)


def load_library() -> list[dict]:
    return json.loads((RECIPES / "library.json").read_text(encoding="utf-8"))


def usable(recipe: dict, products: dict[int, dict]) -> bool:
    """Every product still in stock, and a protein on the plate."""
    return "protein" not in recipe["missing_roles"] and not problems(recipe, products)


def find_options(library: list[dict], products: dict[int, dict]) -> dict[str, list[dict]]:
    """The recipes each track can choose from."""
    options = {}
    for track in TRACKS:
        options[track] = [r for r in library if r["track"] == track and usable(r, products)]
        if len(options[track]) < len(DAYS):
            raise PlanError(
                f"The {track} track needs {len(DAYS)} dishes, but only {len(options[track])} "
                "can be made from the products in stock."
            )
    return options


def pick_random(options: dict[str, list[dict]], rng: random.Random) -> dict[str, list[dict]]:
    """Five different recipes for each track."""
    return {track: rng.sample(options[track], len(DAYS)) for track in TRACKS}


def make_plan(
    picks: dict[str, list[dict]],
    products: dict[int, dict],
    source: str = "random",
    note: str | None = None,
    today: date | None = None,
) -> WeekPlan:
    today = today or date.today()
    return WeekPlan(
        week_of=today + timedelta(days=7 - today.weekday()),
        generated_at=datetime.now().astimezone(),
        source=source,
        note=note,
        days=[
            Day(day=day, meat=make_dish(meat, products), veggie=make_dish(veggie, products))
            for day, meat, veggie in zip(DAYS, picks["meat"], picks["veggie"], strict=True)
        ],
    )


def make_dish(recipe: dict, products: dict[int, dict]) -> Dish:
    cost = kcal = 0.0
    ingredients = []
    for item in recipe["ingredients"]:
        product = products[item["product_id"]]
        item = {**item, "grams": kitchen_grams(item["grams"])}
        item_cost = item["grams"] * float(product["cost_per_100g_eur"]) / 100
        item_kcal = item["grams"] * float(product["energy_kcal_per_100g"]) / 100
        cost += item_cost
        kcal += item_kcal
        ingredients.append(
            Ingredient(
                **item,
                ingredient_group=product["ingredient_group"],
                dietary_class=product["dietary_class"],
                cost_eur=round(item_cost, 3),
                kcal=round(item_kcal, 1),
                allergens=[a for a in ALLERGENS if product[f"allergen_{a}"]],
            )
        )
    ingredients.sort(key=lambda i: -i.grams)
    return Dish(
        recipe_id=recipe["id"],
        track=recipe["track"],
        name=recipe["name"],
        description=describe(ingredients),
        image=f"/{recipe['image']}",
        category=recipe["category"],
        area=recipe["area"],
        source_url=recipe["source_url"],
        ingredients=ingredients,
        portion_grams=round(sum(i.grams for i in ingredients)),
        cost_eur=round(cost, 2),
        kcal=round(kcal),
        allergens=[a for a in ALLERGENS if any(a in i.allergens for i in ingredients)],
        not_in_catalogue=recipe["not_in_catalogue"],
    )


def kitchen_grams(grams: float) -> float:
    """Whole grams, except for spice-sized amounts, where a decimal matters."""
    return round(grams) if grams >= 10 else round(grams, 1)


def describe(ingredients: list[Ingredient]) -> str:
    """The heaviest protein, carb and vegetables, skipping garlic-sized amounts."""
    names = []
    for role, count in (("protein", 1), ("carb", 1), ("vegetable", 2)):
        names += [i.product_name for i in ingredients if i.role == role and i.grams >= 20][:count]
    return ", ".join(names).capitalize()


if __name__ == "__main__":
    catalogue = load_products()
    week = make_plan(pick_random(find_options(load_library(), catalogue), random.Random()), catalogue)
    print(week.model_dump_json(indent=2))
