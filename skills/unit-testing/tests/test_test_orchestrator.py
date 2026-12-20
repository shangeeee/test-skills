import importlib.util
from pathlib import Path
import tempfile
import unittest
import xml.etree.ElementTree as ET


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "test-orchestrator.py"
SPEC = importlib.util.spec_from_file_location("test_orchestrator", SCRIPT)
orchestrator = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(orchestrator)


class OrchestratorTests(unittest.TestCase):
    def test_reads_all_cases_from_junit_suites(self):
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "report.xml"
            report.write_text(
                '<testsuites><testsuite><testcase name="first"/>'
                '<testcase name="second"><skipped/></testcase></testsuite></testsuites>',
                encoding="utf-8",
            )
            cases = orchestrator.read_junit(report)
        self.assertEqual([case.attrib["name"] for case in cases], ["first", "second"])
        self.assertEqual(len(cases[1].findall("skipped")), 1)

    def test_rejects_junit_dtd(self):
        with tempfile.TemporaryDirectory() as directory:
            report = Path(directory) / "report.xml"
            report.write_text(
                '<!DOCTYPE testsuite [<!ENTITY x "x">]><testsuite><testcase name="&x;"/></testsuite>',
                encoding="utf-8",
            )
            with self.assertRaisesRegex(ValueError, "DTD"):
                orchestrator.read_junit(report)

    def test_parses_pytest_and_unittest_summaries(self):
        pytest_counts = orchestrator.summary_counts("3 passed, 1 failed, 2 skipped")
        self.assertEqual(pytest_counts, {"tests": 6, "failures": 1, "errors": 0, "skipped": 2})

        unittest_counts = orchestrator.summary_counts(
            "Ran 4 tests in 0.1s\n\nFAILED (failures=1, errors=1)"
        )
        self.assertEqual(unittest_counts, {"tests": 4, "failures": 1, "errors": 1, "skipped": 0})

    def test_discovers_python_unittest_suite(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            tests = root / "tests"
            tests.mkdir()
            (tests / "test_example.py").touch()
            suites = orchestrator.discover_suites(root)
        self.assertEqual(suites[0][0], "unit")
        self.assertIn("unittest", suites[0][1])

    def test_writes_aggregate_junit_counts(self):
        with tempfile.TemporaryDirectory() as directory:
            destination = Path(directory) / "junit.xml"
            cases = orchestrator.fallback_cases("unit", ["pytest"], 1, "1 failed", 0.2)
            failures, errors, skipped = orchestrator.write_junit(cases, destination, 0.2)
            root = ET.parse(destination).getroot()
        self.assertEqual((failures, errors, skipped), (1, 0, 0))
        self.assertEqual(root.attrib["tests"], "1")
        self.assertEqual(root.find("testsuite").attrib["failures"], "1")

    def test_missing_test_runner_becomes_a_junit_failure(self):
        with tempfile.TemporaryDirectory() as directory:
            report_dir = Path(directory) / "native"
            report_dir.mkdir()
            run = orchestrator.run_suite("unit", ["missing-test-runner"], 1, report_dir, Path(directory))
        self.assertEqual(run["returncode"], 127)
        self.assertIn("Could not start", run["output"])


if __name__ == "__main__":
    unittest.main()
