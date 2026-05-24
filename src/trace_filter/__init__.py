"""trace-filter: filter events from agent JSONL traces by lane, kind, time, or any field.

Public API:
    filter_trace(events, *, predicate, lane, kind, after, before, field, field_value)
    load_jsonl(path)              load a JSONL file into a list of dicts
    iter_jsonl(path)              stream events one at a time
    write_jsonl(events, path)     write events to JSONL, return count
    TraceFilterError              base exception for all filter failures

Predicates:
    lane_is(name)
    kind_is(name)
    field_equals(key, value)
    field_contains(key, substr)
    after_ts(ts)
    before_ts(ts)
    has_error()
    all_of(*preds)
    any_of(*preds)
    negate(pred)
    Predicate                     type alias for Callable[[dict], bool]
"""

from .filter import (
    TraceFilterError,
    filter_trace,
    iter_jsonl,
    load_jsonl,
    write_jsonl,
)
from .predicates import (
    Predicate,
    after_ts,
    all_of,
    any_of,
    before_ts,
    field_contains,
    field_equals,
    has_error,
    kind_is,
    lane_is,
    negate,
)

__all__ = [
    # Core filter
    "filter_trace",
    "load_jsonl",
    "iter_jsonl",
    "write_jsonl",
    "TraceFilterError",
    # Predicates
    "Predicate",
    "lane_is",
    "kind_is",
    "field_equals",
    "field_contains",
    "after_ts",
    "before_ts",
    "has_error",
    "all_of",
    "any_of",
    "negate",
]

__version__ = "0.1.0"
