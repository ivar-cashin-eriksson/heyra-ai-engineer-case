# Heyra AI Engineer Case: Canteen Menu Planning Engine

## Setup

Needs [uv](https://docs.astral.sh/uv/) and Node.js 20+.

```bash
uv sync                                   # Python dependencies
cd webapp/frontend && npm install && cd - # web app dependencies
```

## Let Claude pick the week (optional)

Copy `.env.example` to `.env`, add an Anthropic API key and restart the API. Then switch on "Use Claude" on the page. It's off on every page load because calls cost money; "Random recipes" needs no key. The tests never call it.

## Run the web app

In two terminals, from the repo root:

```bash
uv run uvicorn webapp.api:app --port 8010
cd webapp/frontend && npm run dev         # http://localhost:5180
```

To rebuild the sample weeks: `uv run python webapp/make_fixture.py`.

To rebuild the recipe library: `uv run python -m engine.build_library`. Tests: `uv run python -m pytest`.

## Layout

- `case/`: the case brief. `data/`: the product catalogue.
- `engine/`: the planner. `data/recipes/`: 100 recipes from [TheMealDB](https://www.themealdb.com), mapped to the catalogue.
- `webapp/`: the demo web app and its API. The frontend is vibed and unreviewed; see `webapp/README.md` for what was steered and what wasn't.
- `fixtures/weeks/`: hand-picked sample weeks, from before the engine existed.
