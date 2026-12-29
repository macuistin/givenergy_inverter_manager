# Testing

There are two test suites. They need different virtualenvs because one stubs Home Assistant and the other runs the real thing.

| Suite | Path | What it covers | Time |
| --- | --- | --- | --- |
| Stubbed unit suite | `tests/` (excluding `tests/ha_e2e`) | Core logic, sensors, coordinator and config flow against `MagicMock` stubs of `homeassistant` | about 13 s for about 2340 tests |
| Real Home Assistant suite | `tests/ha_e2e/` | Setting up, reloading and unloading the integration in a real `hass`, the entity registry, the config and options flows, charge target writes, diagnostics and the dashboard | about 17 s for about 190 tests |

## Stubbed suite

```bash
uv venv --python 3.14 .venv
uv pip install --python .venv/bin/python -r requirements-test.txt
.venv/bin/python -m pytest tests -q
.venv/bin/python -m pytest packages/givtcp_mock/tests -q
```

The requirements files install `packages/givtcp_mock` (the fake GivTCP and the system fixtures) as an editable local package, so run `uv pip install` from the repository root.

Home Assistant 2026.5 and newer need Python 3.14.2 or newer, and so does the code (it uses `except A, B:`). `python3 -m venv` on an older system Python fails at install or at collection, so use `uv` to fetch 3.14. The unit suite takes about three minutes.

`tests/conftest.py` replaces `homeassistant` in `sys.modules` before collection. The tests run from any directory. Source paths come from `ROOT` and `PKG` in `tests/helpers.py`, never from the working directory. `pyproject.toml` adds `--ignore=tests/ha_e2e` so this suite never imports the real Home Assistant tests.

`tests/test_dashboard_matrix.py` pins the dashboard for a grid of installs, for an administrator and for another user. After an intended change to the dashboard builder, regenerate the golden file with `UPDATE_DASHBOARD_MATRIX=1 python -m pytest tests/test_dashboard_matrix.py`, and compare the dashboards before and after section by section.

`tests/test_dashboard_strategy.py` runs the strategy JavaScript under `node` when `node` is installed, and skips those tests otherwise.

## Coverage

Every module of the integration needs more than 95% line coverage over both suites together. Run each suite with its own data file, then check the combination:

```bash
COVERAGE_FILE=coverage-unit python -m pytest tests -q --cov
COVERAGE_FILE=coverage-e2e .venv-e2e/bin/python -m pytest tests/ha_e2e -q --cov
python scripts/check_coverage.py coverage-unit coverage-e2e
```

The `coverage` job in CI does the same and fails when a module is at or below 95%. The config flow files stay at 100% in the end-to-end suite.

## Real Home Assistant suite

Use a separate virtualenv. The plugin pins `homeassistant`, `pytest` and `pytest-asyncio`, and Home Assistant 2026.3 and later need Python 3.14.2 or newer.

```bash
uv venv --python 3.14 .venv-e2e
uv pip install --python .venv-e2e/bin/python -r requirements-test-e2e.txt
.venv-e2e/bin/python -m pytest tests/ha_e2e -q
```

Both requirements files pin `habluetooth` to the version in Home Assistant's bluetooth manifest, which pip does not read. Move it when you move the plugin. `tests/ha_e2e/test_environment.py` fails until they match.

Run it from the repository root. `tests/ha_e2e/pytest.ini` is picked up because it is the closest ini file to the test path. That keeps `tests/conftest.py` (the stubs) from loading, which would otherwise overwrite attributes on the real `homeassistant` modules.

If you run `pytest tests/ha_e2e` in the stubbed suite's virtualenv, it reports one skip that points back to this page.

### What the suite does

- Publishes GivTCP-style states with `hass.states.async_set` (solar, SoC, battery, grid, load, daily counters, charge control entities, forecast and carbon sensors).
- Sets up a `MockConfigEntry` with every option filled in and asserts the entry is `LOADED`.
- Runs each scenario at two frozen times: a June afternoon with surplus solar, and a December night inside the cheap-rate window.
- Checks the log for duplicate unique ID errors and `ValueError` raised from sensor state attributes.
- Enables every sensor that is disabled by default, reloads, and checks each one has a state.
- Drives the options flow with the payload the frontend would send, including an empty forecast and carbon selection, and serialises the form schema the way the frontend API does.
- Walks the config flow for the manual path (no discovered inverters) and the discovered path.
- Checks that every field in every setup, reconfigure and options form has a label and help text in `strings.json` and `translations/en.json`, and that every placeholder a description uses is supplied by the flow.
- Moves the immersion temperature numbers, and saves a slider, a threshold and the dry run switch through the options flow, and checks the integration is not reloaded. Changing the immersion switch is checked to reload.
- Unloads, reloads and removes the entry.

Writes to GivTCP are captured with `async_mock_service` for `number.set_value`, `switch.turn_on`, `switch.turn_off` and `select.select_option`. Nothing talks to a real inverter. The 2 s retry sleep in the coordinator is patched to 0.

### Known bugs

Tests marked `xfail(strict=True)` document real defects in the integration. When the bug is fixed the test starts to pass, strict mode turns that into a failure, and you remove the marker.

### Updating Home Assistant

`requirements-test-e2e.txt` pins one plugin release, the latest Home Assistant. Each release pins one `homeassistant` version, so bumping the plugin bumps Home Assistant. Check the plugin's `Requires-Dist` before changing it.

`tests/ha_e2e/requirements-floor.txt` pins the plugin release that pins the minimum in `hacs.json` (`pytest-homeassistant-custom-component` 0.13.329 pins `homeassistant==2026.5.0`). It lives in `tests/ha_e2e` so Dependabot, which reads the repository root, never bumps it. Change it only when the floor changes.

To run the floor locally, install that file into a Python 3.14.2 or newer virtualenv in place of `requirements-test-e2e.txt`. For the stubbed suite, `pip install -r requirements-test.txt homeassistant==2026.5.0`.

## CI

`.github/workflows/tests.yml` has five jobs. Home Assistant 2026.5 and newer need Python 3.14.2 or newer and do not install on Python 3.13, so every job runs on Python 3.14.

| Job | What it runs |
|---|---|
| `lint` | `ruff check`, `mypy` on the whole integration and `packages/givtcp_mock`, and `bandit` |
| `Tests (Home Assistant 2026.5.0)` and `Tests (Home Assistant latest)` | The stubbed suite, with the real `homeassistant` package at the minimum in `hacs.json` and at the newest release |
| `Tests (Home Assistant beta, not blocking)` | The stubbed suite against the newest pre-release. Until a beta is out it resolves to the latest release |
| `Home Assistant end-to-end (2026.5.0)` and `Home Assistant end-to-end (latest)` | The real Home Assistant suite at the minimum and at the release pinned in `requirements-test-e2e.txt` |
| `Home Assistant end-to-end (beta, not blocking)` | The real Home Assistant suite against the newest pre-release plugin |

The two beta jobs use `continue-on-error`, so a failure there does not fail the workflow. They are not required checks. They run only on the nightly schedule, not on pull requests or pushes to `main`. The other jobs run on pull requests, pushes to `main` and manual runs, not on the nightly schedule. A pull request runs the `latest` legs only, and a push to `main` or a manual run runs the `2026.5.0` legs as well. That saves Actions budget, and ideally every pull request would run both. A break against the minimum is then found on `main`, so run the floor locally when a change touches what Home Assistant provides. Only the `latest` legs measure coverage, because only they keep it.

Two more workflows run on every pull request: Hassfest (`validate`) and HACS (`HACS Action`). CodeQL (`Analyze (python)`) also runs on every pull request, to keep up the Platinum quality standard, as well as on pushes to `main` and weekly. Hassfest and HACS also run nightly, and the two beta jobs run nightly, so a change in Home Assistant, HACS or a dependency shows up without a pull request.

Every workflow has read-only `contents` permission at the top, and a new push to a pull request cancels the run it supersedes. One workflow gives one job more: Release. Dependabot opens a weekly pull request for GitHub Actions and one for the Python test dependencies. It does not touch `homeassistant`, whose floor is set by `hacs.json`.
