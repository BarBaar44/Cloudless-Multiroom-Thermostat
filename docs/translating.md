# Translating

The integration's texts are in `custom_components/cloudless_multiroom_thermostat/translations/`: `en.json` is the source, every other file (today `nl.json`) is a translation with the same keys. Translations are done in [Weblate](https://hosted.weblate.org/), which shows the English next to the translation, suggests machine translations and checks every text against the glossary. Weblate sends its changes to this repository as a pull request.

## Rules

- **Every new English text gets its translation in the same pull request.** A missing key fails CI.
- **Placeholders stay as they are.** `{room}`, `{system}` and the like must appear in the translation exactly as in English. CI and Weblate both check this.
- **Use the glossary.** The decided terms per language are in `glossary/<language>.tbx`. Weblate shows them beside each text and marks a text that does not follow them. A term marked forbidden fails CI.

## Dutch terms

| English | Dutch | Never |
|---|---|---|
| schedule | schema (het schema, schema's) | planning |
| overshoot buffer | Doorschietbuffer | overschrijdingsbuffer |
| room | ruimte, ruimtes | kamer (compounds such as kamertemperatuur are fine) |
| heat source | CV (de CV) | warmtebron |
| climate entity (heat source type) | Soort thermostaat | klimaatentiteit |
| target | doeltemperatuur, doeltemperaturen | bare "doel" |
| switch point | schakelmoment | |
| guest mode | gastmode | gastmodus |
| card | dashboard, or Heating Control Card for our card | kaart (Home Assistant's own Markdown-kaart stays) |

To change a term, edit `glossary/nl.tbx` in a pull request (or the glossary in Weblate, which sends it back as a pull request). CI reads the same file, so both stay in step.

## Checks in CI

`tests/test_translations.py` runs with the other tests, without Weblate:

- the same keys as `en.json`, nothing missing and nothing left over;
- the same `{placeholders}` per text;
- no empty texts;
- no forbidden glossary term, as a whole word (`kamer` fails, `kamertemperatuur` passes).

## Weblate setup (maintainer, once)

The project is [cloudless-multiroom-thermostat](https://hosted.weblate.org/projects/cloudless-multiroom-thermostat/) on Hosted Weblate (Libre plan, set up 2026-12-13). How it was set up, for reference:

1. **Project**: *Ask for Libre hosting* on hosted.weblate.org, translation license Apache-2.0.
2. **Component *Integration*** (*Add new translation component → From version control*):
   - Version control system: **GitHub pull request** (Weblate pushes to its own fork and opens a PR; leave push URL and push branch empty)
   - Repository: `https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat`, branch `main`
   - File format **JSON nested structure file**, file mask `custom_components/cloudless_multiroom_thermostat/translations/*.json`
   - Monolingual base language file and template for new translations: `custom_components/cloudless_multiroom_thermostat/translations/en.json`; *Edit base file* off
   - *Settings → Files → File format parameters*: JSON indentation **2**, do not sort keys
   - *Settings → Translation → Translation flags*: `placeholders:r"\{[a-z_]+\}", check-glossary`
   - Add-on *Squash Git commits*: one commit per Weblate PR
3. **Component *Terms*** (*From an existing component*: Integration, so it shares the clone): *Use as a glossary* on, file format **TermBase eXchange file**, file mask `glossary/*.tbx`. Weblate's own empty project glossary stays alongside it; add terms to *Terms*, which is the file in this repository.
4. **Webhook** in GitHub (*Settings → Webhooks*): `https://hosted.weblate.org/hooks/github/`, `application/json`, push events only.
5. **Optional**: machine translation suggestions via DeepL (free API key) under the project's *Automatic suggestions*.

### Working with Weblate pull requests

Weblate's pull request runs the same CI. Merge it before a pull request that changes the same texts in `nl.json`, or Weblate has to merge around it; if it reports a conflict, use *Repository maintenance → Reset* after merging the other change and redo the few edits in Weblate.

## Card

The card is English only for now. When the card gets translations ([#332](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/332)), its files become a third Weblate component in the same project, using the same glossary, and the CI checks cover them too.
