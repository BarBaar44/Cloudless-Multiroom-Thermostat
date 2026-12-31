"""Export the learning data to a local file, scrubbed, for the user to share if they choose (#238).

Nothing is sent anywhere: the file is written under
<config>/cloudless_multiroom_thermostat/export/ with a README that says what is in
it, so a person can check it before sharing. Rooms become room_1, room_2; names,
entity IDs, areas, prices and costs are left out; times become the day since the
start of the export with the weekday and local time kept (they matter for sun
and habits).
"""

from __future__ import annotations

import json
import os
import re
from datetime import date, datetime, timedelta
from typing import TYPE_CHECKING, Any
from urllib.parse import urlencode

from homeassistant.components import persistent_notification
from homeassistant.core import HomeAssistant
from homeassistant.exceptions import HomeAssistantError
from homeassistant.helpers.translation import async_get_translations
from homeassistant.util import dt as dt_util

from ..const import CONF_HEAT_SOURCE_TYPE, CONF_LEARN_AUTO_APPLY, CONF_LEARN_MAX_CH, DOMAIN
from . import store

if TYPE_CHECKING:
    from .runner import LearningRunner

EXPORT_DIR = "export"
ISSUE_URL = "https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/new"
DOWNLOAD_URL = f"/api/{DOMAIN}/export"
FILE_NAME = re.compile(r"^learning-data-\d{8}-\d{4}\.json$")
LINK_VALID = timedelta(days=1)
SCHEMA = 1
FILES = {
    "warm_ups": "episodes.jsonl",
    "nights": "nights.jsonl",
    "heat_up": "heatup.jsonl",
    "hold": "hold.jsonl",
    "heating_curve": "curve.jsonl",
    "gas_days": "gas_days.jsonl",
}
# Keys left out everywhere: names, places, money, and who is home
DROP_KEYS = frozenset(
    {"area", "name", "room_name", "entity_id", "gas_price", "gas_price_before6", "gas_price_after6", "cost"}
    # who is home: the counts per sample, their averages per warm-up and night, and the gas day's "nobody home"
    | {"people", "people_avg", "people_evening", "away"}
)
# Keys whose value is a room id
ROOM_KEYS = frozenset({"room_id", "followed_room_id", "room"})
_TIME = re.compile(r"^\d{4}-\d{2}-\d{2}(T\d{2}:\d{2}(:\d{2})?)?")
_WEEKDAYS = ("Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun")

HOUSE_FIELDS = ("house_type", "build_year", "radiators", "boiler")

README = """# Cloudless Multiroom Thermostat: learning data export

This file was written by the integration on your own Home Assistant. Nothing was
sent anywhere. Share it only if you want to, to help the integration learn from
more houses: open a new "Learning data" issue for each export at
https://github.com/BarBaar44/Cloudless-Multiroom-Thermostat/issues/new?template=learning-data.yml

What is in it
- settings: heat source type, number of rooms, which rooms drive the heat
  source, the flow limit, the PID values and whether advice is applied.
- house: what you filled in when exporting (house type, build year,
  radiators, boiler), if anything.
- warm_ups, nights, heat_up, hold, heating_curve, gas_days: the records of the
  learning files from the export's days.
- samples: the minute samples of each warm-up and top-up in those days: room
  temperature and target, flow and return temperature, burner and hot water,
  outdoor temperature, and every room's temperature and target. When the
  boiler's central heating active sensor is set, also whether the boiler's
  circulation pump was running (ch_active); older samples and houses without
  that sensor do not have the field.

What is taken out
- Room names, areas and entity IDs: rooms are room_1, room_2 and so on.
- Dates: every time is "d<day> <weekday> <HH:MM>", the day counted from the
  start of the export (d0), with the weekday and local time kept.
- Gas prices and costs.
- How many people were home, and which days nobody was.

Check the file before you share it: it is plain JSON.
"""


class Scrubber:
    """Rooms to room_N and times to day, weekday and local time since start."""

    def __init__(self, room_ids: list[str], start: date) -> None:
        self.rooms = {rid: f"room_{i}" for i, rid in enumerate(room_ids, 1)}
        self.start = start

    def room(self, room_id: Any) -> Any:
        if not isinstance(room_id, str):
            return room_id
        if room_id not in self.rooms:
            self.rooms[room_id] = f"room_{len(self.rooms) + 1}"
        return self.rooms[room_id]

    def time(self, value: str) -> str:
        try:
            when = datetime.fromisoformat(value)
        except ValueError:
            return value
        day = (when.date() - self.start).days
        text = f"d{day} {_WEEKDAYS[when.weekday()]}"
        return f"{text} {when:%H:%M}" if "T" in value else text

    def __call__(self, value: Any, key: str | None = None) -> Any:
        if isinstance(value, dict):
            out = {}
            for k, v in value.items():
                if k in DROP_KEYS:
                    continue
                if key == "rooms":
                    # {room_id: ...}: every room's temperature and target in a sample
                    out[self.room(k)] = self(v)
                    continue
                out[k] = self(v, k)
            return out
        if isinstance(value, list):
            return [self(v, key) for v in value]
        if key in ROOM_KEYS:
            return self.room(value)
        if isinstance(value, str) and _TIME.match(value):
            return self.time(value)
        return value


def _day(record: dict[str, Any]) -> str:
    return str(record.get("start") or record.get("date") or record.get("t") or "")[:10]


def build(directory: str, room_ids: list[str], days: int, today: date) -> dict[str, Any]:
    """The scrubbed learning data of the last days (blocking: call from an executor)."""
    first = today - timedelta(days=max(days, 1) - 1)
    scrub = Scrubber(room_ids, first)
    out: dict[str, Any] = {}
    starts: list[str] = []
    for key, name in FILES.items():
        records = [r for r in store.read_episodes(os.path.join(directory, name)) if _day(r) >= first.isoformat()]
        if key == "warm_ups":
            starts = [r["start"] for r in records if r.get("start")]
        out[key] = [scrub({k: v for k, v in r.items() if k != "samples"}) for r in records]
    samples = []
    for start in starts:
        kept = store.read_samples(directory, start)
        if kept:
            samples.append(scrub(kept))
    out["samples"] = samples
    out["first_day"] = first
    out["scrub"] = scrub
    return out


def write(folder: str, stamp: str, export: dict[str, Any]) -> str:
    """Write the export and its README; returns the export's path (blocking)."""
    os.makedirs(folder, exist_ok=True)
    path = os.path.join(folder, f"learning-data-{stamp}.json")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(export, f, indent=1, ensure_ascii=False)
    with open(os.path.join(folder, "README.md"), "w", encoding="utf-8") as f:
        f.write(README)
    return path


def leaks(text: str, names: list[str], ids: list[str]) -> list[str]:
    """Names (as a whole JSON string) and IDs (anywhere) that still appear in text."""
    found = [n for n in names if n and json.dumps(n, ensure_ascii=False) in text]
    return found + [i for i in ids if len(i) > 2 and i in text]


def _ids(ctl: Any) -> list[str]:
    """Room ids, the entry id and every entity ID in the settings and room forms."""
    ids = [r.room_id for r in ctl.rooms.values()] + [ctl.entry.entry_id]
    configs = [ctl.settings] + [r.config for r in ctl.rooms.values()]
    for config in configs:
        for value in config.values():
            for v in value if isinstance(value, list) else [value]:
                if isinstance(v, str) and re.fullmatch(r"[a-z_]+\.[a-z0-9_]+", v):
                    ids.append(v)
    return ids


async def async_export(runner: LearningRunner, days: int, house: dict[str, Any]) -> dict[str, Any]:
    """Write the export; returns the path and a summary (the action's response)."""
    ctl = runner.ctl
    hass = runner.hass
    rooms = list(ctl.rooms.values())
    now = dt_util.now()
    data = await hass.async_add_executor_job(build, runner.dir, [r.room_id for r in rooms], days, now.date())
    scrub: Scrubber = data.pop("scrub")
    data.pop("first_day")
    params = runner._params()
    export = {
        "about": {
            "schema": SCHEMA,
            "integration": DOMAIN,
            "days": days,
            "exported": scrub.time(now.isoformat()),
        },
        "settings": {
            "heat_source_type": ctl.settings.get(CONF_HEAT_SOURCE_TYPE),
            "rooms": len(rooms),
            "drives_heat_source": {scrub.room(r.room_id): r.drives for r in rooms},
            "flow_limit": runner._float(CONF_LEARN_MAX_CH),
            "pid": params if all(v is not None for v in params.values()) else None,
            "apply_pid_advice": bool(ctl.settings.get(CONF_LEARN_AUTO_APPLY)),
        },
        "house": {k: house[k] for k in HOUSE_FIELDS if house.get(k) not in (None, "")},
        **data,
    }
    text = json.dumps(export, ensure_ascii=False)
    found = leaks(text, [r.name for r in rooms] + [ctl.entry.title], _ids(ctl))
    if found:
        # Never write a file that still names something: say what, not where
        raise ValueError(f"the export still holds {len(found)} name(s) or entity ID(s); nothing was written")
    stamp = now.strftime("%Y%m%d-%H%M")
    folder = hass.config.path(DOMAIN, EXPORT_DIR)
    path = await hass.async_add_executor_job(write, folder, stamp, export)
    return {
        "path": path,
        "days": days,
        "warm_ups": len(export["warm_ups"]),
        "nights": len(export["nights"]),
        "gas_days": len(export["gas_days"]),
        "samples": len(export["samples"]),
    }


def issue_url(result: dict[str, Any]) -> str:
    """A new Learning data issue, prefilled: one issue per export. Nothing is posted by the integration."""
    query = {
        "template": "learning-data.yml",
        "title": f"Learning data: {result['days']} days, {result['warm_ups']} warm-ups",
    }
    return f"{ISSUE_URL}?{urlencode(query)}"


async def async_export_and_notify(runner: LearningRunner, days: int, house: dict[str, Any]) -> dict[str, Any]:
    """Write the export and tell the user where it is: a download link and a prefilled issue link.

    The one-click export (the button) and the action both end here. Errors become a
    HomeAssistantError that says nothing was written.
    """
    hass = runner.hass
    try:
        result = await async_export(runner, days, house)
    except (OSError, ValueError) as err:
        raise HomeAssistantError(
            translation_domain=DOMAIN, translation_key="export_failed", translation_placeholders={"error": str(err)}
        ) from err
    result["issue_url"] = issue_url(result)
    download = _download_link(hass, os.path.basename(result["path"]))
    texts = await async_get_translations(hass, hass.config.language, "exceptions", {DOMAIN})
    key = f"component.{DOMAIN}.exceptions"
    message = texts.get(f"{key}.export_ready.message", "{path}").format(
        path=result["path"], warm_ups=result["warm_ups"], issue_url=result["issue_url"]
    )
    if download:
        # An HTML link, not markdown: HA's frontend only leaves a link to the browser when it has a
        # target (#457). hassfest forbids HTML in translations, so only the label comes from there.
        label = texts.get(f"{key}.export_download_label.message", "Download the file")
        link = f'<a href="{download}" target="_blank">{label}</a>'
        message += "\n\n" + texts.get(f"{key}.export_download.message", "{link}").format(link=link)
    persistent_notification.async_create(
        hass,
        message,
        title=texts.get(f"{key}.export_ready_title.message", "Learning data"),
        notification_id=f"{DOMAIN}_export_{runner.ctl.entry.entry_id}",
    )
    return result


def _download_link(hass: HomeAssistant, name: str) -> str | None:
    """A signed link to the file, valid a day; none without the web server (tests)."""
    if getattr(hass, "http", None) is None:
        return None
    from homeassistant.components.http.auth import async_sign_path

    return async_sign_path(hass, f"{DOWNLOAD_URL}/{name}", LINK_VALID)


def register_download(hass: HomeAssistant) -> None:
    """Serve export files by name, behind Home Assistant's login (or a signed link)."""
    if getattr(hass, "http", None) is None:
        return
    from aiohttp import web
    from homeassistant.helpers.http import HomeAssistantView

    folder = hass.config.path(DOMAIN, EXPORT_DIR)

    class ExportView(HomeAssistantView):
        url = DOWNLOAD_URL + "/{name}"
        name = f"api:{DOMAIN}:export"
        requires_auth = True

        async def get(self, request: web.Request, name: str) -> web.StreamResponse:
            path = os.path.join(folder, name)
            if not FILE_NAME.fullmatch(name) or not await hass.async_add_executor_job(os.path.isfile, path):
                return web.Response(status=404)
            return web.FileResponse(path, headers={"Content-Disposition": f'attachment; filename="{name}"'})

    hass.http.register_view(ExportView())
