"""Every translation matches en.json: the same keys and the same placeholders per text."""

import json
import re
from pathlib import Path

import pytest

TRANSLATIONS = Path(__file__).parent.parent / "custom_components" / "cloudless_multiroom_thermostat" / "translations"
PLACEHOLDER = re.compile(r"\{([a-z_]+)\}")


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
def test_same_keys_as_english(name: str) -> None:
    english, other = _load("en.json"), _load(name)
    assert sorted(english.keys() - other.keys()) == [], f"missing in {name}"
    assert sorted(other.keys() - english.keys()) == [], f"not in en.json, left over in {name}"


@pytest.mark.parametrize("name", OTHERS)
def test_same_placeholders_as_english(name: str) -> None:
    english, other = _load("en.json"), _load(name)
    wrong = {
        key: (sorted(set(PLACEHOLDER.findall(text))), sorted(set(PLACEHOLDER.findall(other.get(key, "")))))
        for key, text in english.items()
        if set(PLACEHOLDER.findall(text)) != set(PLACEHOLDER.findall(other.get(key, "")))
    }
    assert wrong == {}


@pytest.mark.parametrize("name", OTHERS)
def test_no_empty_texts(name: str) -> None:
    assert [key for key, text in _load(name).items() if not text.strip()] == []
