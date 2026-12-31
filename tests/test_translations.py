"""Every translation matches en.json: no leftover keys and the same placeholders per text.

Only Dutch must also be complete. Another language may lack a new text: Home Assistant shows English.

Dutch also never uses a term the glossary (glossary/nl.tbx, shared with Weblate) marks forbidden.
"""

import json
import re
import xml.etree.ElementTree as ET
from pathlib import Path

import pytest

TRANSLATIONS = Path(__file__).parent.parent / "custom_components" / "cloudless_multiroom_thermostat" / "translations"
PLACEHOLDER = re.compile(r"\{([a-z_]+)\}")
GLOSSARY = Path(__file__).parent.parent / "glossary"
# Fixed names from Home Assistant itself that contain a forbidden word.
ALLOWED = ["Markdown-kaart"]
LANG = "{http://www.w3.org/XML/1998/namespace}lang"


def _flatten(node: dict, prefix: str = "") -> dict[str, str]:
    flat: dict[str, str] = {}
    for key, value in node.items():
        path = f"{prefix}.{key}" if prefix else key
        if isinstance(value, dict):
            flat.update(_flatten(value, path))
        else:
            flat[path] = value
    return flat


def _load(name: str) -> dict[str, str]:
    return _flatten(json.loads((TRANSLATIONS / name).read_text(encoding="utf-8")))


OTHERS = sorted(p.name for p in TRANSLATIONS.glob("*.json") if p.name != "en.json")


def test_dutch_is_there() -> None:
    assert "nl.json" in OTHERS


@pytest.mark.parametrize("name", OTHERS)
def test_no_keys_beyond_english(name: str) -> None:
    english, other = _load("en.json"), _load(name)
    assert sorted(other.keys() - english.keys()) == [], f"not in en.json, left over in {name}"


def test_dutch_is_complete() -> None:
    assert sorted(_load("en.json").keys() - _load("nl.json").keys()) == [], "missing in nl.json"


@pytest.mark.parametrize("name", OTHERS)
def test_same_placeholders_as_english(name: str) -> None:
    english, other = _load("en.json"), _load(name)
    wrong = {
        key: (sorted(set(PLACEHOLDER.findall(text))), sorted(set(PLACEHOLDER.findall(other[key]))))
        for key, text in english.items()
        if key in other and set(PLACEHOLDER.findall(text)) != set(PLACEHOLDER.findall(other[key]))
    }
    assert wrong == {}


@pytest.mark.parametrize("name", OTHERS)
def test_no_empty_texts(name: str) -> None:
    assert [key for key, text in _load(name).items() if not text.strip()] == []


def _forbidden(language: str) -> list[str]:
    """The terms the glossary marks forbidden for this language."""
    root = ET.parse(GLOSSARY / f"{language}.tbx").getroot()
    return [
        tig.findtext("term", "")
        for lang_set in root.iter("langSet")
        if lang_set.get(LANG) == language
        for tig in lang_set.iter("tig")
        if tig.findtext("termNote") == "forbidden"
    ]


def test_glossary_has_forbidden_terms() -> None:
    assert {"kamer", "warmtebron", "planning", "klimaatentiteit", "kaart", "doel"} <= set(_forbidden("nl"))


@pytest.mark.parametrize(
    "name", sorted(p.name for p in TRANSLATIONS.glob("*.json") if (GLOSSARY / f"{p.stem}.tbx").exists())
)
def test_no_forbidden_terms(name: str) -> None:
    """Whole words only: kamertemperatuur is fine, kamer is not."""
    terms = _forbidden(name.removesuffix(".json"))
    if not terms:
        return  # an empty pattern would match every text
    pattern = re.compile(r"\b(" + "|".join(re.escape(term) for term in terms) + r")\b", re.IGNORECASE)
    found = {}
    for key, text in _load(name).items():
        for allowed in ALLOWED:
            text = text.replace(allowed, "")
        if hits := pattern.findall(text):
            found[key] = hits
    assert found == {}, "forbidden glossary terms (glossary/*.tbx)"
