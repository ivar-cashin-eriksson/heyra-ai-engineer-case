# webapp/

The demo web app: a page that plans a week and shows it, and the small API behind it.

All code in this repo was written with an AI coding agent (Claude Code), because of
the time available. The difference is how much I steered and reviewed it:

| Path | How it was made |
|---|---|
| `frontend/` | **Vibed, not reviewed.** One-page app (React, Vite, Tailwind, shadcn/ui, lucide icons): a box for wishes, a switch for Claude, a "Random recipes" and a "Generate" button, and the week as a table. I gave the requirements and looked at the result in the browser, but haven't read the code. |
| `api.py` | Thin glue. `POST /plan` returns a week from the engine, `POST /summary` turns it into a page for the chef, `/images` serves the recipe photos. |
| `make_fixture.py` | Vibed glue, no longer used by the API. Builds `fixtures/weeks/*.json` (three weeks) from hand-picked dishes. Product ids, cost, kcal and allergen flags are looked up in the catalogue, so every product is real. |
| `../engine/` (outside this folder) | **The back end.** Still mainly AI-written given the time, but this is where my design opinions and decisions went. |

The allergen icons show the catalogue's flags plus the missing ones added by
`data/allergen_corrections.csv`. Wrong extra flags are left in (Corn Tortillas are
flagged gluten, for example), because a needless warning does less harm.
