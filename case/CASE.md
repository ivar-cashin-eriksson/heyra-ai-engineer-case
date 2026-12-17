# AI Engineer Case

Building a Canteen Menu Planning Engine

## Context

You are joining an AI engineering team at Heyra. One of our customers is a university canteen, and they want help planning their weekly menu. Each weekday (Mon–Fri) they serve **two tracks** at lunch: one with meat and one vegetarian. Both tracks need a main dish. Today the canteen team plans this by hand; we want to explore whether an LLM-driven engine can do most of the heavy lifting from a product catalogue.

Your job is to build a proof of concept that, given the canteen's product catalogue and a small set of constraints, produces a complete week of mains: **5 days × 2 tracks = 10 main dishes**, each grounded in real products from the catalogue.

How you get there is up to you. We're more interested in your design decisions than in any specific architecture.

## The Data

You will work with a curated catalogue of plausible food-service ingredients, preprocessed into a single `products` table.

- `products.duckdb`, a [DuckDB](https://duckdb.org/) database file. Zero-setup, queryable from the `duckdb` CLI or Python.
- `products.csv`, the same rows in CSV, if you'd rather use pandas or SQLite.

Use whichever fits your stack; both contain the same data.

### Schema

A single table, `products`, with the following columns:


| Column                 | Type    | Description                                                       |
| ---------------------- | ------- | ----------------------------------------------------------------- |
| `product_id`           | INTEGER | Stable product identifier                                         |
| `product_name`         | TEXT    | Product name (English)                                            |
| `ingredient_group`     | TEXT    | Free-text ingredient group (29 distinct values)                   |
| `cost_per_100g_eur`    | NUMERIC | Cost in € per 100g, **synthesized**, see caveats                  |
| `energy_kcal_per_100g` | NUMERIC | Energy per 100g, sampled deterministically per ingredient         |
| `volume_ml_per_100g`   | NUMERIC | Liquid volume per 100g, non-null only for liquid groups           |
| `dietary_class`        | TEXT    | One of `vegan`, `vegetarian`, `meat`                              |
| `allergen_gluten`      | INTEGER | 0 or 1                                                            |
| `allergen_nuts`        | INTEGER | 0 or 1                                                            |
| `allergen_dairy`       | INTEGER | 0 or 1                                                            |
| `is_available`         | INTEGER | 0 or 1; only `is_available=1` rows should be considered available |


### Loading it

```bash
# DuckDB CLI
duckdb products.duckdb
# SELECT COUNT(*) FROM products;
```

```python
# Python
import duckdb
con = duckdb.connect("products.duckdb")
con.sql("SELECT * FROM products WHERE dietary_class = 'vegan' LIMIT 5").show()
```

```python
# Or just CSV + pandas
import pandas as pd
df = pd.read_csv("products.csv")
```

### What's in there

- **3,137 rows** across **29 ingredient groups**.
- Diet split: **59% / 22% / 19%** (vegan / vegetarian / meat).
- Allergen prevalence: 5.7% contain gluten, 3.6% nuts, 19.1% dairy.
- `volume_ml_per_100g` **is null for non-liquids.** That's expected, not a data error.
- **The catalogue is synthetic and deliberately regular.** Making the data easy to digest and work with was a conscious choice, so you can spend your time budget on the system, not on data cleaning. Feel free to lean on that regularity (consistent naming, stable availability) rather than designing for a messy, multilingual, live catalogue. If you want to discuss how your design would change for real-world data, the presentation is the place for it.
- **Enriching the catalogue is fair game.** If you find it useful to derive or augment the data in some way (normalising ingredient groups, tagging products, etc.), feel free to do so. The same goes for external resources: pulling a library of common dishes or menu structures from online and normalising it into your own schema is fine.

## Your Task

Build a system that produces a **week of canteen mains**: Monday through Friday, two tracks per day (one meat, one vegetarian), grounded in the supplied product catalogue. Note that the catalogue gives you *products*, not dishes. Going from a bag of ingredients to a coherent week of dishes is part of the work. 

The shape is deliberately broad. You decide how to break the problem up, what the LLM does vs. what deterministic code does, and how the pieces fit together. We want to see your design thinking, not a specific architecture.

### What "done" looks like

A weekly plan covering Mon–Fri, with both tracks filled in for each day, where every dish is:

- grounded in real products from the catalogue,
- on the correct track: the meat track uses `dietary_class = 'meat'`, the vegetarian track uses `vegan` or `vegetarian`,
- internally consistent: quantities are positive, the dish makes sense as a main, allergen flags are correct.

> **What counts as a "main dish"?** Treat a main as a reasonably complete plate: a carb base (e.g. rice, pasta, potatoes, bread), a protein component (meat, fish, legumes, tofu, etc.), some vegetables, and ideally a sauce or dressing to tie it together. You don't need to enforce this rigidly but feel free to use it as a guide for what a sensible, balanced main looks like, and decide for yourself how strictly to validate it.

### Requirements

1. **Grounded in products.** Your system must discover ingredients by querying the catalogue: semantic search, filtered SQL, keyword filter, however you like. It should not invent products.
2. **Structured output + validation.** The weekly plan must come back as structured JSON. Validate that every `product_id` actually exists, that quantities make sense, and that track constraints (meat track = meat, veggie track = no meat) hold. The right place to draw the line between "LLM does it" and "code checks it" is part of what we're assessing.
3. **Graceful failure.** When constraints are unsatisfiable, the LLM hallucinates a product, the output JSON is malformed, or the catalogue can't fill a slot, your system should fail in a way that's actually useful to the user, not silent or cryptic.
4. **Weekly summary export.** Produce a weekly summary covering total cost per track, allergen overview, and calorie distribution, in a format that can be handed to a chef (e.g. PDF, CSV, Markdown, printable HTML).

### Looking ahead, extensions to think about (not to build)

The canteen has already floated several follow-up features. You don't need to implement these, but be ready to talk through how you'd approach each one in the interview. A few slides in your presentation is enough.

1. **Pasta Wednesdays.** The meat track on Wednesdays should always be a pasta-based dish. The vegetarian track is unaffected.
2. **No repeats within four weeks.** Across rolling 4-week windows, a given dish shouldn't appear more than once on the same track.
3. **Avoid near-duplicates within a track.** Within a single week, the two meat dishes (or two veggie dishes on consecutive days) shouldn't be near-duplicates of each other, e.g. two pasta-with-tomato-sauce variants. How would you define "near-duplicate"?
4. **Additional capabilities.** Beyond the weekly plan and summary, the canteen team has asked about a few follow-on capabilities. How would you approach each?
  - A "swap this dish" follow-up that replaces one track entry with an alternative.
  - A self-critique pass that flags implausible quantities, pairings, or repetitive choices before returning.
  - An ingredient-substitution suggestion when a chosen product turns out to be unavailable (`is_available = 0`).
5. **Evaluation.** How would you build a lightweight way to evaluate whether the output is correct? Think about test cases with expected properties, automated checks on structural validity, or a structured manual review approach. We care about how you think about correctness more than coverage.

We're interested in the shape of your approach: where does the LLM help, where does deterministic code, what state needs to persist, what would you measure?

## Constraints and Guidance

- **Time budget: 4–8 hours.** This is a focused exercise, not a weekend project. If you find yourself going over, stop and write down what you'd do next.
- Use any LLM API you prefer (OpenAI, Anthropic, open-source, etc.). Free trial credits work fine.
- Use any language and framework. Python, TypeScript, or other, whatever lets you move quickly.
- **A small web app is encouraged** but not required. A single page where you can enter constraints, watch the agent run, and inspect the output makes the demo conversation much easier. Streamlit, Gradio, FastAPI + plain HTML, Next.js, Flask, pick what you can ship fast.
- A working, focused solution beats a sprawling, half-working one.
- AI coding tools are welcome and encouraged. We care about the end result and your decisions, not whether you typed every line.

## Deliverables

1. **Working code** in a Git repository. Include a short README with setup instructions only.
2. **A presentation** to walk us through in the follow-up interview, covering: what design decisions you made and why, what you learned, what you would improve or change with more time, how you approached the evaluation problem, and how you'd tackle the "looking ahead" extensions. You're welcome to use AI to help build the deck, but the storyline and reasoning need to be your own; we'll notice when they're not.

Please send both deliverables (repo access + deck) to your point of contact and the other interview participants **by end of the day before the interview** at the latest.

At the interview itself, expect a **short demo** of the engine in action, followed by a **short presentation** of your architectural decisions, learnings, and reflections. Plan for **about 20 minutes for demo and presentation combined**; the remaining time is for digging into your code and thinking together, questions about your motivation, and any open questions from your side.

## How We Evaluate

We are not looking for a production-ready product. We want to understand how you think and build.


| Criteria                | What we look for                                                                                                                                  |
| ----------------------- | ------------------------------------------------------------------------------------------------------------------------------------------------- |
| **System Design**       | Is the boundary between LLM and deterministic code (validation, search, assembly) clean? Is it clear how the pieces fit together and why?         |
| **Error Handling**      | When the LLM hallucinates a product, returns malformed JSON, or constraints are unsatisfiable, does the system fail gracefully and informatively? |
| **Code Quality**        | Is the code readable, well-organised, and something you'd be comfortable handing to a colleague?                                                  |
| **Evaluation Thinking** | Have you thought about how to verify correctness? We care about the approach more than the coverage.                                              |
| **Pragmatism**          | Did you make sensible trade-offs? Did you focus your effort where it matters most for a 4–8h budget?                                              |


## Questions?

If anything is unclear, don't hesitate to reach out to your point of contact at Heyra. We'd rather you ask than make assumptions. 

Good luck, we're looking forward to seeing what you build.