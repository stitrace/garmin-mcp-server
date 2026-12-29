# Changelog

All notable changes to this project are documented here.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/),
and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [0.5.0] - 2026-12-29

### Added
- **PacePro strategies.** Five new tools: `create_pacepro_strategy`,
  `get_pacepro_strategies`, `get_pacepro_strategy`, `send_pacepro_to_device`
  and `delete_pacepro_strategy`. A strategy is built from a goal time (even
  pace, or a negative split given as the percentage by which the last
  kilometre is faster than the first) or from an explicit list of
  per-kilometre paces. `send_pacepro_to_device` queues it for a watch, which
  downloads it on the next sync. Splits are one kilometre each, and paces are
  not adjusted for the hills of a linked course.
- `GarminClient.request()` for Connect API writes that `garminconnect` has no
  method for, with the same single re-authentication retry as `call()`.

### Changed
- Dependency floor `garminconnect>=0.3.20` (was `>=0.3.6`).
- Lockfile refresh: `garminconnect` 0.3.17 -> 0.3.23, `mcp` 2.3.0 -> 2.4.1,
  `pydantic` 2.13.5 -> 2.14.4, `starlette` 1.7.0 -> 1.11.2, `uvicorn`
  0.54.0 -> 0.58.0, `sse-starlette` 3.5.0 -> 5.0.0, `python-dotenv`
  1.2.4 -> 1.2.5, plus smaller bumps. Dev: `pytest` 9.1.1 -> 9.2.0, `ruff`
  0.16.10 -> 0.17.8.
- This is the first tagged release on MCP Python SDK v2: 0.4.0 was merged but
  never tagged or published.

[0.5.0]: https://github.com/stitrace/garmin-mcp-server/releases/tag/v0.5.0

## [0.4.0] - 2026-11-17

### Changed
- **Migrated to MCP Python SDK v2.** `FastMCP` is now `MCPServer`
  (`mcp.server.mcpserver`). The dependency floor moves from `mcp>=1.9.0,<2` to
  `mcp>=2,<3`. No changes to the tool API or behavior — all 100+ tools work
  exactly as before.

[0.4.0]: https://github.com/stitrace/garmin-mcp-server/releases/tag/v0.4.0

## [0.3.7] - 2026-10-04

### Fixed
- Every numeric parameter of the auto-exposed write tools was advertised to MCP
  clients as a string, so Garmin rejected the calls. `add_hydration_data` failed
  with `value_in_ml must be a number`; `set_blood_pressure` and
  `add_body_composition` were broken the same way. The generated tool signature
  derived each annotation from the *default value's* type, which silently fell
  back to `str` whenever a parameter was required (`value_in_ml: float`,
  `systolic: int`) or defaulted to `None` (`percent_fat: float | None = None`).
  Annotations are now taken from the declaration itself, with the default-based
  guess kept only as a fallback. `dict`/`list` parameters still present as `str`
  on purpose — clients send them as JSON text, which the wrapper decodes.

[0.3.7]: https://github.com/stitrace/garmin-mcp-server/releases/tag/v0.3.7

## [0.3.6] - 2026-10-03

### Fixed
- `get_goals` returned an empty list through the MCP tool. The tool mirrors the
  `garminconnect` signature, and that library defaulted `start=0`, which Garmin
  answers with no goals at all. `garminconnect` 0.3.17 changed the default to
  `start=1`, so the tool now returns the goals it always should have. Callers
  that passed `start=0` explicitly to `get_goals` or to the badge-challenge
  tools must switch to `start=1` — the library now raises `ValueError` there.

### Changed
- The `hatchling<1.28` build pin is removed. It existed because hatchling 1.28
  emits `Metadata-Version: 2.5`, which the tooling of the day rejected;
  `packaging` 26.x lists 2.5 and 2.6 as valid and `twine` 7.0 accepts the
  resulting wheel, so the ceiling only held the build back.
- Lockfile refresh: `garminconnect` 0.3.13 -> 0.3.17, `python-dotenv`
  1.2.3 -> 1.2.4, `cryptography` 50.0.1 -> 50.0.2, `starlette` 1.6.0 -> 1.7.0,
  `uvicorn` 0.52.4 -> 0.54.0, `urllib3` 2.7.0 -> 2.8.0, `pyjwt`
  2.14.0 -> 2.15.1, `sse-starlette` 3.4.11 -> 3.5.0, plus smaller bumps. Dev
  `ruff` 0.16.7 -> 0.16.10. `mcp` stays on 1.30.0 behind the `<2` ceiling;
  migrating to the v2 API is still tracked separately.

[0.3.6]: https://github.com/stitrace/garmin-mcp-server/releases/tag/v0.3.6

## [0.3.5] - 2026-09-11

### Fixed
- Installs pulled a broken dependency set: the `mcp>=1.9.0` requirement had no
  upper bound, so a fresh install resolved to `mcp` 2.x, where `FastMCP` was
  renamed to `MCPServer` and the server API was reshaped. `server.py` targets
  the v1 API, so the server failed at import with
  `ModuleNotFoundError: No module named 'mcp.server.fastmcp'`. The requirement
  is now `mcp>=1.9.0,<2`. Migrating to the v2 API is tracked separately.

### Changed
- Lockfile refresh: `garminconnect` 0.3.6 -> 0.3.13, `mcp` 1.28.1 -> 1.30.0,
  `cryptography` 49.0.0 -> 50.0.1, `starlette` 1.3.1 -> 1.6.0, `uvicorn`
  0.51.0 -> 0.52.4, `curl-cffi` 0.15.0 -> 0.16.3, `anyio` 4.14.2 -> 4.15.1,
  `python-dotenv` 1.2.2 -> 1.2.3, plus 14 smaller bumps and the removal of the
  now-unused `rich` / `markdown-it-py` / `mdurl` chain. Dev `ruff`
  0.16.0 -> 0.16.7. Runtime floors other than `mcp` are unchanged.

[0.3.5]: https://github.com/stitrace/garmin-mcp-server/releases/tag/v0.3.5

## [0.3.4] - 2026-07-24

### Fixed
- Auto-registered tools with JSON-object parameters (`set_activity_exercise_sets`,
  `create_manual_activity_from_json`, `query_garmin_graphql`, `upload_workout`)
  were unusable: the MCP layer exposes such parameters as strings, and the
  wrapper passed the JSON text straight to `garminconnect`, which re-encoded
  it — Garmin rejected the double-encoded body with a 500
  `MismatchedInputException`. The generic wrapper now decodes string arguments
  for parameters whose underlying method expects a `dict`/`list`. Invalid JSON
  raises a clear `ValueError` up front, except for parameters that also accept
  plain strings (e.g. `upload_workout`), where the value passes through
  unchanged.

### Changed
- Lockfile refresh: `annotated-types` 0.8.0, `certifi` 2026.7.22,
  `sse-starlette` 3.4.6, dev `ruff` 0.16.0. Runtime floors unchanged —
  `mcp` 1.28.1, `garminconnect` 0.3.6 and `python-dotenv` 1.2.2 are already
  the latest releases.

[0.3.4]: https://github.com/stitrace/garmin-mcp-server/releases/tag/v0.3.4

## [0.3.3] - 2026-07-14

### Changed
- Dependency-maintenance refresh of the lockfile. Transitive runtime libraries
  move forward (`anyio` 4.14.2, `cffi` 2.1.0, `charset-normalizer` 3.4.9,
  `rpds-py` 2026.6.3, `typing-extensions` 4.16.0, `uvicorn` 0.51.0) along with
  the dev toolchain (`ruff` 0.15.21). No change to the public API or the set
  of exposed tools — `mcp` stays at 1.28.1 and `garminconnect` at 0.3.6, both
  already the latest releases. Declared dependency floors in `pyproject.toml`
  are unchanged.

[0.3.3]: https://github.com/stitrace/garmin-mcp-server/releases/tag/v0.3.3

## [0.3.2] - 2026-06-28

### Fixed
- Resilient token-store resolution. A stale or misconfigured `GARMINTOKENS`
  pointing at a directory with no cached tokens used to fall straight through
  to a credential/MFA login that fails in the headless server context (the
  confusing *"MFA Required but no prompt_mfa mechanism supplied"* error). When
  the configured path has no tokens but the default store (`~/.garminconnect`)
  does, the server now falls back to it and logs a warning instead of failing.
- Clearer authentication errors: the resolved token-store path and whether it
  exists / contains token files are now included in the error message, so a
  bad `GARMINTOKENS` is obvious immediately.

[0.3.2]: https://github.com/stitrace/garmin-mcp-server/releases/tag/v0.3.2

## [0.3.1] - 2026-06-27

### Changed
- Dependency-maintenance refresh of the lockfile. Runtime `mcp` moves
  1.27.2 → 1.28.1, along with transitive runtime libraries (`cryptography`,
  `starlette`, `uvicorn`, `anyio`, `certifi`, and others) and the dev
  toolchain (`pytest` 9.1.1, `ruff` 0.15.20). No change to the public API or
  the set of exposed tools — `garminconnect` stays at 0.3.6. Declared
  dependency floors in `pyproject.toml` are unchanged.

[0.3.1]: https://github.com/stitrace/garmin-mcp-server/releases/tag/v0.3.1

## [0.3.0] - 2026-06-23

### Changed
- Upgraded to `garminconnect` 0.3.6, which brings a **token-store security fix**
  (tokens are now written `0o600` inside a `0o700` directory — GHSA-wjhr-76vg-2hvc),
  **email-based MFA detection** during login, corrected workout end-condition /
  sport-type IDs, persistent HTTP session reuse, and automatic retries with
  backoff for transient errors.
- **Now requires Python 3.12+** (previously 3.10+), following `garminconnect`'s
  minimum-version bump.
- Dropped the direct `garth` dependency: `garminconnect` 0.3.x talks to Garmin
  directly and no longer uses `garth`, which is now deprecated and unmaintained.

### Added
- Two new auto-exposed write tools from `garminconnect` 0.3.6:
  `set_activity_description` and `set_activity_exercise_sets` (**129 tools** total).

[0.3.0]: https://github.com/stitrace/garmin-mcp-server/releases/tag/v0.3.0

## [0.2.0] - 2026-06-01

### Added
- Garmin Connect MCP server with **127 tools** — 48 curated tools with friendly
  date handling, plus every remaining `garminconnect` 0.3.2 method auto-exposed
  (endurance score, intensity minutes, weekly steps/stress, FTP, lactate
  threshold, nutrition, golf, gear stats, scheduled workouts, training plans,
  badge challenges, and write/upload/delete actions). The set stays in sync with
  the library automatically.
- Native Garmin authentication with multi-factor (MFA) support via a one-time
  `garmin-mcp-server-login`; tokens are cached and auto-refreshed.
- LLM-friendly responses: large time-series are trimmed; dates accept
  `today` / `yesterday` / `-7` / ISO.
- Available on PyPI — `pip install garmin-mcp-server`.

[0.2.0]: https://github.com/stitrace/garmin-mcp-server/releases/tag/v0.2.0
