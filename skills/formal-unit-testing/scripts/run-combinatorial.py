#!/usr/bin/env python3
"""Generate a JSON or CSV test matrix using a locally installed PICT or ACTS."""

import argparse
import csv
import io
import json
import math
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile


BIN = Path(__file__).resolve().parent.parent / "bin"


def finite_float(value):
    result = float(value)
    if not math.isfinite(result):
        raise ValueError(f"non-finite JSON number: {value}")
    return result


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
        "number": finite_float,
        "float": finite_float,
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


def typed_rows(rows, type_map=None, invalid_values=None):
    """Hydrate generator rows and retain a row-level invalid-partition marker."""
    type_map = type_map or {}
    invalid_values = invalid_values or {}
    typed = []
    for row in rows:
        if "_isInvalid" in row:
            raise ValueError("_isInvalid is reserved for the generated invalid-partition marker")
        converted = {}
        invalid = False
        for name, raw_value in row.items():
            negative = raw_value.startswith("~")
            value = raw_value[1:] if negative else raw_value
            invalid |= negative or value in invalid_values.get(name, set())
            converted[name] = scalar(value, type_map.get(name))
        converted["_isInvalid"] = invalid
        typed.append(converted)
    return typed


def invalid_values_from_acts(model):
    """Read invalid-value lists from the ACTS template's semicolon notation."""
    invalid_values = {}
    in_parameters = False
    for line in model.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line.startswith("["):
            in_parameters = line.lower() == "[parameter]"
            continue
        if not in_parameters or not line or line.startswith(("#", "--")):
            continue
        match = re.match(r"^([^\s(]+)\s*\([^)]*\)\s*:\s*(.*)$", line)
        if not match:
            continue
        parts = match.group(2).split(";", 1)
        if len(parts) == 2 and parts[1].strip():
            invalid_values[match.group(1)] = {
                value.strip() for value in next(csv.reader([parts[1]], skipinitialspace=True))
            }
    return invalid_values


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
            unknown_types = set(type_map) - set(header)
            if unknown_types:
                raise ValueError(f"--types contains unknown columns: {', '.join(sorted(unknown_types))}")
            invalid_values = invalid_values_from_acts(args.model) if args.tool == "acts" else None
            json.dump(
                typed_rows(rows, type_map, invalid_values),
                sys.stdout,
                ensure_ascii=False,
                indent=2,
                allow_nan=False,
            )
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
