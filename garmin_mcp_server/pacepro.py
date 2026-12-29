"""Build Garmin PacePro strategies ("pace bands").

Garmin Connect stores a PacePro strategy as a summary plus one record per
split. Each split carries its own distance and average speed, and the running
totals from the start. Pure functions only: nothing here talks to Garmin.
"""

from __future__ import annotations

import math
from typing import Any

PACEBANDS_PATH = "/course-service/pacebands"
DEVICE_MESSAGES_PATH = "/device-service/devicemessage/messages"

_SPLIT_M = 1000.0
_MAX_NEGATIVE_SPLIT_PCT = 20.0
# Slower than a walk or faster than the 100 m world record means a typo.
_MIN_PACE_S, _MAX_PACE_S = 100.0, 1200.0


def parse_duration(value: str | int | float) -> float:
    """Turn ``"1:45:30"``, ``"24:10"`` or a number of seconds into seconds."""
    if isinstance(value, bool):
        raise ValueError(f"Invalid duration {value!r}.")
    if isinstance(value, (int, float)):
        seconds = float(value)
    else:
        text = str(value).strip()
        try:
            parts = [float(p) for p in text.split(":")]
        except ValueError as exc:
            raise ValueError(
                f"Invalid duration {value!r}. Use 'H:MM:SS', 'MM:SS' or seconds."
            ) from exc
        if not 1 <= len(parts) <= 3 or any(p < 0 for p in parts):
            raise ValueError(f"Invalid duration {value!r}. Use 'H:MM:SS', 'MM:SS' or seconds.")
        seconds = 0.0
        for part in parts:
            seconds = seconds * 60 + part
    if not math.isfinite(seconds) or seconds <= 0:
        raise ValueError(f"Duration must be positive, got {value!r}.")
    return seconds


def format_pace(seconds_per_km: float) -> str:
    """``312.4`` -> ``"5:12"``."""
    total = int(round(seconds_per_km))
    return f"{total // 60}:{total % 60:02d}"


def format_clock(seconds: float) -> str:
    """``6540`` -> ``"1:49:00"``."""
    total = int(round(seconds))
    hours, rest = divmod(total, 3600)
    return f"{hours}:{rest // 60:02d}:{rest % 60:02d}"


def split_distances(distance_m: float) -> list[float]:
    """One-kilometre splits, with a shorter last one when the distance is not whole."""
    if not math.isfinite(distance_m) or distance_m <= 0:
        raise ValueError("Distance must be positive.")
    full = int(distance_m // _SPLIT_M)
    rest = distance_m - full * _SPLIT_M
    out = [_SPLIT_M] * full
    if rest > 0.5:  # ignore float dust below half a metre
        out.append(rest)
    elif not out:
        out.append(distance_m)
    return out


def even_paces(
    distances: list[float], goal_time_s: float, negative_split_pct: float = 0.0
) -> list[float]:
    """Paces (s/km) per split that add up to ``goal_time_s``.

    ``negative_split_pct`` makes the last split that many percent faster than
    the first, changing evenly in between; a negative value plans a fade.
    """
    if abs(negative_split_pct) > _MAX_NEGATIVE_SPLIT_PCT:
        raise ValueError(
            f"negative_split_pct must be within ±{_MAX_NEGATIVE_SPLIT_PCT:g}, "
            f"got {negative_split_pct:g}."
        )
    n = len(distances)
    factors = [
        1.0 - (negative_split_pct / 100.0) * (i / (n - 1) if n > 1 else 0.0) for i in range(n)
    ]
    weighted_km = sum(f * d / _SPLIT_M for f, d in zip(factors, distances, strict=True))
    first = goal_time_s / weighted_km
    return [first * f for f in factors]


def build_strategy(
    name: str,
    distance_km: float,
    goal_time: str | int | float | None = None,
    split_paces: list[str | int | float] | None = None,
    negative_split_pct: float = 0.0,
    course_id: int | None = None,
    event_date: str | None = None,
) -> dict[str, Any]:
    """Return the request body Garmin expects for a new PacePro strategy."""
    name = (name or "").strip()
    if not name:
        raise ValueError("A PacePro strategy needs a name.")
    distances = split_distances(float(distance_km) * 1000.0)

    if split_paces:
        if negative_split_pct:
            raise ValueError("Give either split_paces or negative_split_pct, not both.")
        if len(split_paces) != len(distances):
            raise ValueError(
                f"{distance_km:g} km needs {len(distances)} split paces, got {len(split_paces)}."
            )
        paces = [parse_duration(p) for p in split_paces]
        planned = sum(p * d / _SPLIT_M for p, d in zip(paces, distances, strict=True))
        if goal_time is not None and abs(planned - parse_duration(goal_time)) > 1.0:
            raise ValueError(
                f"split_paces add up to {planned:.0f} s, goal_time is "
                f"{parse_duration(goal_time):.0f} s. Drop one of them or make them agree."
            )
    elif goal_time is not None:
        paces = even_paces(distances, parse_duration(goal_time), negative_split_pct)
    else:
        raise ValueError("Give goal_time or split_paces.")

    for pace in paces:
        if not _MIN_PACE_S <= pace <= _MAX_PACE_S:
            raise ValueError(
                f"Pace {format_pace(pace)}/km is outside the plausible range "
                f"{format_pace(_MIN_PACE_S)}–{format_pace(_MAX_PACE_S)}/km."
            )

    splits: list[dict[str, Any]] = []
    total_m = total_s = 0.0
    for dist, pace in zip(distances, paces, strict=True):
        seconds = pace * dist / _SPLIT_M
        total_m += dist
        total_s += seconds
        empty_point = {"latitude": None, "longitude": None, "elevation": None}
        splits.append(
            {
                "cumulativeDistanceFromStart": round(total_m, 2),
                "cumulativeTimeFromStart": round(total_s, 3),
                "splitDistance": round(dist, 2),
                "splitAvgSpeed": dist / seconds,
                "bearing": None,
                "startPoint": dict(empty_point),
                "endPoint": dict(empty_point),
            }
        )

    return {
        "paceBandSummary": {
            "name": name,
            "courseId": course_id,
            "splitType": "DISTANCE_KILOMETER",
            "distanceUnit": "KILOMETER",
            "totalDistance": round(total_m, 2),
            "uphillEffort": 0.0,
            "pacingStrategy": 0.0,
            "goalTime": int(round(total_s)),
            "goalSpeed": total_m / total_s,
            "eventDate": event_date,
            "manualPaceEdit": bool(split_paces) or bool(negative_split_pct),
        },
        "paceBandSplits": splits,
    }


def describe(strategy: dict[str, Any]) -> dict[str, Any]:
    """Compact, readable view of a strategy as Garmin returns it."""
    summary = strategy.get("paceBandSummary") or {}
    out: dict[str, Any] = {
        "id": strategy.get("paceBandPk") or summary.get("paceBandPk"),
        "name": summary.get("name"),
        "distance_km": round((summary.get("totalDistance") or 0) / 1000.0, 3),
        "goal_time": format_clock(summary.get("goalTime") or 0),
        "course_id": summary.get("courseId") or None,
        "event_date": summary.get("eventDate"),
        "created": summary.get("createdDate"),
    }
    splits = strategy.get("paceBandSplits")
    if splits is not None:
        out["splits"] = [
            {
                "km": round(s["cumulativeDistanceFromStart"] / 1000.0, 3),
                "pace": format_pace(_SPLIT_M / s["splitAvgSpeed"]),
                "elapsed": format_clock(s["cumulativeTimeFromStart"]),
            }
            for s in splits
        ]
    return out


def device_message(strategy_id: int, name: str, device_id: int) -> list[dict[str, Any]]:
    """Queue entry that makes a device download the strategy on its next sync."""
    return [
        {
            "deviceId": device_id,
            "messageUrl": f"course-service/pacebands/{strategy_id}/fit",
            "messageType": "pace-band",
            "groupName": None,
            "messageName": name,
            "priority": 1,
            "fileType": "FIT",
            "metaDataId": strategy_id,
        }
    ]
