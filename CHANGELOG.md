# Changelog

## Unreleased

- `schedules.test_alert(notify_slack=, schedule_id=, run_id=)` (sync and async) calls `POST /v1/schedules/test` and
  answers a `ScheduleAlertTest`.
- `Schedule.delivery_problems` lists alert destinations that are not taking messages.
- `ScheduleList.alert_channels` names the alert keys that can send a message.
- Documented the schedule alert keys `notify_slack`, `skip_seen` and `newest_first`.

## 0.5.0 - 2026-12-27

- `schedules.create` (sync and async) takes every schedule the API runs: `every="minute"` with `interval_minutes`
  (15, 20, 30 or 45), `every="month"` with `month_days`, `interval_hours`, several `times` a day in a `timezone`,
  `weekdays` and `ends_on`. `at_utc` and `weekday` work as before.
- `schedules.update(id, ...)` (sync and async) changes when a schedule runs or what it sends, keeping its id and
  history; `max_items=None`, `name=None` and `alert=None` remove that setting.
- `schedules.create` no longer refuses an `every` it does not know: the server answers with the ones it accepts.

## 0.4.0 - 2026-12-17

- `catalog.filters(api_id, endpoint_id, category=, search=, filters=)` (sync and async) reads
  `GET /v1/catalog/public/apis/{api_id}/endpoints/{endpoint_id}/filters`: the category's subcategories and each
  filter's key, kind (`list`, `tree`, `toggle`, `range`, `text`), allowed values with counts, range bounds and
  `depends_on`. Free (one live page read, nothing runs); needs a key with the `run` or `read` scope. New
  `CategoryFilters`, `FilterCategory`, `FilterSpec`, `FilterValue` and `FilterRange` models.
- Errors in the `{"error": {"code", "message", "details"}}` envelope (this route's refusals) now set `code`,
  `message` and `detail` on the exception like every other error.

## 0.3.0 - 2026-12-05

- `schedules.create(alert=...)` (sync and async): a condition alert (`{"field", "op", "value"}`) or a changes alert
  (`{"on": ["new", "changed", "removed"], "fields": [...]}`), each with an optional https `notify_url`. Needs a
  service with schedule alerts on.
- `runs.changes(run_id, against=, fields=, on=)` (sync and async) reads `GET /v1/runs/{run_id}/changes`: the
  records that are new, changed or removed against an earlier finished run of the same API. `fields` and `on` take
  lists (sent comma-joined). New `RunChanges`, `ChangeEvent` and `FieldChange` models. Needs an engine that serves
  the route.
- Python 3.10 (end of life) is no longer supported: `requires-python` is now `>=3.11`.

## 0.2.0 - 2026-11-25

- `apis`: build an API from a URL (`create`, `resume`, `get_build`, `get_draft`, `create_many`), sync and async.
  Drives the key-authorized builder routes on `app_url`: preview, inspection, create, build job, result
  (`source_id`, `version`, `schema`). Waiting only reads: the create request is sent once and `draft_id` /
  `job_id` are the resume handles. New `Build` and `Draft` models; `BuildFailedError` (`code`, `reason`,
  `stage`), `PreviewLimitError` (a `RateLimitError` with `cause`, `limit`, `retry_after`) and
  `ScopeRequiredError` (a `PermissionDeniedError` naming `missing_scopes`). `create_many` waits out the
  hourly preview limit. Needs a personal key with the `discover` and `build` scopes.
- `schedules`: `create`, `list`, `get`, `pause`, `resume`, `delete` against `/v1/schedules`, with the idempotency
  key handling of the other SDKs (`schedule.replayed`, `schedule.idempotency_key`), plus `runs`.
- Only new records, on the client: `SeenStore` (JSON or SQLite file, atomic writes), `sources.run(..., new_only=)`
  and `schedules.new_records(schedule_id, store)`. Identity is the contract's `record_identity_path(s)`, else a hash
  of the record. Runs are still billed for every record they deliver.
- `catalog.find(site=)` matches the site's `aliases` (new optional field of the catalog `site` object) on host
  boundaries and normalizes the input (scheme, path, `www.`, trailing dot, case): `seek.com.au` finds an API listed
  as `au.seek.com`, and `notseek.com.au` is not a match. `CatalogApi.site_aliases`; responses without aliases work.
- `Run` carries `source_id`, `definition_version`, `created_at` and `finished_at`.

## 0.1.0 - 2026-11-20

- First version: sync `CleanedWeb` and async `AsyncCleanedWeb` clients for the public catalog
  (`list`, `get`, `find`, `run`, `result`), runs (`get`, `items`, `result`, `abort`, `list`) and
  private sources (`run`).
- `catalog.run` generates and returns an idempotency key, follows `202` + `Retry-After` by
  reading `/result` with the same key, and never resends the POST while it waits.
- Typed exceptions for the documented error codes.
