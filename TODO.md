# TODO

## Open

- [ ] **Add the catalogue audit to the repo.** Put the data-audit scripts (currently only in a temporary folder) into `scripts/audit_catalogue.py`, with a short findings note. Waiting until we've decided how it fits the project.
- [ ] **Ask Heyra about the missing "caveats" section.** The schema says cost is "synthesized, see caveats", but the brief has no caveats section.
- [ ] **Handle the wrong allergen flags.** The catalogue's dairy, gluten and nut flags are wrong for dozens of products (see `PROJECT_LOG.md`, 2026-12-17). Plan: a correction layer that only ever *adds* flags, based on name keywords and a short manual override list.
- [ ] **Decide how to treat fish and seafood.** They're classed `meat`, so they can only go on the meat track. Probably fine, but say so in the presentation.
- [ ] **Decide on missing allergens.** There's no egg, soy, fish or shellfish column. Either derive them or state it as a limitation in the summary.

## Later

- [ ] Replace the placeholder "Setup" section in `README.md` once there is code.
- [ ] Give Heyra repo access (the repo is private) by end of day before the interview.
