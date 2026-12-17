# vibed/

Everything in this folder was generated with an AI coding agent (Claude Code), with
little or no hand review. It's here to make the demo pleasant, not to be judged as
my own code. The hand-written planning engine lives outside this folder.

| Path | What it is |
|---|---|
| `frontend/` | One-page web app (React, Vite, Tailwind, shadcn/ui, lucide icons). A "Generate meals" button and the week as a table. |
| `api.py` | Thin FastAPI layer. `POST /plan` cycles through the sample weeks for now; it will call the engine once it exists. |
| `make_fixture.py` | Builds `fixtures/weeks/*.json` (three weeks) from hand-picked dishes. Product ids, cost, kcal and allergen flags are looked up in the catalogue, so every product is real. |

The allergen icons show the catalogue's flags as they are. Several are wrong (for
example Tikka Masala Sauce and Hollandaise Sauce have no dairy flag, and Corn
Tortillas are flagged gluten); correcting
them belongs to the engine, not the UI.
