import contextlib
import importlib.util
import io
import json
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
    def test_typed_rows_infer_scalars_and_mark_invalid_partitions(self):
        rows = wrapper.typed_rows([
            {"count": "4", "enabled": "true", "label": "001", "weight": "~0"}
        ])
        self.assertEqual(rows, [{
            "count": 4,
            "enabled": True,
            "label": "001",
            "weight": 0,
            "_isInvalid": True,
        }])

    def test_typed_rows_accept_explicit_column_types(self):
        rows = wrapper.typed_rows(
            [{"identifier": "001", "score": "2.5"}],
            {"identifier": "string", "score": "float"},
        )
        self.assertEqual(rows, [{"identifier": "001", "score": 2.5, "_isInvalid": False}])

    def test_reserved_marker_column_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "reserved"):
            wrapper.typed_rows([{"_isInvalid": "false"}])

    def test_acts_invalid_values_are_marked(self):
        with tempfile.TemporaryDirectory() as directory:
            model = Path(directory) / "model.acts.txt"
            model.write_text(
                "[System]\nName: Example\n\n[Parameter]\n"
                "size (int): 1, 2 ; 0, 3\nrole (enum): admin, user\n",
                encoding="utf-8",
            )
            invalid_values = wrapper.invalid_values_from_acts(model)
        self.assertEqual(invalid_values, {"size": {"0", "3"}})
        self.assertEqual(
            wrapper.typed_rows([{"size": "0", "role": "admin"}], invalid_values=invalid_values),
            [{"size": 0, "role": "admin", "_isInvalid": True}],
        )

    def test_non_finite_explicit_float_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "cannot convert"):
            wrapper.typed_rows([{"score": "NaN"}], {"score": "float"})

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
            self.assertEqual(json.loads(stdout.getvalue()), [{"a": 1, "b": 2, "_isInvalid": False}])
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
