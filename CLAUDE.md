# CLAUDE.md

Cloudless Multiroom Thermostat: a Home Assistant custom integration (Python 3.14) plus a Lovelace card (JS). Maintainer: Bb (`BarBaar44`), who has no programming background: explain choices plainly, push back when something is a bad idea. Read `docs/how-we-work.md` for the process.

## Layout

- `custom_components/cloudless_multiroom_thermostat/`: the integration. Pure logic in `logic.py`, `schedule.py`, `decision.py`; learning in `learning/` (`*_core.py` are pure, `runner*.py` run them); HA platforms (`climate.py`, `sensor.py`, ...); `translations/` (en, nl); `manifest.json` (version).
- `frontend/src/`: the card's sources, ES modules, one per part of the card. The class `HeatingControlCard` is in `card.js`; its other methods live in mixin objects (`rows.js`, `boiler.js`, ...) copied onto it, declared for the type check in `frontend/card-mixins.d.ts`. `npm run build` bundles them into `custom_components/.../www/heating-control-card.js`, the one file the integration serves: never edit that file by hand, rebuild and commit it.
- `thermostat.yaml`: ESPHome boiler thermostat config. `dev/`: Docker test HA with a simulated house (`dev/README.md`). `docs/`: user docs, one page per topic; also the website (`mkdocs.yml`: add a new page to its `nav`; link to files outside `docs/` with a full GitHub address). `glossary/`: Dutch term list.
- `tests/`: pytest, including closed-loop runs against the simulated house.

## Commands

Run from the repo root. Install: `pip install -r requirements_test.txt`, and `cd frontend && npm install`.

- Tests: `python -m pytest -q --cov --cov-report=term` (slow weekly runs: `-m slow`). Re-run only failing tests while fixing.
- Coverage: at least 97 % total and 95 % per module (`python dev/coverage_per_module.py`). Never lower the floor.
- Lint: `ruff check custom_components tests dev` and `ruff format --check custom_components tests dev`. Max function complexity 10: split, do not raise it.
- Types: `mypy` (strict, every function fully annotated).
- Shell: `shellcheck dev/vm/*.sh`. shellcheck-py is unpinned in CI, so new releases can turn lint red.
- Card, in `frontend/`: `npm run build` after every change in `src/` (CI runs `npm run build:check`), `npm run lint`, `npm run format:check`, `npm run typecheck`, `npm test`, `npm run coverage`. Also `node --check` on the built card file. `npm run lint` includes the rule `card/escaped-html` (`frontend/eslint-rules/`): every `${...}` in an HTML template must be `esc(...)`, a number formatter or an audited HTML builder. Wrap new values in `esc()`; extend the allow-lists in the rule only for a helper that escapes inside itself.

## Rules for every change

- One issue per PR, linked with `Fixes #N` in the PR body. Fixes get the `bug` label. Create the issue first.
- Read the design rules in `docs/architecture.md` before designing a change. A new feature's issue says which rules it touches; never widen a listed gap, and close the gap's entry when you fix it.
- Branch names: `feat/<issue>-<slug>`, `fix/<issue>-<slug>`, `release/X.Y.Z`. Branch off `main`. Keep PRs small.
- A user-visible change updates its docs page and the Dutch text in the same PR. Feature and fix PRs do not touch `CHANGELOG.md` (it conflicted every time): put the user-facing text in the PR description under a "Changelog" heading.
- Dutch strings: write the English and the Dutch together; terms must follow `glossary/`. Bb reviews Dutch; Weblate handles translator edits, so do not hand-fix `nl` files that Weblate owns outside your own change.
- Naming: the product is "Cloudless Multiroom Thermostat" or "Cloudless", never "Heating".
- Never lower thresholds, skip tests or loosen lint to get CI green.

## Milestones and releases

- Fast, small releases. A feature release (2.X) holds at most 5 issues (each with a PR); a patch (2.X.Y) fewer, fixes only. Check the milestone size before adding an issue.
- Each feature release has one theme, shown in the milestone title ("v2.8.0 · Expanding the house card"). Put a new issue in the release whose theme fits.
- When a milestone is full, create the next one (for example 2.3.2 full, new 2.3.3). "Later" is not a dump for unscheduled work; "Waiting for input" is for hardware or tester blockers.
- Docs- or CI-only issues go in the standing milestone "Repo" (no limit, merged whenever ready, no release slot).
- Release prep PR "Prepare vX.Y.Z" (branch `release/X.Y.Z`): version in `manifest.json` and the `VERSION` const in `frontend/src/util.js` (then `npm run build`), the merged PRs' "Changelog" texts (and anything under Unreleased) collected into a CHANGELOG section with a short intro, ROADMAP line. Bb merges, tags and publishes himself.

## GitHub etiquette

- Never post comments, replies or reviews on issues or PRs opened by others. That is Bb's job. Draft text for him only when asked.
- Open PRs as drafts, assign `BarBaar44` and request his review. Bb merges; never merge yourself.
- Do not watch or poll CI after pushing. Stop and let Bb check the PR.
- Save credits: one short thread per issue, ending when its PR is up. Put state in the PR body so a fresh session can resume.
