#!/usr/bin/env python3
"""Generate a JSON or CSV test matrix using a locally installed PICT or ACTS."""

import argparse
import csv
import io
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


BIN = Path(__file__).resolve().parent.parent / "bin"


def parse_table(text, delimiter, skip_comments=False):
    if skip_comments:
        lines = text.splitlines(keepends=True)
        while lines and lines[0].startswith("#"):
            lines.pop(0)
        text = "".join(lines)
    reader = csv.reader(io.StringIO(text, newline=""), delimiter=delimiter, strict=True)
    header = next(reader, None)
    if not header or any(not name.strip() for name in header) or len(set(header)) != len(header):
        raise ValueError("generator output has an empty or duplicate column name")
    rows = []
    for row in reader:
        if len(row) != len(header):
            raise ValueError(f"generator output row {reader.line_num} has {len(row)} columns, expected {len(header)}")
        rows.append(dict(zip(header, row)))
    if not rows:
        raise ValueError("generator returned no test cases")
    return header, rows


def run_generator(command):
    result = subprocess.run(command, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if result.returncode:
        raise RuntimeError(f"generator exited with status {result.returncode}: {result.stderr.strip() or result.stdout.strip()}")
    return result.stdout


def scalar(value, type_name=None):
    """Convert a model value to a JSON scalar, preserving explicitly typed values."""
    converters = {
        "string": lambda item: item,
        "str": lambda item: item,
        "integer": int,
        "int": int,
        "number": float,
        "float": float,
        "boolean": lambda item: {"true": True, "false": False}[item.lower()],
        "bool": lambda item: {"true": True, "false": False}[item.lower()],
        "null": lambda item: None if item.lower() == "null" else _invalid_type(item, "null"),
    }
    if type_name:
        try:
            return converters[type_name.lower()](value)
        except KeyError as error:
            if type_name.lower() in ("boolean", "bool"):
                raise ValueError(f"invalid boolean value: {value}") from error
            raise ValueError(f"unsupported type {type_name!r}") from error
        except (TypeError, ValueError) as error:
            raise ValueError(f"cannot convert {value!r} to {type_name}") from error

    lowered = value.lower()
    if lowered in ("true", "false"):
        return lowered == "true"
    if lowered == "null":
        return None
    if re.fullmatch(r"[+-]?(?:0|[1-9]\d*)", value):
        try:
            return int(value)
        except ValueError:
            pass
    if re.fullmatch(r"[+-]?(?:\d+\.\d*|\.\d+)(?:[eE][+-]?\d+)?|[+-]?\d+[eE][+-]?\d+", value):
        try:
            return float(value)
        except ValueError:
            pass
    return value


def _invalid_type(value, expected):
    raise ValueError(f"cannot convert {value!r} to {expected}")


def typed_rows(rows, type_map=None):
    """Hydrate generator rows and retain a row-level invalid-partition marker."""
    type_map = type_map or {}
    typed = []
    for row in rows:
        converted = {}
        invalid = False
        for name, raw_value in row.items():
            negative = raw_value.startswith("~")
            value = raw_value[1:] if negative else raw_value
            invalid |= negative
            converted[name] = scalar(value, type_map.get(name))
        converted["_isInvalid"] = invalid
        typed.append(converted)
    return typed


def generate(tool, model, strength):
    if tool == "pict":
        executable = BIN / ("pict.exe" if os.name == "nt" else "pict")
        if not executable.is_file():
            raise FileNotFoundError(f"PICT not found at {executable}; run setup-tools first")
        return parse_table(run_generator([str(executable), str(model), f"/o:{strength}"]), "\t")

    jar = BIN / "acts.jar"
    if not jar.is_file():
        raise FileNotFoundError(f"ACTS not found at {jar}; see setup-tools for manual installation")
    with tempfile.TemporaryDirectory() as directory:
        output = Path(directory) / "matrix.csv"
        run_generator(["java", "-Dalgo=ipog", f"-Ddoi={strength}", "-Doutput=csv",
                       "-jar", str(jar), str(model), str(output)])
        if not output.is_file():
            raise ValueError("ACTS did not produce its CSV output")
        return parse_table(output.read_text(encoding="utf-8-sig"), ",", skip_comments=True)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tool", required=True, choices=("pict", "acts"))
    parser.add_argument("--model", required=True, type=Path)
    parser.add_argument("--strength", type=int, choices=(2, 3, 4), default=2)
    parser.add_argument("--format", required=True, choices=("json", "csv"))
    parser.add_argument(
        "--types",
        type=Path,
        help="JSON object mapping model columns to string, int, float, bool, or null",
    )
    args = parser.parse_args(argv)
    if not args.model.is_file():
        parser.error(f"model file not found: {args.model}")
    try:
        type_map = json.loads(args.types.read_text(encoding="utf-8")) if args.types else {}
        if not isinstance(type_map, dict) or any(not isinstance(value, str) for value in type_map.values()):
            raise ValueError("--types must contain a JSON object of column names to type names")
        header, rows = generate(args.tool, args.model.resolve(), args.strength)
        if args.format == "json":
            json.dump(typed_rows(rows, type_map), sys.stdout, ensure_ascii=False, indent=2)
            print()
        else:
            writer = csv.DictWriter(sys.stdout, fieldnames=header, lineterminator="\n")
            writer.writeheader()
            writer.writerows(rows)
    except (OSError, ValueError, csv.Error, RuntimeError) as error:
        print(f"Error: {error}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
