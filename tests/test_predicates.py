"""Tests for trace_filter.predicates."""

import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../src"))

import pytest
from trace_filter import (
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

# ---------------------------------------------------------------------------
# lane_is
# ---------------------------------------------------------------------------

def test_lane_is_match():
    assert lane_is("supervisor")({"lane": "supervisor", "kind": "tool_call"}) is True

def test_lane_is_miss():
    assert lane_is("supervisor")({"lane": "worker1", "kind": "tool_call"}) is False

def test_lane_is_missing_field():
    assert lane_is("supervisor")({}) is False

# ---------------------------------------------------------------------------
# kind_is
# ---------------------------------------------------------------------------

def test_kind_is_match_kind():
    assert kind_is("tool_call")({"kind": "tool_call"}) is True

def test_kind_is_match_event_type():
    assert kind_is("tool_call")({"event_type": "tool_call"}) is True

def test_kind_is_match_type():
    assert kind_is("tool_call")({"type": "tool_call"}) is True

def test_kind_is_miss():
    assert kind_is("tool_call")({"kind": "session_open"}) is False

def test_kind_is_no_kind_field():
    assert kind_is("tool_call")({"msg": "hello"}) is False

# ---------------------------------------------------------------------------
# field_equals
# ---------------------------------------------------------------------------

def test_field_equals_flat():
    assert field_equals("tool", "search_web")({"tool": "search_web"}) is True

def test_field_equals_flat_miss():
    assert field_equals("tool", "search_web")({"tool": "other"}) is False

def test_field_equals_missing_key():
    assert field_equals("tool", "search_web")({"kind": "tool_call"}) is False

def test_field_equals_dot_notation():
    assert field_equals("meta.tool", "search_web")({"meta": {"tool": "search_web"}}) is True

def test_field_equals_dot_notation_miss():
    assert field_equals("meta.tool", "search_web")({"meta": {"tool": "other"}}) is False

def test_field_equals_dot_notation_not_dict():
    assert field_equals("meta.tool", "search_web")({"meta": "flat"}) is False

# ---------------------------------------------------------------------------
# field_contains
# ---------------------------------------------------------------------------

def test_field_contains_match():
    assert field_contains("msg", "error")({"msg": "connection error occurred"}) is True

def test_field_contains_miss():
    assert field_contains("msg", "error")({"msg": "success"}) is False

def test_field_contains_missing():
    assert field_contains("msg", "error")({}) is False

def test_field_contains_non_string_coerced():
    # int coerced via str()
    assert field_contains("code", "42")({"code": 4200}) is True

# ---------------------------------------------------------------------------
# after_ts / before_ts
# ---------------------------------------------------------------------------

BASE = 1_000_000.0

def test_after_ts_match():
    assert after_ts(BASE)({"ts": BASE + 1}) is True

def test_after_ts_equal():
    assert after_ts(BASE)({"ts": BASE}) is True

def test_after_ts_miss():
    assert after_ts(BASE)({"ts": BASE - 1}) is False

def test_after_ts_no_ts():
    assert after_ts(BASE)({"kind": "x"}) is False

def test_before_ts_match():
    assert before_ts(BASE)({"ts": BASE - 1}) is True

def test_before_ts_equal():
    # strictly less-than
    assert before_ts(BASE)({"ts": BASE}) is False

def test_before_ts_iso_string():
    import datetime
    dt = datetime.datetime(2001, 9, 9, 1, 46, 40, tzinfo=datetime.timezone.utc)
    iso = dt.isoformat()
    # 2001-09-09T01:46:40+00:00 = 1_000_000_000.0 seconds
    assert after_ts(999_999_999.0)({"ts": iso}) is True

def test_after_ts_milliseconds_heuristic():
    # 1_000_000_000_000 ms = 1_000_000_000 s
    assert after_ts(999_999_999.0)({"ts": 1_000_000_000_000}) is True

# ---------------------------------------------------------------------------
# has_error
# ---------------------------------------------------------------------------

def test_has_error_truthy_string():
    assert has_error()({"error": "connection refused"}) is True

def test_has_error_truthy_dict():
    assert has_error()({"error": {"code": 500}}) is True

def test_has_error_false_value():
    assert has_error()({"error": ""}) is False

def test_has_error_false_none():
    assert has_error()({"error": None}) is False

def test_has_error_missing():
    assert has_error()({"kind": "x"}) is False

# ---------------------------------------------------------------------------
# Combinators
# ---------------------------------------------------------------------------

def test_all_of_both_pass():
    assert all_of(lane_is("a"), kind_is("tool_call"))({"lane": "a", "kind": "tool_call"}) is True

def test_all_of_one_fails():
    assert all_of(lane_is("a"), kind_is("tool_call"))({"lane": "b", "kind": "tool_call"}) is False

def test_all_of_empty_returns_true():
    assert all_of()({"anything": 1}) is True

def test_any_of_one_passes():
    assert any_of(lane_is("a"), lane_is("b"))({"lane": "b"}) is True

def test_any_of_none_pass():
    assert any_of(lane_is("a"), lane_is("b"))({"lane": "c"}) is False

def test_any_of_empty_returns_false():
    assert any_of()({"anything": 1}) is False

def test_negate_true_becomes_false():
    assert negate(lane_is("a"))({"lane": "a"}) is False

def test_negate_false_becomes_true():
    assert negate(lane_is("a"))({"lane": "b"}) is True

def test_nested_combinators():
    pred = all_of(
        any_of(lane_is("sup"), lane_is("worker")),
        negate(kind_is("session_open")),
    )
    assert pred({"lane": "sup", "kind": "tool_call"}) is True
    assert pred({"lane": "sup", "kind": "session_open"}) is False
    assert pred({"lane": "other", "kind": "tool_call"}) is False
