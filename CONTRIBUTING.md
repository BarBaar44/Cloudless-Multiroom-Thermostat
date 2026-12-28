# Contributing

Bug reports, ideas, translations and pull requests are welcome. [How this is built](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/how-we-work/) explains who decides what and how a change gets merged.

## Report a bug or suggest a feature

[Open an issue](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/new/choose) and pick a form. For a bug, check [Troubleshooting](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/troubleshooting/) first and attach the diagnostics file. To help improve the learning features, you can [share your learning data](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/share-learning-data/).

## Translate

Translations are done on [Weblate](https://hosted.weblate.org/engage/cloudless-multiroom-thermostat/), not by editing files. See [Translating](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/translating/).

## Try a beta

Now and then a release is first published as a pre-release on the [Releases page](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/releases). Its notes say what is new. A beta is not for daily use yet: make a Home Assistant backup first. To go back, redownload the latest normal version in HACS. Report what you find with the bug form, with the beta's version number.

## Send a pull request

1. **Start with an issue.** Every pull request has its own, so agree on the change there before writing it.
2. **Branch off `main`** and keep it small: one issue per pull request, linked with `Fixes #N`.
3. **Include the docs** for anything a user sees or does, and the Dutch text for every new English one (terms in [`glossary/`](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/tree/main/glossary)).
4. **Don't edit `CHANGELOG.md`.** Write the text for users under a `Changelog` heading in the pull request description.
5. **Card changes** go in `frontend/src/`. Run `npm run build` and commit the built file too.
6. **Test it.** [`dev/`](https://barbaar44.github.io/Cloudless-Multiroom-Thermostat/test-setup/) gives you a Home Assistant with a simulated house, so no real heating is needed.

The maintainer reviews every pull request, tests it where needed, and is the only one who merges.

The [Tests](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/.github/workflows/tests.yaml) and [Validate](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/.github/workflows/validate.yaml) workflows must pass. To run the main checks yourself (Python 3.14):

```bash
pip install -r requirements_test.txt
python -m pytest -q --cov && python dev/coverage_per_module.py
ruff check custom_components tests dev && ruff format --check custom_components tests dev
mypy
```

For the card: `cd frontend && npm install`, then `npm run build:check`, `lint`, `format:check`, `typecheck` and `coverage` (each with `npm run`).

## How releases are planned

Releases are small and come often. Each is a [milestone](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/milestones), and every open issue has one.

- **Feature release (2.X.0):** at most 5 issues. **Patch release (2.X.Y):** bug fixes only, and fewer. User requests can move an issue into a release, and then another moves out. GitHub's milestone counter also counts pull requests, so it reads higher.
- **One theme per feature release,** shown in the milestone title (for example "v2.8.0 · Expanding the house card"). A new issue goes to the release whose theme fits.
- **When a milestone is full,** the next one is created, so planned work stays scheduled.
- **Repo:** changes to docs, CI or upkeep that leave the integration as it is. No limit, merged when ready, no release needed.
- **Waiting for input:** blocked on hardware or a tester. **Later:** ideas with no plan yet.

To publish, a "Prepare vX.Y.Z" pull request raises the version (`manifest.json` and the card's `VERSION`), collects the changelog texts into `CHANGELOG.md` and updates the [roadmap](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/blob/main/ROADMAP.md). The maintainer merges, tags and publishes, the release notes and the HACS zip file are added automatically, and the milestone is closed.
