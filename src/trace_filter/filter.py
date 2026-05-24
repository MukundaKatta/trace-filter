"""Core filter engine: apply predicates to agent JSONL events."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Iterable, Iterator, Sequence

from .predicates import (
    Predicate,
    after_ts,
    all_of,
    before_ts,
    field_equals,
    kind_is,
    lane_is,
)


class TraceFilterError(Exception):
    """Base error for trace-filter failures."""


def load_jsonl(path: str | Path) -> list[dict[str, Any]]:
    """Load a JSONL file and return a list of event dicts.

    Blank lines are silently skipped. Non-dict JSON values raise
    TraceFilterError. The caller owns the returned list.
    """
    p = Path(path)
    if not p.exists():
        raise TraceFilterError(f"file does not exist: {p}")
    events: list[dict[str, Any]] = []
    with p.open("r", encoding="utf-8") as f:
        for lineno, raw in enumerate(f, start=1):
            line = raw.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as e:
                raise TraceFilterError(
                    f"{p}:{lineno}: invalid JSON: {e.msg}"
                ) from e
            if not isinstance(obj, dict):
                raise TraceFilterError(
                    f"{p}:{lineno}: expected JSON object, got {type(obj).__name__}"
                )
            events.append(obj)
    return events


def iter_jsonl(path: str | Path) -> Iterator[dict[str, Any]]:
    """Yield event dicts from a JSONL file one at a time (streaming)."""
    p = Path(path)
    if not p.exists():
        raise TraceFilterError(f"file does not exist: {p}")
    with p.open("r", encoding="utf-8") as f:
        for lineno, raw in enumerate(f, start=1):
            line = raw.strip()
            if not line:
                continue
            try:
                obj = json.loads(line)
            except json.JSONDecodeError as e:
                raise TraceFilterError(
                    f"{p}:{lineno}: invalid JSON: {e.msg}"
                ) from e
            if not isinstance(obj, dict):
                raise TraceFilterError(
                    f"{p}:{lineno}: expected JSON object, got {type(obj).__name__}"
                )
            yield obj


def write_jsonl(events: Iterable[dict[str, Any]], path: str | Path) -> int:
    """Write events to a JSONL file. Returns the count of events written."""
    p = Path(path)
    count = 0
    with p.open("w", encoding="utf-8") as f:
        for ev in events:
            f.write(json.dumps(ev, ensure_ascii=False))
            f.write("\n")
            count += 1
    return count


def filter_trace(
    events: Iterable[dict[str, Any]],
    *,
    predicate: Predicate | None = None,
    lane: str | None = None,
    kind: str | None = None,
    after: float | None = None,
    before: float | None = None,
    field: str | None = None,
    field_value: Any = None,
) -> list[dict[str, Any]]:
    """Filter a list (or any iterable) of event dicts.

    Convenience keyword args build simple AND predicates:
        lane        — shorthand for lane_is(lane)
        kind        — shorthand for kind_is(kind)
        after       — shorthand for after_ts(after)
        before      — shorthand for before_ts(before)
        field+field_value — shorthand for field_equals(field, field_value)

    Pass ``predicate`` for full composable predicate control. If both
    ``predicate`` and convenience args are given, they are ANDed together.

    Returns a list so callers can index, slice, and measure length.
    """
    parts: list[Predicate] = []

    if lane is not None:
        parts.append(lane_is(lane))
    if kind is not None:
        parts.append(kind_is(kind))
    if after is not None:
        parts.append(after_ts(after))
    if before is not None:
        parts.append(before_ts(before))
    if field is not None:
        parts.append(field_equals(field, field_value))
    if predicate is not None:
        parts.append(predicate)

    if not parts:
        # No filter at all — return all events as a list.
        return list(events)

    combined = all_of(*parts)
    return [ev for ev in events if combined(ev)]
