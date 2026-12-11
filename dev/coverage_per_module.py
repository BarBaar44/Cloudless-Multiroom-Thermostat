"""Fail when a module of the integration is at or under 95 % test coverage.

Home Assistant quality scale, Silver (test-coverage): "more than 95% of the
code, in every module". The total floor in pyproject.toml can't see one weak
module, so CI runs this after pytest --cov. Reads the .coverage file.
"""

from __future__ import annotations

import json
import subprocess
import sys

FLOOR = 95.0


def main() -> int:
    report = json.loads(
        subprocess.run(["coverage", "json", "-o", "-"], check=True, capture_output=True, text=True).stdout
    )
    low = {
        name: data["summary"]["percent_covered"]
        for name, data in report["files"].items()
        if data["summary"]["percent_covered"] <= FLOOR
    }
    for name, percent in sorted(low.items()):
        print(f"{name}: {percent:.2f} % (needs more than {FLOOR:.0f} %)")
    return 1 if low else 0


if __name__ == "__main__":
    sys.exit(main())
