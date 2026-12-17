"""The allergen corrections on top of the catalogue."""

import csv

import duckdb
import pytest

from engine.build_library import CORRECTIONS, ROOT, add_missing_allergens, load_products
from engine.plan import ALLERGENS


@pytest.fixture(scope="module")
def catalogue():
    """The flags as the catalogue has them, without corrections."""
    con = duckdb.connect(str(ROOT / "data" / "products.duckdb"), read_only=True)
    rows = con.execute(
        "SELECT product_id, product_name, allergen_gluten, allergen_nuts, allergen_dairy FROM products"
    ).fetchall()
    return {i: {"product_name": name, **dict(zip(ALLERGENS, flags))} for i, name, *flags in rows}


def test_every_correction_is_applied_and_needed(catalogue):
    products = load_products()
    with CORRECTIONS.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert rows
    for row in rows:
        product_id = int(row["product_id"])
        assert products[product_id][f"allergen_{row['allergen']}"] == 1
        assert catalogue[product_id][row["allergen"]] == 0, f"already flagged: {row}"


def test_no_flag_is_ever_removed(catalogue):
    products = load_products()
    for product_id, flags in catalogue.items():
        for allergen in ALLERGENS:
            assert products[product_id][f"allergen_{allergen}"] >= flags[allergen]


def test_products_called_gluten_free_are_not_given_gluten():
    with CORRECTIONS.open(encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    assert not [
        r for r in rows if r["allergen"] == "gluten" and "gluten-free" in r["product_name"].lower()
    ]


@pytest.mark.parametrize(
    ("name", "allergen"),
    [
        ("Goat Milk", "dairy"),
        ("Pesto", "nuts"),
        ("Hollandaise Sauce", "dairy"),
        ("Teriyaki Sauce", "gluten"),
        ("Freekeh", "gluten"),
    ],
)
def test_known_mistakes_are_fixed(name, allergen):
    matches = [p for p in load_products().values() if p["product_name"].endswith(name)]
    assert matches
    assert all(p[f"allergen_{allergen}"] for p in matches)


@pytest.mark.parametrize(
    "change", [{"product_id": "999999"}, {"product_name": "Something else"}, {"allergen": "egg"}]
)
def test_a_row_that_does_not_fit_the_catalogue_is_an_error(change):
    row = {"product_id": "1", "product_name": "Pesto", "allergen": "nuts", **change}
    products = {1: {"product_name": "Pesto", "allergen_nuts": 0}}
    with pytest.raises(ValueError, match="doesn't match the catalogue"):
        add_missing_allergens(products, [row])
