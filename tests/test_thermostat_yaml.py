"""Design rule 3: without Home Assistant the boiler does not run on unchecked (thermostat.yaml).

ESPHome itself does not run here. The fail safes' own C++ is cut out of the file and compiled with small
stand-ins for what ESPHome provides, so what is tested is the code that runs on the thermostat.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import textwrap
from pathlib import Path
from typing import Any

import pytest
import yaml

COMPILER = shutil.which("g++")
# CI always has a compiler: there a missing one fails the test instead of skipping it
needs_compiler = pytest.mark.skipif(COMPILER is None and "CI" not in os.environ, reason="needs g++")


class _Loader(yaml.SafeLoader):
    """Reads ESPHome's own tags (!lambda, !secret) as plain values."""


_Loader.add_multi_constructor("!", lambda loader, suffix, node: loader.construct_scalar(node))


def _config() -> dict[str, Any]:
    text = (Path(__file__).parent.parent / "thermostat.yaml").read_text(encoding="utf-8")
    return yaml.load(text, _Loader)


STUBS = """
#include <algorithm>
#include <cmath>
#include <cstdint>
#include <cstdio>
using std::isnan;  // Arduino has it without std::
#define id(x) x
#define ESP_LOGW(...)
static uint32_t now_ms = 0;
static uint32_t millis() { return now_ms; }
struct Number { float state = 0; };
struct Sensor { float state = 20; void publish_state(float v) { state = v; } };
struct Api { bool up = true; bool is_connected() { return up; } };
namespace api { static Api server; static Api *global_api_server = &server; }
static Number max_flow, flow_setpoint;
static Sensor ch_room_temperature;
static uint32_t flow_setpoint_at = 0;
"""


def _run(tmp_path: Path, functions: str, main: str) -> list[float]:
    """Compile the stand-ins with the lambdas, run, and return the printed numbers."""
    source = tmp_path / "failsafe.cpp"
    source.write_text(f"{STUBS}\n{functions}\nint main() {{\n{textwrap.dedent(main)}\n}}\n", encoding="utf-8")
    binary = tmp_path / "failsafe"
    subprocess.run([str(COMPILER), "-std=c++17", str(source), "-o", str(binary)], check=True)
    out = subprocess.run([str(binary)], check=True, capture_output=True, text=True).stdout
    return [float(line) for line in out.split()]


def _interval_lambda(config: dict[str, Any], containing: str) -> str:
    lambdas = [step["lambda"] for item in config["interval"] for step in item["then"] if "lambda" in step]
    return next(code for code in lambdas if containing in code)


@needs_compiler
def test_room_temperature_becomes_unknown_without_home_assistant(tmp_path: Path) -> None:
    body = _interval_lambda(_config(), "global_api_server")
    out = _run(
        tmp_path,
        f"static void tick() {{\n{body}\n}}",
        """
        auto at = [](uint32_t s, bool up) { now_ms = s * 1000; api::server.up = up; tick();
          printf("%d\\n", std::isnan(ch_room_temperature.state) ? 1 : 0); };
        at(0, true);
        at(30, false);
        at(329, false);
        at(330, false);
        """,
    )
    assert out == [0, 0, 0, 1]


def test_the_pid_heats_on_that_temperature_and_is_checked_often() -> None:
    config = _config()
    assert any(c.get("id") == "main_climate" and c["sensor"] == "ch_room_temperature" for c in config["climate"])
    assert {item["interval"] for item in config["interval"]} == {"30s"}


@needs_compiler
def test_an_old_flow_setpoint_turns_the_boiler_off(tmp_path: Path) -> None:
    apply = next(s for s in _config()["script"] if s["id"] == "apply_flow_setpoint")
    body = apply["then"][0]["if"]["then"][0]["output.set_level"]["level"]
    out = _run(
        tmp_path,
        f"static float level() {{\n{body}\n}}",
        """
        max_flow.state = 40; flow_setpoint.state = 35;
        now_ms = 1000; printf("%f\\n", level());
        flow_setpoint_at = 1000;
        now_ms = 1000 + 299999; printf("%f\\n", level());
        now_ms = 1000 + 300000; printf("%f\\n", level());
        """,
    )
    assert out == pytest.approx([0, 0.35, 0])


def test_the_flow_setpoint_is_applied_again_by_itself() -> None:
    """Without this, an old value would stay on the boiler until the next one arrives."""
    steps = [step for item in _config()["interval"] for step in item["then"]]
    assert {"script.execute": "apply_flow_setpoint"} in steps
