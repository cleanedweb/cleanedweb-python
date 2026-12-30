"""``client.schedules``: recurring runs (asynchronous)."""

from __future__ import annotations

import asyncio
from datetime import date
from typing import TYPE_CHECKING, Any, AsyncIterator, Dict, Iterable, List, Optional, Union

from . import _core as core
from ._schedules import (
    SCHEDULES_PATH,
    UNSET,
    Unset,
    alert_test_body,
    cadence_body,
    change_body,
    schedule_body,
)
from .exceptions import CleanedWebError
from .models import Run, Schedule, ScheduleAlertTest, ScheduleDeleted, ScheduleList
from .seen import NewRecords, SeenStore

if TYPE_CHECKING:
    from ._async import AsyncCleanedWeb


class Schedules:
    """Run a catalog endpoint or one of your own APIs on a schedule (``/v1/schedules``).

    Each due slot starts an ordinary run, **charged for every record it delivers**, owned by your
    workspace; read them with ``runs`` or ``new_records``. The key that creates a schedule stands
    behind it and must keep the ``run`` scope (a workspace holds at most 50 schedules).
    """

    def __init__(self, client: AsyncCleanedWeb) -> None:
        self._c = client

    def _url(self, suffix: str = "") -> str:
        return f"{self._c.base_url}{SCHEDULES_PATH}{suffix}"

    async def create(
        self,
        *,
        every: str,
        source_id: Optional[str] = None,
        api_id: Optional[str] = None,
        endpoint_id: Optional[str] = None,
        input: Optional[Dict[str, Any]] = None,
        timezone: Optional[str] = None,
        times: Union[str, Iterable[str], None] = None,
        weekdays: Optional[Iterable[int]] = None,
        month_days: Optional[Iterable[int]] = None,
        interval_hours: Optional[int] = None,
        interval_minutes: Optional[int] = None,
        ends_on: Union[str, date, None] = None,
        at_utc: Optional[str] = None,
        weekday: Optional[int] = None,
        max_items: Optional[int] = None,
        timeout_seconds: Optional[int] = None,
        fields: Optional[Iterable[str]] = None,
        version: Optional[int] = None,
        run_now: bool = False,
        name: Optional[str] = None,
        idempotency_key: Optional[str] = None,
        alert: Optional[Dict[str, Any]] = None,
    ) -> Schedule:
        """Create a schedule for ``source_id`` (one of your APIs) or ``api_id`` + ``endpoint_id``
        (a catalog API).

        When it runs: ``every`` is ``"minute"`` (with ``interval_minutes`` 15, 20, 30 or 45),
        ``"hour"`` (with ``interval_hours`` 1, 2, 3, 4, 6, 8 or 12), ``"day"``, ``"week"`` (with
        ``weekdays``, 0 Monday to 6 Sunday) or ``"month"`` (with ``month_days``; 31 is the last day
        of every month). ``times`` are ``"HH:MM"`` times of day in ``timezone`` (an IANA name such
        as ``"Europe/Berlin"``, default UTC; 09:00 stays 09:00 there when the clocks change). For
        minutes and hours give one time to count from, and ``weekdays`` to run on some days only.
        ``ends_on`` is the last day it runs. ``at_utc`` and ``weekday`` are the older UTC form of
        hour, day and week: use one form or the other. ``run_now`` also runs once at the next tick.

        ``alert`` checks each run: a condition ``{"field", "op", "value"}`` or changes since the
        previous run ``{"on": ["new", "changed", "removed"], "fields": [...]}`` (``changed`` needs
        ``fields``), each with an optional https ``notify_url`` signed with the secret the create
        returns once, or ``"notify_email": True`` to be emailed what a run found.
        ``"notify_slack"`` takes a Slack incoming webhook link; try it with ``test_alert`` first. With
        ``"on": ["new"]`` and a list sorted newest first, ``"skip_seen": True`` and ``"newest_first": True``
        together end a run at the first page with nothing new, and save and charge only records no earlier
        run had. The first run, and the next one after ``max_items`` is raised, charge all they read.
        Without them every run does.

        ``idempotency_key`` is generated when omitted and returned as ``schedule.idempotency_key``:
        a retry with the same key and arguments answers the same schedule (``schedule.replayed``)
        and never makes a second one; another request under the same key is a ``409``.
        """
        body = schedule_body(
            source_id=source_id,
            api_id=api_id,
            endpoint_id=endpoint_id,
            input=input,
            cadence=cadence_body(
                every=every,
                timezone=timezone,
                times=times,
                weekdays=weekdays,
                month_days=month_days,
                interval_hours=interval_hours,
                interval_minutes=interval_minutes,
                ends_on=ends_on,
                at_utc=at_utc,
                weekday=weekday,
            ),
            max_items=max_items,
            timeout_seconds=timeout_seconds,
            fields=fields,
            version=version,
            run_now=run_now,
            name=name,
            alert=alert,
        )
        key = (
            core.validate_idempotency_key(idempotency_key) if idempotency_key else core.new_idempotency_key()
        )
        response, data = await self._c._send("POST", self._url(), auth=True, json=body, idempotency_key=key)
        replayed = response.headers.get("Idempotent-Replayed", "").lower() == "true"
        return Schedule.from_dict(_object(data), replayed=replayed, idempotency_key=key)

    async def list(self) -> ScheduleList:
        """Your schedules, paused ones included (scope ``read``)."""
        return ScheduleList.from_dict(_object(await self._c._get_json(self._url(), auth=True)))

    async def get(self, schedule_id: str) -> Schedule:
        return Schedule.from_dict(
            _object(await self._c._get_json(self._url(f"/{core.seg(schedule_id)}"), auth=True))
        )

    async def update(
        self,
        schedule_id: str,
        *,
        every: Optional[str] = None,
        timezone: Optional[str] = None,
        times: Union[str, Iterable[str], None] = None,
        weekdays: Optional[Iterable[int]] = None,
        month_days: Optional[Iterable[int]] = None,
        interval_hours: Optional[int] = None,
        interval_minutes: Optional[int] = None,
        ends_on: Union[str, date, None] = None,
        at_utc: Optional[str] = None,
        weekday: Optional[int] = None,
        input: Optional[Dict[str, Any]] = None,
        fields: Optional[Iterable[str]] = None,
        timeout_seconds: Optional[int] = None,
        max_items: Union[int, None, Unset] = UNSET,
        name: Union[str, None, Unset] = UNSET,
        alert: Union[Dict[str, Any], None, Unset] = UNSET,
    ) -> Schedule:
        """Change a schedule, keeping its id, history and state. Give only what changes.

        A new time replaces the whole cadence, so give ``every`` with any part of it (the arguments
        are those of ``create``). ``max_items=None``, ``name=None`` and ``alert=None`` remove that
        setting. A paused schedule stays paused.
        """
        body = change_body(
            cadence=cadence_body(
                every=every,
                timezone=timezone,
                times=times,
                weekdays=weekdays,
                month_days=month_days,
                interval_hours=interval_hours,
                interval_minutes=interval_minutes,
                ends_on=ends_on,
                at_utc=at_utc,
                weekday=weekday,
            ),
            input=input,
            fields=fields,
            timeout_seconds=timeout_seconds,
            max_items=max_items,
            name=name,
            alert=alert,
        )
        _, data = await self._c._send("POST", self._url(f"/{core.seg(schedule_id)}"), auth=True, json=body)
        return Schedule.from_dict(_object(data))

    async def test_alert(
        self,
        *,
        notify_slack: Optional[str] = None,
        schedule_id: Optional[str] = None,
        run_id: Optional[str] = None,
    ) -> ScheduleAlertTest:
        """Post one test message where an alert would go (scope ``run``). Starts no run, costs nothing.

        ``notify_slack`` tries a Slack incoming webhook link; ``schedule_id`` tries that schedule's
        Slack link and ``notify_url``. ``run_id`` shows that run's records in the message. A refused
        link is not an error: read ``delivered`` and ``results``. 10 a minute per workspace.
        """
        body = alert_test_body(notify_slack, schedule_id, run_id)
        _, data = await self._c._send("POST", self._url("/test"), auth=True, json=body)
        return ScheduleAlertTest.from_dict(_object(data))

    async def pause(self, schedule_id: str) -> Schedule:
        """No slot starts after this answer, except one already being started (``inflight_run_id``)."""
        return await self._post(schedule_id, "pause")

    async def resume(self, schedule_id: str) -> Schedule:
        """Resume a paused schedule from now; slots missed while paused count in ``skipped_slots``."""
        return await self._post(schedule_id, "resume")

    async def delete(self, schedule_id: str) -> ScheduleDeleted:
        _, data = await self._c._send("DELETE", self._url(f"/{core.seg(schedule_id)}"), auth=True)
        return ScheduleDeleted.from_dict(_object(data))

    async def _post(self, schedule_id: str, action: str) -> Schedule:
        _, data = await self._c._send("POST", self._url(f"/{core.seg(schedule_id)}/{action}"), auth=True)
        return Schedule.from_dict(_object(data))

    # -- the runs of a schedule --------------------------------------------------------------

    async def runs(self, schedule_id: str, *, status: Optional[str] = None) -> AsyncIterator[Run]:
        """The runs of the schedule's source, newest first (the server has no per-schedule list, so
        manual runs of the same source are included; ``schedule.last_run_id`` names the latest slot)."""
        source_id = self._source_of(await self.get(schedule_id))
        async for run in self._c.runs.iter(source_id=source_id, status=status):
            yield run

    async def new_records(
        self,
        schedule_id: str,
        store: SeenStore,
        *,
        mark: bool = True,
        max_runs: Optional[int] = None,
        full_scan: bool = False,
    ) -> NewRecords:
        """The records of the schedule's finished runs that ``store`` has not seen, oldest run first.

        Reads the runs newer than the last one a previous call handled (every finished run the first
        time, or the newest ``max_runs``) and returns only unseen records. Every record the runs
        delivered was still charged: this saves your processing, not the bill. Identity is the
        record identity the source contract declares, else a hash of the whole record (see
        :mod:`cleanedweb.seen`). ``mark=False`` leaves the records unmarked until you call
        ``result.commit()``. The scan stops at the first run already handled; ``full_scan=True``
        reads every finished run (for a run that finished after a newer one was read).
        """
        schedule = await self.get(schedule_id)
        source_id = self._source_of(schedule)
        run_ns = f"schedule:{schedule_id}"
        unread: List[Run] = []
        async for run in self._c.runs.iter(source_id=source_id, status="finished"):
            if await asyncio.to_thread(store.run_seen, run_ns, run.run_id):
                if full_scan:
                    continue
                break
            unread.append(run)
            if max_runs is not None and len(unread) >= max_runs:
                break
        unread.reverse()
        records: List[Dict[str, Any]] = []
        for run in unread:
            records.extend([record async for record in self._c.runs.items(run.run_id)])
        version = unread[-1].definition_version if unread else None
        paths = await self._c.sources.identity_paths(source_id, version) if version else ()
        result = await asyncio.to_thread(store.filter_new, source_id, records, paths, mark=False)
        result.run_ids = [r.run_id for r in unread]
        result._run_namespace = run_ns
        if mark:
            await asyncio.to_thread(result.commit)
        return result

    @staticmethod
    def _source_of(schedule: Schedule) -> str:
        if not schedule.source_id:
            raise CleanedWebError(f"schedule {schedule.schedule_id} names no source_id to read runs of")
        return schedule.source_id


def _object(data: Any) -> Dict[str, Any]:
    if not isinstance(data, dict):
        raise CleanedWebError("the answer was not a JSON object")
    return data
