"""The manifest names a range of each shared library, and the test environments install its floor.

Home Assistant keeps one copy of each package. A range lets this integration and any other that
uses a library share one copy, where two exact pins would each put their own version back.
The floor is the version tested here, so the test environments install exactly that.
"""

from __future__ import annotations

import json
import re

from tests.helpers import PKG, ROOT

LIBRARIES = ("utility-tariffs-lib", "utility-devices-lib", "utility-ha-lib")
RANGE = re.compile(r"(utility-[a-z-]+)>=(\d+\.\d+\.\d+),<1\.0")
ENVIRONMENTS = ("requirements-test.txt", "requirements-test-e2e.txt", "tests/ha_e2e/requirements-floor.txt")


def _floors() -> dict[str, str]:
    manifest = json.loads((PKG / "manifest.json").read_text(encoding="utf-8"))
    matches = [RANGE.fullmatch(requirement) for requirement in manifest["requirements"]]
    assert all(matches), manifest["requirements"]
    return {match.group(1): match.group(2) for match in matches if match}


def test_the_manifest_names_a_range_of_each_library_below_the_next_major_version() -> None:
    assert tuple(_floors()) == LIBRARIES


def test_every_test_environment_installs_the_floor_of_each_range() -> None:
    wanted = {f"{name}=={floor}" for name, floor in _floors().items()}
    for file in ENVIRONMENTS:
        lines = (ROOT / file).read_text(encoding="utf-8").splitlines()
        assert {line.strip() for line in lines if line.startswith("utility-")} == wanted, file


def test_the_beta_job_installs_the_floor_of_each_range() -> None:
    workflow = (ROOT / ".github/workflows/tests.yml").read_text(encoding="utf-8")
    assert dict(re.findall(r"(utility-[a-z-]+)==([\d.]+)", workflow)) == _floors()
