"""Design rule 7: your data stays home. Neither the integration nor the card can send anything out."""

from __future__ import annotations

import ast
import json
import re
from pathlib import Path

ROOT = Path(__file__).parent.parent
INTEGRATION = ROOT / "custom_components" / "cloudless_multiroom_thermostat"

# Modules that open a connection. aiohttp's `web` is the other direction (serving a download) and is allowed.
NETWORK_MODULES = (
    "aiohttp",
    "ftplib",
    "homeassistant.helpers.aiohttp_client",
    "homeassistant.helpers.httpx_client",
    "http.client",
    "httpx",
    "requests",
    "smtplib",
    "socket",
    "urllib.request",
    "urllib3",
    "websockets",
)
# What a card would need to reach another server
CARD_SENDS = r"\bfetch\(|XMLHttpRequest|WebSocket\(|sendBeacon|EventSource\(|new Image\b|\bimport\(|src=[\"']https?:"


def _imports(source: str) -> set[str]:
    """Every module a file imports, `from a import b` counted as a.b."""
    found: set[str] = set()
    for node in ast.walk(ast.parse(source)):
        if isinstance(node, ast.Import):
            found.update(alias.name for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            found.update(f"{node.module}.{alias.name}" for alias in node.names)
    return found


def _is_network(module: str) -> bool:
    if module == "aiohttp.web" or module.startswith("aiohttp.web."):
        return False
    return any(module == name or module.startswith(f"{name}.") for name in NETWORK_MODULES)


def test_integration_imports_nothing_that_connects_out() -> None:
    found = {
        f"{path.name}: {module}"
        for path in INTEGRATION.rglob("*.py")
        for module in _imports(path.read_text(encoding="utf-8"))
        if _is_network(module)
    }
    assert not found


def test_integration_installs_no_packages() -> None:
    """A dependency could send things out without this repo showing it."""
    manifest = json.loads((INTEGRATION / "manifest.json").read_text(encoding="utf-8"))
    assert manifest["requirements"] == []


def test_integration_publishes_nothing_over_mqtt() -> None:
    """MQTT can leave the house through a bridge; the integration only listens to it."""
    for path in INTEGRATION.rglob("*.py"):
        source = path.read_text(encoding="utf-8")
        assert not re.search(r"mqtt\.async_publish|[\"']mqtt[\"'],\s*[\"']publish", source), path.name


def test_card_sends_nothing_out() -> None:
    for path in (ROOT / "frontend" / "src").glob("*.js"):
        assert not re.search(CARD_SENDS, path.read_text(encoding="utf-8")), path.name
