"""Install the habluetooth version that the installed Home Assistant pins.

Home Assistant keeps the pin in its bluetooth manifest, which pip does not read. The nightly beta
job does not know the version in advance, so it asks the installed release.
"""

from __future__ import annotations

import json
import subprocess
import sys
from importlib.util import find_spec
from pathlib import Path


def bluetooth_pin() -> str:
    """Return the habluetooth requirement, such as habluetooth==1.2.3."""
    spec = find_spec("homeassistant")
    assert spec and spec.origin, "Home Assistant is not installed"
    manifest = Path(spec.origin).parent / "components" / "bluetooth" / "manifest.json"
    requirements = json.loads(manifest.read_text(encoding="utf-8"))["requirements"]
    return next(line for line in requirements if line.startswith("habluetooth=="))


if __name__ == "__main__":
    subprocess.run([sys.executable, "-m", "pip", "install", bluetooth_pin()], check=True)
