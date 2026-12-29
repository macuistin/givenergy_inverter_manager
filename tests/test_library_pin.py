"""The manifest names a range of the tariff library, and the test environments install its floor.

Home Assistant keeps one copy of each package. A range lets this integration and any other that
uses the library share one copy, where two exact pins would each put their own version back.
The floor is the version tested here, so the test environments install exactly that.
"""

from __future__ import annotations

import json
import re

from tests.helpers import PKG, ROOT

RANGE = re.compile(r"utility-tariffs-lib>=(\d+\.\d+\.\d+),<1\.0")
ENVIRONMENTS = ("requirements-test.txt", "requirements-test-e2e.txt", "tests/ha_e2e/requirements-floor.txt")


def _manifest_requirements() -> list[str]:
    return json.loads((PKG / "manifest.json").read_text(encoding="utf-8"))["requirements"]


def _floor() -> str:
    (requirement,) = _manifest_requirements()
    match = RANGE.fullmatch(requirement)
    assert match, requirement
    return match.group(1)


def test_the_manifest_names_one_range_of_the_library_below_the_next_major_version() -> None:
    assert len(_manifest_requirements()) == 1
    assert _floor()


def test_every_test_environment_installs_the_floor_of_the_range() -> None:
    for name in ENVIRONMENTS:
        lines = (ROOT / name).read_text(encoding="utf-8").splitlines()
        pins = {line.strip() for line in lines if line.startswith("utility-tariffs-lib")}
        assert pins == {f"utility-tariffs-lib=={_floor()}"}, name


def test_the_beta_job_installs_the_floor_of_the_range() -> None:
    workflow = (ROOT / ".github/workflows/tests.yml").read_text(encoding="utf-8")
    assert re.findall(r"utility-tariffs-lib==([\d.]+)", workflow) == [_floor()]
