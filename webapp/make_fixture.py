"""Build `fixtures/weeks/*.json`: hand-picked sample weeks of mains for the web app.

AI-generated demo scaffolding (see webapp/README.md), not the planning engine.
The dishes are chosen by hand; everything else (product ids, diet class, allergen flags, cost, kcal) is
looked up in the catalogue, so the fixtures only contain real products.

Run from the repo root:  uv run python webapp/make_fixture.py
"""

from __future__ import annotations

import json
from datetime import date
from pathlib import Path

import duckdb

ROOT = Path(__file__).resolve().parent.parent
DB = ROOT / "data" / "products.duckdb"
OUT_DIR = ROOT / "fixtures" / "weeks"

# (product name, grams per portion, role)
Ingredient = tuple[str, float, str]

WEEK_1: list[dict] = [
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


WEEK_2: list[dict] = [
    {
        "day": "Monday",
        "meat": {
            "name": "Beef stew with mashed potatoes",
            "description": "Slow-braised beef with carrot and celery in a rich stock, over mash.",
            "ingredients": [
                ("Beef Stew Meat", 150, "protein"),
                ("Potatoes", 200, "carb"),
                ("Carrots", 60, "vegetable"),
                ("Celery", 30, "vegetable"),
                ("Onions", 30, "vegetable"),
                ("Beef Stock", 150, "sauce"),
            ],
        },
        "veggie": {
            "name": "Shakshuka with chickpeas and pita",
            "description": "Eggs baked in spiced tomato and pepper sauce with chickpeas and feta.",
            "ingredients": [
                ("Chicken Eggs", 120, "protein"),
                ("Chickpeas", 60, "protein"),
                ("Pita Bread", 80, "carb"),
                ("Tomato Sauce", 150, "sauce"),
                ("Red Bell Peppers", 60, "vegetable"),
                ("Onions", 30, "vegetable"),
                ("Feta", 20, "other"),
            ],
        },
    },
    {
        "day": "Tuesday",
        "meat": {
            "name": "Teriyaki chicken rice bowl",
            "description": "Glazed chicken breast on sushi rice with bok choy, carrot and spring onion.",
            "ingredients": [
                ("Chicken Breast", 150, "protein"),
                ("Sushi Rice", 80, "carb"),
                ("Bok Choy", 80, "vegetable"),
                ("Carrots", 40, "vegetable"),
                ("Spring Onions", 10, "vegetable"),
                ("Teriyaki Sauce", 40, "sauce"),
            ],
        },
        "veggie": {
            "name": "Lentil bolognese with penne",
            "description": "Green lentils simmered in tomato with carrot and celery, topped with parmesan.",
            "ingredients": [
                ("Penne", 100, "carb"),
                ("Green Lentils", 80, "protein"),
                ("Tomato Sauce", 120, "sauce"),
                ("Carrots", 30, "vegetable"),
                ("Celery", 30, "vegetable"),
                ("Onions", 30, "vegetable"),
                ("Parmigiano Reggiano", 10, "other"),
            ],
        },
    },
    {
        "day": "Wednesday",
        "meat": {
            "name": "Creamy chicken and mushroom tagliatelle",
            "description": "Tagliatelle with chicken, mushrooms and spinach in a light cream sauce.",
            "ingredients": [
                ("Tagliatelle", 100, "carb"),
                ("Chicken Breast", 120, "protein"),
                ("Cremini Mushrooms", 80, "vegetable"),
                ("Spinach", 40, "vegetable"),
                ("Single Cream", 50, "sauce"),
                ("Parmigiano Reggiano", 10, "other"),
            ],
        },
        "veggie": {
            "name": "Paneer tikka masala with basmati rice",
            "description": "Paneer, cauliflower and peas in tikka masala sauce, with basmati rice.",
            "ingredients": [
                ("Paneer", 100, "protein"),
                ("Basmati Rice", 80, "carb"),
                ("Tikka Masala Sauce", 100, "sauce"),
                ("Cauliflower", 80, "vegetable"),
                ("Green Peas", 40, "vegetable"),
            ],
        },
    },
    {
        "day": "Thursday",
        "meat": {
            "name": "Baked cod with potatoes, peas and tartar sauce",
            "description": "Oven-baked cod fillet with boiled potatoes, garden peas and tartar sauce.",
            "ingredients": [
                ("Cod Fillet", 150, "protein"),
                ("Potatoes", 200, "carb"),
                ("Green Peas", 80, "vegetable"),
                ("Tartar Sauce", 30, "sauce"),
            ],
        },
        "veggie": {
            "name": "Chickpea and sweet potato quinoa bowl",
            "description": "Roast sweet potato, chickpeas and kale over quinoa with tahini dressing.",
            "ingredients": [
                ("Chickpeas", 120, "protein"),
                ("Quinoa", 70, "carb"),
                ("Sweet Potatoes", 100, "vegetable"),
                ("Kale", 50, "vegetable"),
                ("Tahini Sauce", 30, "sauce"),
            ],
        },
    },
    {
        "day": "Friday",
        "meat": {
            "name": "Pulled pork tacos",
            "description": "BBQ pulled pork shoulder in corn tortillas with black beans, cabbage and pico de gallo.",
            "ingredients": [
                ("Pork Shoulder", 140, "protein"),
                ("Corn Tortillas", 90, "carb"),
                ("Black Beans", 50, "protein"),
                ("Cabbage", 60, "vegetable"),
                ("Pico de Gallo", 50, "sauce"),
                ("BBQ Sauce", 30, "sauce"),
            ],
        },
        "veggie": {
            "name": "Mushroom and butter bean stroganoff with rice",
            "description": "Portobello mushrooms and butter beans in a crème fraîche sauce, with rice.",
            "ingredients": [
                ("Portobello Mushrooms", 150, "vegetable"),
                ("Butter Beans", 80, "protein"),
                ("White Rice", 80, "carb"),
                ("Onions", 40, "vegetable"),
                ("Creme Fraiche", 50, "sauce"),
                ("Vegetable Stock", 100, "sauce"),
            ],
        },
    },
]


def paired(day: str, shared: list[Ingredient], meat: dict, veggie: dict) -> dict:
    """A day where both tracks share their base, vegetables and sauce; only the protein differs."""
    return {
        "day": day,
        "meat": {**meat, "ingredients": [meat.pop("protein"), *shared]},
        "veggie": {**veggie, "ingredients": [veggie.pop("protein"), *shared]},
    }


WEEK_3: list[dict] = [
    paired(
        "Monday",
        [("Basmati Rice", 80, "carb"), ("Coconut Curry Sauce", 100, "sauce"),
         ("Spinach", 50, "vegetable"), ("Onions", 30, "vegetable")],
        {"name": "Chicken and spinach coconut curry",
         "description": "Chicken thighs in coconut curry sauce with spinach, over basmati rice.",
         "protein": ("Chicken Thighs", 140, "protein")},
        {"name": "Chickpea and spinach coconut curry",
         "description": "Chickpeas in coconut curry sauce with spinach, over basmati rice.",
         "protein": ("Chickpeas", 120, "protein")},
    ),
    paired(
        "Tuesday",
        [("Egg Noodles", 90, "carb"), ("Broccoli", 80, "vegetable"),
         ("Carrots", 40, "vegetable"), ("Hoisin Sauce", 40, "sauce")],
        {"name": "Hoisin beef noodles",
         "description": "Seared flank steak tossed with egg noodles, broccoli and carrot in hoisin.",
         "protein": ("Beef Flank Steak", 120, "protein")},
        {"name": "Hoisin tofu noodles",
         "description": "Crispy tofu tossed with egg noodles, broccoli and carrot in hoisin.",
         "protein": ("Firm Tofu", 140, "protein")},
    ),
    paired(
        "Wednesday",
        [("Penne", 100, "carb"), ("Marinara Sauce", 120, "sauce"), ("Zucchini", 60, "vegetable")],
        {"name": "Penne with pork meatballs in marinara",
         "description": "Pork meatballs and courgette in marinara sauce with penne.",
         "protein": ("Ground Pork", 120, "protein")},
        {"name": "Penne with white beans and mozzarella in marinara",
         "description": "Cannellini beans and courgette in marinara with penne and melted mozzarella.",
         "protein": ("Cannellini Beans", 100, "protein")},
    ),
    paired(
        "Thursday",
        [("Corn Tortillas", 90, "carb"), ("Salsa", 50, "sauce"),
         ("Lettuce", 30, "vegetable"), ("Avocados", 40, "vegetable")],
        {"name": "Turkey tacos",
         "description": "Spiced ground turkey in corn tortillas with lettuce, avocado and salsa.",
         "protein": ("Ground Turkey", 120, "protein")},
        {"name": "Black bean tacos",
         "description": "Spiced black beans in corn tortillas with lettuce, avocado and salsa.",
         "protein": ("Black Beans", 120, "protein")},
    ),
    paired(
        "Friday",
        [("Potatoes", 200, "carb"), ("Green Beans", 80, "vegetable"), ("Carrots", 60, "vegetable")],
        {"name": "Roast lamb with potatoes and green beans",
         "description": "Roast leg of lamb with roast potatoes, carrots and green beans.",
         "protein": ("Lamb Leg", 140, "protein")},
        {"name": "Grilled halloumi with potatoes and green beans",
         "description": "Grilled halloumi with roast potatoes, carrots and green beans.",
         "protein": ("Halloumi", 100, "protein")},
    ),
]
# The veggie Wednesday gets its mozzarella on top of the shared components.
WEEK_3[2]["veggie"]["ingredients"].append(("Mozzarella", 40, "other"))

WEEKS = [
    {"week_of": "2026-12-21", "note": None, "days": WEEK_1},
    {"week_of": "2026-12-28", "note": None, "days": WEEK_2},
    {
        "week_of": "2027-01-04",
        "note": "Shared prep: each day's two dishes share their base, vegetables and sauce; only the protein differs.",
        "days": WEEK_3,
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


def build_week(con, week: dict) -> dict:
    return {
        "week_of": week["week_of"],
        "generated_at": date.today().isoformat(),
        "source": "fixture",
        "note": week["note"],
        "days": [
            {
                "day": d["day"],
                "meat": build_dish(con, "meat", d["meat"]),
                "veggie": build_dish(con, "veggie", d["veggie"]),
            }
            for d in week["days"]
        ],
    }


def main() -> None:
    con = duckdb.connect(str(DB), read_only=True)
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    for old in OUT_DIR.glob("*.json"):
        old.unlink()
    for week in WEEKS:
        plan = build_week(con, week)
        out = OUT_DIR / f"{plan['week_of']}.json"
        out.write_text(json.dumps(plan, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"\n{out.relative_to(ROOT)}")
        for d in plan["days"]:
            for t in ("meat", "veggie"):
                x = d[t]
                print(f"  {d['day']:<9} {t:<6} {x['kcal']:>5} kcal  €{x['cost_eur']:<5} {x['allergens']}  {x['name']}")


if __name__ == "__main__":
    main()
