"""The weekly summary for the chef: one HTML page that can be opened, printed or saved as PDF."""

from __future__ import annotations

from html import escape

from engine.plan import ALLERGENS, TRACKS, Dish, WeekPlan

TITLES = {"meat": "Meat track", "veggie": "Vegetarian track"}
STYLE = """
body { font: 14px/1.45 system-ui, sans-serif; color: #1a1a1a; max-width: 860px; margin: 32px auto; padding: 0 20px }
h1 { font-size: 24px; margin: 0 0 4px }
h2 { font-size: 17px; margin: 28px 0 8px }
h3 { font-size: 14px; margin: 16px 0 2px }
p { margin: 4px 0 }
.muted { color: #666 }
.warn { color: #8a4b00 }
table { width: 100%; border-collapse: collapse }
th, td { text-align: left; padding: 6px 8px; border-bottom: 1px solid #ddd; vertical-align: top }
.n { text-align: right; white-space: nowrap }
.c { text-align: center }
tfoot td { font-weight: 600; border-bottom: 0 }
.products { break-before: page }
.dish { break-inside: avoid }
@media print { body { margin: 0; max-width: none } }
"""


def summary_html(plan: WeekPlan) -> str:
    parts = [
        f"<h1>Lunch menu, week of {plan.week_of.day} {plan.week_of:%B %Y}</h1>",
        '<p class="muted">Amounts, costs and calories are per portion.</p>',
        wishes_section(plan),
        *(track_section(plan, track) for track in TRACKS),
        '<p class="muted">Only gluten, nuts and dairy are tracked. Check the product labels for '
        "everything else, such as egg, soy, fish and shellfish.</p>",
        products_section(plan),
    ]
    return (
        '<!doctype html><html lang="en"><head><meta charset="utf-8">'
        f"<title>Lunch menu {plan.week_of}</title><style>{STYLE}</style></head>"
        f"<body>{''.join(parts)}</body></html>"
    )


def wishes_section(plan: WeekPlan) -> str:
    if not plan.wish_checks:
        return f"<p>{escape(plan.note)}</p>" if plan.note else ""
    rows = []
    for check in plan.wish_checks:
        if check.status == "met":
            rows.append(f"<li>{escape(check.wish)}: met</li>")
        if check.cannot_confirm:
            rows.append(
                f'<li class="warn"><b>{escape(check.wish)}: can\'t confirm.</b> '
                f"{escape(check.cannot_confirm)}</li>"
            )
        for p in check.problems:
            where = p.day if p.track == "both" else f"{p.day}, {p.track}"
            rows.append(
                f'<li class="warn"><b>{escape(check.wish)}: not met.</b> '
                f"{where}: {escape(p.explanation)}</li>"
            )
    return f"<h2>Wishes, as checked by Claude</h2><ul>{''.join(rows)}</ul>"


def track_section(plan: WeekPlan, track: str) -> str:
    dishes: list[Dish] = [getattr(day, track) for day in plan.days]
    kcal = [d.kcal for d in dishes]
    rows = "".join(
        f"<tr><td>{day.day}</td><td>{escape(d.name)}</td>"
        + "".join(f'<td class="c">{"Yes" if a in d.allergens else "–"}</td>' for a in ALLERGENS)
        + f'<td class="n">{d.kcal}</td><td class="n">€{d.cost_eur:.2f}</td></tr>'
        for day, d in zip(plan.days, dishes, strict=True)
    )
    heads = "".join(f'<th class="c">{a.capitalize()}</th>' for a in ALLERGENS)
    counts = "".join(
        f'<td class="c">{sum(a in d.allergens for d in dishes)} of {len(dishes)}</td>' for a in ALLERGENS
    )
    return (
        f"<h2>{TITLES[track]}</h2><table><thead><tr><th>Day</th><th>Dish</th>{heads}"
        f'<th class="n">kcal</th><th class="n">Cost</th></tr></thead><tbody>{rows}</tbody>'
        f'<tfoot><tr><td colspan="2">Week</td>{counts}'
        f'<td class="n">{round(sum(kcal) / len(kcal))} average</td>'
        f'<td class="n">€{sum(d.cost_eur for d in dishes):.2f} total</td></tr></tfoot></table>'
        f'<p class="muted">Calories run from {min(kcal)} to {max(kcal)} kcal.</p>'
    )


def products_section(plan: WeekPlan) -> str:
    parts = []
    for day in plan.days:
        for dish in (day.meat, day.veggie):
            products = ", ".join(f"{escape(i.product_name)} {i.grams:g} g" for i in dish.ingredients)
            missing = ""
            if dish.not_in_catalogue:
                missing = f'<p class="warn">Not in the catalogue: {escape(", ".join(dish.not_in_catalogue))}</p>'
            parts.append(
                f'<div class="dish"><h3>{day.day}, {dish.track}: {escape(dish.name)}</h3>'
                f'<p>{products}</p>{missing}<p class="muted">Recipe: {escape(dish.source_url)}</p></div>'
            )
    return f'<section class="products"><h2>Products per portion</h2>{"".join(parts)}</section>'
