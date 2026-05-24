"""CLI entry point for trace-filter.

Usage:
    python3 -m trace_filter [OPTIONS] PATH

Options:
    --lane LANE         keep only events where lane == LANE
    --kind KIND         keep only events where kind/event_type == KIND
    --after TS          keep events with ts >= TS (seconds since epoch)
    --before TS         keep events with ts < TS (seconds since epoch)
    --field KEY=VALUE   keep events where field KEY == VALUE (string match)
    --errors            keep only events with a truthy "error" field
    -o / --output PATH  write output to PATH instead of stdout
    --count             print event count to stderr (always on when -o is used)
"""

from __future__ import annotations

import json
import sys
from pathlib import Path


def _parse_field(raw: str) -> tuple[str, str]:
    """Split KEY=VALUE. Raises SystemExit on bad format."""
    if "=" not in raw:
        print(f"trace-filter: --field must be KEY=VALUE, got {raw!r}", file=sys.stderr)
        sys.exit(1)
    key, _, value = raw.partition("=")
    return key.strip(), value


def main(argv: list[str] | None = None) -> None:
    import argparse

    parser = argparse.ArgumentParser(
        prog="trace-filter",
        description="Filter events from an agent JSONL trace.",
    )
    parser.add_argument("path", help="JSONL file to filter")
    parser.add_argument("--lane", help="keep only events from this lane")
    parser.add_argument("--kind", help="keep only events with this kind/event_type")
    parser.add_argument("--after", type=float, help="keep events with ts >= TS")
    parser.add_argument("--before", type=float, help="keep events with ts < TS")
    parser.add_argument("--field", metavar="KEY=VALUE", help="keep events where field equals value")
    parser.add_argument("--errors", action="store_true", help="keep only events with a truthy error field")
    parser.add_argument("-o", "--output", help="write output to FILE instead of stdout")
    parser.add_argument("--count", action="store_true", help="print event count to stderr")
    args = parser.parse_args(argv)

    from . import (
        TraceFilterError,
        all_of,
        field_equals,
        filter_trace,
        has_error,
        iter_jsonl,
        kind_is,
        lane_is,
    )
    from .predicates import after_ts, before_ts

    try:
        events = list(iter_jsonl(args.path))
    except TraceFilterError as e:
        print(f"trace-filter: {e}", file=sys.stderr)
        sys.exit(1)

    kwargs: dict = {}
    if args.lane:
        kwargs["lane"] = args.lane
    if args.kind:
        kwargs["kind"] = args.kind
    if args.after is not None:
        kwargs["after"] = args.after
    if args.before is not None:
        kwargs["before"] = args.before
    if args.field:
        key, value = _parse_field(args.field)
        kwargs["field"] = key
        kwargs["field_value"] = value
    if args.errors:
        kwargs["predicate"] = has_error()

    result = filter_trace(events, **kwargs)

    if args.output:
        from . import write_jsonl
        n = write_jsonl(result, args.output)
        print(f"trace-filter: wrote {n} events to {args.output}", file=sys.stderr)
    else:
        for ev in result:
            print(json.dumps(ev, ensure_ascii=False))

    if args.count and not args.output:
        print(f"trace-filter: {len(result)} events", file=sys.stderr)


if __name__ == "__main__":
    main()
