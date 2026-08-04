#!/usr/bin/env python3
"""Validate a CSV against a stage schema. Fails loudly, exits nonzero.

Usage: python3 scripts/validate.py <stage> <file.csv>
Stages: raw | clean | enriched | contacts | copy | campaign | analysis

Checks, in order:
  1. Every schema column exists in the header (missing columns are fatal).
     Extra columns are a warning only, never fatal.
  2. Per row: required columns are non-empty, enums are legal values,
     int/float/iso8601 columns parse when non-empty.

This script is the gate between stages. A stage must run it on its input
before doing any work, and on its own output before reporting success.
"""

import csv
import sys
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from schema import ENUMS, SCHEMAS

MAX_ERRORS_SHOWN = 25


def parse_iso8601(value):
    datetime.fromisoformat(value.replace("Z", "+00:00"))


def check_value(value, col_type):
    """Returns an error string or None. Empty values are handled by caller."""
    if col_type == "str":
        return None
    if col_type == "int":
        try:
            int(value)
        except ValueError:
            return f"expected int, got {value!r}"
        return None
    if col_type == "float":
        try:
            float(value)
        except ValueError:
            return f"expected float, got {value!r}"
        return None
    if col_type == "iso8601":
        try:
            parse_iso8601(value)
        except ValueError:
            return f"expected ISO 8601 timestamp, got {value!r}"
        return None
    if col_type.startswith("enum:"):
        enum_name = col_type.split(":", 1)[1]
        allowed = ENUMS[enum_name]
        if value not in allowed:
            return f"expected one of {allowed}, got {value!r}"
        return None
    return f"unknown type {col_type!r} in schema"


def main():
    if len(sys.argv) != 3:
        print(__doc__)
        sys.exit(2)

    stage, path = sys.argv[1], Path(sys.argv[2])
    if stage not in SCHEMAS:
        print(f"FAIL: unknown stage {stage!r}. Stages: {', '.join(SCHEMAS)}")
        sys.exit(2)
    if not path.exists():
        print(f"FAIL: file not found: {path}")
        sys.exit(2)

    spec = SCHEMAS[stage]
    with open(path, newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        header = reader.fieldnames or []

        expected = [name for name, _, _ in spec]
        missing = [c for c in expected if c not in header]
        extra = [c for c in header if c not in expected]

        if missing:
            print(f"FAIL: {path} does not conform to the {stage!r} schema.")
            print(f"  Missing columns: {', '.join(missing)}")
            print("  Refusing to proceed. Fix the upstream stage or the file.")
            sys.exit(1)
        if extra:
            print(f"  warning: extra columns ignored by contract: {', '.join(extra)}")

        errors = []
        row_count = 0
        for i, row in enumerate(reader, start=2):  # line 1 is the header
            row_count += 1
            for name, col_type, required in spec:
                value = (row.get(name) or "").strip()
                if not value:
                    if required:
                        errors.append(f"  line {i}: {name} is required but empty")
                    continue
                problem = check_value(value, col_type)
                if problem:
                    errors.append(f"  line {i}: {name}: {problem}")

    if errors:
        print(f"FAIL: {path} has {len(errors)} value violation(s) against the {stage!r} schema:")
        for e in errors[:MAX_ERRORS_SHOWN]:
            print(e)
        if len(errors) > MAX_ERRORS_SHOWN:
            print(f"  ... and {len(errors) - MAX_ERRORS_SHOWN} more")
        sys.exit(1)

    print(f"OK: {path} conforms to the {stage!r} schema ({row_count} rows)")


if __name__ == "__main__":
    main()
