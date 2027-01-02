"""year_on_year.py: this bill period against the same days of the period a year before.

A period part way through cannot be set beside a whole one, so only the days both periods
recorded are added up, counted from each period's first day.

Pure Python, no Home Assistant imports.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from datetime import date
from typing import Any

_KWH_KEYS = ("solar_kwh", "import_kwh", "export_kwh")


def _rows_by_offset(
    days: Sequence[Mapping[str, Any]], start_iso: str
) -> dict[int, Mapping[str, Any]]:
    """The rows keyed by how many days after the period's start they fall."""
    start = date.fromisoformat(start_iso[:10])
    return {(date.fromisoformat(str(row["date"])) - start).days: row for row in days}


def _totals(rows: Sequence[Mapping[str, Any]]) -> dict[str, float]:
    totals = {key: round(sum(float(row.get(key, 0.0)) for row in rows), 3) for key in _KWH_KEYS}
    totals["import_cost"] = round(
        sum(sum(row.get("import_cost_by_period", {}).values()) for row in rows), 4
    )
    totals["export_earnings"] = round(sum(float(row.get("export_credit", 0.0)) for row in rows), 4)
    return totals


def same_days(
    days: Sequence[Mapping[str, Any]], start_iso: str, last_year: Mapping[str, Any]
) -> dict[str, Any] | None:
    """Totals of the finished days both periods hold, or None when either keeps no days.

    *days* and *start_iso* are the running period's. *last_year* is a stored period snapshot.
    A snapshot from before the daily rows were kept has none.
    """
    last_start = last_year.get("period_start")
    if not start_iso or not last_start or "days" not in last_year:
        return None
    now_rows = _rows_by_offset(days, start_iso)
    then_rows = _rows_by_offset(last_year["days"], str(last_start))
    both = sorted(now_rows.keys() & then_rows.keys())
    return {
        "days": len(both),
        "current": _totals([now_rows[offset] for offset in both]),
        "last_year": _totals([then_rows[offset] for offset in both]),
    }


def delta(current: dict[str, Any], snapshot: dict[str, Any], key: str) -> float:
    """Return how much *key* changed since the snapshot."""
    curr_val = current.get(key, 0.0) or 0.0
    prev_val = float(snapshot.get(key, 0.0) or 0.0)
    return round(curr_val - prev_val, 4)


def delta_pct(current: dict[str, Any], snapshot: dict[str, Any], key: str) -> float | None:
    """Return the percentage change of *key* since the snapshot, or None from a zero base."""
    prev_val = float(snapshot.get(key, 0.0) or 0.0)
    if prev_val == 0:
        return None
    return round((float(current.get(key, 0.0)) - prev_val) / prev_val * 100, 1)
