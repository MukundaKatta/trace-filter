# trace-filter

Filter events from agent JSONL audit logs by lane, kind, time range, or any field — composable predicates, zero runtime dependencies.

```bash
pip install trace-filter
```

## Why

After you merge N agent logs with [trace-merge](https://github.com/MukundaKatta/trace-merge) you might have 5000 events in one file. trace-filter is the next step: drill down to the events you care about without writing a one-off `grep | jq` pipeline every time.

```bash
# Only worker1's tool calls
python3 -m trace_filter merged.jsonl --lane worker1 --kind tool_call

# Events that had errors
python3 -m trace_filter merged.jsonl --errors

# A 2-second window
python3 -m trace_filter merged.jsonl --after 1779638601.0 --before 1779638603.0

# Filter to a specific tool
python3 -m trace_filter merged.jsonl --field tool=search_web
```

## Quickstart

```python
from trace_filter import filter_trace, load_jsonl

events = load_jsonl("merged.jsonl")

# Simple keyword filters (ANDed)
worker_tool_calls = filter_trace(events, lane="worker1", kind="tool_call")

# Composable predicates
from trace_filter import all_of, any_of, lane_is, kind_is, has_error, negate

result = filter_trace(events, predicate=all_of(
    any_of(lane_is("worker1"), lane_is("worker2")),
    negate(kind_is("session_open")),
))
```

## Predicates

| Predicate | Matches |
|---|---|
| `lane_is(name)` | `event["lane"] == name` |
| `kind_is(name)` | `event["kind"]` or `event["event_type"]` equals name |
| `field_equals(key, value)` | any field equals value (supports dot-notation) |
| `field_contains(key, substr)` | string field contains substr |
| `after_ts(ts)` | event timestamp >= ts (seconds since epoch) |
| `before_ts(ts)` | event timestamp < ts |
| `has_error()` | truthy `error` field |
| `all_of(*preds)` | AND |
| `any_of(*preds)` | OR |
| `negate(pred)` | NOT |

## Timestamp handling

trace-filter understands the same timestamp formats as trace-merge: float seconds, int seconds, int milliseconds (>1e12 heuristic), and ISO 8601 strings. The key is auto-detected from `ts`, `timestamp`, or `time`.

## Writing results

```python
from trace_filter import write_jsonl

n = write_jsonl(result, "worker1_tool_calls.jsonl")
print(f"wrote {n} events")
```

Or with the CLI:

```bash
python3 -m trace_filter merged.jsonl --lane worker1 -o worker1.jsonl
```

## Part of the agent trace toolchain

- [agenttrace](https://github.com/MukundaKatta/agenttrace) / [agentleash](https://github.com/MukundaKatta/agentleash) — write the logs
- [trace-merge](https://github.com/MukundaKatta/trace-merge) — stitch N logs into one chronological stream
- **trace-filter** — drill down to the events you care about
- [trace-tree](https://github.com/MukundaKatta/trace-tree) — render any JSONL as an ASCII tree
- [tool-call-diff](https://github.com/MukundaKatta/tool-call-diff) — compare two runs

## Testing

```bash
PYTHONPATH=src python3 -m pytest tests/ -q
# 58 passed
```

Zero runtime dependencies. Python 3.10+. MIT license.
