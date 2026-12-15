#!/usr/bin/env python3
"""Check that the test Home Assistant came up right, after setup_heating.py.

Logs in as the owner that setup_heating.py --onboard created and checks:

- the integration's config entry is loaded (heating_sim is set up from YAML)
- a thermostat per sim room, none unavailable
- the sim's boiler thermostat is there
- the Cloudless Thermostat Card is served
- with --log FILE (Home Assistant's log): no errors from either integration

Exits 1 with a list of what failed. Standard library only. Used by the weekly
dev environment run (.github/workflows/dev-env.yaml), on Docker and on the VM:

  python3 smoke_test.py --url http://localhost:8124 --log ha.log
"""

from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

from setup_heating import _OPENER, DOMAIN, ROOMS, Api

SIM = "heating_sim"
CARD = f"/{DOMAIN}/heating-control-card.js"
# HA's log lines: "2026-12-15 16:00:00.123 ERROR (MainThread) [logger] message"
LEVEL = re.compile(r"\b(ERROR|CRITICAL|WARNING)\b")
# Expected on every start, not worth listing
KNOWN = ("which has not been tested by Home Assistant", "fake rooms. Test only.")


def login(api: Api, username: str, password: str) -> None:
    client_id = api.url + "/"
    flow = api.call(
        "POST",
        "/auth/login_flow",
        {"client_id": client_id, "handler": ["homeassistant", None], "redirect_uri": client_id},
    )
    done = api.call(
        "POST",
        f"/auth/login_flow/{flow['flow_id']}",
        {"client_id": client_id, "username": username, "password": password},
    )
    if done.get("type") != "create_entry":
        sys.exit(f"Login as {username} failed: {done}")
    token = api.call(
        "POST",
        "/auth/token",
        {"grant_type": "authorization_code", "code": done["result"], "client_id": client_id},
        form=True,
    )
    api.token = token["access_token"]


def template(api: Api, text: str):
    return api.call("POST", "/api/template", {"template": text})


def check_ha(api: Api) -> list[str]:
    problems = []
    version = api.call("GET", "/api/config")["version"]
    print(f"Home Assistant {version}")

    entries = api.call("GET", "/api/config/config_entries/entry")
    loaded = [e["state"] for e in entries if e["domain"] == DOMAIN]
    print(f"  {DOMAIN}: {loaded or 'no entry'}")
    if not loaded:
        problems.append(f"{DOMAIN} has no config entry")
    elif any(s != "loaded" for s in loaded):
        problems.append(f"{DOMAIN} entry not loaded: {loaded}")

    ids = template(api, f"{{{{ integration_entities('{DOMAIN}') | list | to_json }}}}")
    states = {s["entity_id"]: s["state"] for s in api.call("GET", "/api/states")}
    climates = [i for i in ids if i.startswith("climate.")]
    print(f"  {len(ids)} entities, {len(climates)} thermostats")
    if len(climates) < len(ROOMS):
        problems.append(f"{len(climates)} thermostats, expected one per room ({len(ROOMS)}): {climates}")
    dead = sorted(i for i in climates if states.get(i) in (None, "unavailable"))
    if dead:
        problems.append(f"thermostats unavailable: {dead}")
    other = sorted(i for i in ids if i not in climates and states.get(i) == "unavailable")
    if other:
        print(f"  note: unavailable (not failing): {other}")
    if states.get("climate.sim_boiler") in (None, "unavailable"):
        problems.append(f"climate.sim_boiler is {states.get('climate.sim_boiler')}")

    try:
        with _OPENER.open(api.url + CARD, timeout=30) as resp:
            body = resp.read().decode(errors="replace")
        if "customElements.define" not in body:
            problems.append(f"{CARD} does not look like the card")
        else:
            print(f"  card served ({len(body) // 1024} KB)")
    except OSError as err:
        problems.append(f"{CARD} not served: {err}")
    return problems


def check_log(path: Path) -> list[str]:
    """Errors from either integration fail; their warnings are only listed."""
    ours = re.compile(rf"{DOMAIN}|{SIM}")
    errors, warnings = [], []
    for line in path.read_text(errors="replace").splitlines():
        level = LEVEL.search(line)
        if not level or not ours.search(line) or any(k in line for k in KNOWN):
            continue
        (warnings if level.group(1) == "WARNING" else errors).append(line.strip())
    for line in warnings:
        print(f"  log warning: {line}")
    print(f"  log: {len(errors)} errors, {len(warnings)} warnings from the integrations")
    return [f"log error: {line}" for line in errors]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--url", default="http://localhost:8124")
    parser.add_argument("--username", default="test")
    parser.add_argument("--password", default="testtest")
    parser.add_argument("--log", type=Path, help="Home Assistant's log (docker logs) to check for errors")
    args = parser.parse_args()

    api = Api(args.url)
    login(api, args.username, args.password)
    problems = check_ha(api)
    if args.log:
        problems += check_log(args.log)
    if problems:
        print("\nFAILED:")
        for p in problems:
            print(f"- {p}")
        sys.exit(1)
    print("\nAll checks passed")


if __name__ == "__main__":
    main()
