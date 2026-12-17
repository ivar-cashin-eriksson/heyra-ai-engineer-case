"""Download the 100 recipes (and photos) the planner chooses from.

The recipe ids were picked by hand from TheMealDB: 50 mains for each track. This
script is only needed to rebuild `data/recipes/`; the planner itself runs offline.

Run from the repo root:  uv run python -m engine.fetch_recipes
"""

from __future__ import annotations

import json
import re
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "data" / "recipes"
API = "https://www.themealdb.com/api/json/v1/1/lookup.php?i="

MEAT_IDS = """
52904 52773 53053 53366 52834 52826 52770 52844 53006 52952 53300 52827 53057 53098
52947 53193 52997 52850 52795 52846 53161 53011 53367 52820 52945 52814 52993 52934
52937 53376 52774 53287 53156 52994 52949 52980 53166 53034 52847 52805 52843 53083
52884 52783 52959 52802 53191 52852 52887 52839
""".split()

# TheMealDB files 14 recipes with meat or fish under "Vegetarian"; none are used here.
VEGGIE_IDS = """
53278 53267 52807 53313 53536 53305 52870 53490 52785 53486 53266 53283 53025 53541
53012 53255 53352 53357 52868 53027 52973 52865 52864 53160 52921 52908 52811 53506
53273 52816 53296 52963 52784 52872 53142 52771 52849 52866 52817 53067 52869 53405
53091 53240 52911 53576 53222 53236 52942 52775
""".split()


def get(url: str) -> bytes:
    for attempt in range(4):
        try:
            with urllib.request.urlopen(url, timeout=30) as response:
                return response.read()
        except OSError:
            if attempt == 3:
                raise
            time.sleep(2**attempt)
    raise AssertionError("unreachable")


def clean(text: str | None) -> str:
    return re.sub(r"\s+", " ", text or "").strip()


def fetch(recipe_id: str, track: str) -> dict:
    meal = json.loads(get(API + recipe_id))["meals"][0]
    image = OUT / "images" / f"{recipe_id}.jpg"
    if not image.exists():
        image.write_bytes(get(meal["strMealThumb"] + "/medium"))
    return {
        "id": int(recipe_id),
        "name": clean(meal["strMeal"]),
        "track": track,
        "category": clean(meal["strCategory"]),
        "area": clean(meal["strArea"]) or None,
        "image": f"images/{recipe_id}.jpg",
        "source_url": f"https://www.themealdb.com/meal/{recipe_id}",
        "ingredients": [
            {"name": name, "measure": clean(meal[f"strMeasure{i}"])}
            for i in range(1, 21)
            if (name := clean(meal.get(f"strIngredient{i}")))
        ],
    }


def main() -> None:
    (OUT / "images").mkdir(parents=True, exist_ok=True)
    jobs = [(i, "meat") for i in MEAT_IDS] + [(i, "veggie") for i in VEGGIE_IDS]
    with ThreadPoolExecutor(4) as pool:
        recipes = list(pool.map(lambda job: fetch(*job), jobs))
    path = OUT / "recipes.json"
    path.write_text(json.dumps(recipes, indent=1, ensure_ascii=False) + "\n", encoding="utf-8")
    print(f"{len(recipes)} recipes, {len(list((OUT / 'images').glob('*.jpg')))} images -> {OUT}")


if __name__ == "__main__":
    main()
