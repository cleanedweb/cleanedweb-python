"""Request bodies for ``/v1/schedules`` (no I/O)."""

from __future__ import annotations

import copy
import re
from datetime import date
from enum import Enum
from typing import Any, Dict, Iterable, List, Optional, Union

SCHEDULES_PATH = "/v1/schedules"
_AT = re.compile(r"^([01][0-9]|2[0-3]):[0-5][0-9]$")


class Unset(Enum):
    """The default of an ``update`` argument where ``None`` means "remove it"."""

    UNSET = "unset"


UNSET = Unset.UNSET


def _integer(name: str, value: Any, low: int, high: Optional[int], text: str) -> None:
    if isinstance(value, bool) or not isinstance(value, int) or value < low or (high and value > high):
        raise ValueError(f"{name} must be {text}")


def cadence_body(
    *,
    every: Optional[str],
    timezone: Optional[str],
    times: Union[str, Iterable[str], None],
    weekdays: Optional[Iterable[int]],
    month_days: Optional[Iterable[int]],
    interval_hours: Optional[int],
    interval_minutes: Optional[int],
    ends_on: Union[str, date, None],
    at_utc: Optional[str],
    weekday: Optional[int],
) -> Dict[str, Any]:
    """The keys that say when a schedule runs. Only formats are checked here: which periods and
    intervals exist is the server's answer (a ``422`` that names them), so a new one needs no
    new release of this package."""
    body: Dict[str, Any] = {}
    if every is not None:
        body["every"] = every
    if timezone is not None:
        body["timezone"] = timezone
    if times is not None:
        listed: List[str] = [times] if isinstance(times, str) else list(times)
        if not listed or not all(isinstance(at, str) and _AT.match(at) for at in listed):
            raise ValueError("times must be times of day 'HH:MM'")
        body["times"] = listed
    if weekdays is not None:
        days = list(weekdays)
        for day in days:
            _integer("weekdays", day, 0, 6, "0 (Monday) to 6 (Sunday)")
        body["weekdays"] = days
    if month_days is not None:
        days = list(month_days)
        for day in days:
            _integer("month_days", day, 1, 31, "1 to 31")
        body["month_days"] = days
    if interval_hours is not None:
        body["interval_hours"] = interval_hours
    if interval_minutes is not None:
        body["interval_minutes"] = interval_minutes
    if ends_on is not None:
        body["ends_on"] = ends_on.strftime("%Y-%m-%d") if isinstance(ends_on, date) else ends_on
    if at_utc is not None:
        if not _AT.match(at_utc):
            raise ValueError("at_utc must be a UTC time 'HH:MM'")
        body["at_utc"] = at_utc
    if weekday is not None:
        _integer("weekday", weekday, 0, 6, "0 (Monday) to 6 (Sunday)")
        body["weekday"] = weekday
    if body and not every:
        raise ValueError("give every ('minute', 'hour', 'day', 'week' or 'month') with the times it runs")
    return body


def _alert(alert: Any) -> Dict[str, Any]:
    if not isinstance(alert, dict):
        raise ValueError("alert must be a dict: {field, op, value} or {on, fields}")
    return copy.deepcopy(alert)


def schedule_body(
    *,
    source_id: Optional[str],
    api_id: Optional[str],
    endpoint_id: Optional[str],
    input: Optional[Dict[str, Any]],
    cadence: Dict[str, Any],
    max_items: Optional[int],
    timeout_seconds: Optional[int],
    fields: Optional[Iterable[str]],
    version: Optional[int],
    run_now: bool,
    name: Optional[str],
    alert: Optional[Dict[str, Any]] = None,
) -> Dict[str, Any]:
    """The create body, checked the way the server checks it (the server stays the authority)."""
    has_catalog = bool(api_id or endpoint_id)
    if bool(source_id) == has_catalog or (has_catalog and not (api_id and endpoint_id)):
        raise ValueError("give api_id and endpoint_id, or source_id, not both")
    if not cadence:
        raise ValueError("every must be 'minute', 'hour', 'day', 'week' or 'month'")
    if max_items is not None:
        _integer("max_items", max_items, 1, None, "an integer >= 1")
    body: Dict[str, Any] = dict(cadence)
    for key, value in (
        ("source_id", source_id),
        ("api_id", api_id),
        ("endpoint_id", endpoint_id),
        ("name", name),
    ):
        if value:
            body[key] = value
    if input is not None:
        body["input"] = dict(input)
    if fields is not None:
        body["fields"] = list(fields)
    for key, number in (
        ("version", version),
        ("max_items", max_items),
        ("timeout_seconds", timeout_seconds),
    ):
        if number is not None:
            body[key] = number
    if run_now:
        body["run_now"] = True
    if alert is not None:
        body["alert"] = _alert(alert)
    return body


def alert_test_body(
    notify_slack: Optional[str], schedule_id: Optional[str], run_id: Optional[str]
) -> Dict[str, Any]:
    """The body of an alert test: what was given. A link or a schedule is needed."""
    if not notify_slack and not schedule_id:
        raise ValueError("give notify_slack or schedule_id")
    given = (("notify_slack", notify_slack), ("schedule_id", schedule_id), ("run_id", run_id))
    return {key: value for key, value in given if value}


def change_body(
    *,
    cadence: Dict[str, Any],
    input: Optional[Dict[str, Any]],
    fields: Optional[Iterable[str]],
    timeout_seconds: Optional[int],
    max_items: Union[int, None, Unset],
    name: Union[str, None, Unset],
    alert: Union[Dict[str, Any], None, Unset],
) -> Dict[str, Any]:
    """The body of a change: only what was given, and ``None`` where that removes a setting."""
    body: Dict[str, Any] = dict(cadence)
    if input is not None:
        body["input"] = dict(input)
    if fields is not None:
        body["fields"] = list(fields)
    if timeout_seconds is not None:
        body["timeout_seconds"] = timeout_seconds
    if not isinstance(max_items, Unset):
        if max_items is not None:
            _integer("max_items", max_items, 1, None, "an integer >= 1")
        body["max_items"] = max_items
    if not isinstance(name, Unset):
        body["name"] = name
    if not isinstance(alert, Unset):
        body["alert"] = None if alert is None else _alert(alert)
    if not body:
        raise ValueError("name at least one thing to change")
    return body
