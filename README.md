# Heyra AI Engineer Case: Canteen Menu Planning Engine

## Setup

Needs [uv](https://docs.astral.sh/uv/) and Node.js 20+.

```bash
uv sync                                   # Python dependencies
cd vibed/frontend && npm install && cd -  # web app dependencies
```

## Run the web app

In two terminals, from the repo root:

```bash
uv run uvicorn vibed.api:app --port 8010
cd vibed/frontend && npm run dev          # http://localhost:5180
```

To rebuild the sample weeks: `uv run python vibed/make_fixture.py`.

To rebuild the recipe library: `uv run python -m engine.build_library`. Tests: `uv run python -m pytest`.

## Layout

- `case/`: the case brief. `data/`: the product catalogue.
- `engine/`: the planner. `data/recipes/`: 100 recipes from [TheMealDB](https://www.themealdb.com), mapped to the catalogue.
- `vibed/`: AI-generated demo code (web app, API, fixture builder). See `vibed/README.md`.
- `fixtures/weeks/`: sample weeks built from real catalogue products. Each click on "Generate" shows the next one.
