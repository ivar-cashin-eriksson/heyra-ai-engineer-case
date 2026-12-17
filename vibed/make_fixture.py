"""Build `fixtures/week_plan.json`: a hand-picked week of mains for the web app.

VIBED: this is demo scaffolding, not the planning engine. The dishes are chosen
by hand; everything else (product ids, diet class, allergen flags, cost, kcal) is
looked up in the catalogue, so the fixture only contains real products.

Run from the repo root:  uv run python vibed/make_fixture.py
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "products.duckdb"
OUT = ROOT / "fixtures" / "week_plan.json"

# (product name, grams per portion, role)
Ingredient = tuple[str, float, str]

WEEK: list[dict] = [
    {
        "day": "Monday",
        "meat": {
            "name": "Chicken tikka masala with basmati rice",
            "description": "Chicken thighs simmered in tikka masala sauce with spinach and onion.",
            "ingredients": [
                ("Chicken Thighs", 150, "protein"),
                ("Basmati Rice", 80, "carb"),
                ("Tikka Masala Sauce", 100, "sauce"),
                ("Spinach", 50, "vegetable"),
                ("Onions", 40, "vegetable"),
            ],
        },
        "veggie": {
            "name": "Mushroom and pea risotto",
            "description": "Creamy arborio risotto with cremini mushrooms, green peas and parmesan.",
            "ingredients": [
                ("Arborio Rice", 90, "carb"),
                ("Green Peas", 60, "protein"),
                ("Parmigiano Reggiano", 20, "protein"),
                ("Cremini Mushrooms", 120, "vegetable"),
                ("Onions", 30, "vegetable"),
                ("Vegetable Stock", 200, "sauce"),
            ],
        },
    },
    {
        "day": "Tuesday",
        "meat": {
            "name": "Roast pork tenderloin with potatoes and green beans",
            "description": "Mustard-glazed pork tenderloin, roast potatoes, green beans and gravy.",
            "ingredients": [
                ("Pork Tenderloin", 150, "protein"),
                ("Potatoes", 200, "carb"),
                ("Green Beans", 100, "vegetable"),
                ("Gravy", 60, "sauce"),
                ("Dijon Mustard", 10, "sauce"),
            ],
        },
        "veggie": {
            "name": "Teriyaki tofu stir-fry with jasmine rice",
            "description": "Crispy tofu, broccoli and red pepper tossed in teriyaki and sesame.",
            "ingredients": [
                ("Extra-firm Tofu", 150, "protein"),
                ("Jasmine Rice", 80, "carb"),
                ("Broccoli", 100, "vegetable"),
                ("Red Bell Peppers", 60, "vegetable"),
                ("Teriyaki Sauce", 40, "sauce"),
                ("Toasted Sesame Oil", 5, "other"),
            ],
        },
    },
    {
        "day": "Wednesday",
        "meat": {
            "name": "Spaghetti bolognese",
            "description": "Slow-cooked beef ragù with carrot and onion, finished with grana padano.",
            "ingredients": [
                ("Spaghetti", 100, "carb"),
                ("Ground Beef", 120, "protein"),
                ("Tomato Sauce", 120, "sauce"),
                ("Carrots", 30, "vegetable"),
                ("Onions", 30, "vegetable"),
                ("Grana Padano", 10, "other"),
            ],
        },
        "veggie": {
            "name": "Black bean burrito bowl",
            "description": "Brown rice, black beans, corn, tomato and avocado with fresh salsa.",
            "ingredients": [
                ("Brown Rice", 80, "carb"),
                ("Black Beans", 120, "protein"),
                ("Corn", 60, "vegetable"),
                ("Tomatoes", 60, "vegetable"),
                ("Avocados", 50, "vegetable"),
                ("Salsa", 40, "sauce"),
            ],
        },
    },
    {
        "day": "Thursday",
        "meat": {
            "name": "Baked salmon with potatoes, asparagus and hollandaise",
            "description": "Oven-baked salmon fillet, boiled potatoes and asparagus with hollandaise.",
            "ingredients": [
                ("Salmon Fillet", 150, "protein"),
                ("Potatoes", 200, "carb"),
                ("Asparagus", 100, "vegetable"),
                ("Hollandaise Sauce", 40, "sauce"),
            ],
        },
        "veggie": {
            "name": "Halloumi and roast vegetable couscous",
            "description": "Grilled halloumi over couscous with roast courgette, pepper and aubergine.",
            "ingredients": [
                ("Halloumi", 100, "protein"),
                ("Couscous", 80, "carb"),
                ("Zucchini", 80, "vegetable"),
                ("Red Bell Peppers", 60, "vegetable"),
                ("Eggplant", 60, "vegetable"),
                ("Tzatziki", 40, "sauce"),
            ],
        },
    },
    {
        "day": "Friday",
        "meat": {
            "name": "Lamb and chickpea tagine with bulgur",
            "description": "Lamb shoulder braised with chickpeas, carrot, tomato and harissa.",
            "ingredients": [
                ("Lamb Shoulder", 140, "protein"),
                ("Chickpeas", 60, "protein"),
                ("Bulgur Wheat", 80, "carb"),
                ("Carrots", 60, "vegetable"),
                ("Onions", 40, "vegetable"),
                ("Tomato Sauce", 80, "sauce"),
                ("Harissa Paste", 15, "sauce"),
            ],
        },
        "veggie": {
            "name": "Sweet potato and red lentil dal",
            "description": "Red lentils and sweet potato in coconut curry sauce, with spinach and rice.",
            "ingredients": [
                ("Red Lentils", 80, "protein"),
                ("Basmati Rice", 70, "carb"),
                ("Sweet Potatoes", 120, "vegetable"),
                ("Spinach", 50, "vegetable"),
                ("Coconut Curry Sauce", 100, "sauce"),
            ],
        },
    },
]

ALLERGENS = ("gluten", "nuts", "dairy")


def lookup(con: duckdb.DuckDBPyConnection, name: str) -> dict:
    rows = con.execute(
        "SELECT product_id, product_name, ingredient_group, dietary_class, "
        "cost_per_100g_eur, energy_kcal_per_100g, allergen_gluten, allergen_nuts, "
        "allergen_dairy, is_available FROM products WHERE product_name = ?",
        [name],
    ).fetchall()
    if len(rows) != 1:
        raise SystemExit(f"Expected exactly one product named {name!r}, found {len(rows)}")
    (pid, pname, group, diet, cost, kcal, gl, nu, da, avail) = rows[0]
    if not avail:
        raise SystemExit(f"{name!r} is not available")
    return {
        "product_id": pid,
        "product_name": pname,
        "ingredient_group": group,
        "dietary_class": diet,
        "cost_per_100g_eur": float(cost),
        "kcal_per_100g": float(kcal),
        "allergens": [a for a, flag in zip(ALLERGENS, (gl, nu, da)) if flag],
    }


def build_dish(con, track: str, spec: dict) -> dict:
    ingredients = []
    for name, grams, role in spec["ingredients"]:
        p = lookup(con, name)
        ingredients.append(
            {
                "product_id": p["product_id"],
                "product_name": p["product_name"],
                "ingredient_group": p["ingredient_group"],
                "dietary_class": p["dietary_class"],
                "role": role,
                "grams": grams,
                "cost_eur": round(p["cost_per_100g_eur"] * grams / 100, 3),
                "kcal": round(p["kcal_per_100g"] * grams / 100, 1),
                "allergens": p["allergens"],
            }
        )
    classes = {i["dietary_class"] for i in ingredients}
    if track == "meat" and "meat" not in classes:
        raise SystemExit(f"{spec['name']!r} is on the meat track but has no meat product")
    if track == "veggie" and "meat" in classes:
        raise SystemExit(f"{spec['name']!r} is on the veggie track but contains meat")
    return {
        "track": track,
        "name": spec["name"],
        "description": spec["description"],
        "ingredients": ingredients,
        "portion_grams": sum(i["grams"] for i in ingredients),
        "cost_eur": round(sum(i["cost_eur"] for i in ingredients), 2),
        "kcal": round(sum(i["kcal"] for i in ingredients)),
        "allergens": sorted({a for i in ingredients for a in i["allergens"]}, key=ALLERGENS.index),
    }


def main() -> None:
    con = duckdb.connect(str(DB), read_only=True)
    plan = {
        "week_of": "2026-12-21",
        "generated_at": date.today().isoformat(),
        "source": "fixture",
        "days": [
            {
                "day": d["day"],
                "meat": build_dish(con, "meat", d["meat"]),
                "veggie": build_dish(con, "veggie", d["veggie"]),
            }
            for d in WEEK
        ],
    }
    OUT.parent.mkdir(exist_ok=True)
    OUT.write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    for d in plan["days"]:
        for t in ("meat", "veggie"):
            x = d[t]
            print(f"{d['day']:<9} {t:<6} {x['kcal']:>5} kcal  €{x['cost_eur']:<5} {x['allergens']}  {x['name']}")
    print(f"Wrote {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
