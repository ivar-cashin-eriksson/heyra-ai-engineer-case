# Project log

What was done and why, in order. Newest entries at the bottom.

## 2026-12-17: Project set up

- Moved the case folder from `Downloads\heyra-ai-engineer-case` to `Personal Projects\heyra-ai-engineer-case` and removed the empty Downloads folder. All four files were relevant and kept:
  - `case/CASE.md`, `case/CASE.pdf`: the case brief.
  - `data/products.duckdb`, `data/products.csv`: the product catalogue.
- Added a placeholder `README.md` and a Python `.gitignore`.
- Created a git repo on `main` and a **private** GitHub repo: <https://github.com/ivar-cashin-eriksson/heyra-ai-engineer-case>.
- Git's line-ending conversion treated the PDF as text, which could corrupt it on checkout. Added `.gitattributes` so `.pdf` and `.duckdb` are treated as binary and text uses LF line endings. Checked that the committed PDF and CSV are byte-for-byte the same as the originals.

## 2026-12-17: Checked the brief against the data

Read the PDF and Markdown brief (same text) and checked every claim against the data with DuckDB and pandas.

**The brief's numbers are accurate:**

- 3,137 rows and 29 ingredient groups.
- Diet split 58.75 / 21.80 / 19.45 % (brief: 59 / 22 / 19).
- Allergens: 5.71 % gluten, 3.57 % nuts, 19.13 % dairy (brief: 5.7 / 3.6 / 19.1).
- The DuckDB file and the CSV contain identical rows.
- Structure is clean: unique IDs 1–3137 with no gaps, no duplicate names, no stray whitespace, no unexpected nulls. 178 products (5.7 %) are unavailable.

**Gaps in the brief:**

- The cost column says "see caveats", but there is no caveats section.
- `volume_ml_per_100g` is set by whole ingredient group, not by product, so butter, ghee and yogurts have a volume. Every value is 95–110 ml per 100 g, so it's not a usable density.
- Calories carry random noise of about ±40 kcal per variant. Full-fat is lower than low-fat in 21 of 37 pairs, and 17 oils or ghees exceed 900 kcal, which is physically impossible.
- Cost looks random within each group: organic products are cheaper than the plain version in 193 of 391 pairs.

**Allergen and diet flags are wrong in places.** The pattern suggests keyword matching on product names. Variants ("Organic X", "Sliced X") always copy the base product's flags, so each mistake is repeated across the variants.

- Dairy marked present when it isn't: Butternut Squash, Butter Beans, seed butters, and 24 plant milks (Pistachio, Walnut, Quinoa, Flax, Sesame, Tigernut, Spelt, Banana).
- Dairy missing, and wrongly classed vegan: every goat product (milk, cheese, brie, yogurt, butter), Peach Yogurt, European-style Butter.
- Other dairy errors: Spinach Ricotta Ravioli, Carbonara Sauce and Caesar Dressing are missing dairy. Vegan Mozzarella is classed vegetarian with dairy.
- Gluten missing: Freekeh, Kamut, Triticale, Atta flour. Gluten wrongly flagged: buckwheat, Shirataki Noodles. Contradictory names: "Gluten-free Rye Bread", "Gluten-free Whole Wheat Sandwich Bread".
- Nuts: Water Chestnuts are flagged (wrong). Pesto is not flagged (debatable).
- No meat product is classed vegan or vegetarian, so the meat/veggie track check is safe. Fish and seafood are classed `meat`. Thai curry pastes, Worcestershire sauce and dashi are `meat` (fish- or shellfish-based).
- There's no egg, soy, fish or shellfish allergen column.

**Conclusion:** track rules can rely on `dietary_class`. Allergen flags need a correction layer before the summary can claim they're correct. Cost and calories are fine as rough totals only.

The check used keyword matching and spot checks, not a read of every row, so there are likely more errors. The audit scripts aren't in the repo yet (see `TODO.md`).

## 2026-12-17: How to read the track rules

The brief says the meat track "uses `dietary_class = 'meat'`" and the veggie track "uses `vegan` or `vegetarian`". Read literally, a meat dish couldn't contain rice or vegetables, which contradicts the brief's own definition of a main (carb, protein, vegetables, sauce). The requirements section is more precise: "meat track = meat, veggie track = no meat".

**Our reading:**

- Veggie track: a hard rule. No product in the dish may be `meat`.
- Meat track: at least one product must be `meat`. Every other product may be any class.

**Open question:** should the meat dish's *protein* have to be `meat`? Otherwise a meat-sauced vegetable dish (fish sauce, Worcestershire) would pass. Added to `TODO.md`.

## 2026-12-17: Vibed web app with a sample week

Interview confirmed by email: Fri 18 Dec, 10:00, at Heyra's office, 60 minutes. Hendrik said there's no need to put in the full 4 hours.

**Decision:** keep a visible line between what I build myself and what's AI-generated. Everything AI-generated goes in `vibed/`, explained in `vibed/README.md`.

Built in `vibed/`, using the same stack as my unapply project (React, Vite, Tailwind, shadcn/ui, lucide icons; FastAPI with uv):

- `make_fixture.py` builds `fixtures/week_plan.json` from 10 hand-picked dishes. Every product is looked up by exact name in the catalogue, and the script checks the track rule (meat dish has a `meat` product, veggie dish has none).
- `api.py`: `POST /plan` returns the fixture after a short pause.
- `frontend/`: one page with a "Generate meals" button, then the week as a table (days × tracks). It shows kcal, cost and allergen icons per dish, the products behind each dish, and weekly totals per track.
- Runs on ports 8010 (API) and 5180 (web) so it doesn't clash with unapply.

More flag errors turned up while building the fixture: Tikka Masala Sauce and Hollandaise Sauce have no dairy flag, and Teriyaki Sauce has no gluten flag. The page shows the catalogue's flags as they are.

## 2026-12-17: More sample weeks, allergens per product

- The product list under each dish now shows each product's allergen icons, so you can see which product a dish's allergen comes from.
- There are now three sample weeks in `fixtures/weeks/` (one file per week), and "Generate" cycles through them.
- The third week tries out an idea: each day's meat and veggie dish share the carb, vegetables and sauce, and only the protein differs (chicken curry and chickpea curry, for example). Less extra work for the chefs. Added to `TODO.md` as something to consider for the engine.
- Another flag error: Corn Tortillas are flagged gluten (corn has none).

## 2026-12-17: Local recipe library (TheMealDB) mapped to the catalogue

**Decision:** the LLM picks the week from a local library of real recipes. It never invents a dish, a product or an amount. Code builds the JSON from the chosen recipes.

**Why TheMealDB:** small but curated, with amounts, categories and photos. The Food.com dump (about 1M rows) has amounts without units. RecipeNLG is limited to non-commercial research and education.

**What's in `data/recipes/`:**

- `recipes.json` and `images/`: 100 recipes (50 meat or fish, 50 veggie) with photos, downloaded by `engine/fetch_recipes.py`.
- `ingredient_map.csv`: 344 recipe ingredients mapped to catalogue products. 304 match, 35 are the closest substitute, 5 have no product (water, three wines, cocoa). Also holds typical weights ("1 onion" = 110 g). Claude wrote the map; it needs a human look.
- `sides.csv`: a carb for the 37 recipes that have none of their own (rice with rendang, for example).
- `library.json`: what the planner reads. Built by `engine/build_library.py`, which leaves out any recipe that breaks a rule.

**Problems found in TheMealDB:**

- 14 of its 107 vegetarian or vegan recipes contain meat or fish, so the track is checked by code against the catalogue's `dietary_class`.
- Its "Beef Mandi" lists no beef. The build check caught it.
- Catalogue curry pastes are classed `meat`, which rules out an otherwise vegetarian Thai soup.

**Assumptions:**

- TheMealDB gives no serving counts. Servings are estimated so a portion lands near 700 kcal and under about 650 g. Portions range from 391 to 829 kcal. Because of this, calories per dish are partly a result of our own target.
- Frying fat is capped at 15 g per portion.
- The meat track needs meat or fish as the *protein*, not just in a sauce. This settles the open question above.

## 2026-12-17: Renamed `vibed/` to `webapp/`

`vibed/` suggested that only that folder was AI-written, but everything is, given the time. The real line is between code I haven't looked at and code I've steered:

- `webapp/frontend/`: vibed, not reviewed.
- `webapp/api.py`, `webapp/make_fixture.py`: vibed glue.
- `engine/`: the back end. Still mainly AI-written, but where my design opinions went.

`webapp/README.md` spells this out. The API now runs as `uv run uvicorn webapp.api:app --port 8010`.


## 2026-12-17: Back end, first version: a random week

`POST /plan` now returns a week from the engine instead of a sample week: 5 random recipes per track from the library, no repeats.

- **Picking and building are separate** (`engine/plan.py`). `pick_random` returns recipes and `make_plan` turns them into JSON. The LLM will replace only the first part, so it never touches products, amounts or sums.
- Cost, calories and allergens are worked out from the catalogue on each request. Allergens are still the catalogue's own flags, errors included.
- The JSON keeps the shape the web app already reads, and adds the recipe id, photo, cuisine, source link, the recipe's own name for each ingredient, whether the product is a match, a substitute or an added side, and ingredients the catalogue lacks (wine).
- Stock is checked on each request. If a track can't be filled, the API answers 422 with a message saying which one and how many dishes are possible.
- Veggie recipes without a protein are skipped for now (41 of 50 left).

## 2026-12-17: The LLM can pick the week, switched off by default

- `engine/llm_pick.py`: Claude sees one line per recipe (name, cuisine, main products, calories, cost, allergens) plus the canteen's wishes. It returns ten recipe ids and a short reason. Code does the rest.
- **Code checks the ids:** five per track, on the right track, no repeats, nothing invented. A bad answer goes back once with what was wrong. If the second try fails too, the user gets an explanation.
- **Off by default** (`LLM_ENABLED=false`) because credits are limited. The week is then picked at random. One click makes at most two calls, each with at most 4,000 tokens of output. Tests use a stand-in client.
- Not tried against the real API yet.
- Decided: veggie recipes without a protein are left out for good (41 of 50 left).

## 2026-12-17: Recipe photos in the web app

- `main` now includes the `vibed/` to `webapp/` rename. The `investigation` branch is retired.
- On `feat/recipe-images-ui` (branched from `feat/planner`, because the photos come from the planner's API), the page now shows the planner's real output:
  - A photo for each dish, its category and cuisine, and a link to the original recipe.
  - In the product list: which products stand in for a recipe ingredient ("Tomato Sauce · for tomato puree"), and which are sides the planner added.
  - Recipe ingredients the catalogue can't supply.
- Errors are clearer. When the planner can't fill a week (422), the page shows its message. If the API is down, the page says how to start it.


## 2026-12-17: Wishes and a Claude switch on the page

- The page has a box for the canteen's wishes, a "Use Claude" switch, a "Generate" button for Claude's week and a "Random recipes" button.
- **The switch replaces `LLM_ENABLED`.** It's off on every page load, and "Generate" can't be clicked until it's on. The API also picks at random unless a request sets `use_llm`.
- Checked in a browser against a stand-in for Claude. Still not tried against the real API.

## 2026-12-17: Allergen corrections

- `data/allergen_corrections.csv` lists 192 missing flags on 176 products (93 gluten, 84 dairy, 15 nuts), each with a reason. Claude wrote it from general food knowledge; it hasn't been reviewed.
- `load_products()` applies it in memory, so every total, the page and the prompt use it. The database is unchanged.
- **Corrections only add flags.** A row that doesn't match the catalogue stops the planner, because skipping it would silently lose a warning.
- One cause of the errors: the flags look like they come from matching letters inside names. "Goat" contains "oat" and "European" contains "pea", so both were treated as plant-based and have no dairy flag.
- Effect: 3 of the 91 usable dishes gained a flag.

## 2026-12-17: First real Claude runs

- Ivar ran it from the page and it worked. Claude Code then made one run with Haiku 5.5: 3 seconds, 5,767 tokens in and 158 out, under $0.001. The ids were valid on the first try.
- Wishes: "No pork all week, and fish on Friday." **Both were broken, and Claude's reason said both were met.** The salmon was on Monday, and Thursday's Beef Bourguignon contains bacon, which the prompt doesn't list because it only shows a dish's main products.
- Takeaway: code guarantees the structure, but nothing checks the wishes yet, and the model's own explanation can't be trusted as a check.

## 2026-12-17: One call per track, a separate wish check, and the chef's summary

- **Picking** (`engine/llm_pick.py`) is now one call per track, run side by side. Each sees only its own track's recipes, with the description and every ingredient, and answers with an id for each weekday by name.
- **Checking** (`engine/llm_review.py`) is a separate last call. It splits the request into wishes and lists the dishes that break each one. The page shows the list and flags the dishes. It never changes the week, and it's skipped when there are no wishes. If it fails, the week is still returned and marked as not checked.
- **Summary** (`engine/summary.py`): "Download summary" saves a printable page with cost, allergens and calories per track, the wish check, and the products for each dish.
- One click is now 3 calls, at most 5.
- **Real run with Haiku 5.5**, same wishes as before ("No pork all week, and fish on Friday."): 8 seconds, about $0.003. The salmon was on Friday this time. The picker still chose Beef Bourguignon, although bacon was in the ingredients it saw. The check caught it and flagged that dish.
- Takeaway: a separate check found what the picker missed, in this one run. That's a single example, not a measured hit rate.

## 2026-12-17: Contradicting wishes, and wishes we can't confirm

Ivar asked for "a completely muslim friendly plan with fish on friday and pork on monday". The week came back with "Muslim friendly: met", although the catalogue doesn't say whether meat is halal, and the contradiction only showed after a full plan.

- **Contradictions** (`engine/llm_wishes.py`): a short first call looks for wishes that no menu could meet. If it finds any, nothing is planned and the page asks the canteen to choose. "Plan anyway" skips this, in case Claude is wrong.
- **"Can't confirm"** is a third result next to met and not met. It says what the chef has to check.
- One click is now 4 calls, at most 6. With contradicting wishes it's 1.
- **Real run with Haiku 5.5**, same request: the contradiction was caught in 3 seconds, for about $0.0001. With "Plan anyway", Muslim friendly became "can't confirm" (halal slaughter, stocks, rennet, alcohol) and the whole run cost about $0.004.
- **Still wrong:** the picker left out fish on Friday again, with Beef stroganoff instead. The check flagged it.

## 2026-12-17: A second try when a wish is broken

- `engine/llm_plan.py` now runs the steps: pick, check, and if a wish is broken, pick once more and check again. Only the tracks with a problem are picked again, and Claude sees its first week and what was wrong with it.
- **Code decides which week to keep.** The second week is only used if it breaks fewer wishes. If it doesn't, or if the second try fails, the first week stays, with its flags. The page says which of these happened.
- If wishes contradict each other and the canteen plans anyway, religion, allergies and diet come first.
- One click is 4 calls when all wishes are met, usually 6 or 7 when one is broken, and never more than 11.
- Not tried against the real API yet.

## 2026-12-17: Last real run, and the merge to main

- Request: "I want a completely muslim friendly plan with fish on friday", on Haiku 5.5. 14 seconds, about $0.004, no errors, no pork or alcohol products in the week.
- **The check was wrong this time.** Friday's meat dish was Thai Green Curry, a chicken dish whose only fish is fish sauce, and the check called "fish on Friday" met. Because nothing was flagged, the second try didn't start.
- Across the real runs, the check caught bacon in a Beef Bourguignon and two missing fish dishes, and missed this one. Good enough to warn, not good enough to trust.
- `feat/wishes-ui` is merged into `main`.
