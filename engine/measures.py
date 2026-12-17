"""Turn a recipe's free-text amount ("2 x 400g tins", "1 1/2 cups") into grams."""

from __future__ import annotations

import re
from dataclasses import dataclass

FRACTIONS = {"½": " 1/2", "¼": " 1/4", "¾": " 3/4", "⅓": " 1/3", "⅔": " 2/3"}
NUMBER = r"(\d+\s+\d+/\d+|\d+/\d+|\d*\.\d+|\d+)"
WEIGHT_G = {"kg": 1000, "g": 1, "lb": 454, "lbs": 454, "pound": 454, "pounds": 454,
            "oz": 28.35, "ounce": 28.35, "ounces": 28.35}
VOLUME_ML = {"ml": 1, "l": 1000, "litre": 1000, "litres": 1000, "cup": 240, "cups": 240,
             "tsp": 5, "teaspoon": 5, "teaspoons": 5,
             "tbsp": 15, "tbs": 15, "tbls": 15, "tblsp": 15, "tablespoon": 15, "tablespoons": 15}
CONTAINER_G = {"can": 400, "cans": 400, "tin": 400, "tins": 400, "tub": 250, "tubs": 250,
               "bag": 200, "packet": 25}
# Amounts of leaves and the like, where the word matters more than the number.
LOOSE_G = {"handful": 20, "handfull": 20, "handfuls": 20, "bunch": 30, "knob": 15}


@dataclass(frozen=True)
class Sizes:
    """What one piece, one ml and an unstated amount of an ingredient weigh."""

    each: float
    per_ml: float
    unstated: float


@dataclass(frozen=True)
class Amount:
    grams: float
    per_portion: bool = False  # "to serve" and "to taste" don't scale with the recipe


def _number(text: str) -> float:
    return sum(
        int(p.split("/")[0]) / int(p.split("/")[1]) if "/" in p else float(p)
        for p in text.split()
    )


def to_grams(measure: str, sizes: Sizes) -> Amount:
    text = measure.lower()
    for symbol, plain in FRACTIONS.items():
        text = text.replace(symbol, plain)
    text = re.sub(r"(\d)\s*-\s*(\d+/\d+)", r"\1 \2", text).strip()  # "2-1/2" is 2.5
    if "zest" in text and "juice" not in text:
        return Amount(3)

    # A metric weight wins wherever it is: "2 x 400g", "3 400g cans", "12 ounces (340g)".
    if m := re.search(rf"(?:^{NUMBER}\s*x?\s+)?{NUMBER}\s*(kg|g)\b", text):
        return Amount((_number(m[1]) if m[1] else 1) * _number(m[2]) * WEIGHT_G[m[3]])

    if m := re.search(rf"{NUMBER}\s*([a-z]+)?", text):
        count, unit = _number(m[1]), m[2] or ""
        if unit in WEIGHT_G:
            return Amount(count * WEIGHT_G[unit])
        if unit in VOLUME_ML:
            return Amount(count * VOLUME_ML[unit] * sizes.per_ml)
        if unit == "cm":  # a length of ginger
            return Amount(count * 5)
        if "bag" in text.split() and sizes.each <= 1:  # a bag of herbs, not of noodles
            return Amount(count * LOOSE_G["bunch"])
        for table in (CONTAINER_G, LOOSE_G):
            if unit in table:
                return Amount(count * table[unit])
        return Amount(count * sizes.each)

    if re.search(r"\b(can|tin)\b", text):
        return Amount(400)
    if m := re.search(r"\b(handfull?|bunch)\b", text):
        return Amount(LOOSE_G[m[1]])
    return Amount(sizes.unstated, per_portion=True)
