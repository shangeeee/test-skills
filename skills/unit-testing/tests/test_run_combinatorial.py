import contextlib
import importlib.util
import io
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest import mock


SCRIPT = Path(__file__).resolve().parents[1] / "scripts" / "run-combinatorial.py"
SPEC = importlib.util.spec_from_file_location("run_combinatorial", SCRIPT)
wrapper = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(wrapper)


class WrapperTests(unittest.TestCase):
    def test_pict_output_preserves_values_and_quoted_tabs(self):
        header, rows = wrapper.parse_table('size\tlabel\n~0\t"hello\tworld"\n', "\t")
        self.assertEqual(header, ["size", "label"])
        self.assertEqual(rows, [{"size": "~0", "label": "hello\tworld"}])

    def test_acts_comments_and_quoted_csv(self):
        header, rows = wrapper.parse_table(
            '# ACTS\n# metadata\nsize,label\n1,"a,b"\n', ",", skip_comments=True
        )
        self.assertEqual(header, ["size", "label"])
        self.assertEqual(rows, [{"size": "1", "label": "a,b"}])

    def test_invalid_tables_are_rejected(self):
        for text in ("", "a,a\n1,2\n", "a,b\n1\n", "a,b\n"):
            with self.subTest(text=text), self.assertRaises(ValueError):
                wrapper.parse_table(text, ",")

    def test_pict_command_and_json(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / ("pict.exe" if wrapper.os.name == "nt" else "pict")).touch()
            model = root / "model.pict"
            model.touch()
            result = subprocess.CompletedProcess([], 0, "a\tb\n1\t2\n", "")
            stdout = io.StringIO()
            with mock.patch.object(wrapper, "BIN", root), \
                 mock.patch.object(wrapper.subprocess, "run", return_value=result) as run, \
                 contextlib.redirect_stdout(stdout):
                self.assertEqual(wrapper.main(["--tool", "pict", "--model", str(model),
                                               "--strength", "3", "--format", "json"]), 0)
            self.assertIn('"a": "1"', stdout.getvalue())
            self.assertEqual(run.call_args.args[0][-1], "/o:3")

    def test_acts_command_uses_csv_output_file(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "acts.jar").touch()

            def run(command):
                self.assertIn("-Dalgo=ipog", command)
                self.assertIn("-Ddoi=2", command)
                self.assertIn("-Doutput=csv", command)
                Path(command[-1]).write_text("# ACTS\nx,y\n1,2\n", encoding="utf-8")
                return "progress"

            with mock.patch.object(wrapper, "BIN", root), mock.patch.object(wrapper, "run_generator", side_effect=run):
                self.assertEqual(wrapper.generate("acts", root / "model.txt", 2),
                                 (["x", "y"], [{"x": "1", "y": "2"}]))

    def test_generator_failure_does_not_emit_json(self):
        with tempfile.TemporaryDirectory() as directory:
            model = Path(directory) / "model"
            model.touch()
            stdout, stderr = io.StringIO(), io.StringIO()
            with mock.patch.object(wrapper, "generate", side_effect=RuntimeError("failed")), \
                 contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                self.assertEqual(wrapper.main(["--tool", "pict", "--model", str(model),
                                               "--format", "json"]), 1)
            self.assertEqual(stdout.getvalue(), "")
            self.assertIn("failed", stderr.getvalue())


if __name__ == "__main__":
    unittest.main()
