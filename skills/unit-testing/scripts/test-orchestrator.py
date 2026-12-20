#!/usr/bin/env python3
"""Run unit/flow test suites and aggregate native reports into JUnit XML."""

import argparse
from copy import deepcopy
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shlex
import subprocess
import sys
import time
import xml.etree.ElementTree as ET


def discover_suites(root):
    """Find conventional test commands without assuming a single language."""
    root = root.resolve()
    package = root / "package.json"
    if package.is_file():
        try:
            package_data = json.loads(package.read_text(encoding="utf-8"))
            scripts = package_data.get("scripts", {})
        except (OSError, ValueError):
            package_data = {}
            scripts = {}
        suites = []
        test_script = next((name for name in ("test", "test:unit", "unit") if name in scripts), None)
        if test_script:
            suites.append(("unit", ["npm", "run", test_script]))
        flow_script = next(
            (name for name in ("test:e2e", "test:integration", "e2e", "test:flows") if name in scripts),
            None,
        )
        if flow_script:
            suites.append(("flows", ["npm", "run", flow_script]))
        dependencies = {
            **package_data.get("dependencies", {}),
            **package_data.get("devDependencies", {}),
        }
        has_playwright_config = any(root.glob("playwright.config.*"))
        if has_playwright_config and dependencies.get("@playwright/test") and not any(
            suite == "flows" for suite, _ in suites
        ):
            suites.append(("flows", ["npx", "--no-install", "playwright", "test"]))
        if suites:
            return suites

    has_pytest = any((root / name).is_file() for name in ("pytest.ini", "pyproject.toml", "setup.cfg"))
    has_tests = (root / "tests").is_dir()
    if has_pytest and has_tests:
        flows = next((path for path in (root / "tests" / "e2e", root / "tests" / "flows") if path.is_dir()), None)
        if flows:
            return [
                ("unit", [sys.executable, "-m", "pytest", "tests", "--ignore", str(flows.relative_to(root))]),
                ("flows", [sys.executable, "-m", "pytest", str(flows.relative_to(root))]),
            ]
        return [("unit", [sys.executable, "-m", "pytest"])]

    if (root / "go.mod").is_file():
        return [("unit", ["go", "test", "./..."])]
    if (root / "pom.xml").is_file():
        return [("unit", ["mvn", "test"])]
    if any(root.glob("build.gradle*")):
        wrapper = root / ("gradlew.bat" if os.name == "nt" else "gradlew")
        return [("unit", [str(wrapper if wrapper.is_file() else "gradle"), "test"])]
    if list(root.glob("*.sln")) or list(root.glob("*.csproj")):
        project = next(iter(root.glob("*.sln")), None) or next(iter(root.glob("*.csproj")))
        return [("unit", ["dotnet", "test", str(project)])]

    unittest_dirs = [
        path.parent for path in root.rglob("test_*.py")
        if ".git" not in path.parts and "site-packages" not in path.parts
    ]
    if unittest_dirs:
        tests_dir = root / "tests"
        start_dir = tests_dir if tests_dir.is_dir() else unittest_dirs[0]
        return [("unit", [sys.executable, "-m", "unittest", "discover", "-s", str(start_dir)])]
    return []


def read_junit(path):
    """Return copied testcases from a JUnit XML file."""
    try:
        content = path.read_bytes()
        if b"<!DOCTYPE" in content.upper() or b"<!ENTITY" in content.upper():
            raise ValueError("DTD and entity declarations are not allowed")
        root = ET.fromstring(content)
    except (ET.ParseError, OSError, ValueError) as error:
        raise ValueError(f"invalid JUnit report {path}: {error}") from error
    if root.tag not in ("testsuite", "testsuites"):
        raise ValueError(f"unsupported report root in {path}: {root.tag}")
    return [deepcopy(case) for case in root.iter("testcase")]


def summary_counts(output):
    """Extract useful counts from common pytest and unittest terminal summaries."""
    counts = {"tests": 0, "failures": 0, "errors": 0, "skipped": 0}
    for label in ("passed", "failed", "error", "errors", "skipped", "xfailed", "xpassed"):
        matches = re.findall(rf"\b(\d+)\s+{label}\b", output, re.IGNORECASE)
        if matches:
            amount = int(matches[-1])
            counts["tests"] += amount
            if label == "failed":
                counts["failures"] += amount
            elif label in ("error", "errors"):
                counts["errors"] += amount
            elif label in ("skipped", "xfailed"):
                counts["skipped"] += amount
    ran = re.search(r"\bRan\s+(\d+)\s+tests?\b", output)
    if ran:
        counts["tests"] = int(ran.group(1))
        details = re.search(r"FAILED\s+\(([^)]*)\)", output)
        if details:
            for name, number in re.findall(r"(failures|errors|skipped)=(\d+)", details.group(1)):
                counts[name] = int(number)
    return counts


def fallback_cases(suite, command, returncode, output, duration):
    counts = summary_counts(output)
    total = max(counts["tests"], 1)
    cases = []
    for index in range(total):
        case = ET.Element(
            "testcase",
            name=f"{suite} test {index + 1}" if counts["tests"] else "command",
            classname=suite,
            time=f"{duration / total:.6f}",
        )
        if index < counts["failures"]:
            ET.SubElement(case, "failure", message="test failed").text = output[-8000:]
        elif index < counts["failures"] + counts["errors"]:
            ET.SubElement(case, "error", message="test errored").text = output[-8000:]
        elif index >= total - counts["skipped"]:
            ET.SubElement(case, "skipped")
        elif returncode and counts["tests"] == 0 and index == 0:
            ET.SubElement(case, "failure", message=f"command exited with status {returncode}").text = output[-8000:]
        cases.append(case)
    return cases


def run_suite(suite, command, index, report_dir, cwd):
    command = list(command)
    generated_report = report_dir / f"{suite}-{index}.xml"
    environment = os.environ.copy()
    lower_command = [part.lower() for part in command]
    if any(part == "pytest" for part in lower_command) and not any("junitxml" in part for part in lower_command):
        command.append(f"--junitxml={generated_report}")
    elif any(part == "vitest" for part in lower_command):
        if not any("reporter" in part for part in lower_command):
            command.extend(["--reporter=junit", f"--outputFile={generated_report}"])
    elif any("playwright" in part for part in lower_command):
        if not any("reporter" in part for part in lower_command):
            command.append("--reporter=junit")
        environment["PLAYWRIGHT_JUNIT_OUTPUT_NAME"] = str(generated_report)

    started = time.monotonic()
    try:
        result = subprocess.run(
            command, cwd=cwd, capture_output=True, text=True, errors="replace", env=environment
        )
    except OSError as error:
        result = subprocess.CompletedProcess(command, 127, "", f"Could not start test command: {error}")
    duration = time.monotonic() - started
    output = f"{result.stdout}\n{result.stderr}".strip()
    return {
        "suite": suite,
        "command": command,
        "returncode": result.returncode,
        "output": output,
        "duration": duration,
        "generated_report": generated_report,
    }


def aggregate_reports(runs, report_dir, external_report_dir=None):
    cases = []
    report_paths = set(report_dir.glob("*.xml"))
    if external_report_dir and external_report_dir.is_dir():
        report_paths.update(external_report_dir.rglob("*.xml"))
    for run in runs:
        for pattern in ("**/surefire-reports/TEST-*.xml", "**/build/test-results/**/*.xml"):
            report_paths.update(
                path for path in Path(run["cwd"]).glob(pattern)
                if path.is_file() and path.stat().st_mtime >= run["started_at"]
            )

    parsed_suites = set()
    external_reports_found = False
    for path in sorted(report_paths):
        try:
            parsed = read_junit(path)
        except ValueError as error:
            print(f"Warning: {error}", file=sys.stderr)
            continue
        cases.extend(parsed)
        for run in runs:
            is_external = external_report_dir and path.is_relative_to(external_report_dir)
            is_build_report = (
                "surefire-reports" in path.parts or "test-results" in path.parts
            ) and path.stat().st_mtime >= run["started_at"]
            if path == run["generated_report"] or is_build_report:
                parsed_suites.add(run["suite"])
            if is_external:
                external_reports_found = True
    if external_reports_found:
        parsed_suites.update(run["suite"] for run in runs)
    for run in runs:
        if run["suite"] not in parsed_suites:
            cases.extend(fallback_cases(
                run["suite"], run["command"], run["returncode"], run["output"], run["duration"]
            ))
    return cases


def write_junit(cases, destination, duration):
    suite = ET.Element("testsuite", name="test-orchestrator")
    failures = errors = skipped = 0
    for case in cases:
        failures += len(case.findall("failure"))
        errors += len(case.findall("error"))
        skipped += len(case.findall("skipped"))
        suite.append(case)
    suite.attrib.update({
        "tests": str(len(cases)),
        "failures": str(failures),
        "errors": str(errors),
        "skipped": str(skipped),
        "time": f"{duration:.6f}",
    })
    root = ET.Element("testsuites", tests=str(len(cases)), failures=str(failures), errors=str(errors),
                      skipped=str(skipped), time=f"{duration:.6f}")
    root.append(suite)
    destination.parent.mkdir(parents=True, exist_ok=True)
    ET.indent(root, space="  ")
    ET.ElementTree(root).write(destination, encoding="utf-8", xml_declaration=True)
    return failures, errors, skipped


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", action="store_true", help="run discovered or explicitly supplied suites")
    parser.add_argument("--unit-command", help="unit test command (parsed as arguments; never run through a shell)")
    parser.add_argument("--flows-command", help="flow test command (parsed as arguments; never run through a shell)")
    parser.add_argument("--root", type=Path, default=Path.cwd(), help="repository root (default: current directory)")
    parser.add_argument("--output", type=Path, default=Path(".test-reports/junit.xml"), help="aggregate JUnit XML path")
    parser.add_argument("--report-dir", type=Path, help="additional directory containing native JUnit XML reports")
    args = parser.parse_args(argv)
    if not args.run:
        parser.error("--run is required")

    root = args.root.resolve()
    explicit = []
    if args.unit_command:
        explicit.append(("unit", shlex.split(args.unit_command)))
    if args.flows_command:
        explicit.append(("flows", shlex.split(args.flows_command)))
    if any(not command for _, command in explicit):
        parser.error("test commands must not be empty")
    suites = explicit or discover_suites(root)
    if not suites:
        print("Error: no supported test suite found; supply --unit-command and/or --flows-command", file=sys.stderr)
        return 2

    run_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
    report_dir = root / ".test-reports" / run_id / "native"
    report_dir.mkdir(parents=True, exist_ok=True)
    runs = []
    for index, (suite, command) in enumerate(suites, start=1):
        print(f"[{suite}] {' '.join(command)}")
        started_at = time.time()
        run = run_suite(suite, command, index, report_dir, root)
        run["cwd"] = root
        run["started_at"] = started_at
        runs.append(run)
        if run["output"]:
            print(run["output"])
        print(f"[{suite}] exit status {run['returncode']}")

    cases = aggregate_reports(runs, report_dir, args.report_dir.resolve() if args.report_dir else None)
    destination = args.output if args.output.is_absolute() else root / args.output
    duration = sum(run["duration"] for run in runs)
    failures, errors, skipped = write_junit(cases, destination, duration)
    print(f"JUnit: {destination} ({len(cases)} tests, {failures} failures, {errors} errors, {skipped} skipped)")
    return 1 if any(run["returncode"] for run in runs) or failures or errors else 0


if __name__ == "__main__":
    sys.exit(main())
