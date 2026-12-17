# TODO

## Open

- [ ] **Add the catalogue audit to the repo.** Put the data-audit scripts (currently only in a temporary folder) into `scripts/audit_catalogue.py`, with a short findings note. Waiting until we've decided how it fits the project.
- [ ] **Ask Heyra about the missing "caveats" section.** The schema says cost is "synthesized, see caveats", but the brief has no caveats section.
- [ ] **Handle the wrong allergen flags.** The catalogue's dairy, gluten and nut flags are wrong for dozens of products (see `PROJECT_LOG.md`, 2026-12-17). Plan: a correction layer that only ever *adds* flags, based on name keywords and a short manual override list.
- [ ] **Confirm how the track rules are read (state it in the presentation, or ask Heyra).** Read literally, the brief would ban rice or vegetables from a meat dish. Our reading, based on "meat track = meat, veggie track = no meat": the veggie track may contain no `meat` products, and the meat track must contain at least one. Open question: should the meat dish's *protein* have to be `meat`? Otherwise a veggie dish with a dash of fish sauce or Worcestershire would count as a meat dish.
- [ ] **Decide how to treat fish and seafood.** They're classed `meat`, so they can only go on the meat track. Probably fine, but say so in the presentation.
- [ ] **Decide on missing allergens.** There's no egg, soy, fish or shellfish column. Either derive them or state it as a limitation in the summary.

- [ ] **Send Heyra repo access and the deck.** The brief asks for both by end of day before the interview (Thu 17 Dec). The interview is Fri 18 Dec, 10:00, at Heyra's office, with Hendrik and Jonas.
- [ ] **Consider keeping each day's meat and veggie dish similar, so the chefs don't have loads of extra work.** Two unrelated dishes a day means two sets of prep. If both tracks share the carb, vegetables and sauce and only swap the protein, it's one base plus two proteins. Options: a hard rule, or a soft preference (score how many components the pair shares). The third sample week (`fixtures/weeks/2027-01-04.json`) shows what it looks like. Trade-off: less variety for veggie eaters, and it couples the tracks, so "swap this dish" may have to swap both.
- [ ] **Look over the ingredient map.** Claude wrote `data/recipes/ingredient_map.csv`. Start with the 35 rows marked `substitute` (tomato puree is Tomato Sauce, all vinegars are Rice Vinegar).
- [ ] **Show recipe photos in the web app.** Each dish from `POST /plan` has an `image` path such as `/images/53053.jpg`, served by the API (so `/api/images/53053.jpg` from the page).

## Later

- [ ] **Try the LLM pick for real.** It's built and tested with a stand-in client only. Needs `LLM_ENABLED=true`; check with Ivar first, credits are limited.
- [ ] **Measure how alike two dishes are** (embeddings weighted by role) and reject near-duplicates in code. For now only the prompt asks for variety.
- [ ] **Add a wishes box to the web app.** `POST /plan` takes `{"wishes": "..."}`, up to 500 characters.
- [ ] Give Heyra repo access (the repo is private) by end of day before the interview.
