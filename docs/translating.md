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
| card | dashboard, or Heating Control Card for our card | kaart (Home Assistant's own Markdown-kaart stays) |

To change a term, edit `glossary/nl.tbx` in a pull request (or the glossary in Weblate, which sends it back as a pull request). CI reads the same file, so both stay in step.

## Checks in CI

`tests/test_translations.py` runs with the other tests, without Weblate:

- the same keys as `en.json`, nothing missing and nothing left over;
- the same `{placeholders}` per text;
- no empty texts;
- no forbidden glossary term, as a whole word (`kamer` fails, `kamertemperatuur` passes).

## Weblate setup (maintainer, once)

On [Hosted Weblate](https://hosted.weblate.org/), sign in with GitHub, then:

1. **Add project**: name *Cloudless Multiroom Thermostat*, website the GitHub repository. Ask for the free Libre hosting plan.
2. **Add component** *Integration*, from version control:
   - Version control system: **GitHub pull request** (Weblate pushes to its own fork and opens a PR; it needs no write access here)
   - Repository: `https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat`, branch `main`
   - File format: **JSON nested structure file**
   - File mask: `custom_components/cloudless_multiroom_thermostat/translations/*.json`
   - Monolingual base language file: `custom_components/cloudless_multiroom_thermostat/translations/en.json`
   - Translation flags: `placeholders:r"\{[a-z_]+\}", check-glossary`
3. **Add component** *Glossary*, same repository (choose "from existing component" to share the clone):
   - File format: **TBX file**, file mask `glossary/*.tbx`, source language English
   - Turn on **Use as a glossary**
4. **Add-ons** on *Integration*: **Customize JSON output** with indentation 2 and sorting off, so Weblate keeps the file layout and the diffs small.
5. **Automatic suggestions** (project settings): turn on the Weblate translation memory; add DeepL with a free DeepL API key for machine translation suggestions.
6. **Webhook**: in the GitHub repository, *Settings → Webhooks → Add webhook*, payload URL `https://hosted.weblate.org/hooks/github/`, content type `application/json`, just the push event. Weblate then pulls every change on `main` right away.

### Working with Weblate pull requests

Weblate's pull request runs the same CI. Merge it before a pull request that changes the same texts in `nl.json`, or Weblate has to merge around it; if it reports a conflict, use *Repository maintenance → Reset* after merging the other change and redo the few edits in Weblate.

## Card

The card is English only for now. When the card gets translations ([#332](https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/332)), its files become a third Weblate component in the same project, using the same glossary, and the CI checks cover them too.
