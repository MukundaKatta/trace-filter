"""Tests for trace_filter.filter (filter_trace, load_jsonl, write_jsonl, iter_jsonl)."""

import json
import sys
import os
import tempfile
from pathlib import Path

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "../src"))

import pytest
from trace_filter import (
    TraceFilterError,
    field_equals,
    filter_trace,
    has_error,
    iter_jsonl,
    kind_is,
    lane_is,
    load_jsonl,
    write_jsonl,
)


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

BASE_TS = 1_779_638_601.0

EVENTS = [
    {"ts": BASE_TS + 0.0, "lane": "sup", "kind": "session_open", "msg": "start"},
    {"ts": BASE_TS + 0.1, "lane": "sup", "kind": "tool_call", "tool": "spawn_worker"},
    {"ts": BASE_TS + 0.2, "lane": "w1", "kind": "session_open", "msg": "w1 start"},
    {"ts": BASE_TS + 0.3, "lane": "w1", "kind": "tool_call", "tool": "search_web"},
    {"ts": BASE_TS + 0.4, "lane": "w1", "kind": "tool_ok", "tool": "search_web"},
    {"ts": BASE_TS + 0.5, "lane": "w2", "kind": "tool_call", "tool": "summarize", "error": "timeout"},
    {"ts": BASE_TS + 0.6, "lane": "sup", "kind": "session_close", "msg": "done"},
]


def _write_jsonl_temp(events: list[dict]) -> Path:
    tmp = tempfile.NamedTemporaryFile(suffix=".jsonl", delete=False, mode="w")
    for ev in events:
        tmp.write(json.dumps(ev) + "\n")
    tmp.close()
    return Path(tmp.name)


# ---------------------------------------------------------------------------
# load_jsonl
# ---------------------------------------------------------------------------

def test_load_jsonl_basic():
    p = _write_jsonl_temp(EVENTS)
    try:
        loaded = load_jsonl(p)
        assert len(loaded) == len(EVENTS)
        assert loaded[0]["lane"] == "sup"
    finally:
        p.unlink()


def test_load_jsonl_skips_blank_lines():
    tmp = tempfile.NamedTemporaryFile(suffix=".jsonl", delete=False, mode="w")
    tmp.write('{"ts": 1.0}\n')
    tmp.write("\n")
    tmp.write('{"ts": 2.0}\n')
    tmp.close()
    p = Path(tmp.name)
    try:
        loaded = load_jsonl(p)
        assert len(loaded) == 2
    finally:
        p.unlink()


def test_load_jsonl_missing_file():
    with pytest.raises(TraceFilterError, match="does not exist"):
        load_jsonl("/tmp/does_not_exist_xyz.jsonl")


def test_load_jsonl_bad_json():
    tmp = tempfile.NamedTemporaryFile(suffix=".jsonl", delete=False, mode="w")
    tmp.write("not json\n")
    tmp.close()
    p = Path(tmp.name)
    try:
        with pytest.raises(TraceFilterError, match="invalid JSON"):
            load_jsonl(p)
    finally:
        p.unlink()


def test_load_jsonl_non_dict():
    tmp = tempfile.NamedTemporaryFile(suffix=".jsonl", delete=False, mode="w")
    tmp.write("[1, 2, 3]\n")
    tmp.close()
    p = Path(tmp.name)
    try:
        with pytest.raises(TraceFilterError, match="expected JSON object"):
            load_jsonl(p)
    finally:
        p.unlink()


# ---------------------------------------------------------------------------
# write_jsonl
# ---------------------------------------------------------------------------

def test_write_jsonl_count():
    tmp = tempfile.NamedTemporaryFile(suffix=".jsonl", delete=False)
    tmp.close()
    p = Path(tmp.name)
    try:
        n = write_jsonl(EVENTS, p)
        assert n == len(EVENTS)
        reloaded = load_jsonl(p)
        assert reloaded == EVENTS
    finally:
        p.unlink()


# ---------------------------------------------------------------------------
# iter_jsonl
# ---------------------------------------------------------------------------

def test_iter_jsonl_streams():
    p = _write_jsonl_temp(EVENTS)
    try:
        it = iter_jsonl(p)
        first = next(it)
        assert first["kind"] == "session_open"
    finally:
        p.unlink()


# ---------------------------------------------------------------------------
# filter_trace — no predicate
# ---------------------------------------------------------------------------

def test_filter_no_args_returns_all():
    result = filter_trace(EVENTS)
    assert result == EVENTS


# ---------------------------------------------------------------------------
# filter_trace — convenience kwargs
# ---------------------------------------------------------------------------

def test_filter_by_lane():
    result = filter_trace(EVENTS, lane="sup")
    assert all(e["lane"] == "sup" for e in result)
    assert len(result) == 3  # session_open, tool_call, session_close


def test_filter_by_kind():
    result = filter_trace(EVENTS, kind="tool_call")
    assert all(e["kind"] == "tool_call" for e in result)
    assert len(result) == 3


def test_filter_by_after():
    cutoff = BASE_TS + 0.35
    result = filter_trace(EVENTS, after=cutoff)
    assert all(e["ts"] >= cutoff for e in result)
    assert len(result) == 3  # indices 4, 5, 6


def test_filter_by_before():
    cutoff = BASE_TS + 0.35
    result = filter_trace(EVENTS, before=cutoff)
    assert all(e["ts"] < cutoff for e in result)
    assert len(result) == 4  # indices 0, 1, 2, 3


def test_filter_by_field():
    result = filter_trace(EVENTS, field="tool", field_value="search_web")
    assert len(result) == 2  # tool_call + tool_ok


def test_filter_combined_lane_and_kind():
    result = filter_trace(EVENTS, lane="w1", kind="tool_call")
    assert len(result) == 1
    assert result[0]["tool"] == "search_web"


# ---------------------------------------------------------------------------
# filter_trace — predicate kwarg
# ---------------------------------------------------------------------------

def test_filter_by_predicate_has_error():
    result = filter_trace(EVENTS, predicate=has_error())
    assert len(result) == 1
    assert result[0]["lane"] == "w2"


def test_filter_predicate_and_convenience_anded():
    # predicate + lane arg combined
    result = filter_trace(EVENTS, lane="w2", predicate=has_error())
    assert len(result) == 1


def test_filter_predicate_and_convenience_miss():
    # predicate passes but lane doesn't match any w2+kind=tool_ok
    result = filter_trace(EVENTS, lane="w2", kind="tool_ok")
    assert len(result) == 0


def test_filter_empty_input():
    result = filter_trace([], lane="sup")
    assert result == []
