"""Composable predicates for filtering agent JSONL events.

All predicates are callables: ``Predicate = Callable[[dict], bool]``.

Exported combinators and leaf predicates:
    lane_is(name)                match events where event["lane"] == name
    kind_is(name)                match by "kind" or "event_type" field
    field_equals(key, value)     match by any field (supports dot-notation)
    field_contains(key, substr)  substring match on any string field
    after_ts(ts)                 event ts >= ts
    before_ts(ts)                event ts < ts
    has_error()                  event has a truthy "error" field
    all_of(*preds)               AND combinator
    any_of(*preds)               OR combinator
    negate(pred)                 NOT combinator
"""

from __future__ import annotations

from typing import Any, Callable

Predicate = Callable[[dict[str, Any]], bool]

# Keys we try for timestamp when normalizing events
_TS_KEYS = ("ts", "timestamp", "time")

# Keys we try for event kind
_KIND_KEYS = ("kind", "event_type", "type")


def _get_ts(event: dict[str, Any]) -> float | None:
    """Extract a float timestamp from an event, or return None."""
    for k in _TS_KEYS:
        v = event.get(k)
        if v is None:
            continue
        if isinstance(v, bool):
            continue
        if isinstance(v, (int, float)):
            f = float(v)
            if f > 1e12:
                return f / 1000.0
            return f
        if isinstance(v, str):
            s = v.strip()
            if not s:
                continue
            try:
                from datetime import datetime, timezone
                if s.endswith("Z"):
                    s = s[:-1] + "+00:00"
                dt = datetime.fromisoformat(s)
                if dt.tzinfo is None:
                    dt = dt.replace(tzinfo=timezone.utc)
                return dt.timestamp()
            except ValueError:
                continue
    return None


def _get_field(event: dict[str, Any], key: str) -> Any:
    """Retrieve a field from the event, supporting one level of dot-notation.

    E.g. key "meta.tool" looks up event["meta"]["tool"] when event["meta.tool"]
    doesn't exist. This keeps the API simple without pulling in jsonpath deps.
    """
    if key in event:
        return event[key]
    if "." in key:
        parts = key.split(".", 1)
        sub = event.get(parts[0])
        if isinstance(sub, dict):
            return sub.get(parts[1])
    return None


# ---------------------------------------------------------------------------
# Leaf predicates
# ---------------------------------------------------------------------------


def lane_is(name: str) -> Predicate:
    """Match events where ``event["lane"] == name``."""
    def _pred(event: dict[str, Any]) -> bool:
        return event.get("lane") == name
    _pred.__name__ = f"lane_is({name!r})"
    return _pred


def kind_is(name: str) -> Predicate:
    """Match events where the kind/event_type/type field equals *name*."""
    def _pred(event: dict[str, Any]) -> bool:
        for k in _KIND_KEYS:
            v = event.get(k)
            if v is not None:
                return str(v) == name
        return False
    _pred.__name__ = f"kind_is({name!r})"
    return _pred


def field_equals(key: str, value: Any) -> Predicate:
    """Match events where *key* equals *value* (supports dot-notation)."""
    def _pred(event: dict[str, Any]) -> bool:
        return _get_field(event, key) == value
    _pred.__name__ = f"field_equals({key!r}, {value!r})"
    return _pred


def field_contains(key: str, substr: str) -> Predicate:
    """Match events where the string value of *key* contains *substr*."""
    def _pred(event: dict[str, Any]) -> bool:
        v = _get_field(event, key)
        if v is None:
            return False
        return substr in str(v)
    _pred.__name__ = f"field_contains({key!r}, {substr!r})"
    return _pred


def after_ts(ts: float) -> Predicate:
    """Match events with a timestamp >= *ts* (seconds since epoch)."""
    def _pred(event: dict[str, Any]) -> bool:
        t = _get_ts(event)
        if t is None:
            return False
        return t >= ts
    _pred.__name__ = f"after_ts({ts})"
    return _pred


def before_ts(ts: float) -> Predicate:
    """Match events with a timestamp < *ts* (seconds since epoch)."""
    def _pred(event: dict[str, Any]) -> bool:
        t = _get_ts(event)
        if t is None:
            return False
        return t < ts
    _pred.__name__ = f"before_ts({ts})"
    return _pred


def has_error() -> Predicate:
    """Match events that have a truthy ``error`` field."""
    def _pred(event: dict[str, Any]) -> bool:
        return bool(event.get("error"))
    _pred.__name__ = "has_error()"
    return _pred


# ---------------------------------------------------------------------------
# Combinators
# ---------------------------------------------------------------------------


def all_of(*preds: Predicate) -> Predicate:
    """Return a predicate that passes only when ALL of *preds* pass (AND)."""
    if not preds:
        def _always_true(event: dict[str, Any]) -> bool:
            return True
        return _always_true

    def _pred(event: dict[str, Any]) -> bool:
        return all(p(event) for p in preds)

    _pred.__name__ = "all_of(" + ", ".join(getattr(p, "__name__", repr(p)) for p in preds) + ")"
    return _pred


def any_of(*preds: Predicate) -> Predicate:
    """Return a predicate that passes when ANY of *preds* passes (OR)."""
    if not preds:
        def _always_false(event: dict[str, Any]) -> bool:
            return False
        return _always_false

    def _pred(event: dict[str, Any]) -> bool:
        return any(p(event) for p in preds)

    _pred.__name__ = "any_of(" + ", ".join(getattr(p, "__name__", repr(p)) for p in preds) + ")"
    return _pred


def negate(pred: Predicate) -> Predicate:
    """Return the logical NOT of *pred*."""
    def _pred(event: dict[str, Any]) -> bool:
        return not pred(event)
    _pred.__name__ = f"negate({getattr(pred, '__name__', repr(pred))})"
    return _pred
