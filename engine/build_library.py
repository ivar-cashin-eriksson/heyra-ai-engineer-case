"""Join the recipes to the catalogue: `data/recipes/library.json`.

For each recipe: every ingredient's product id and grams per portion. A recipe that
breaks a rule is reported and left out, so the planner only sees usable ones.

Run from the repo root:  uv run python -m engine.build_library
"""

from __future__ import annotations

import csv
import json
from collections import defaultdict
from pathlib import Path

import duckdb

from engine.measures import Sizes, to_grams

ROOT = Path(__file__).resolve().parent.parent
RECIPES = ROOT / "data" / "recipes"
CORRECTIONS = ROOT / "data" / "allergen_corrections.csv"

# TheMealDB doesn't say how many a recipe serves, so pick the number of servings
# that brings a portion closest to this energy without making it heavier than this.
TARGET_KCAL = 700
MAX_PORTION_G = 650
MAX_SERVINGS = 12
# Most frying oil stays in the pan.
MAX_FAT_G = 15
FATS = {"oils"}
# The same word can mean different things, and the amount tells them apart.
REREAD = {
    ("lime", "4 leaves"): "lime leaves",
    ("lime", "2 fresh kaffir leaves"): "lime leaves",
    ("red pepper", "1/2 tsp"): "red chilli flakes",
    ("pepper", "2 tablespoons"): "green pepper",
}


def load_map() -> dict[str, dict]:
    with (RECIPES / "ingredient_map.csv").open(encoding="utf-8") as f:
        return {row["ingredient"]: row for row in csv.DictReader(f)}


def load_sides() -> dict[int, dict]:
    """The carb served with each recipe that has none of its own."""
    with (RECIPES / "sides.csv").open(encoding="utf-8") as f:
        return {int(row["recipe_id"]): row for row in csv.DictReader(f)}


def load_products() -> dict[int, dict]:
    """The catalogue by product id, with its missing allergen flags filled in."""
    con = duckdb.connect(str(ROOT / "data" / "products.duckdb"), read_only=True)
    cursor = con.execute("SELECT * FROM products")
    columns = [c[0] for c in cursor.description]
    products = {row[0]: dict(zip(columns, row)) for row in cursor.fetchall()}
    with CORRECTIONS.open(encoding="utf-8") as f:
        add_missing_allergens(products, list(csv.DictReader(f)))
    return products


def add_missing_allergens(products: dict[int, dict], corrections: list[dict]) -> None:
    """Switch on the flags the catalogue left out, in memory only.

    Corrections can add a flag but never remove one: a needless warning is a nuisance, a
    missing one can make somebody ill. A row that doesn't fit the catalogue is an error,
    because skipping it would silently lose a warning.
    """
    for row in corrections:
        product = products.get(int(row["product_id"]))
        flag = f"allergen_{row['allergen']}"
        if product is None or product["product_name"] != row["product_name"] or flag not in product:
            raise ValueError(f"{CORRECTIONS.name} doesn't match the catalogue: {row}")
        product[flag] = 1


def build(
    recipe: dict, mapping: dict[str, dict], sides: dict[int, dict], products: dict[int, dict]
) -> dict:
    scaled: dict[int, float] = defaultdict(float)  # grams in the whole recipe
    fixed: dict[int, float] = defaultdict(float)  # grams per portion, whatever it serves
    rows: dict[int, dict] = {}
    missing = []
    for item in recipe["ingredients"]:
        name = item["name"].lower()
        row = mapping[REREAD.get((name, item["measure"].lower()), name)]
        if row["match"] == "none":
            if name != "water":
                missing.append(item["name"])
            continue
        product_id = int(row["product_id"])
        sizes = Sizes(*(float(row[k]) for k in ("grams_each", "grams_per_ml", "grams_if_unstated")))
        amount = to_grams(item["measure"], sizes)
        (fixed if amount.per_portion else scaled)[product_id] += amount.grams
        rows.setdefault(product_id, row)

    if side := sides.get(recipe["id"]):
        product_id = int(side["product_id"])
        fixed[product_id] += float(side["grams"])
        rows[product_id] = {
            "ingredient": None, "product_name": side["product_name"], "role": "carb", "match": "side",
        }

    def portion(servings: int) -> dict[int, float]:
        grams = {p: scaled[p] / servings + fixed[p] for p in rows}
        return {
            p: min(g, MAX_FAT_G) if products[p]["ingredient_group"] in FATS else g
            for p, g in grams.items()
        }

    def kcal(grams: dict[int, float]) -> float:
        return sum(g * float(products[p]["energy_kcal_per_100g"]) / 100 for p, g in grams.items())

    def misfit(servings: int) -> float:
        grams = portion(servings)
        too_heavy = max(0, sum(grams.values()) - MAX_PORTION_G) / MAX_PORTION_G
        return abs(kcal(grams) - TARGET_KCAL) / TARGET_KCAL + too_heavy

    servings = min(range(1, MAX_SERVINGS + 1), key=misfit)
    grams = portion(servings)
    roles = {row["role"] for row in rows.values()}
    return {
        **{k: recipe[k] for k in ("id", "name", "track", "category", "area", "image", "source_url")},
        "servings": servings,
        "kcal": round(kcal(grams)),
        "ingredients": [
            {
                "product_id": p,
                "product_name": row["product_name"],
                "recipe_ingredient": row["ingredient"],
                "role": row["role"],
                "match": row["match"],
                "grams": max(round(grams[p], 1), 0.1),
            }
            for p, row in rows.items()
        ],
        "not_in_catalogue": missing,
        "missing_roles": [r for r in ("carb", "protein", "vegetable") if r not in roles],
    }


def problems(recipe: dict, products: dict[int, dict]) -> list[str]:
    found = []
    has_meat = False
    for item in recipe["ingredients"]:
        product = products.get(item["product_id"])
        if product is None:
            found.append(f"product {item['product_id']} does not exist")
            continue
        if product["product_name"] != item["product_name"]:
            found.append(f"product {item['product_id']} is not {item['product_name']}")
        if not product["is_available"]:
            found.append(f"{item['product_name']} is unavailable")
        if item["grams"] <= 0:
            found.append(f"{item['product_name']} has no weight")
        if product["dietary_class"] == "meat":
            has_meat |= item["role"] == "protein"
            if recipe["track"] == "veggie":
                found.append(f"{item['product_name']} is meat, in a veggie dish")
    if recipe["track"] == "meat" and not has_meat:
        found.append("the protein is not meat")
    if not 350 <= recipe["kcal"] <= 1000:
        found.append(f"{recipe['kcal']} kcal per portion")
    return found


def main() -> None:
    mapping, sides, products = load_map(), load_sides(), load_products()
    recipes = json.loads((RECIPES / "recipes.json").read_text(encoding="utf-8"))
    library = []
    for recipe in recipes:
        built = build(recipe, mapping, sides, products)
        if found := problems(built, products):
            print(f"left out {built['id']} {built['name']} ({built['track']}): {'; '.join(found)}")
        else:
            library.append(built)
    path = RECIPES / "library.json"
    path.write_text(json.dumps(library, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    tracks = [r["track"] for r in library]
    print(f"{len(library)} recipes: {tracks.count('meat')} meat, {tracks.count('veggie')} veggie")


if __name__ == "__main__":
    main()
