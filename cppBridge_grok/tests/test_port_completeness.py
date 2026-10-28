"""The complete-port rule: every equation is translated, every function has a bitwise unit test,
and the regression record is bitwise identical (atol 0 and max_ulp 0).

Reference behaviour is the checker itself. A default elementwise budget is not a pass.
Nothing here loosens a tolerance to obtain a pass.
"""

import subprocess
import sys
import tempfile
import textwrap
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))

import port_completeness as pc  # noqa: E402
import verification_evidence as ve  # noqa: E402


def _write(path: Path, text: str) -> None:
    path.write_text(textwrap.dedent(text).lstrip("\n"), encoding="utf-8")


def _bitwise(call: str, expected: str) -> str:
    return (
        f"    got = {call}\n"
        f"    assert ulp_distance(got, {expected}) == 0 and not zero_signbit_differs(got, {expected})\n"
    )


def _log(root: Path, originals, translated, extras, **kwargs):
    dtype = kwargs.get("dtype", "float64")
    if kwargs.get("budget") == "default":
        limits = ve.limits(dtype, kwargs.get("rtol"), kwargs.get("atol"))
    else:
        limits = ve.limits(dtype, kwargs.get("rtol"), kwargs.get("atol"), kwargs.get("max_ulp", 0))
    subjects = [ve.subject(str(path), root) for path in list(originals) + list(translated) + list(extras)]
    ve.append(root / ".verification" / "log.jsonl", {
        "tool": kwargs.get("tool", pc.TOOL), "plugin": "cppbridge", "kind": kwargs.get("kind", "compare"),
        "name": "simulation_output", "key": "compare:port", "passed": kwargs.get("passed", True),
        "exit_status": kwargs.get("exit_status", 0),
        "tolerance": {"rtol": limits["rtol"], "atol": limits["atol"], "max_ulp": limits["max_ulp"]},
        "subjects": subjects, "flags": list(kwargs.get("flags") or []), "justification": kwargs.get("justification"),
        "detail": {"checker_version": kwargs.get("version", "2"), "dtype": dtype},
    })
    return root / ".verification" / "log.jsonl"


class PortCompleteness(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.orig = self.root / "orig.c"
        self.port = self.root / "port.py"
        self.unit = self.root / "test_port.py"
        self.ref = self.root / "ref.txt"
        self.out = self.root / "out.txt"
        self.inputs = self.root / "inputs.txt"
        _write(self.ref, "0\n")
        _write(self.out, "0\n")
        _write(self.inputs, "1\n")

    def tearDown(self):
        self.tmp.cleanup()

    def prime(self, original, translated, tests, **log_kwargs):
        _write(self.orig, original)
        _write(self.port, translated)
        _write(self.unit, tests)
        extras = log_kwargs.pop("extras", [self.ref, self.out, self.inputs])
        return _log(self.root, [self.orig], [self.port], extras, **log_kwargs)

    def check(self, log, **kwargs):
        return pc.check_port(
            originals=kwargs.get("originals", [str(self.orig)]),
            translated=kwargs.get("translated", [str(self.port)]),
            unit_tests=kwargs.get("unit_tests", [str(self.unit)]),
            regression_tests=kwargs.get("regression_tests", []),
            evidence_log=str(log),
            renames=kwargs.get("renames"),
        )

    def test_self_test_rejects_its_negative_controls(self):
        self.assertTrue(pc.run_self_test())

    def test_directives_state_the_rule(self):
        text = (ROOT / "rules" / "directives.md").read_text(encoding="utf-8")
        self.assertIn("port_completeness.py", text)
        self.assertIn("mathematically identical", text.lower())
        self.assertIn("unit test", text.lower())
        self.assertIn("regression", text.lower())
        self.assertIn("bitwise", text.lower())
        self.assertIn("investigate", text.lower())
        self.assertIn("max_ulp", text)

    def test_a_complete_port_passes_and_lists_the_formula(self):
        log = self.prime(
            """
            double scale(double x, double a) {
                double y = a * x + 1.0;
                return y;
            }
            int main(void) {
                return scale(2.0, 3.0) > 0.0 ? 0 : 1;
            }
            """,
            """
            def scale(x: float, a: float) -> float:
                y = a * x + 1.0
                return y

            def main() -> int:
                return 0 if scale(2.0, 3.0) > 0.0 else 1
            """,
            """
            def test_scale():
                got = scale(2.0, 3.0)
                assert ulp_distance(got, 7.0) == 0 and not zero_signbit_differs(got, 7.0)
            """,
        )
        report = self.check(log)
        self.assertEqual(report.failures, [], format_report(report))
        self.assertTrue(report.ok)
        self.assertEqual(report.exit_code, 0)
        texts = [eq.text for eq in report.equations]
        self.assertTrue(any("a * x + 1.0" in text for text in texts))
        self.assertFalse(any(text.strip().startswith("int n") for text in texts))

    def test_a_literal_return_is_not_an_equation_but_the_function_is_still_tested(self):
        log = self.prime(
            """
            int one(void) { return 1; }
            int main(void) { return one(); }
            """,
            """
            def one() -> int:
                return 1

            def main() -> int:
                return one()
            """,
            """
            def test_one():
                got = one()
                assert ulp_distance(got, 1.0) == 0 and not zero_signbit_differs(got, 1.0)
            """,
        )
        report = self.check(log)
        self.assertEqual(report.failures, [], format_report(report))
        self.assertFalse(any(eq.function == "one" for eq in report.equations))

    def test_missing_unit_test_self_comparison_and_a_comment_do_not_count(self):
        original = """
            double scale(double x) { return x + 1.0; }
            int main(void) { return scale(1.0) > 0.0 ? 0 : 1; }
        """
        translated = """
            def scale(x: float) -> float:
                return x + 1.0

            def main() -> int:
                return 0 if scale(1.0) > 0.0 else 1
        """
        log = self.prime(original, translated, "def test_other():\n    assert 1 == 1\n")
        missing = self.check(log)
        self.assertFalse(missing.ok)
        self.assertTrue(any("no unit test" in item and "scale" in item for item in missing.failures))

        _write(self.unit, "def test_scale():\n    assert scale(1.0) == scale(1.0)\n")
        selfish = self.check(log)
        self.assertTrue(any("no unit test" in item for item in selfish.failures))

        _write(self.unit, "def test_scale():\n    # scale(1.0) == 2.0\n    assert True\n")
        commented = self.check(log)
        self.assertTrue(any("no unit test" in item for item in commented.failures))

    def test_untranslated_marker_and_empty_body_fail(self):
        original = """
            double scale(double x) { return x + 1.0; }
            int main(void) { return scale(1.0) > 0.0 ? 0 : 1; }
        """
        log = self.prime(
            original,
            "def scale(x):\n    raise NotImplementedError('cppBridge: untranslated C/C++ statement')\n\n"
            "def main():\n    return 0\n",
            "def test_scale():\n" + _bitwise("scale(1.0)", "2.0"),
        )
        marked = self.check(log)
        self.assertTrue(any("not complete" in item and "scale" in item for item in marked.failures))

        _write(self.port, "def scale(x):\n    pass\n\ndef main():\n    return scale(1.0)\n")
        empty = self.check(log)
        self.assertTrue(any("empty body" in item for item in empty.failures))

    def test_a_renamed_function_must_be_declared(self):
        log = self.prime(
            """
            double scale(double x) { return x + 1.0; }
            int main(void) { return scale(1.0) > 0.0 ? 0 : 1; }
            """,
            """
            def scale_py(x: float) -> float:
                return x + 1.0

            def main() -> int:
                return 0 if scale_py(1.0) > 0.0 else 1
            """,
            "def test_scale():\n" + _bitwise("scale_py(1.0)", "2.0"),
        )
        unnamed = self.check(log)
        self.assertTrue(any("not defined" in item for item in unnamed.failures))
        renamed = self.check(log, renames={"scale": "scale_py"})
        self.assertEqual(renamed.failures, [], format_report(renamed))

    def test_a_helper_main_does_not_call_needs_a_bound_regression_test(self):
        _write(self.orig, textwrap.dedent("""
            double bias(double x) { return x + 1.0; }
            int main(void) { return 0; }
        """).lstrip("\n"))
        _write(self.port, "def bias(x):\n    return x + 1.0\n\ndef main():\n    return 0\n")
        _write(self.unit, "def test_bias():\n" + _bitwise("bias(1.0)", "2.0"))
        log = _log(self.root, [self.orig], [self.port], [self.ref, self.out, self.inputs])
        uncovered = self.check(log)
        self.assertTrue(any("not executed by the regression" in item and "bias" in item for item in uncovered.failures))

        reg = self.root / "test_regress.py"
        _write(reg, "def test_bias():\n" + _bitwise("bias(1.0)", "2.0"))
        bound = _log(self.root, [self.orig], [self.port], [self.ref, self.out, self.inputs, reg])
        covered = self.check(bound, regression_tests=[str(reg)], unit_tests=[str(self.unit)])
        self.assertEqual(covered.failures, [], format_report(covered))

    def test_a_looser_or_withheld_or_old_record_does_not_pass(self):
        original = "int main(void) { return 1 + 0; }\n"
        translated = "def main():\n    return 1 + 0\n"
        log = self.prime(original, translated, "")
        strict = self.check(log, unit_tests=[])
        self.assertEqual(strict.failures, [], format_report(strict))

        _log(self.root, [self.orig], [self.port], [self.ref, self.out, self.inputs], rtol=1e-6, max_ulp=1)
        loose = self.check(log, unit_tests=[])
        self.assertTrue(any("rtol" in item for item in loose.failures))

        root = Path(tempfile.mkdtemp(dir=self.root))
        for name in ("orig.c", "port.py", "ref.txt", "out.txt", "inputs.txt"):
            (root / name).write_text((self.root / name).read_text(encoding="utf-8"), encoding="utf-8")
        approved = root / ".verification" / "tolerance-approvals.json"
        approved.parent.mkdir(parents=True)
        approved.write_text('{"schema": "verification-tolerance-approvals/1"}\n', encoding="utf-8")
        _log(root, [root / "orig.c"], [root / "port.py"],
             [root / "ref.txt", root / "out.txt", root / "inputs.txt"], rtol=1e-6, max_ulp=1,
             justification="approved relaxation: not consulted")
        ignored = pc.check_port(originals=[str(root / "orig.c")], translated=[str(root / "port.py")],
                                 unit_tests=[], evidence_log=str(root / ".verification" / "log.jsonl"))
        self.assertTrue(any("rtol" in item for item in ignored.failures))

        _write(self.orig, original)
        _write(self.port, translated)
        fresh = self.root / "fresh"
        fresh.mkdir()
        for name in ("orig.c", "port.py", "ref.txt", "out.txt", "inputs.txt"):
            (fresh / name).write_text((self.root / name).read_text(encoding="utf-8"), encoding="utf-8")
        _log(fresh, [fresh / "orig.c"], [fresh / "port.py"],
             [fresh / "ref.txt", fresh / "out.txt", fresh / "inputs.txt"],
             passed=True, exit_status=3, flags=["withheld"])
        withheld = pc.check_port(originals=[str(fresh / "orig.c")], translated=[str(fresh / "port.py")],
                                  unit_tests=[], evidence_log=str(fresh / ".verification" / "log.jsonl"))
        self.assertTrue(any("did not pass" in item for item in withheld.failures))

    def test_stale_hash_old_checker_atol_and_max_ulp_fail(self):
        log = self.prime(
            "int main(void) { return 1 + 0; }\n",
            "def main():\n    return 1 + 0\n",
            "",
        )
        self.orig.write_text(self.orig.read_text(encoding="utf-8") + "\n", encoding="utf-8")
        stale = self.check(log, unit_tests=[])
        self.assertTrue(any("stale" in item or "does not bind" in item for item in stale.failures))

        _write(self.orig, "int main(void) { return 1 + 0; }\n")
        root = self.root / "old"
        root.mkdir()
        for name in ("orig.c", "port.py", "ref.txt", "out.txt", "inputs.txt"):
            (root / name).write_text((self.root / name).read_text(encoding="utf-8"), encoding="utf-8")
        _log(root, [root / "orig.c"], [root / "port.py"],
             [root / "ref.txt", root / "out.txt", root / "inputs.txt"], version="1")
        old = pc.check_port(originals=[str(root / "orig.c")], translated=[str(root / "port.py")],
                            unit_tests=[], evidence_log=str(root / ".verification" / "log.jsonl"))
        self.assertTrue(any("checker_version" in item for item in old.failures))

        root2 = self.root / "atol"
        root2.mkdir()
        for name in ("orig.c", "port.py", "ref.txt", "out.txt", "inputs.txt"):
            (root2 / name).write_text((self.root / name).read_text(encoding="utf-8"), encoding="utf-8")
        _log(root2, [root2 / "orig.c"], [root2 / "port.py"],
             [root2 / "ref.txt", root2 / "out.txt", root2 / "inputs.txt"], atol=1e-9)
        absolute = pc.check_port(originals=[str(root2 / "orig.c")], translated=[str(root2 / "port.py")],
                                  unit_tests=[], evidence_log=str(root2 / ".verification" / "log.jsonl"))
        self.assertTrue(any("atol" in item for item in absolute.failures))

        root3 = self.root / "ulp"
        root3.mkdir()
        for name in ("orig.c", "port.py", "ref.txt", "out.txt", "inputs.txt"):
            (root3 / name).write_text((self.root / name).read_text(encoding="utf-8"), encoding="utf-8")
        wide = ve.limits("float64")["max_ulp"] + 1
        _log(root3, [root3 / "orig.c"], [root3 / "port.py"],
             [root3 / "ref.txt", root3 / "out.txt", root3 / "inputs.txt"], max_ulp=wide)
        ulp = pc.check_port(originals=[str(root3 / "orig.c")], translated=[str(root3 / "port.py")],
                            unit_tests=[], evidence_log=str(root3 / ".verification" / "log.jsonl"))
        self.assertTrue(any("max_ulp" in item for item in ulp.failures))

    def test_default_budget_is_not_bitwise_and_zero_ulps_pass(self):
        original = "int main(void) { return 1 + 0; }\n"
        translated = "def main():\n    return 1 + 0\n"
        _write(self.orig, original)
        _write(self.port, translated)
        _log(self.root, [self.orig], [self.port], [self.ref, self.out, self.inputs],
             dtype="float32", budget="default")
        budget = self.check(self.root / ".verification" / "log.jsonl", unit_tests=[])
        self.assertTrue(any("bitwise" in item and "investigate" in item.lower() for item in budget.failures))

        _log(self.root, [self.orig], [self.port], [self.ref, self.out, self.inputs], dtype="float32")
        report = self.check(self.root / ".verification" / "log.jsonl", unit_tests=[])
        self.assertEqual(report.failures, [], format_report(report))

        root = self.root / "f32"
        root.mkdir()
        for name in ("orig.c", "port.py", "ref.txt", "out.txt", "inputs.txt"):
            (root / name).write_text((self.root / name).read_text(encoding="utf-8"), encoding="utf-8")
        _log(root, [root / "orig.c"], [root / "port.py"],
             [root / "ref.txt", root / "out.txt", root / "inputs.txt"], dtype="float32", max_ulp=9)
        nine = pc.check_port(originals=[str(root / "orig.c")], translated=[str(root / "port.py")],
                             unit_tests=[], evidence_log=str(root / ".verification" / "log.jsonl"))
        self.assertTrue(any("max_ulp" in item and "investigate" in item.lower() for item in nine.failures))

        wide = self.root / "f64"
        wide.mkdir()
        for name in ("orig.c", "port.py", "ref.txt", "out.txt", "inputs.txt"):
            (wide / name).write_text((self.root / name).read_text(encoding="utf-8"), encoding="utf-8")
        _log(wide, [wide / "orig.c"], [wide / "port.py"],
             [wide / "ref.txt", wide / "out.txt", wide / "inputs.txt"], budget="default")
        default64 = pc.check_port(originals=[str(wide / "orig.c")], translated=[str(wide / "port.py")],
                                   unit_tests=[], evidence_log=str(wide / ".verification" / "log.jsonl"))
        self.assertTrue(any("max_ulp" in item and "bitwise" in item for item in default64.failures))

    def test_include_class_method_file_scope_and_an_inlined_macro(self):
        log = self.prime(
            """
            #include <stdio.h>
            #define ADD(a, b) ((a) + (b))
            const double twopi = 2 * 3.0;
            struct S {
                double bar(double x) { return ADD(x, 1.0); }
            };
            int main(void) {
                S s;
                return s.bar(twopi) > 0.0 ? 0 : 1;
            }
            """,
            """
            twopi = 2 * 3.0

            def bar(x: float) -> float:
                return x + 1.0

            def main() -> int:
                return 0 if bar(twopi) > 0.0 else 1
            """,
            "def test_bar():\n" + _bitwise("bar(1.0)", "2.0"),
        )
        report = self.check(log)
        self.assertEqual(report.failures, [], format_report(report))
        self.assertTrue(any("ADD" in eq.text or "+" in eq.text for eq in report.equations))
        self.assertTrue(any(eq.function == "twopi" for eq in report.equations))

    def test_a_broken_log_or_unbalanced_source_is_not_a_pass(self):
        log = self.prime("int main(void) { return 1 + 0; }\n", "def main():\n    return 1 + 0\n", "")
        with log.open("a", encoding="utf-8") as handle:
            handle.write("{not json}\n")
        broken = self.check(log, unit_tests=[])
        self.assertEqual(broken.exit_code, 2)
        self.assertFalse(broken.ok)

        _write(self.orig, "int main(void) { return 1 +\n")
        unbalanced = self.check(log, unit_tests=[])
        self.assertEqual(unbalanced.exit_code, 2)

    def test_approximate_equality_fails_and_bitwise_forms_pass(self):
        original = """
            double scale(double x) { return x + 1.0; }
            int main(void) { return scale(1.0) > 0.0 ? 0 : 1; }
        """
        translated = """
            def scale(x: float) -> float:
                return x + 1.0

            def main() -> int:
                return 0 if scale(1.0) > 0.0 else 1
        """
        log = self.prime(original, translated, "def test_scale():\n    assert abs(scale(1.0) - 2.0) < 1e-12\n")
        approximate = self.check(log)
        self.assertTrue(any("bitwise" in item and "scale" in item for item in approximate.failures))
        self.assertTrue(any("investigate" in item.lower() for item in approximate.failures))

        _write(self.unit, "def test_scale():\n    assert math_isclose(scale(1.0), 2.0)\n")
        self.assertTrue(any("bitwise" in item for item in self.check(log).failures))

        _write(self.unit, "def test_scale():\n" + _bitwise("scale(1.0)", "2.0"))
        self.assertEqual(self.check(log).failures, [], format_report(self.check(log)))

        _write(self.unit, (
            "def test_scale():\n"
            "    assert compare_vectors([scale(1.0)], [2.0], rtol=1e-12, atol=0.0, max_ulp=0, bits=64)['passed']\n"
        ))
        self.assertEqual(self.check(log).failures, [], format_report(self.check(log)))

        _write(self.unit, (
            "def test_scale():\n"
            "    assert compare_vectors([scale(1.0)], [scale(1.0)], rtol=1e-12, atol=0, max_ulp=0, bits=64)['passed']\n"
        ))
        self.assertTrue(any("bitwise" in item for item in self.check(log).failures))

        _write(self.unit, (
            "def test_scale():\n"
            "    got = scale(1.0)\n"
            "    assert bit_cast<uint64_t>(got) == bit_cast<uint64_t>(2.0)\n"
        ))
        self.assertEqual(self.check(log).failures, [], format_report(self.check(log)))

    def test_cli_self_test_and_usage(self):
        script = ROOT / "scripts" / "port_completeness.py"
        good = subprocess.run([sys.executable, "-B", str(script), "--self-test"], capture_output=True, text=True)
        self.assertEqual(good.returncode, 0, good.stdout + good.stderr)
        usage = subprocess.run([sys.executable, "-B", str(script)], capture_output=True, text=True)
        self.assertEqual(usage.returncode, 2)


def format_report(report):
    return pc.format_report(report)


if __name__ == "__main__":
    unittest.main()
